# MinionBench: DoraHacks BUIDL fields

**Name:** MinionBench

**One-liner:** A test lab that runs OpenMinion's building blocks on real models,
explains every failure, and turns the failures into fixes.

**Hackathon:** Cortensor Hackathon #5 (DoraHacks 2418)

**Repo:** https://github.com/Redoxwork/MinionBench

**Demo video:** https://youtu.be/EdJ0AGP-slc

## What it is

MinionBench runs 36 tests across all 10 OpenMinion building blocks (execution,
models, tools, permissions, sessions, memory, skills, tasks, delegation,
diagnostics) on three models through the OpenMinion 0.1 Python SDK: GPT-4.1-mini,
gpt-oss-20b (the model Cortensor Portal serves) and Gemma 4. Every check uses
something a model can't fake: a random token only a tool knows, a side-effect
counter, or a thread id.

When a test fails, MinionBench says why. Hooks catch the exceptions OpenMinion
swallows, and each failure gets a root cause (closure judge, freshness guard,
task-context guard, markup leak…). An OpenMinion **Bench Analyst agent** then reads
the run with read-only tools, compares it with the last run, and writes GitHub issue
drafts. Each draft is a write tool, so the action policy asks a human first. A
**release watch** re-runs everything when PyPI ships a new openminion and reports
regressions. A single-file dashboard shows it all.

## Results on openminion 0.1.26

- 13 reproduced findings, each with a minimal SDK-only repro script. 5 are new; the
  rest confirm or add evidence to existing issues.
- **Root cause and fix for "closure judgment unavailable" (#1021), filed as #1119, fix PR [#1120](https://github.com/openminion/openminion/pull/1120):** the judge's
  `memory_use_refs` validation raises and voids finished turns. With our patch the
  failures went from 4/4 to 0/4 in the repro and from 8/28 to 0/28 on the bench.
  Upstream tests: 4604 passed.
- Gemma 4 tool-call markup leaks into subagent replies (new, 3/3 reproducible): filed as [#1141](https://github.com/openminion/openminion/issues/1141), fix PR [#1142](https://github.com/openminion/openminion/pull/1142) parses Gemma's `call:NAME{...}` format so the call runs instead of leaking.
- **Run metadata always reported `model: brain-orchestrator`** (new): filed as [#1143](https://github.com/openminion/openminion/issues/1143), fix PR [#1144](https://github.com/openminion/openminion/pull/1144) reports the model that actually served the turn.
- **The admit command `skill.ingest` prints fails for skills without a verification section** (new): filed as [#1159](https://github.com/openminion/openminion/issues/1159), fix PR [#1160](https://github.com/openminion/openminion/pull/1160) adds the evidence flags admission needs.
- Gemma 4 had the best pass rate (67%) and lowest latency. gpt-oss-20b beat
  gpt-4.1-mini (64% vs 56%) at about 1/17th of the cost.

## Upstream review status (14 Dec)

- All three fix PRs are in active review with the OpenMinion maintainer, and every review point so far has been answered.
- #1142 (Gemma) is on its 4th round: one parser selection path, number and depth limits inside the parser, and a stricter grammar. 36 Gemma tests and 6,185 wider tests pass at `582f9ba`.
- #1120 is now framed as a proposed contract change, waiting on a brain/core policy decision. #1144 is waiting on the maintainer's choice of metadata contract.
- The maintainer has a brain/core hold in place, so none of them will merge before the deadline.

## Building blocks tested

All 10. See BUILDING_BLOCKS.md.

## What we learned

See WHAT_WE_LEARNED.md. Short version: OpenMinion's runtime guards fail more turns
than the models do, swallowed exceptions hide the real causes, and the fix is to
drop model-written claims that can't be proven instead of failing the whole turn.
