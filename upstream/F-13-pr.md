Refs #1159

- Head `d5ab6db` on `dev` `9d06c02`. The only observable change is the admission refusal message. The admit command printed by `skill.ingest` / `skill.ingest_url`, the admission rules and the CLI are unchanged.
- `status.requires_verification` lint message (`modules/skill/runtime/skill/ingest.py`): now says the skill needs verification rules, or verification evidence the operator supplies at admission (check, result, evidence ref).
- `SKILL_ADMISSION_VALIDATION_FAILED` (`modules/skill/runtime/skill/catalog.py`): the message now includes the blocking lint messages instead of only "Skill version is not ready for admission." Code and `blockers` details are unchanged, and admission still refuses when no evidence was supplied.
- Release note added under Unreleased.

Validation

- `test_url_ingest_command_admits_skill_with_declared_verification` at `d5ab6db`: `ingest_skill_url` (fetch stubbed) → real `skill admit` argparse → `Skill.admit_skill_version`. The printed command has no `--verification-*` flags and admits as printed.
- `test_url_ingest_command_without_verification_needs_operator_evidence` at `d5ab6db`: same path. The printed command has no `--verification-*` flags, is refused as printed (`SKILL_ADMISSION_VALIDATION_FAILED`, blockers `["status.requires_verification"]`, message names the evidence), the version stays pending, and it admits only once the operator adds check, result and evidence ref. On `dev` it fails only on the message assertion.
- `pytest tests/tools tests/test_skill*.py tests/skill tests/cli` at `d5ab6db` (local): 5325 passed, 15 skipped, 4 failed. The same 4 fail on `dev` `9d06c02` in that environment (tool surface snapshot, two GitHub token env tests, skill authoring docs path).
- Historical: the 5325-pass count earlier in this PR's history was measured on `b7ae606` and does not apply to this head.
- `ruff check .` and `ruff format --check .` clean at `d5ab6db`.
