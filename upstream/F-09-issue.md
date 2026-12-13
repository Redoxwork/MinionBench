**Title:** run metadata `model` is always `brain-orchestrator`; nothing reports the provider model that served the turn

## Summary

`AgentRunResult.metadata["model"]` (and `response.metadata["model"]` on the bridge) is the constant `"brain-orchestrator"` for every run, whatever model is configured. No other run metadata field names the provider model, so callers can't tell which model answered. That matters for multi-model setups, cost reports, and checking that `Agent(model=...)` or a profile switch took effect. The `llm.call.completed` events for the same run do record the real model.

## Environment

- openminion 0.1.26 (pip) and `dev` at 8744a8a, Python 3.13, Linux
- Seen live with three OpenRouter profiles (`google/gemma-4-31b-it`, `openai/gpt-4.1-mini`, `openai/gpt-oss-20b`); reproduced below without a paid key, using a local OpenAI-compatible stub

## Steps to reproduce

```bash
# any OpenAI-compatible endpoint works; a local stub that always returns model "vendor/real-model-7b" is enough
openminion setup --no-chat --agent fake --provider custom-openai-compatible \
  --base-url http://127.0.0.1:8765/v1 --model vendor/real-model-7b
```

```python
from openminion import Agent

with Agent(agent_id="fake", name="t") as agent:
    result = agent.run("say pong")
print({k: result.metadata.get(k) for k in ("agent", "provider", "model")})
```

## Expected

`{'agent': 'fake', 'provider': 'openai', 'model': 'vendor/real-model-7b'}`

## Actual

`{'agent': 'fake', 'provider': 'openai', 'model': 'brain-orchestrator'}`

All four `llm.call.completed` events for that run have `payload["model"] == "vendor/real-model-7b"`.

## Where

`src/openminion/services/brain/post_execution/postprocess_metadata.py` `_build_turn_response_metadata`:

```python
"model": "brain-orchestrator",
```

The function already collects the run's `llm.call.completed` / `llm.call.failed` events (`collect_llm_call_events`) for usage totals.

## Suggested fix

Set `model` from the latest completed LLM call in those events, and keep `brain-orchestrator` as the fallback when no call was recorded.

Found with MinionBench (Cortensor Hackathon #5): https://github.com/Redoxwork/MinionBench (test `mdl.model_reported`)
