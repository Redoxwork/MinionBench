You're right, prefilling `passed` with placeholders made a command that admits with evidence nobody produced. Fixed in d5ab6db:

- reverted the printed command to what dev prints (no `--verification-*` flags)
- the guidance is now in the existing admission refusal: the `status.requires_verification` message says the skill needs verification rules or operator-supplied evidence (check, result, evidence ref), and the refusal includes it. Still refused until evidence is supplied
- added controls on the real URL-ingest path for both the no-verification and the declared-verification case. The no-verification one runs the printed command unchanged and expects the refusal (it fails on b7ae606)
- fixed the release note, it no longer says the printed command stops failing

Description updated to this head.
