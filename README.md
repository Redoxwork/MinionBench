# MinionBench

A test lab for [OpenMinion](https://github.com/OpenMinion/openminion). It runs the
OpenMinion 0.1 Python SDK through every building block (tools, permissions,
sessions, memory, skills, tasks, delegation, diagnostics…) on real models,
grades each run, works out *why* things failed, and turns the failures into
issue drafts you can file.

Built for Cortensor Hackathon #5. **Demo video (3 min):** https://youtu.be/EdJ0AGP-slc

```
$ python -m minionbench run
MinionBench: 3 agent(s): gemma4, gpt41mini, gptoss20b
[    gemma4] PASS tool.forced                     4.1s
[ gpt41mini] FAIL tool.grounded_live_data        10.8s  answer uses tool reading
...
block               gemma4    gpt41mini    gptoss20b
execution              4/7          4/7          4/7
tools                  5/6          3/6          4/6
...
```

## What it does

1. **Runs 36 tests across 10 building blocks** on every model profile you set up,
   in parallel. Each test makes real SDK calls and checks facts that can't be
   faked, such as random tokens that only a tool knows, side-effect counters on
   write tools, and thread ids.
2. **Explains the failures.** Hooks catch errors OpenMinion swallows (for example
   the closure judge's `ValueError`). Every failure gets a root cause label such as
   `closure_judge`, `freshness_guard`, `task_context_guard` or `markup_leak`.
3. **Tracks findings.** `minionbench/findings.py` lists 13 reproduced findings
   with expected/actual behaviour, the code that owns each one, and a fix. Each one
   has a minimal SDK-only repro in `repro/`.
4. **Bench Analyst agent.** An OpenMinion agent reads the run through read-only
   tools, compares it with the previous run, and writes GitHub issue drafts.
   Writing a draft is a write tool, so OpenMinion's action policy asks a human
   before each one.
5. **Release watch.** When PyPI ships a new `openminion`, it upgrades, re-runs
   and diffs the results (regressions and fixes). A GitHub Action does this
   daily.
6. **Dashboard.** A single-file HTML page with the scorecard, a block × model
   grid where you click any test for its evidence, root causes, findings and
   history.

## Setup

Python 3.11+.

```bash
git clone https://github.com/Redoxwork/MinionBench.git
cd MinionBench
python -m venv .venv && source .venv/bin/activate
pip install -e .

cp .env.example .env        # put your OpenRouter key in it
bash scripts/setup_profiles.sh
```

`setup_profiles.sh` creates three OpenMinion agent profiles on OpenRouter:

| profile | model | why |
|---|---|---|
| `gpt41mini` | `openai/gpt-4.1-mini` | OpenMinion's recommended default |
| `gptoss20b` | `openai/gpt-oss-20b` | the model Cortensor Portal serves (`oss-20b`) |
| `gemma4` | `google/gemma-4-31b-it` | Gemma 4 |

If `CORTENSOR_API_KEY` is set it also adds a `portal` profile on
`cortensor-portal`.

## Run

```bash
python -m minionbench list                      # every test and the block it covers
python -m minionbench run                       # all profiles, all tests (~14 min, ~$0.35)
python -m minionbench run --agents gemma4 --only tools,sessions
python -m minionbench run --repeat 3            # measure flakiness
python -m minionbench report                    # REPORT.md from runs/latest.json
python -m minionbench analyze                   # Bench Analyst agent → issues/*.md
python -m minionbench dashboard                 # dashboard/index.html
python -m minionbench watch                     # release watch
python -m pytest tests                          # offline tests, no key needed
```

Results go to `runs/<run_id>.json`. OpenMinion's own logs go to `runs/raw/`.

## How it uses the OpenMinion SDK

Everything that runs a model goes through the public SDK:

- **`APIRuntime`**: one application-owned runtime per process, shared by every test
  (`runtime=`), closed at the end.
- **`Agent(agent_id=…)`**: picks the model profile. Tests use `instructions`,
  `output_type` (Pydantic), `tools`, `forced_tools`, `session_id`, `thread_id`,
  `resume`, `timeout_seconds` and `run_stream(on_delta=…)`.
- **`@tool`**: decorated Python tools with `min_scope="READ_ONLY"`, bare writes,
  typed `int` / `Literal` arguments, and chained tools.
- **Action policy**: `approval_callback` allow/deny, the pause-then-"yes" flow on
  `thread_id`, and read-only tools that skip approval.
- **Built-in tools**: `memory.write` / `memory.search`, `skill.ingest` /
  `skill.list` (plus the operator `openminion skill admit` step),
  `task.schedule` / `task.list` / `task.cancel`.
- **Delegation**: `subagent(parent, …)` and `Handoff(target=…)`.
- **Diagnostics**: `AgentRunResult.stats` / `metadata` / `run_id`, `ProviderError`,
  `TurnTimeoutError`, `openminion doctor --json` and `openminion status runs`.
- **The Bench Analyst** (`minionbench/analyst.py`) is itself an OpenMinion agent:
  five `@tool` functions (four read-only, one write), `forced_tools`, an
  approval callback acting as the human gate, `output_type=Triage` and a
  per-run `session_id`.

## Findings

All of these were reproduced on OpenMinion 0.1.26 with real models. Several
were already reported upstream by other people; the table says which.

| id | finding | severity | upstream |
|---|---|---|---|
| F-10 | Closure judge throws away finished turns over a bad memory citation (`_validate_closure_memory_use_refs`) | high | new: [#1119](https://github.com/openminion/openminion/issues/1119), fix PR [#1120](https://github.com/openminion/openminion/pull/1120) |
| F-03 | Gemma 4 tool-call markup (`<\|tool_call>call:respond{…}`) leaks into subagent replies | medium | new: [#1141](https://github.com/openminion/openminion/issues/1141), fix PR [#1142](https://github.com/openminion/openminion/pull/1142) |
| F-09 | `metadata.model` is always `brain-orchestrator`; no field names the real model | medium | new: [#1143](https://github.com/openminion/openminion/issues/1143), fix PR [#1144](https://github.com/openminion/openminion/pull/1144) |
| F-13 | `skill.ingest` prints an admit command that `skill admit` rejects | low | new: [#1159](https://github.com/openminion/openminion/issues/1159), fix PR [#1160](https://github.com/openminion/openminion/pull/1160) |
| F-08 | `setup --agent X` silently makes X the default agent | low | new |
| F-02 | `subagent()` drops the parent's `agent_id` | high | confirms #949 |
| F-06 | Freshness guard refuses answers a tool just grounded | high | confirms #478 / #726 |
| F-07 | Approved `Handoff` never runs the target's tools | high | related #774 |
| F-11 | "could not safely update the task conditions" on simple prompts | medium | confirms #719 / #895 |
| F-01 | Same `session_id` doesn't continue context; `sessions.py` example implies it does | medium | related #941 / #930 |
| F-05 | `output_type` schema never reaches the model | medium | confirms #853 |
| F-04 | `result.text` carries a `<agent>: ` prefix | low | confirms #1022 / #567 |
| F-12 | Short `instructions` ("reply only in JSON") ignored by all 3 models | low | related #811 |

### Fix verification (F-10)

Opened upstream as [openminion#1120](https://github.com/openminion/openminion/pull/1120).

`upstream/F-10-fix.patch` is applied on top of OpenMinion `dev`. Its upstream
tests: 4604 passed (the 1 failure also fails on `dev` without it).

| | openminion 0.1.26 | + fix |
|---|---|---|
| `repro/f10.py --tries 4` (gpt-4.1-mini) | 4/4 turns lost | 0/4 |
| bench: tools + permissions + models, ×2 | 8/28 closure failures, 18/28 pass | 0/28, 20/28 pass |
| Bench Analyst run | ends in "closure judgment unavailable" | completes, writes drafts |

The issue texts are in `upstream/`.

Details, code locations and fixes: [`BUILDING_BLOCKS.md`](BUILDING_BLOCKS.md),
[`WHAT_WE_LEARNED.md`](WHAT_WE_LEARNED.md), and `issues/` for the drafts.

## Project layout

```
minionbench/
  core.py         test registry, result model, Ctx helpers
  suites/         the tests, one file per area
  hooks.py        surfaces swallowed exceptions, labels root causes
  findings.py     the findings registry
  runner.py       parallel multi-profile runner
  report.py       console + REPORT.md scorecards
  analyst.py      Bench Analyst (OpenMinion agent)
  issues.py       issue-draft renderer
  dashboard.py    single-file dashboard
  watch.py        release watch
repro/            minimal SDK-only scripts per finding
tests/            offline tests for the bench itself
```

## Cost

One full run over the three profiles comes to about 1.55M tokens, roughly $0.35 on
OpenRouter. Most of that is GPT-4.1-mini; gpt-oss-20b costs about a cent. Measured
OpenMinion overhead: a one-word reply takes 1–3 LLM calls and 9–12k input tokens,
and a single forced tool call takes 6–8 calls and 13–16k tokens.

## License

MIT. Uses `openminion` (Apache-2.0).
