"""F-06: the freshness guard refuses an answer that a tool just grounded.

Usage: python repro/f06.py [--agent gemma4]
"""
import argparse
from openminion import Agent, tool

calls = []

@tool(min_scope="READ_ONLY", idempotent=True)
def station_weather(city: str) -> str:
    """Return the current weather reading from our own weather station in a city."""
    calls.append(city)
    return f"{city} station reading right now: 31C, clear sky (reading id WS-1)"

p = argparse.ArgumentParser(); p.add_argument("--agent"); a = p.parse_args()
with Agent(agent_id=a.agent, tools=[station_weather],
           instructions="Use station_weather. Answer in one sentence and quote the reading id.") as agent:
    run = agent.run("What's the weather in Abuja right now from our station?")
print("tool calls:", calls)
print("reply     :", run.text)
print("BUG REPRODUCED" if "freshness" in run.text.lower() else "not reproduced (it is intermittent; retry)")
