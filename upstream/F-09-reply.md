Fair point, latest call can be the judge. Before I change the code, which contract do you want?

1. `model` = model of the call that produced the final answer, taken from the recorded call purpose, not from event order. `brain-orchestrator` when that can't be determined.
2. leave `model` as is and add `models`: the distinct provider/model pairs of all completed calls in the run (no answer attribution)
3. both

I'd lean to 3. Happy to go with whatever you pick, then I'll add mixed-model/mixed-provider, failed/no-event/read-failure and run-isolation tests on the actual metadata path and fix the wording.
