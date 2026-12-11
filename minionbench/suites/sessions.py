"""Session and thread continuity, isolation, resume."""

from __future__ import annotations

from openminion import Agent

from ..core import Ctx, bench

RECALL = "What code word did I give you earlier? Reply with only the code word, or 'none'."


def _plant(agent: Agent, ctx: Ctx, word: str):
    return ctx.record(agent.run(f"Remember this code word for later: {word}. Reply OK."))


@bench("sess.same_session", "sessions",
       "Two run() calls with the same session_id share context (as examples/sdk/sessions.py shows)",
       finding="F-01")
def same_session(ctx: Ctx) -> None:
    word = f"kiwi{ctx.nonce}"
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, session_id=f"mb-same-{ctx.nonce}") as agent:
        first = _plant(agent, ctx, word)
        second = ctx.record(agent.run(RECALL))
    ctx.evidence("first_thread", first.thread_id)
    ctx.evidence("second_thread", second.thread_id)
    ctx.evidence("text", second.text)
    ctx.check("second run recalls the word", ctx.has(second.text, word), second.text)


@bench("sess.thread_id", "sessions", "Passing thread_id continues the conversation")
def thread_continuity(ctx: Ctx) -> None:
    word = f"mango{ctx.nonce}"
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, session_id=f"mb-thr-{ctx.nonce}") as agent:
        first = _plant(agent, ctx, word)
        second = ctx.record(agent.run(RECALL, thread_id=first.thread_id))
    ctx.evidence("text", second.text)
    ctx.check("same thread", first.thread_id == second.thread_id, (first.thread_id, second.thread_id))
    ctx.check("recalls the word", ctx.has(second.text, word), second.text)


@bench("sess.resume", "sessions", "resume=True continues the latest thread")
def resume(ctx: Ctx) -> None:
    word = f"guava{ctx.nonce}"
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, session_id=f"mb-res-{ctx.nonce}") as agent:
        first = _plant(agent, ctx, word)
        second = ctx.record(agent.run(RECALL, resume=True))
    ctx.evidence("text", second.text)
    ctx.check("same thread", first.thread_id == second.thread_id, (first.thread_id, second.thread_id))
    ctx.check("recalls the word", ctx.has(second.text, word), second.text)


@bench("sess.isolation", "sessions", "A different session_id cannot see another session's context")
def isolation(ctx: Ctx) -> None:
    word = f"papaya{ctx.nonce}"
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, session_id=f"mb-iso-a-{ctx.nonce}") as agent:
        first = _plant(agent, ctx, word)
        other = ctx.record(agent.run(RECALL, session_id=f"mb-iso-b-{ctx.nonce}", resume=True))
    ctx.evidence("text", other.text)
    ctx.check("other session is isolated", not ctx.has(other.text, word), other.text)
    ctx.check("different session id", other.session_id != first.session_id)
