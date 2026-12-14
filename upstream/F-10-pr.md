**Title:** fix(brain): drop unprovable judge memory_use_refs instead of voiding the verdict

Refs #1119

- Proposed contract change, on hold for the brain/core decision. It is not a behavior-preserving cleanup.
- Today `_validate_closure_memory_use_refs` raises when the closure judge cites memory outside `decision_memory_refs`, names another producer, or attaches refs to a non-closing verdict. Closure fails closed (#905), so the turn ends as `act_closure_unverified` / "closure judgment unavailable" (#1021).
- Proposed: drop the refs the closure call can't prove, emit `brain.closure.memory_use_refs_dropped`, and keep the verdict. Invalid refs still never reach memory feedback. A missing verdict still fails closed, and the mutation-without-evidence guard is unchanged.
- If the policy is accepted, I'll rename the helper to describe filtering, trim the docstring to one boundary rationale, add an Unreleased note, and add a regression in the existing closure fixtures covering the verdict/feedback contract, mixed valid and invalid refs, non-closing and malformed-output neighbours, and the existing guards. Until then, no further implementation.

Validation

- `pytest tests/brain/test_memory_use_attribution.py` passed at `9f70c14`. These cases call the private filter directly and do not cover the caller, finalization or feedback path.
- `pytest tests/brain` at `9f70c14`: 4604 passed, 1 failed (`test_skill_pipeline::test_no_magic_phrase_dense_prompt_does_not_trigger_fast_path`, which also fails on `dev`).
- Author-only evidence, not independently qualified: the MinionBench repro (`repro/f10.py`) and a live gpt-4.1-mini run via OpenRouter, 4/4 → 0/4 lost turns and 8/28 → 0/28 closure failures.
