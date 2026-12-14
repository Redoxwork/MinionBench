**Title:** fix(llm): parse Gemma 4 call:NAME{...} text tool calls

Refs #1141

- Head `08e7fa2` on `dev` `8744a8a`. Scope: text tool-call parsing and normalization only. It does not show `respond` dispatch, subagent delivery, or success against a live provider. The captured Gemma replies used as fixtures are author evidence from #1141.
- There is one selection authority: the behavior profile's `parser_plugin_selection`. `resolve_behavior_profile` adds `gemma_call` when the resolved model family is `gemma`, and an explicit `provider_identity.model_family` wins. `resolve_tool_call_source_precedence` records that selection in the adapter's normalization metadata (`tool_call_parser_plugin_selection`). The runtime inline-tool-call step (`runtime/client.py`) and `normalize_provider_response` reuse the recorded selection instead of inferring from the model name. Without a recorded selection, Gemma parsing does not run.
- The family classification is a proposal for maintainers to accept or reject: `resolve_model_family` maps names containing `gemma` to `gemma`. Before this, `google/gemma-*` fell through to `gemini` via the `google/` prefix. Request compatibility keys only on `service_vendor`, so it is unaffected.
- The grammar and ownership contract is the header comment in `models/gemma_call.py`. A reply that starts with Gemma call syntax is either fully parsed or rejected with an error that stops the fallback chain. Number conversion and nesting depth (32) are rejected inside the parser.
- `<|tool_call>` and `<tool_call|>` are added to the shared raw-markup detector, so an unparseable wrapped call takes the existing `UNEXECUTABLE_TOOL_ENVELOPE` path.

Validation

- `pytest tests/test_tool_calling_gemma.py`: 36 passed. This includes the OpenRouter adapter → runtime chain with a stubbed HTTP response, the explicit-identity controls (`local-alias` with family `gemma` is selected; `google/gemma-4-31b-it` with explicit family `gemini` is not selected), the same decision in both the runtime and normalizer paths, model name alone not selecting Gemma, a 5,000-digit integer rejected next to an ordinary 20-digit integer, depth 600, and malformed-Gemma-then-JSON.
- `pytest tests/llm tests/cli tests/brain tests/services tests/api tests/test_brain_bridge_parity.py tests/test_tool_call*.py tests/test_tool_calling*.py tests/test_provider*.py`: 10618 passed, 4 skipped, 1 xfailed, 1 failed (`test_pbpgh_05_bounded_extension_proof`, which also fails on `dev` because of a missing docs artifact).
- `ruff check .` and `ruff format --check .` are clean.
- `scripts.validate.mypy_error_budget`: 4286 on both this branch and `dev` 8744a8a in the same environment, with identical whole-tree mypy output.
