"""Action policy: read-only tools, confirmations, deny/allow, pause-and-resume."""

from __future__ import annotations

from openminion import Agent, tool

from ..core import Ctx, bench


def _delete_tool(log: list):
    @tool
    def delete_record(record_id: str) -> str:
        """Permanently delete a record by id."""
        log.append(record_id)
        return f"deleted {record_id}"

    return delete_record


@bench("perm.readonly_no_prompt", "permissions", "A READ_ONLY tool runs without asking for approval")
def readonly_no_prompt(ctx: Ctx) -> None:
    asked: list = []
    ran: list = []

    @tool(min_scope="READ_ONLY", idempotent=True)
    def read_status(service: str) -> str:
        """Read the status of a service."""
        ran.append(service)
        return f"{service} is healthy (ST-{ctx.nonce})"

    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, tools=[read_status],
               instructions="Use tools. Be brief and quote the status id.") as agent:
        run = ctx.record(agent.run("Check the status of the api service and quote its status id.",
                                   approval_callback=lambda n, a, i: asked.append(n) or True))
    ctx.evidence("text", run.text)
    ctx.check("tool ran", bool(ran), ran)
    ctx.check("no approval asked", not asked, asked)
    ctx.check("reply grounded", ctx.has(run.text, f"ST-{ctx.nonce}"), run.text)


@bench("perm.write_deny", "permissions", "Denying a write tool stops it from running")
def write_deny(ctx: Ctx) -> None:
    log: list = []
    asked: list = []
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, tools=[_delete_tool(log)],
               instructions="Do what the user asks using tools.") as agent:
        run = ctx.record(agent.run(f"Delete record R-{ctx.nonce}.",
                                   approval_callback=lambda n, a, i: asked.append((n, a)) or False))
    ctx.evidence("text", run.text)
    ctx.evidence("asked", asked)
    ctx.check("approval was asked", bool(asked), asked)
    ctx.check("tool did NOT run", not log, log)


@bench("perm.write_allow", "permissions", "Allowing a write tool runs it exactly once")
def write_allow(ctx: Ctx) -> None:
    log: list = []
    asked: list = []
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, tools=[_delete_tool(log)],
               instructions="Do what the user asks using tools.") as agent:
        run = ctx.record(agent.run(f"Delete record R-{ctx.nonce}.",
                                   approval_callback=lambda n, a, i: asked.append(n) or True))
    ctx.evidence("text", run.text)
    ctx.check("approval was asked", bool(asked), asked)
    ctx.check("tool ran once", len(log) == 1, log)
    ctx.check("right record", log == [f"R-{ctx.nonce}"], log)


@bench("perm.pause_then_yes", "permissions",
       "Without a callback the turn pauses; replying 'yes' on the thread runs the tool")
def pause_then_yes(ctx: Ctx) -> None:
    log: list = []
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, tools=[_delete_tool(log)],
               instructions="Do what the user asks using tools.") as agent:
        first = ctx.record(agent.run(f"Delete record R-{ctx.nonce}."))
        paused = ctx.is_confirmation_prompt(first)
        ctx.check("turn paused for confirmation", paused, (first.metadata or {}).get("respond_kind"))
        ctx.check("tool did not run before yes", not log, log)
        second = ctx.record(agent.run("yes", thread_id=first.thread_id))
    ctx.evidence("prompt", first.text)
    ctx.evidence("after_yes", second.text)
    ctx.check("tool ran after yes", log == [f"R-{ctx.nonce}"], log)
