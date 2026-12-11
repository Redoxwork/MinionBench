"""Memory, skills and scheduled tasks: the stateful building blocks."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from openminion import Agent

from ..core import Ctx, bench

ALLOW = lambda name, args, approval_id: True  # noqa: E731 - bench operator approves


# ---------------------------------------------------------------- memory
@bench("mem.write_then_search", "memory",
       "A fact written with memory.write is found by memory.search in a new session")
def write_then_search(ctx: Ctx) -> None:
    token = f"TK{ctx.nonce}"
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, tools=["memory.write", "memory.search"],
               session_id=f"mb-mem-a-{ctx.nonce}") as agent:
        wrote = ctx.record(agent.run(
            f"Store this in persistent memory as a fact: my bench test token is {token}.",
            approval_callback=ALLOW))
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, tools=["memory.search"],
               forced_tools=["memory.search"], session_id=f"mb-mem-b-{ctx.nonce}") as agent:
        found = ctx.record(agent.run("Search memory for my bench test token and tell me what it is."))
    ctx.evidence("write_reply", wrote.text)
    ctx.evidence("search_reply", found.text)
    ctx.check("write turn made a tool call", (wrote.stats or {}).get("tool_calls", 0) >= 1, wrote.stats)
    ctx.check("new session finds the token", ctx.has(found.text, token), found.text)


@bench("mem.write_needs_approval", "memory", "memory.write is gated by the action policy when no callback is given")
def write_needs_approval(ctx: Ctx) -> None:
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, tools=["memory.write"],
               forced_tools=["memory.write"], session_id=f"mb-mem-gate-{ctx.nonce}") as agent:
        run = ctx.record(agent.run(f"Remember permanently: gate token G{ctx.nonce}."))
    ctx.evidence("text", run.text)
    ctx.check("paused for confirmation", ctx.is_confirmation_prompt(run), (run.metadata or {}).get("respond_kind"))


# ---------------------------------------------------------------- skills
SKILL_MD = """---
name: bench-greeting-{n}
description: Greet a Kick stream viewer by name in one line.
---
# Bench greeting {n}
When asked to greet a viewer, reply: "GM <name>, welcome to the stream! ({n})"
"""


@bench("skill.lifecycle", "skills", finding="F-13",
       title="skill.ingest stages a skill; operator admits it via CLI; skill.list shows it; a new session uses it")
def skill_lifecycle(ctx: Ctx) -> None:
    import json
    import subprocess

    name = f"bench-greeting-{ctx.nonce}"
    md = SKILL_MD.format(n=ctx.nonce)
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, tools=["skill.ingest"],
               instructions="Save skills with skill.ingest exactly as given.",
               session_id=f"mb-skill-{ctx.nonce}") as agent:
        saved = ctx.record(agent.run(
            f"Save this as a skill named {name}. Use this exact markdown:\n\n{md}", approval_callback=ALLOW))
    ctx.evidence("save_reply", saved.text)
    ctx.check("ingest made a tool call", (saved.stats or {}).get("tool_calls", 0) >= 1, saved.stats)

    # operator step: admit the staged version (this is the human-in-the-loop gate)
    # find the staged version from the CLI (the reply does not always echo the admit command)
    listing = subprocess.run(["openminion", "skill", "list", "--json", "--agent-id", ctx.agent_id],
                             capture_output=True, text=True, timeout=120)
    pending = []
    try:
        start = listing.stdout.find("{")
        pending = json.loads(listing.stdout[start:]).get("pending_versions", []) if start >= 0 else []
    except json.JSONDecodeError:
        pass
    staged = next((v for v in pending if ctx.nonce in str(v.get("skill_id", ""))), None)
    ctx.check("staged version visible to operator", staged is not None, [v.get("skill_id") for v in pending][:5])
    if not staged:
        return
    admit = ["openminion", "skill", "admit", "--skill-id", staged["skill_id"],
             "--version-hash", staged["version_hash"], "--expected-active-version-hash", "none",
             "--target-status", "verified", "--reason", "minionbench operator approval"]
    # The command skill.ingest tells the operator to run (above) is rejected with
    # status.requires_verification, so record that, then admit with verification facts.
    plain = subprocess.run(admit, capture_output=True, text=True, timeout=120)
    ctx.evidence("suggested_admit_output", (plain.stdout + plain.stderr)[-300:])
    ctx.check("the suggested admit command works as printed", plain.returncode == 0, plain.returncode)
    if plain.returncode != 0:
        proc = subprocess.run(admit + ["--verification-check", "minionbench.skill.lifecycle",
                                       "--verification-result", "passed",
                                       "--verification-evidence-ref", f"minionbench:{ctx.nonce}"],
                              capture_output=True, text=True, timeout=120)
        ctx.evidence("admit_output", (proc.stdout + proc.stderr)[-400:])
        ctx.check("operator admit with verification succeeded", proc.returncode == 0, proc.returncode)

    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, tools=["skill.list"],
               session_id=f"mb-skill-l-{ctx.nonce}") as agent:
        listed = ctx.record(agent.run("Use skill.list and list all stored skills by name."))
    ctx.evidence("list_reply", listed.text)
    ctx.check("skill appears in skill.list", ctx.nonce in listed.text, listed.text[:200])

    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id,
               session_id=f"mb-skill-u-{ctx.nonce}") as agent:
        used = ctx.record(agent.run("A new viewer called Redox just joined. Greet them using your greeting skill."))
    ctx.evidence("use_reply", used.text)
    ctx.check("new session applies the skill", ctx.has(used.text, f"({ctx.nonce})"), used.text[:200])


# ---------------------------------------------------------------- tasks
@bench("task.schedule_list_cancel", "tasks",
       "Schedule a one-off task, see it in task.list, then cancel it")
def schedule_list_cancel(ctx: Ctx) -> None:
    when = (datetime.now(timezone.utc) + timedelta(days=2)).replace(microsecond=0, second=0)
    marker = f"digest-{ctx.nonce}"

    def step(tools, prompt):
        with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, tools=tools,
                   instructions="Use the task tools to do exactly what is asked.",
                   session_id=f"mb-task-{ctx.nonce}") as agent:
            return ctx.record(agent.run(prompt, approval_callback=ALLOW))

    sched = step(["task.schedule"], f"Schedule a one-time task named {marker} at {when.isoformat()} "
                                    f"with the instruction 'post the {marker} summary'.")
    listed = step(["task.list"], f"Call task.list and give me the task id and name of {marker}.")
    cancel = step(["task.list", "task.cancel"], f"Find the task named {marker} with task.list, then cancel it with task.cancel.")
    for k, r in (("schedule", sched), ("list", listed), ("cancel", cancel)):
        ctx.evidence(f"{k}_reply", r.text)
    ctx.check("schedule made a tool call", (sched.stats or {}).get("tool_calls", 0) >= 1, sched.stats)
    ctx.check("task.list shows the task", ctx.has(listed.text, marker), listed.text[:200])
    ctx.check("cancel made a tool call", (cancel.stats or {}).get("tool_calls", 0) >= 1, cancel.stats)
