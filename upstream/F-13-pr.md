Refs #1159

- Head `b7ae606` on `dev` `9d06c02`. Scope: the admit command that `skill.ingest` and `skill.ingest_url` print for a pending version. Admission rules, lint and the CLI are unchanged.
- `operator_admission_command` now checks the staged package. If it declares no verification (no `verification_rules` and no recipe verification), the command adds `--verification-check "<check>" --verification-result passed --verification-evidence-ref "<evidence-ref>"`, the evidence `_admission_lint_errors` already accepts in place of verification rules. The placeholders are left for the operator to fill in. Skills with a verification section get the same command as before.
- `SkillPackage.has_verification()` holds the existing check, and the ingest lint uses it, so the lint and the command can't drift apart.
- Not changed: the `skillctl proposal apply` admission command in `modules/skill/cli.py` builds its command separately and is out of scope here.

Validation

- New `test_printed_admission_command_admits_the_staged_version` (with and without a verification section) ingests through `_h_skill_ingest`, parses the printed command with the real `skill admit` argparse subcommands, fills in the placeholders and admits through `Skill.admit_skill_version`. Without the fix, the no-verification case fails with `SKILL_ADMISSION_VALIDATION_FAILED`.
- `pytest tests/tools tests/test_skill*.py tests/skill tests/cli`: 5325 passed, 15 skipped, 4 failed. The same 4 also fail on `dev` `9d06c02` in this environment (tool surface snapshot, two GitHub token env tests, and a skill authoring docs path).
- `ruff check .` and `ruff format --check .` are clean.
