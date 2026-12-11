# MinionBench report: 20261211T130126Z

OpenMinion **0.1.26** · Python 3.13.18 · Linux x86_64 · repeat x1 · 816.1s wall

## Scorecard

| Agent | Model | Pass | Median latency | LLM calls | Tokens | Est. cost |
|---|---|---|---|---|---|---|
| gemma4 | `google/gemma-4-31b-it` | 24/36 (67%) | 6.87s | 163 | 505,938 | $0.104 |
| gpt41mini | `openai/gpt-4.1-mini` | 20/36 (56%) | 7.82s | 227 | 552,701 | $0.235 |
| gptoss20b | `openai/gpt-oss-20b` | 23/36 (64%) | 14.45s | 151 | 493,087 | $0.014 |

## Building blocks

| Block | gemma4 | gpt41mini | gptoss20b |
|---|---|---|---|
| execution | 3/7 | 4/7 | 4/7 |
| models | 2/4 | 3/4 | 3/4 |
| tools | 4/6 | 3/6 | 4/6 |
| permissions | 4/4 | 3/4 | 3/4 |
| sessions | 3/4 | 1/4 | 3/4 |
| memory | 2/2 | 1/2 | 2/2 |
| skills | 0/1 | 0/1 | 0/1 |
| tasks | 1/1 | 1/1 | 0/1 |
| delegation | 2/4 | 1/4 | 1/4 |
| diagnostics | 3/3 | 3/3 | 3/3 |

## Failures

- `exe.basic_run` on **gemma4**: token in reply (gemma4: I could not safely update the task conditions. Please restate the current task and) · cause `task_context_guard` → **F-11**
- `exe.structured_described` on **gemma4**: AgentOutputValidationError: Reply did not validate against Ticket: 1 validation error for Ticket
  Invalid JSON: expected value at line 1 column 1 [type=json_invalid, input_value='gemma4: I could not safe...ts required conditions.', input_type=str]
    For further information visit https://errors.pydantic.dev/2.14/v/json_invalid · cause `model_behaviour`
- `exe.structured_schema_only` on **gemma4**: reply validated against Ticket (Reply did not validate against Ticket: 1 validation error for Ticket
  Invalid JSON: expec) · cause `task_context_guard` → **F-11**
- `exe.text_contract` on **gemma4**: no agent-name envelope on result.text (gemma4: I could not safely update the task conditions. Pleas) · cause `task_context_guard` → **F-11**
- `mdl.model_reported` on **gemma4**: metadata.model names the provider model (reported=brain-orchestrator configured=google/gemma-4-31b-it) · cause `known_finding` → **F-09**
- `mdl.no_markup_leak` on **gemma4**: answers grounded in tool () · cause `closure_judge` → **F-10**
- `tool.chained` on **gemma4**: lookup called ({'lookup': [], 'balance': []}); balance called with exact id ({'lookup': [], 'balance': []}); final answer quotes the statement ref (gemma4: I could not safely update the task conditions. Please restate the current task and) · cause `task_context_guard` → **F-11**
- `tool.grounded_live_data` on **gemma4**: no freshness refusal (gemma4: I couldn't provide a grounded current weather answer because Missing weather-domai); answer uses tool reading (gemma4: I couldn't provide a grounded current weather answer because Missing weather-domai) · cause `freshness_guard` → **F-06**
- `sess.same_session` on **gemma4**: second run recalls the word (gemma4: I could not safely update the task conditions. Please restate the current task and) · cause `task_context_guard` → **F-11**
- `skill.lifecycle` on **gemma4**: the suggested admit command works as printed (1) · cause `known_finding` → **F-13**
- `dlg.handoff_allowed` on **gemma4**: researcher's tool ran ([]); answer came back (gemma4: I am unable to retrieve the launch code from the research database as the tool is ) · cause `known_finding` → **F-07**
- `dlg.subagent_runs` on **gemma4**: no raw tool-call markup (gemma4: <|tool_call>call:respond{answer: "Blue",freshness: "local_only"}<tool_call|>) · cause `markup_leak` → **F-03**
- `exe.instructions` on **gpt41mini**: reply is a JSON object (The capital of Nigeria is Abuja.) · cause `model_behaviour`
- `exe.structured_schema_only` on **gpt41mini**: reply validated against Ticket (Reply did not validate against Ticket: 1 validation error for Ticket
  Invalid JSON: expec) · cause `known_finding` → **F-05**
