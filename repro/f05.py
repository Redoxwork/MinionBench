"""F-05: output_type is validated but the schema is never sent to the model.

Usage: python repro/f05.py [--agent gpt41mini]
"""
import argparse
from pydantic import BaseModel
from openminion import Agent, AgentOutputValidationError

class Ticket(BaseModel):
    title: str
    severity: int
    labels: list[str]

p = argparse.ArgumentParser(); p.add_argument("--agent"); a = p.parse_args()
with Agent(agent_id=a.agent, output_type=Ticket) as agent:
    try:
        print("validated:", agent.run("Make a ticket for: the login page crashes on Safari.").output)
        print("not reproduced")
    except AgentOutputValidationError as exc:
        print("raw reply:", exc.raw_text[:300])
        print("BUG REPRODUCED: the model was never told the Ticket schema")
