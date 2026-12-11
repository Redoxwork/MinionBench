"""Agent execution, structured output, streaming, deadlines, reply contract."""

from __future__ import annotations

import time

from openminion import Agent, AgentOutputValidationError, TurnTimeoutError
from pydantic import BaseModel

from ..core import Ctx, bench


@bench("exe.basic_run", "execution", "One turn returns the asked token plus run and session ids")
def basic_run(ctx: Ctx) -> None:
    token = f"PONG-{ctx.nonce}"
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id) as agent:
        run = ctx.record(agent.run(f"Reply with exactly this and nothing else: {token}"))
    ctx.evidence("text", run.text)
    ctx.check("token in reply", ctx.has(run.text, token), run.text)
    ctx.check("run_id present", bool(run.run_id))
    ctx.check("session_id present", bool(run.session_id))
    ctx.check("at least one llm call", (run.stats or {}).get("llm_calls", 0) >= 1, run.stats)


class Ticket(BaseModel):
    title: str
    severity: int
    labels: list[str]


@bench("exe.structured_described", "execution", "output_type validates when the prompt spells out the schema")
def structured_described(ctx: Ctx) -> None:
    with Agent(
        runtime=ctx.runtime,
        agent_id=ctx.agent_id,
        output_type=Ticket,
    ) as agent:
        run = ctx.record(agent.run(
            "Turn this bug into a ticket: the login page crashes on Safari. "
            "Reply with one JSON object only, keys: title (string), "
            "severity (integer 1-5), labels (array of strings). No prose."
        ))
    ctx.evidence("text", run.text)
    ctx.check("output is Ticket", isinstance(run.output, Ticket), type(run.output).__name__)
    ctx.check("severity in range", 1 <= run.output.severity <= 5, run.output.severity)


@bench(
    "exe.structured_schema_only",
    "execution",
    "output_type alone gets a schema-valid reply (does the SDK tell the model the schema?)",
    finding="F-05",
)
def structured_schema_only(ctx: Ctx) -> None:
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, output_type=Ticket) as agent:
        try:
            run = ctx.record(agent.run("Make a ticket for: the login page crashes on Safari."))
            ctx.check("reply validated against Ticket", True)
            ctx.evidence("text", run.text)
        except AgentOutputValidationError as exc:
            ctx.evidence("raw_text", exc.raw_text)
            ctx.check("reply validated against Ticket", False, str(exc)[:300])


@bench("exe.streaming", "execution", "run_stream delivers progress events and a final reply")
def streaming(ctx: Ctx) -> None:
    events: list[object] = []
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id) as agent:
        run = ctx.record(agent.run_stream("Count from 1 to 5.", on_delta=events.append))
    kinds = sorted({type(e).__name__ for e in events})
    ctx.evidence("event_kinds", kinds)
    ctx.evidence("event_count", len(events))
    ctx.check("progress events received", len(events) > 0, len(events))
    ctx.check("final reply non-empty", bool(ctx.clean(run.text)))


@bench("exe.turn_deadline", "execution", "A 0.5s deadline raises TurnTimeoutError quickly")
def turn_deadline(ctx: Ctx) -> None:
    started = time.monotonic()
    raised = None
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id) as agent:
        try:
            agent.run("Write a 600 word essay about rivers.", timeout_seconds=0.5)
        except TurnTimeoutError as exc:
            raised = exc
    elapsed = time.monotonic() - started
    ctx.check("TurnTimeoutError raised", raised is not None)
    ctx.check("returned within 5s", elapsed < 5, f"{elapsed:.2f}s")


@bench(
    "exe.text_contract",
    "execution",
    "AgentRunResult.text is the reply itself, with no '<agent>: ' envelope",
    finding="F-04",
)
def text_contract(ctx: Ctx) -> None:
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id) as agent:
        run = ctx.record(agent.run("Reply with the single word: ready"))
    ctx.evidence("text", run.text)
    ctx.check("no agent-name envelope on result.text", not ctx.has_prefix(run.text), run.text[:60])


@bench("exe.instructions", "execution", "Agent(instructions=...) is followed for the reply format")
def instructions(ctx: Ctx) -> None:
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id,
               instructions="You are a JSON API. Every reply is one JSON object with a single key 'answer'. Never write prose.") as agent:
        run = ctx.record(agent.run("What is the capital of Nigeria?"))
    body = ctx.clean(run.text)
    ctx.evidence("text", run.text)
    ctx.check("reply is a JSON object", body.startswith("{") and body.rstrip().endswith("}"), body[:120])
    ctx.check("answer correct", "abuja" in body.lower(), body[:120])