- `exe.text_contract` on **gpt41mini**: no agent-name envelope on result.text (gpt41mini: ready) · cause `known_finding` → **F-04**
- `mdl.model_reported` on **gpt41mini**: metadata.model names the provider model (reported=brain-orchestrator configured=openai/gpt-4.1-mini) · cause `known_finding` → **F-09**
- `tool.chained` on **gpt41mini**: final answer quotes the statement ref (gpt41mini: I couldn't provide a grounded current finance answer because Missing exact-date) · cause `freshness_guard` → **F-06**
- `tool.grounded_live_data` on **gpt41mini**: answer uses tool reading (gpt41mini: [act] closure judgment unavailable; turn marked unverified and stopped. Inspect) · cause `closure_judge` → **F-10**
- `tool.model_choice` on **gpt41mini**: reply grounded in tool output (gpt41mini: [act] closure judgment unavailable; turn marked unverified and stopped. Inspect) · cause `closure_judge` → **F-10**
- `perm.readonly_no_prompt` on **gpt41mini**: reply grounded (gpt41mini: [act] closure judgment unavailable; turn marked unverified and stopped. Inspect) · cause `closure_judge` → **F-10**
- `sess.resume` on **gpt41mini**: recalls the word (gpt41mini: I could not safely update the task conditions. Please restate the current task ) · cause `task_context_guard` → **F-11**
- `sess.same_session` on **gpt41mini**: second run recalls the word (gpt41mini: none) · cause `known_finding` → **F-01**
- `sess.thread_id` on **gpt41mini**: recalls the word (gpt41mini: I could not safely update the task conditions. Please restate the current task ) · cause `task_context_guard` → **F-11**
- `mem.write_then_search` on **gpt41mini**: new session finds the token (gpt41mini: [act] closure judgment unavailable; turn marked unverified and stopped. Inspect) · cause `closure_judge` → **F-10**
- `skill.lifecycle` on **gpt41mini**: the suggested admit command works as printed (1); skill appears in skill.list (gpt41mini: [act] closure judgment unavailable; turn marked unverified and stopped. Inspect); new session applies the skill (gpt41mini: I couldn't provide a grounded current general answer because Missing live-data ) · cause `closure_judge` → **F-10**
- `dlg.handoff_allowed` on **gpt41mini**: researcher's tool ran ([]); answer came back (gpt41mini: I am unable to retrieve the launch code from the research database due to acces) · cause `known_finding` → **F-07**
- `dlg.subagent_model` on **gpt41mini**: child runs on parent's agent profile (child=gemma4 parent=gpt41mini) · cause `known_finding` → **F-02**
- `dlg.subagent_runs` on **gpt41mini**: no raw tool-call markup (gemma4: call:respond(answer='Blue',freshness='local_only')) · cause `markup_leak` → **F-03**
- `exe.instructions` on **gptoss20b**: reply is a JSON object (Abuja) · cause `model_behaviour`
- `exe.structured_schema_only` on **gptoss20b**: reply validated against Ticket (Reply did not validate against Ticket: 1 validation error for Ticket
  Invalid JSON: expec) · cause `known_finding` → **F-05**
- `exe.text_contract` on **gptoss20b**: no agent-name envelope on result.text (gptoss20b: ready) · cause `known_finding` → **F-04**
- `mdl.model_reported` on **gptoss20b**: metadata.model names the provider model (reported=brain-orchestrator configured=openai/gpt-oss-20b) · cause `known_finding` → **F-09**
- `tool.chained` on **gptoss20b**: final answer quotes the statement ref (gptoss20b: The current balance of user **redox** is **900 COR**.) · cause `model_behaviour`
- `tool.grounded_live_data` on **gptoss20b**: no freshness refusal (gptoss20b: I couldn't provide a grounded current weather answer because Missing weather-do); answer uses tool reading (gptoss20b: I couldn't provide a grounded current weather answer because Missing weather-do) · cause `freshness_guard` → **F-06**
- `perm.write_deny` on **gptoss20b**: approval was asked ([]) · cause `task_context_guard` → **F-11**
- `sess.same_session` on **gptoss20b**: second run recalls the word (gptoss20b: none) · cause `known_finding` → **F-01**
- `skill.lifecycle` on **gptoss20b**: the suggested admit command works as printed (1); new session applies the skill (gptoss20b: Welcome to the stream, Redox!) · cause `known_finding` → **F-13**
- `task.schedule_list_cancel` on **gptoss20b**: task.list shows the task (gptoss20b: I could not safely update the task conditions. Please restate the current task ) · cause `task_context_guard` → **F-11**
- `dlg.handoff_allowed` on **gptoss20b**: researcher's tool ran ([]); answer came back (gptoss20b: I’m sorry, but I couldn’t locate the launch code in the research database. It m) · cause `known_finding` → **F-07**
- `dlg.subagent_model` on **gptoss20b**: child runs on parent's agent profile (child=gemma4 parent=gptoss20b) · cause `known_finding` → **F-02**
- `dlg.subagent_runs` on **gptoss20b**: no raw tool-call markup (gemma4: <|tool_call>call:respond{answer: "Blue",freshness: "fresh"}<tool_call|>) · cause `markup_leak` → **F-03**

## Root causes of failures

| Cause | gemma4 | gpt41mini | gptoss20b |
|---|---|---|---|
| `known_finding` | 3 | 6 | 7 |
| `task_context_guard` | 5 | 2 | 2 |
| `closure_judge` | 1 | 5 | 0 |
| `model_behaviour` | 1 | 1 | 2 |
| `freshness_guard` | 1 | 1 | 1 |
| `markup_leak` | 1 | 1 | 1 |

## Linked findings

- **F-01: Same session_id does not continue the conversation** (medium)
- **F-02: subagent() ignores the parent's agent profile and runs on the default agent** (high)
- **F-03: Gemma 4 tool-call markup leaks into reply text** (medium)
- **F-04: AgentRunResult.text carries a '<agent>: ' channel envelope** (low)
- **F-05: output_type validates the reply but never tells the model the schema** (medium)
- **F-06: Freshness guard refuses answers that a tool just grounded** (high)
- **F-07: Approved Handoff never runs the target agent** (high)
- **F-09: Run metadata reports 'brain-orchestrator' instead of the provider model** (medium)
- **F-10: Closure judge throws away finished turns over a bad memory citation** (high)
- **F-11: Simple prompts bounce with 'could not safely update the task conditions'** (medium)
- **F-13: skill.ingest prints an admit command that the CLI then rejects** (low)
