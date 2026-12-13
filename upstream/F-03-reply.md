Thanks for the review, all six controls were right. Pushed 3fd051e:

- scoped to Gemma models only (not in the shared handler lists anymore)
- strings decode JSON escapes exactly; bad escapes, empty/unquoted values, duplicate keys and unclosed wrappers are rejected
- only promotes when the whole reply is calls; prose before/after or a broken second call → nothing promoted
- added the `call:NAME(key=value)` form since it shows up in the captured replies too
- each of your controls is now a test, plus captured Gemma replies as fixtures and non-Gemma neighbours

Updated the description: dropped the subagent/respond claim (this is parser normalization only) and used a plain Validation section.
