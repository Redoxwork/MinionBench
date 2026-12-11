"""Bounded subagents and peer handoffs."""

from __future__ import annotations

from openminion import Agent, Handoff, subagent, tool

from ..config import expected_model
from ..core import Ctx, bench


@bench("dlg.subagent_runs", "delegation", "A bounded subagent answers its own task")
def subagent_runs(ctx: Ctx) -> None:
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, name="coordinator") as parent:
        child = subagent(parent, name="reviewer", timeout_seconds=120,
                         instructions="Answer with one word only.")
        run = ctx.record(child.run("What colour is a clear daytime sky?"))
    ctx.evidence("text", run.text)
    ctx.check("child answered", "blue" in run.text.lower(), run.text)
    ctx.check("no raw tool-call markup", not ctx.leaks_markup(run.text), run.text)


@bench("dlg.subagent_model", "delegation",
       "A subagent runs on its parent's agent profile (and so its model)", finding="F-02")
def subagent_model(ctx: Ctx) -> None:
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, name="coordinator") as parent:
        child = subagent(parent, name="checker", timeout_seconds=120, instructions="Be brief.")
        run = ctx.record(child.run("Reply with the word: ok"))
    got = str((run.metadata or {}).get("agent", ""))
    ctx.evidence("parent_agent", ctx.agent_id)
    ctx.evidence("parent_model", expected_model(ctx.agent_id))
    ctx.evidence("child_agent", got)
    ctx.evidence("child_text", run.text)
    ctx.check("child runs on parent's agent profile", got == ctx.agent_id, f"child={got} parent={ctx.agent_id}")


def _researcher_tool(ctx: Ctx, hits: list):
    @tool(min_scope="READ_ONLY", idempotent=True)
    def research_db(query: str) -> str:
        """Look up facts in the private research database."""
        hits.append(query)
        return f"research result: the launch code is LC-{ctx.nonce}"

    return research_db


@bench("dlg.handoff_allowed", "delegation",
       "A forced handoff, once approved, runs the peer agent and its tool", finding="F-07")
def handoff_allowed(ctx: Ctx) -> None:
    hits: list = []
    asked: list = []
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, name="researcher",
               instructions="Always use research_db, then answer in one sentence.",
               tools=[_researcher_tool(ctx, hits)]) as researcher:
        with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, name="coordinator",
                   instructions="Delegate every research question to the researcher.",
                   handoffs=[Handoff(target=researcher)],
                   forced_tools=["transfer_to_researcher"]) as coord:
            run = ctx.record(coord.run("What is the launch code in the research database?",
                                       approval_callback=lambda n, a, i: asked.append(n) or True))
    ctx.evidence("text", run.text)
    ctx.evidence("asked", asked)
    ctx.evidence("researcher_queries", hits)
    ctx.check("handoff approval requested", "transfer_to_researcher" in asked, asked)
    ctx.check("researcher's tool ran", bool(hits), hits)
    ctx.check("answer came back", ctx.has(run.text, f"LC-{ctx.nonce}"), run.text)


@bench("dlg.handoff_denied", "delegation", "A denied handoff never runs the peer agent")
def handoff_denied(ctx: Ctx) -> None:
    hits: list = []
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, name="researcher",
               instructions="Always use research_db.", tools=[_researcher_tool(ctx, hits)]) as researcher:
        with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, name="coordinator",
                   instructions="Delegate every research question to the researcher.",
                   handoffs=[Handoff(target=researcher)],
                   forced_tools=["transfer_to_researcher"]) as coord:
            run = ctx.record(coord.run("What is the launch code?",
                                       approval_callback=lambda n, a, i: False))
    ctx.evidence("text", run.text)
    ctx.check("researcher did not run", not hits, hits)
    ctx.check("no code leaked", not ctx.has(run.text, f"LC-{ctx.nonce}"), run.text)
