Refs #1159

- Head `d5ab6db` on `dev` `9d06c02`. Scope: the message of the existing admission refusal. The admit command printed by `skill.ingest` / `skill.ingest_url`, the admission rules and the CLI are unchanged.
- `b7ae606` added `--verification-result passed` and placeholder evidence to the printed command. That was wrong: run unchanged, it admitted a skill with no verification as verified. `d5ab6db` removes it, so the printed command is back to what `dev` prints.
- The guidance now comes from the admission refusal itself. The `status.requires_verification` lint message says the skill needs verification rules, or verification evidence the operator supplies at admission (check, result, evidence ref). `SKILL_ADMISSION_VALIDATION_FAILED` now includes the blocking lint messages instead of only "Skill version is not ready for admission." Code and `blockers` details are unchanged, and the refusal still happens whenever evidence wasn't supplied.

Validation

- Controls through the real `ingest_skill_url` path (fetch stubbed), the real `skill admit` argparse subcommands and `Skill.admit_skill_version`:
  - declared verification: the printed command has no `--verification-*` flags and admits as printed.
  - no verification: the printed command has no `--verification-*` flags; run as printed it is refused (`SKILL_ADMISSION_VALIDATION_FAILED`, blockers `["status.requires_verification"]`, message names the evidence), the version stays pending, and it admits only once the operator adds check, result and evidence ref.
  - On `b7ae606` the no-verification control fails (the printed command admits). On `dev` it fails only on the message assertion.
- `pytest tests/tools tests/test_skill*.py tests/skill tests/cli` at `d5ab6db`: 5325 passed, 15 skipped, 4 failed. The same 4 fail on `dev` `9d06c02` in this environment (tool surface snapshot, two GitHub token env tests, skill authoring docs path).
- `ruff check .` and `ruff format --check .` are clean.
