**Title:** brain(closure): drop unprovable judge memory_use_refs instead of voiding the verdict

Fixes #ISSUE_NUMBER

## What

`_validate_closure_memory_use_refs` raised `ValueError` when the closure judge model cited a memory record outside `decision_memory_refs`, named another producer, or attached refs to a non-closing verdict. Because closure fails closed (#905), the turn ended as "closure judgment unavailable" (#1021) after its tools had already run.

This change keeps only the refs the closure call can prove, emits `brain.closure.memory_use_refs_dropped` (kept/dropped counts and reasons), and returns the verdict. Invalid refs still never reach memory feedback.

## Tests

- `tests/brain/test_memory_use_attribution.py`: the two `pytest.raises` cases are now drop cases (unavailable memory, foreign producer), plus new cases for a non-closing verdict and for valid refs passing through unchanged.
- `tests/brain`: 4604 passed. The 1 failure (`test_skill_pipeline::test_no_magic_phrase_dense_prompt_does_not_trigger_fast_path`) also fails on `dev` without this change.

## Live check (gpt-4.1-mini via OpenRouter)

| | before | after |
|---|---|---|
| repro script, 4 forced-tool turns | 4/4 lost | 0/4 |
| MinionBench tools+permissions+models, x2 | 8/28 closure failures | 0/28 |

Repro and bench: https://github.com/Redoxwork/MinionBench (`repro/f10.py`)
