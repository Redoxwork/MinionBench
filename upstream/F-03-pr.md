**Title:** fix(llm): parse Gemma 4 call:NAME{...} text tool calls

- Gemma 4 writes text tool calls as `<|tool_call>call:NAME{key:value,...}<tool_call|>`, sometimes with only a leading bare `call:NAME{...}`, and with strings in `<|"|>` tokens or plain quotes. No fallback parser understood this form and `_RAW_TOOL_MARKUP_RE` did not flag it, so in subagent runs the `respond` call came back as the reply text (3/3 runs in #1141).
- This adds a `gemma_call` fallback parser (registered after `minimax_bracket` in both the full and structured handler lists) and adds `<|tool_call>`, `<tool_call|>` and a leading `call:NAME{` to the raw-markup detector. A parseable call is promoted to a tool call, so `respond` returns its answer. A malformed one is sanitized through the existing `UNEXECUTABLE_TOOL_ENVELOPE` path. A bare `call:` in the middle of prose is not matched.
- The `\begin{tool_call} ... \end{tool_call}` form also seen in #1141 is left out of this change.

Refs #1141

Self review evidence

- Reviewed head and base: `b141b2f` on `dev` `8744a8a`.
- Changed files: `tool_calling/models/gemma_call.py` (new parser, same shape as `MinimaxBracketToolCallParser`: `name`, `parse_text`, and the same `fallback_parse_mode` / `fallback_tool_name_raw` / `fallback_rejected_reason` metadata), `models/__init__.py` and `registry.py` (registration), `contracts.py` (detector regex), `CHANGELOG.md`, tests. The caller is `normalize_provider_response` → `_normalize_fallback_tool_markup` → `parse_fallback_tool_calls`. Tool names are still resolved through `_resolve_allowed_tool_name`, so the allowlist contract is unchanged.
- Simplicity: the argument reader is a small recursive reader because the values can nest (`{}`, `[]`) and quotes can be `<|"|>`, `"` or `'`. A regex could not split these safely. There are no new options or layers.
- Regression control: `tests/llm/providers/behavior/test_pbpgh_baseline.py` pins the parser counts, so I raised them by one for the new handler (5→6, 4→5, ≥6→≥7). No assertion was weakened otherwise.

Validation (local, Python 3.13, provider free)

- `pytest tests/test_tool_calling_gemma.py`: 8 passed. Before the fix, 7 of the 8 fail; the prose case passes either way.
- `pytest tests/llm`: 744 passed, 1 failed (`test_pbpgh_05_bounded_extension_proof`, which also fails on `dev` because a workspace docs artifact is missing).
- `pytest tests/brain`: 4630 passed, 1 skipped.
- `pytest tests/*.py tests/e2e -k "not live"`: the same 5 failures and 3 errors as `dev` at `8744a8a` (`test_tool_selection_provider_compat` needs the workspace `test-configs/`, and `test_blockchain_autonomous_evidence` has setup errors). No new failures. On `dev`, `test_run_cli_chat_probe::test_probe_handles_partial_writes_for_long_messages` also failed once and passed on this branch, so it looks timing dependent.
- `ruff format --check` and `ruff check` are clean on the changed files. `scripts.validate.mypy_error_budget`: current 4282 = baseline 4282.
- Not run: `make validate-patterns` fails on both branches because the `openminion-eval` checkout is missing. No live provider run for this branch. The bug was reproduced live with `google/gemma-4-31b-it` via OpenRouter (#1141, MinionBench `repro/f03.py`).

Contributor review

- [x] I completed the required self review on the full final diff.
- [x] I used the smallest clear change in the existing owner.
- [x] Changed names follow the owner conventions (`*ToolCallParser`, `_GEMMA_*_RE`).
- [x] My tests exercise the affected path. I did not add skips or xfails.
- [x] I updated `CHANGELOG.md` (Unreleased).
- [x] Not a broad cleanup.
