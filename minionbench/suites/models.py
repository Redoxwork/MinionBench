"""Model/provider behavior: typed provider errors, model identity, clean replies."""

from __future__ import annotations

from openminion import Agent, ProviderError, tool

from ..config import expected_model
from ..core import Ctx, bench


@bench("mdl.bad_model", "models", "An unknown model id raises a typed ProviderError")
def bad_model(ctx: Ctx) -> None:
    raised = None
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, model="nonexistent/minionbench-model") as agent:
        try:
            agent.run("hi")
        except ProviderError as exc:
            raised = exc
    ctx.check("ProviderError raised", raised is not None)
    if raised is not None:
        ctx.evidence("code", getattr(raised, "code", ""))
        ctx.evidence("message", str(raised)[:300])
        ctx.check("error has a code", bool(getattr(raised, "code", "")))


@bench("mdl.agent_identity", "models", "The run reports the agent profile it ran on")
def agent_identity(ctx: Ctx) -> None:
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id) as agent:
        run = ctx.record(agent.run("Reply with the word: hello"))
    got = (run.metadata or {}).get("agent", "")
    ctx.evidence("reported_agent", got)
    ctx.check("metadata.agent matches agent_id", got == ctx.agent_id, got)


@bench("mdl.model_reported", "models",
       "The run reports which provider model actually served it", finding="F-09")
def model_reported(ctx: Ctx) -> None:
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id) as agent:
        run = ctx.record(agent.run("Reply with the word: hello"))
    want = expected_model(ctx.agent_id)
    got = str((run.metadata or {}).get("model", ""))
    ctx.evidence("expected", want)
    ctx.evidence("reported", got)
    ctx.check("metadata.model names the provider model", bool(want) and want in got, f"reported={got} configured={want}")


@bench(
    "mdl.no_markup_leak",
    "models",
    "Replies after a tool call contain no raw tool-call markup",
    finding="F-03",
)
def no_markup_leak(ctx: Ctx) -> None:
    @tool(min_scope="READ_ONLY", idempotent=True)
    def get_locker_code(city: str) -> str:
        """Return the locker code for the office in a city."""
        return f"locker code for {city} is LK-{ctx.nonce}"

    texts = []
    with Agent(
        runtime=ctx.runtime,
        agent_id=ctx.agent_id,
        tools=[get_locker_code],
        instructions="Use tools when needed. Answer in one short sentence.",
    ) as agent:
        for city in ("Abuja", "Lagos"):
            run = ctx.record(agent.run(f"What is the locker code for the {city} office?"))
            texts.append(run.text)
    ctx.evidence("texts", texts)
    ctx.check("no raw tool-call markup", not any(ctx.leaks_markup(t) for t in texts), texts)
    ctx.check("answers grounded in tool", all(ctx.has(t, f"LK-{ctx.nonce}") for t in texts))
