**Title:** fix(llm): parse Gemma 4 call:NAME{...} text tool calls

Refs #1141

## What changes

The Gemma call parser runs only when the model name contains `gemma`. It is not in the shared handler lists. A reply is promoted to tool calls only when the **entire** reply is one or more well-formed calls. Anything else is not promoted.

Supported grammar, taken from replies captured from `google/gemma-4-31b-it` (fixtures in `tests/test_tool_calling_gemma.py`):

- A call is `call:NAME{key: value, ...}` or `call:NAME(key=value, ...)`. It can be wrapped in `<|tool_call>` … `<tool_call|>`, but then both markers are required.
- Values are strings, JSON numbers, `true`/`false`/`null`, lists, or nested `{}` objects. Unquoted words and empty values are rejected.
- `"..."` strings use JSON escapes (decoded exactly). `'...'` strings use JSON escapes plus `\'`. `<|"|>...<|"|>` is taken literally. Invalid escapes, duplicate keys and unterminated strings are rejected.

Not promoted: unclosed or stray wrappers, any prose before or after a call, a valid call followed by a broken one, tools outside the allowlist, and any non-Gemma model.

Display: `<|tool_call>` and `<tool_call|>` are added to the shared raw-markup detector, so an unparseable wrapped call goes through the existing `UNEXECUTABLE_TOOL_ENVELOPE` path. A bare `call:` reply is only looked at for Gemma models. If it can't be parsed, its text is left unchanged.

This PR covers parser normalization only. It does not prove subagent dispatch or the result end to end.

## Validation

- `pytest tests/test_tool_calling_gemma.py`: 25 passed. This covers the 6 captured forms, escapes, typed and nested values, multiple calls, 10 malformed, partial or mixed inputs, disallowed tools, and non-Gemma neighbours (`gpt-4`, `openai/gpt-4.1-mini`).
- `pytest tests/llm/providers/behavior/test_pbpgh_baseline.py`: passed. The parser counts are unchanged for non-Gemma models, and a new check shows `gemma_call` is added only for a Gemma model.
- `pytest tests/llm tests/test_tool_call*.py tests/test_tool_calling*.py tests/test_provider*.py`: 1533 passed, 2 skipped, 1 failed (`test_pbpgh_05_bounded_extension_proof`, which also fails on `dev` 8744a8a because of a missing docs artifact).
- `pytest tests/brain tests/services tests/test_brain_bridge_parity.py`: 6449 passed, 2 skipped.
- `ruff format --check` and `ruff check` are clean. `scripts.validate.mypy_error_budget`: 4282 = baseline 4282.
- No new live provider run. The captured replies are from the author's earlier OpenRouter runs (#1141).
