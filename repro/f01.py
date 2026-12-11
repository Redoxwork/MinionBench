"""F-01: two run() calls with the same session_id do not share context.

Mirrors examples/sdk/sessions.py. Usage: python repro/f01.py [--agent gpt41mini]
"""
import argparse, secrets
from openminion import Agent

p = argparse.ArgumentParser(); p.add_argument("--agent"); a = p.parse_args()
word = f"teal{secrets.token_hex(2)}"
with Agent(agent_id=a.agent, session_id=f"repro-f01-{word}") as agent:
    first = agent.run(f"Remember that the launch color is {word}. Reply OK.")
    second = agent.run("What is the launch color? Reply with the color only, or 'none'.")
    third = agent.run("What is the launch color? Reply with the color only, or 'none'.", thread_id=first.thread_id)
print("first thread :", first.thread_id)
print("second thread:", second.thread_id, "->", second.text)
print("with thread_id:", third.thread_id, "->", third.text)
print("BUG REPRODUCED" if word not in second.text and word in third.text else "not reproduced")
