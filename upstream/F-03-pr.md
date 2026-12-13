**Title:** fix(llm): parse Gemma 4 call:NAME{...} text tool calls

Refs #1141

Head `fab9b16` on `dev` `8744a8a`.

## What changes

- **Selection.** The parser is selected through the existing provider-identity model-family contract. `resolve_model_family` now maps model names containing `gemma` to a new `gemma` family (`GEMMA_MODEL_FAMILY`). Before this, `google/gemma-*` fell through to `gemini` via the `google/` prefix. `resolve_behavior_profile` passes the resolved identity's `model_family` to `resolve_fallback_parser_plugins`, so an explicit `provider_identity.model_family` takes precedence. If the identity has no family, as with OpenRouter, the family comes from the model name. Request compatibility keys only on `service_vendor`, so it is unaffected.
- **Ownership.** A reply that starts with Gemma call syntax (`call:NAME{` / `call:NAME(`, optionally after `<|tool_call>`) is owned by `gemma_call`. If it is rejected, the parser returns a `ToolCallParseError` and the fallback chain stops, so no later parser promotes a fragment of it. A reply that doesn't start that way is not claimed, and the other parsers run exactly as before.
- **Grammar.** The grammar contract is the module docstring in `models/gemma_call.py`. In short: the whole reply must be calls, wrapper markers come in pairs, strings use exact JSON escapes, and nesting is capped at 32 levels.
- `<|tool_call>` and `<tool_call|>` are added to the shared raw-markup detector, so an unparseable wrapped call takes the existing `UNEXECUTABLE_TOOL_ENVELOPE` path. A bare `call:` reply is only checked for Gemma-family models.

Evidence boundary: these are parser and normalization controls. They do not show `respond` dispatch, subagent delivery, or success against a live provider. The captured replies used as fixtures are attributed author evidence from #1141.

## Validation

- `pytest tests/test_tool_calling_gemma.py`: 29 passed. This includes your two controls (`call:respond{answer:}{"name":"respond",...}` gives no calls through the behavior-profile selection and through `normalize_provider_response`; 600 nested lists give no calls and no exception), a JSON tool-call neighbour for a Gemma model that still uses `json_fallback`, and the model-family selection cases.
- `pytest tests/llm tests/cli tests/brain tests/services tests/api tests/test_brain_bridge_parity.py tests/test_tool_call*.py tests/test_tool_calling*.py tests/test_provider*.py`: 10604 passed, 4 skipped, 1 xfailed, 1 failed (`test_pbpgh_05_bounded_extension_proof`, which also fails on `dev` because of a missing docs artifact).
- `ruff check .` and `ruff format --check .` are clean.
- `scripts.validate.mypy_error_budget` gives the same total for this branch and for `dev` 8744a8a in the same environment (4286), and the whole-tree mypy output is identical between them.
