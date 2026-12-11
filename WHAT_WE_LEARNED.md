# What We Learned

Product feedback for the OpenMinion and Cortensor teams, from building and running
MinionBench. Each point has evidence in `runs/`.

## 1. The runtime's own guards fail more turns than the models do

On the baseline run, 37 of 41 failures trace to OpenMinion's runtime or SDK rather
than to a wrong answer. The breakdown is known findings 16, task-context entry 9,
closure judge 6, freshness guard 3 and tool-call markup leak 3. Only 4 look like
plain model behaviour. Fixing the guards is worth more than any model
swap.

**Ask:** treat guard outcomes as typed results (#1021 asks for the same) and add a
test lane that runs real providers, because these failures don't show up with stub
providers.

## 2. Swallowed exceptions make bugs invisible

`_evaluate_closure_or_unverified` keeps only the exception *type*. We found the real
cause of most "closure judgment unavailable" replies (F-10) only after monkey-patching
that function. **Ask:** log the message and the owning function at WARNING, and put a
reason code in `metadata`.

## 3. Validate model-written claims by dropping them, not by failing the turn

`memory_use_refs` are claims by the judge model. Raising on a bad claim throws away a
turn whose tools already had side effects. Our fix drops the unprovable refs and emits
`brain.closure.memory_use_refs_dropped`. On the same 14 tests × 2 repeats,
closure-judge failures went **8 → 0** and passes went 18 → 20. The same principle
probably applies to #925 (over-length critique).

## 4. Fixing one guard uncovers the next

With F-10 fixed, the freshness guard (F-06) caught 6 of the same turns. A tool that
returns live data should count as live-data evidence, or a `@tool` should be able to
declare `freshness="live"`.

## 5. The SDK surface is good; a few defaults surprise you

- `subagent()` should inherit `agent_id` (F-02, #949). One line.
- `output_type` should send its JSON schema to the model (F-05, #853).
- `result.text` should not carry the `<agent>: ` envelope (F-04, #1022).
- `examples/sdk/sessions.py` should show `thread_id` / `resume=True` (F-01).
- `metadata` should name the real model (F-09). We caught F-02 only because
  `metadata.agent` still said which profile ran.

## 6. Cost and latency overhead is real

A one-word reply costs 1–3 LLM calls and 9–12k input tokens. One forced tool call
costs 6–8 calls and 13–16k tokens. Schedule → list → cancel costs 18–26 calls and
40–69k tokens. For Cortensor-hosted inference, where each call is a network task, that
multiplier matters more than for a single API vendor. **Ask:** a "lean" profile that
skips reflect/judge passes for simple turns, plus per-purpose token stats (the
`llm_call_counts_by_purpose` field is already there).

## 7. Gemma 4 and gpt-oss-20b are viable OpenMinion backends

Gemma 4 had the best pass rate and the lowest latency of the three. gpt-oss-20b, the
model Cortensor serves, beat gpt-4.1-mini's pass rate (64% vs 56%) at about 1/17th
of the cost.
Gemma 4 needs its native tool-call format parsed (F-03). gpt-oss needs unicode
normalisation of ids, which is worth doing in the runtime before tool-argument
matching.

## 8. Skills: good safety, rough operator path

Staging plus operator admission is the right design. But the admit command the agent
prints fails until you add `--verification-*` flags (F-13), and pending skills only
show with `skill list --agent-id <id>`. Once admitted, a fresh session used the skill
correctly.

## 9. Benchmarks need nonce-based checks

Model-generated "looks right" answers hide bugs. Every MinionBench check uses a random
token that only the tool knows, a side-effect counter, or a thread id. That's how we
could tell "the tool ran but the turn was thrown away" (F-10) apart from "the model
answered wrong".
