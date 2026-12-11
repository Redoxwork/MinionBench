"""F-02: subagent() runs on the default agent profile, not the parent's.

Needs two profiles where the parent is NOT the default, e.g.
  openminion setup --agent gpt41mini --provider openrouter --model openai/gpt-4.1-mini --no-chat
  openminion setup --agent gemma4 --provider openrouter --model google/gemma-4-31b-it --no-chat   # becomes default
Usage: python repro/f02.py --agent gpt41mini
"""
import argparse
from openminion import Agent, subagent

p = argparse.ArgumentParser(); p.add_argument("--agent", required=True); a = p.parse_args()
with Agent(agent_id=a.agent, name="coordinator") as parent:
    child = subagent(parent, name="checker", instructions="Be brief.", timeout_seconds=120)
    print("child.agent_id:", child.agent_id)          # None: the parent's profile was not passed
    run = child.run("Reply with the word: ok")
print("parent profile:", a.agent)
print("child ran on  :", run.metadata.get("agent"))
print("child text    :", run.text)
print("BUG REPRODUCED" if run.metadata.get("agent") != a.agent else "not reproduced")
