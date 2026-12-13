**Title:** llm: Gemma 4 text tool calls (`<|tool_call>call:respond{...}<tool_call|>`) are returned as the reply in subagent runs

## Summary

When a `subagent()` runs on Gemma 4 (`google/gemma-4-31b-it` via OpenRouter), the reply text is the model's raw tool-call markup instead of the answer. 3 out of 3 subagent runs leaked, and 0 of 6 plain `Agent` runs did. The hybrid text parser recognises MiniMax, `<tool_call>` and the harmony channel envelopes. It does not recognise Gemma 4's native call syntax, and `_RAW_TOOL_MARKUP_RE` does not flag it either, so nothing catches the leak.

## Environment

- openminion 0.1.26 (pip), Python 3.13, Linux
- OpenRouter `google/gemma-4-31b-it` (provider `openrouter`, `tool_call_strategy` default `hybrid`)

## Steps to reproduce

```python
from openminion import Agent, subagent

with Agent(agent_id="gemma4", name="coord") as parent:
    child = subagent(parent, name="checker", instructions="Be brief.", timeout_seconds=120)
    print(repr(child.run("Reply with the word: ok").text))
```

(If your Gemma profile is not the default agent, see #949: `subagent()` falls back to the default profile.)

## Expected

`'gemma4: ok'`, or at minimum a detected/sanitised leak.

## Actual

Three consecutive runs:

```
'gemma4: <|tool_call>call:respond{answer: "ok",freshness: "local_only"}<tool_call|>'
'gemma4: call:respond{answer: "ok",freshness: "local_only"}'
"gemma4: call:respond{answer: 'ok', freshness: 'local_only'}"
```

Also seen: `\begin{tool_call} respond(answer="ok", freshness="local_only") \end{tool_call}`.

The same prompt on a plain `Agent(agent_id="gemma4")` returns `'gemma4: ok'`, so this is specific to the subagent run context (empty `tool_allowlist`, `respond` offered through the text contract).

## Where

Checked on `dev` at 8744a8a (11 Dec): still present.

- `modules/llm/providers/tool_calling/contracts.py`: `_RAW_TOOL_MARKUP_RE` / `_RAW_XML_TOOL_WRAPPER_RE` have no `<|tool_call>` / `<tool_call|>` / `call:<name>{` pattern, so `detect_raw_tool_markup` returns False.
- There is no parser for the Gemma 4 form `call:NAME{key: value, ...}` (bare keys, single or double quotes).

## Suggested fix

1. Add `<\|tool_call>`, `<tool_call\|>` and `^\s*call:[\w.-]+\{` to the raw-markup detectors, so the existing leak handling triggers.
2. Parse `call:NAME{...}` into a `ProviderToolCall` by normalising bare keys and quotes to JSON, so the `respond` call is executed instead of shown.

Found with MinionBench (Cortensor Hackathon #5): https://github.com/Redoxwork/MinionBench (repro: `repro/f03.py`)
