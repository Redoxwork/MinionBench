"""Read the project's OpenMinion config (./.openminion/agents.json)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

CONFIG_PATH = Path(".openminion/agents.json")


@lru_cache(maxsize=1)
def load_config() -> dict:
    if not CONFIG_PATH.exists():
        return {}
    return json.loads(CONFIG_PATH.read_text())


def agent_profiles() -> list[str]:
    return sorted((load_config().get("agents") or {}).keys())


def expected_model(agent_id: str) -> str:
    agent = (load_config().get("agents") or {}).get(agent_id) or {}
    model = (agent.get("provider_config_overrides") or {}).get("model")
    if model:
        return model
    for conn in (agent.get("model_connections") or {}).values():
        if conn.get("models"):
            return conn["models"][0]
    return ""


def default_agent() -> str:
    return load_config().get("default_agent", "")
