`skill.ingest` / `skill.ingest_url` return an `operator_admission_command` that the admit path rejects whenever the staged skill has no verification section. The operator copies the command exactly as the tool says to, and admission fails.

**Version:** `dev` `9d06c02` (first seen on openminion 0.1.26 in MinionBench, finding F-13)

**Repro**

1. Ingest a Markdown skill with a procedure but no `# Verification` section (agent `skill.ingest`, or `ingest_skill_url`). It is staged as pending.
2. Run the returned command as printed:
   ```
   openminion skill admit --skill-id confirmed-save --version-hash <hash> --expected-active-version-hash none --target-status verified --reason "Reviewed and approved staged skill"
   ```
3. Admission fails with `SKILL_ADMISSION_VALIDATION_FAILED: Skill version is not ready for admission.` The lint error behind it is `status.requires_verification`.

**Cause**

`operator_admission_command` in `tools/skill/url_ingest.py` always targets `verified` and never adds evidence. `_admission_lint_errors` only waives `status.requires_verification` when `--verification-check/--verification-result/--verification-evidence-ref` are supplied, or when the package declares verification rules. Existing tests only use skills that have a `# Verification` section, so the printed command was never run against one without it.

**Expected**

The printed command either admits the version or shows the evidence the operator still has to supply.
