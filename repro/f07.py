"""F-07: an approved Handoff never runs the target agent.

Usage: python repro/f07.py [--agent gpt41mini]
"""
import argparse
from openminion import Agent, Handoff, tool

hits, asked = [], []

@tool(min_scope="READ_ONLY", idempotent=True)
def research_db(query: str) -> str:
    """Look up facts in the private research database."""
    hits.append(query)
    return "research result: the launch code is LC-77"

p = argparse.ArgumentParser(); p.add_argument("--agent"); a = p.parse_args()
with Agent(agent_id=a.agent, name="researcher", tools=[research_db],
           instructions="Always use research_db, then answer in one sentence.") as researcher:
    with Agent(agent_id=a.agent, name="coordinator", handoffs=[Handoff(target=researcher)],
               forced_tools=["transfer_to_researcher"],
               instructions="Delegate every research question to the researcher.") as coord:
        run = coord.run("What is the launch code in the research database?",
                        approval_callback=lambda n, args, i: asked.append(n) or True)
print("approvals asked:", asked)
print("researcher tool calls:", hits)
print("reply:", run.text)
print("BUG REPRODUCED" if asked and not hits else "not reproduced")
