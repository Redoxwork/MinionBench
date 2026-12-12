**Title:** brain(closure): model-written memory_use_refs make `_validate_closure_memory_use_refs` raise, voiding finished turns ("closure judgment unavailable")

## Summary

A large share of `[act] closure judgment unavailable; turn marked unverified and stopped` replies (the symptom in #1021) come from one place: `_validate_closure_memory_use_refs` raises a `ValueError` whenever the **closure judge model** puts a `memory_use_ref` in its verdict that isn't in `state.decision_memory_refs`, or adds one to a verdict that doesn't close. Because closure fails closed (#905), the turn is thrown away **after its tools already ran**, and the user gets the canned unverified message instead of a correct answer.

The refs are attribution *claims* written by the judge model. A bad claim should never be credited to memory, but it is not evidence that the turn failed.

## Environment

- openminion 0.1.26 (pip) and `dev` @ 8b62705, Python 3.13, Linux
- OpenRouter `openai/gpt-4.1-mini` (most frequent), also seen on `google/gemma-4-31b-it`

## Steps to reproduce

```bash
pip install openminion==0.1.26
openminion setup --agent gpt41mini --provider openrouter --model openai/gpt-4.1-mini --no-chat
python repro/f10.py --agent gpt41mini --tries 6
```

[`repro_f10.py`](https://github.com/Redoxwork/MinionBench/blob/main/repro/f10.py) runs a forced read-only `@tool` turn six times. It wraps `_evaluate_closure_or_unverified` only to **print the exception that OpenMinion swallows** (upstream keeps only the type).

Typical output:

```
try 0: tool_calls=1 broken=False []
try 1: tool_calls=1 broken=True ['ValueError: judge memory use references unavailable memory']
try 2: tool_calls=1 broken=True ['ValueError: judge memory use requires a closing final answer']
...
```

## Expected

The tool ran and the judge produced a closing verdict with a correct `final_answer`, so the turn should close. Any `memory_use_ref` that cannot be proven (unavailable record, wrong producer, non-closing verdict) is dropped and never reaches memory feedback.

## Actual

`modules/brain/execution/runtime/closure/evaluator.py`:

```python
def _validate_closure_memory_use_refs(*, state, judgment, llm_call_id) -> None:
    if judgment.memory_use_refs and not (judgment.satisfied and ... and judgment.final_answer):
        raise ValueError("judge memory use requires a closing final answer")
    allowed = set(state.decision_memory_refs)
    for ref in judgment.memory_use_refs:
        if ref.record_id not in allowed:
            raise ValueError("judge memory use references unavailable memory")
        ...
```

The raise propagates to `finalization._evaluate_closure_or_unverified`, which returns `_ClosureFailure("closure_judge_exception", "ValueError")` and drops the message. The user-visible result is the unverified text from #1021.

## Measured impact (MinionBench)

Same 14 tests (tools, permissions, models) × 2 repeats on `gpt-4.1-mini`:

| build | closure-judge failures | tests passing |
|---|---|---|
| 0.1.26 as released | 8 / 28 (10 swallowed judge exceptions) | 18 / 28 |
| 0.1.26 + fix below | 0 / 28 | 20 / 28 |

`repro_f10.py` with 4 tries on `gpt-4.1-mini`: **4/4 turns lost on 0.1.26, 0/4 with the fix.**

On a full 3-model bench run of 0.1.26, `closure_judge` was the largest single runtime cause on `gpt-4.1-mini` (5 of its 16 failures).

## Proposed fix (PR ready)

Make `_validate_closure_memory_use_refs` return the judgment with only the provable refs kept, and emit `brain.closure.memory_use_refs_dropped` (kept/dropped counts and reasons) when it drops any. Memory integrity is unchanged: invalid refs still never reach `_apply_typed_closure_memory_outcome`. The turn's verdict is no longer voided by them.

Tests: the two existing `pytest.raises` tests become drop tests (unavailable memory, foreign producer). New tests cover a non-closing verdict and confirm valid refs are returned unchanged (`is judgment`). `tests/brain`: 4604 passed. The one failure, `test_skill_pipeline::test_no_magic_phrase_dense_prompt_does_not_trigger_fast_path`, fails on `dev` without the change too.

Related: #1021 (symptom), #905 (fail-closed design), #925 (another verdict-voiding validation).

Found with MinionBench (Cortensor Hackathon #5): https://github.com/Redoxwork/MinionBench
