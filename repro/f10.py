"""F-10: closure judge turns a finished tool turn into 'closure judgment unavailable'.

Runs a forced read-only tool several times and prints the exception OpenMinion
swallows. Intermittent (depends on the judge model's memory_use_refs).
Usage: python repro/f10.py [--agent gpt41mini] [--tries 6]
"""
import argparse, traceback
import openminion.modules.brain.loop.adaptive.finalization as fin
from openminion import Agent, tool

seen = []
_orig = fin._evaluate_closure_or_unverified

def _spy(ctx, **kw):
    try:
        j = ctx.evaluate_turn_closure(action_result=kw["action_result"], completion_reason=kw["completion_reason"])
        return j, ctx.apply_closure_judgment(judgment=j)
    except Exception as exc:  # same as upstream, but keep the message
        seen.append(f"{type(exc).__name__}: {exc}")
        return fin._ClosureFailure(code="closure_judge_exception", error_type=type(exc).__name__)

fin._evaluate_closure_or_unverified = _spy

@tool(min_scope="READ_ONLY", idempotent=True)
def get_vault_code(room: str) -> str:
    """Return the secret vault code for a room."""
    return f"vault code for {room} is VC-42"

p = argparse.ArgumentParser(); p.add_argument("--agent"); p.add_argument("--tries", type=int, default=6); a = p.parse_args()
bad = 0
with Agent(agent_id=a.agent, tools=[get_vault_code], forced_tools=["get_vault_code"],
           instructions="Use get_vault_code and answer in one sentence.") as agent:
    for i in range(a.tries):
        seen.clear()
        run = agent.run(f"Vault code for room B{i}?")
        broken = "closure judgment unavailable" in run.text
        bad += broken
        print(f"try {i}: tool_calls={run.stats.get('tool_calls')} broken={broken} {seen[:1]}")
print(f"{bad}/{a.tries} turns lost after the tool already ran")
print("BUG REPRODUCED" if bad else "not reproduced this time (intermittent)")
