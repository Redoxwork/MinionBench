**Title:** fix(brain): report the served provider model in run metadata

- `_build_turn_response_metadata` set `metadata["model"]` to the constant `"brain-orchestrator"`, so no run metadata named the model that answered (#1143). The same function already collects the run's `llm.call.completed` / `llm.call.failed` events for usage totals, and those payloads carry `model`.
- This adds `served_model(events)` next to `summarize_llm_usage` / `count_llm_calls` in `post_execution/usage.py`. It returns the model of the latest completed call, and `model` now uses it, falling back to `brain-orchestrator` when no call was recorded. Failed calls are ignored. `provider`, `agent` and the other keys are unchanged.

Refs #1143

Self review evidence

- Reviewed head and base: `f13a42b` on `dev` `8744a8a`.
- Changed files: `services/brain/post_execution/usage.py` (new helper beside the existing event summarizers), `postprocess_metadata.py` (one line), `CHANGELOG.md`, `tests/brain/test_llm_usage.py`. The only producer of `metadata["model"]` is `_build_turn_response_metadata`. Consumers that already read it, such as `telemetry/execution_lifecycle.py`, now get the real model.
- Simplicity: one helper and one changed line. The fallback keeps the existing value for runs without recorded calls (for example the bridge parity fakes, whose session stub returns no events).
- Regression control: `tests/test_brain_bridge_parity.py::test_brain_mode_smoke_chat` still asserts `brain-orchestrator` on the no-events path and passes unchanged.

Validation (local, Python 3.13)

- `pytest tests/brain/test_llm_usage.py`: 4 passed. The new `test_served_model_is_latest_completed_call_model` fails on `dev`.
- End to end with a local OpenAI-compatible stub (`openminion setup --provider custom-openai-compatible --base-url http://127.0.0.1:8765/v1 --model vendor/real-model-7b`, then `Agent(agent_id="fake").run("say pong")`): `metadata["model"]` is `brain-orchestrator` on `dev` and `vendor/real-model-7b` on this branch.
- `pytest tests/brain tests/services tests/api tests/test_brain_bridge_parity.py`: 6988 passed, 2 skipped, 1 xfailed. `pytest tests/telemetry tests/cli`: 2489 passed, 5 skipped.
- `pytest tests/*.py tests/e2e -k "not live"`: the same 5 failures and 3 errors as `dev` (`test_tool_selection_provider_compat` needs the workspace `test-configs/`, and `test_blockchain_autonomous_evidence` has setup errors), plus one failure in `tests/e2e/test_run_cli_chat_probe.py`. That file passed 2 of 3 reruns and also fails sometimes on `dev`, so it looks timing dependent.
- `ruff format --check` and `ruff check` are clean on the changed files. `scripts.validate.mypy_error_budget`: current 4282 = baseline 4282.
- Not run: `make validate-patterns`, which needs the `openminion-eval` checkout. Live providers: the bug was seen with OpenRouter (Gemma 4, gpt-4.1-mini, gpt-oss-20b) in MinionBench, but the fix was not re-run live.

Contributor review

- [x] I completed the required self review on the full final diff.
- [x] I used the smallest clear change in the existing owner.
- [x] Changed names follow the owner conventions.
- [x] My tests exercise the affected path. I did not add skips or xfails.
- [x] I updated `CHANGELOG.md` (Unreleased).
- [x] Not a broad cleanup.
