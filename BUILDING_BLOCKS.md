# Building Blocks Tested

OpenMinion 0.1.26 (pip). Models via OpenRouter: `openai/gpt-4.1-mini`,
`openai/gpt-oss-20b` (the model Cortensor Portal serves) and `google/gemma-4-31b-it`.
The numbers are from the baseline run `20261211T130126Z` (`runs/`), one attempt per
test per model. "Pass" means every check in the test passed.

| Block | What we used | gemma4 | gpt-4.1-mini | gpt-oss-20b |
|---|---|---|---|---|
| execution | `Agent.run`, `run_stream(on_delta)`, `output_type`, `instructions`, `timeout_seconds` | 3/7 | 4/7 | 4/7 |
| models | `agent_id` profiles, `model=` override, `ProviderError`, `metadata` | 2/4 | 3/4 | 3/4 |
| tools | `@tool` read-only + typed args, `forced_tools`, model-chosen calls, chaining | 4/6 | 3/6 | 4/6 |
| permissions | `approval_callback` allow/deny, pause then "yes" on `thread_id`, READ_ONLY bypass | 4/4 | 3/4 | 3/4 |
| sessions | `session_id`, `thread_id`, `resume=True`, isolation | 3/4 | 1/4 | 3/4 |
| memory | `memory.write` → `memory.search` across sessions, approval gate | 2/2 | 1/2 | 2/2 |
| skills | `skill.ingest` → `openminion skill admit` → `skill.list` → used in a new session | 0/1 | 0/1 | 0/1 |
| tasks | `task.schedule` → `task.list` → `task.cancel` | 1/1 | 1/1 | 0/1 |
| delegation | `subagent()`, `Handoff` allowed and denied | 2/4 | 1/4 | 1/4 |
| diagnostics | `doctor --json`, `stats`, `status runs` from the CLI | 3/3 | 3/3 | 3/3 |

## What worked

- **Decorated tools are solid.** Forced calls, model-chosen calls and typed
  `int`/`Literal` arguments came through correctly on all three models. Every model
  also skipped a tool it didn't need (`tool.restraint`).
- **The action policy does what it says.** Bare `@tool` writes always asked;
  denying stopped the write (the side-effect counter stayed at 0); allowing ran it
  exactly once; READ_ONLY tools never asked. The pause → `agent.run("yes",
  thread_id=…)` flow resumed correctly.
- **`thread_id` and `resume=True` continuity works**, and different session ids
  stay isolated.
- **Memory across sessions works.** A fact written with `memory.write` in one
  session was found by `memory.search` in a fresh session. `memory.write` correctly
  pauses for approval when no callback is given.
- **Skills work end to end once admitted.** After `skill admit`, a brand-new session
  picked up the greeting skill and replied `GM Redox, welcome to the stream! (300c0b)`.
- **Task scheduling works** with gpt-4.1-mini and Gemma 4: schedule, list by name,
  cancel.
- **Typed errors are good.** `TurnTimeoutError` fires at 0.5s without hanging, and an
  unknown model raises `ProviderError` with `code=PROVIDER_ERROR` and the provider's
  message.
- **Diagnostics are good.** `doctor --json` is clean, every run has `stats`
  (llm_calls, tool_calls, tokens, duration), and `openminion status runs` finds a run
  that was made from the SDK.
- **Provider switching is easy.** One `openminion setup --agent … --provider
  openrouter` per model, then `Agent(agent_id=…)`. The Cortensor Portal and Router
  presets are built in.

## What didn't

Each line links to a finding in `minionbench/findings.py` (expected/actual, where in
the code, and a fix). Root causes come from `minionbench/hooks.py`.

- **F-10 Closure judge voids finished turns** (gpt-4.1-mini worst). The judge model
  adds a `memory_use_ref` it can't back, `_validate_closure_memory_use_refs` raises,
  and the user gets "closure judgment unavailable" *after the tools already ran*.
  The exception message is swallowed; only our hook shows it. **Fix PR prepared:
  failures went from 8/28 to 0/28.**
- **F-11 "could not safely update the task conditions"** hits one-line prompts on
  all models. It was the biggest single cause on Gemma 4 (5 tests).
- **F-06 Freshness guard** refuses answers that a tool just grounded ("weather",
  "balance" and "status" are enough to trigger it). With F-10 fixed, this became the
  next blocker for those turns.
- **F-02 + F-03 Delegation.** `subagent()` drops the parent's `agent_id` and runs on
  the default profile. On Gemma 4 the subagent then answers with raw
  `<|tool_call>call:respond{…}` markup (3 out of 3 runs).
- **F-07 Handoff.** The transfer was approved 2–5 times per turn, but the
  researcher's tool never ran on any model.
- **F-01 Sessions.** Two `run()` calls with the same `session_id` start different
  threads, so the second can't recall the first. That contradicts
  `examples/sdk/sessions.py`.
- **F-05 / F-12 Structured output and instructions.** `output_type` alone never
  reached the model, and a short "JSON only" rule in `instructions` was ignored by all
  three models. The same rule in the user message works.
- **F-09** `metadata.model` is always `brain-orchestrator`, so you can't tell which
  model answered. We noticed F-02 only because `metadata.agent` still showed it.
- **F-13** The admit command `skill.ingest` suggests is rejected
  (`status.requires_verification`) until you add `--verification-*` flags.
- **F-04** `result.text` starts with `<agent>: `.
- **F-08** `setup --agent X` silently makes X the default.

## Model notes (Gemma 4, gpt-oss-20b, Portal)

- **Gemma 4** (`google/gemma-4-31b-it`) was the fastest at a 6.9s median and had the
  best pass rate (67%). Its weak spot is OpenMinion's text tool-call path (F-03) and
  the task-context entry step (F-11).
- **gpt-oss-20b** costs about a cent per full run and passed 64%, but had a 14.5s
  median and was slowest on multi-step tools (43–86s). It writes U+2011 non-breaking
  hyphens inside ids (`LK‑503fd6`), so exact-match checks need normalising.
- **gpt-4.1-mini** is OpenMinion's recommended default but had the lowest pass rate
  (56%), almost all of it from runtime guards (closure judge) rather than wrong
  answers.
- **Cortensor Portal**: the `cortensor-portal` preset (`oss-20b`) is built in and
  `scripts/setup_profiles.sh` adds it when `CORTENSOR_API_KEY` is set. We didn't have
  Portal access during the build, so gpt-oss-20b on OpenRouter stands in for the same
  model.
