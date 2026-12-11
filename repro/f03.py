"""F-03: Gemma 4 tool-call markup leaks into subagent replies.

Needs a Gemma 4 profile, e.g.
  openminion setup --agent gemma4 --provider openrouter --model google/gemma-4-31b-it --no-chat
Usage: python repro/f03.py --agent gemma4 [--tries 3]
"""
import argparse, re
from openminion import Agent, subagent

LEAK = re.compile(r"<\|?tool_call|call:[a-z_]+\{|\\begin\{tool_call\}")
p = argparse.ArgumentParser(); p.add_argument("--agent", required=True); p.add_argument("--tries", type=int, default=3)
a = p.parse_args()
leaks = 0
for i in range(a.tries):
    with Agent(agent_id=a.agent, name="coord") as parent:
        child = subagent(parent, name="checker", instructions="Be brief.", timeout_seconds=120)
        text = child.run("Reply with the word: ok").text
    leaks += bool(LEAK.search(text))
    print(f"try {i}: {text!r}")
print(f"{leaks}/{a.tries} replies are raw tool-call markup")
print("BUG REPRODUCED" if leaks else "not reproduced")
