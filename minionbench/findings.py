"""Findings registry.

Every entry was reproduced by a bench test (``tests``) or a script in
``repro/``. ``where`` points at the code in openminion 0.1.26 that owns the
behaviour. The report, the analyst agent and the dashboard all read this.
"""

FINDINGS: dict[str, dict] = {
    "F-01": {
        "upstream": "related to #941 / #930 (examples/sdk/sessions.py still implies continuity)",
        "title": "Same session_id does not continue the conversation",
        "block": "sessions",
        "severity": "medium",
        "kind": "docs/behaviour mismatch",
        "tests": ["sess.same_session"],
        "expected": "Two agent.run() calls with the same session_id share context, as "
                    "examples/sdk/sessions.py ('shared first' / 'shared second') implies.",
        "actual": "Each run() opens a new thread inside the session, so the second run cannot see the "
                  "first. Context only carries over with thread_id=... or resume=True.",
        "where": "openminion/api/agent.py _build_payload (no thread routing unless thread_id/resume)",
        "fix": "Either make Agent remember its last thread per session, or update sessions.py and the "
               "README to show thread_id / resume=True for continuity.",
    },
    "F-02": {
        "upstream": "already reported as #949; confirmed on 3 models",
        "title": "subagent() ignores the parent's agent profile and runs on the default agent",
        "block": "delegation",
        "severity": "high",
        "kind": "bug",
        "tests": ["dlg.subagent_model"],
        "expected": "subagent(parent) runs on the same agent profile (and so the same model/provider) as "
                    "the parent Agent(agent_id=...).",
        "actual": "The child is built without agent_id, so it runs on config.default_agent. A parent on "
                  "gpt-4.1-mini silently delegates to whatever the default profile is (Gemma 4 in our run).",
        "where": "openminion/api/handoff.py subagent(): Agent(...) is constructed without agent_id=parent.agent_id",
        "fix": "Pass agent_id=parent.agent_id when constructing the child (one line) and add a test.",
    },
    "F-03": {
        "upstream": "new",
        "title": "Gemma 4 tool-call markup leaks into reply text",
        "block": "models",
        "severity": "medium",
        "kind": "bug (provider adapter)",
        "tests": ["dlg.subagent_runs", "dlg.subagent_model", "mdl.no_markup_leak"],
        "expected": "Tool calls are parsed; users never see raw tool-call syntax.",
        "actual": "Replies such as \"<|tool_call>call:respond{answer: 'ok',freshness: 'local_only'}<tool_call|>\" "
                  "and '\\begin{tool_call} respond(...) \\end{tool_call}' come back as the answer.",
        "where": "openminion/modules/llm/providers/tool_calling (hybrid strategy text parser)",
        "fix": "Teach the hybrid text parser Gemma 4's native call format, or reject unparsed markup and retry.",
    },
    "F-04": {
        "upstream": "already reported as #1022 / #567",
        "title": "AgentRunResult.text carries a '<agent>: ' channel envelope",
        "block": "execution",
        "severity": "low",
        "kind": "API contract",
        "tests": ["exe.text_contract"],
        "expected": "result.text is the reply, ready to show or parse.",
        "actual": "Every reply is prefixed, e.g. 'gpt41mini: ready'. Structured output only survives because "
                  "_coerce_output hunts for the first JSON object.",
        "where": "openminion/services/brain/post_execution/postprocess_response.py:276",
        "fix": "Keep the envelope for console channels but strip it in Agent._to_run_result (or expose the raw body).",
    },
    "F-05": {
        "upstream": "already reported as #853",
        "title": "output_type validates the reply but never tells the model the schema",
        "block": "execution",
        "severity": "medium",
        "kind": "API gap",
        "tests": ["exe.structured_schema_only"],
        "expected": "Agent(output_type=Model) asks the model for that schema.",
        "actual": "The schema is only used after the fact. Without describing the fields in the prompt, all three "
                  "models answered in prose and the run raised AgentOutputValidationError.",
        "where": "openminion/api/agent.py _build_payload / _coerce_output",
        "fix": "Send output_type.model_json_schema() as a response contract (or structured-output mode where the provider supports it).",
    },
    "F-06": {
        "upstream": "same family as #478 / #726 / #809",
        "title": "Freshness guard refuses answers that a tool just grounded",
        "block": "tools",
        "severity": "high",
        "kind": "bug",
        "tests": ["tool.grounded_live_data", "tool.chained"],
        "expected": "If a tool returns the live reading, the answer is grounded.",
        "actual": "Words like weather/balance/status trip a domain freshness contract and the turn ends with "
                  "\"I couldn't provide a grounded current weather answer because Missing weather-domain "
                  "live-data evidence...\" even though the decorated tool returned the data.",
        "where": "openminion/modules/brain (freshness_contract / freshness_obligations)",
        "fix": "Count successful decorated-tool results as live-data evidence, or let tools declare freshness.",
    },
    "F-07": {
        "upstream": "related to #774 / #526",
        "title": "Approved Handoff never runs the target agent",
        "block": "delegation",
        "severity": "high",
        "kind": "bug",
        "tests": ["dlg.handoff_allowed"],
        "expected": "After approval_callback allows transfer_to_researcher, the researcher runs (and its tool runs).",
        "actual": "The approval is requested 2-5 times per turn, each approved, but the researcher's tool is never "
                  "called; the coordinator ends with 'unable to retrieve' or a closure error. Same on all three models.",
        "where": "openminion/api/handoff.py build_delegate_family_spec / delegate tool handler",
        "fix": "Investigate the delegate tool handler after approval; add an SDK test that asserts the target's tool ran.",
    },
    "F-08": {
        "upstream": "new",
        "title": "`openminion setup --agent X` silently makes X the default agent",
        "block": "models",
        "severity": "low",
        "kind": "UX",
        "tests": [],
        "expected": "Adding a second profile keeps the existing default unless asked.",
        "actual": "Each setup --agent call rewrote default_agent; after adding gpt41mini, gptoss20b and gemma4 the "
                  "default was gemma4. Combined with F-02 this changed which model subagents used.",
        "where": "openminion/cli setup",
        "fix": "Only set default_agent on first setup, or add --make-default.",
    },
    "F-09": {
        "upstream": "new",
        "title": "Run metadata reports 'brain-orchestrator' instead of the provider model",
        "block": "diagnostics",
        "severity": "medium",
        "kind": "observability",
        "tests": ["mdl.model_reported"],
        "expected": "metadata.model names the model that served the turn (e.g. openai/gpt-oss-20b).",
        "actual": "metadata.model is always 'brain-orchestrator'. Nothing in AgentRunResult names the real model, so "
                  "you cannot audit which model answered (we needed this to catch F-02).",
        "where": "openminion/services/brain/post_execution (metadata assembly)",
        "fix": "Add provider_model (and per-purpose model ids) to run metadata.",
    },
    "F-10": {
        "upstream": "new root cause for #1021 (symptom) under #905's fail-closed design; fix PR prepared",
        "title": "Closure judge throws away finished turns over a bad memory citation",
        "block": "execution",
        "severity": "high",
        "kind": "bug",
        "tests": ["tool.model_choice", "tool.forced", "tool.chained", "skill.ingest_list", "task.schedule_list_cancel"],
        "expected": "If the tools ran and the judge's answer is fine, the turn closes. An invalid memory_use_ref "
                    "from the judge model is dropped, not fatal.",
        "actual": "_validate_closure_memory_use_refs raises ValueError ('judge memory use references unavailable "
                  "memory' / 'requires a closing final answer'). The exception is swallowed, only its type is kept, "
                  "and the user gets '[act] closure judgment unavailable; turn marked unverified and stopped' "
                  "after the tool side effects already happened.",
        "where": "openminion/modules/brain/execution/runtime/closure/evaluator.py:374 and "
                 "modules/brain/loop/adaptive/finalization.py:_evaluate_closure_or_unverified",
        "fix": "Filter invalid model-produced memory_use_refs (and emit an event) instead of raising; log the "
               "exception message when closure does fail.",
    },
    "F-11": {
        "upstream": "same family as #719 / #895 / #927",
        "title": "Simple prompts bounce with 'could not safely update the task conditions'",
        "block": "execution",
        "severity": "medium",
        "kind": "reliability",
        "tests": ["exe.instructions", "sess.resume", "skill.ingest_list", "perm.write_deny"],
        "expected": "A one-line request either runs or asks a real clarifying question.",
        "actual": "The entry step's task-context update fails validation and the turn ends with a generic "
                  "clarify message. Seen on all three models, more often on gpt-oss-20b and Gemma 4.",
        "where": "openminion/modules/brain/loop/context/task_entry.py:173 (invalid_or_missing_update)",
        "fix": "Retry the entry call once with the validation error before falling back to clarify, and log why.",
    },
    "F-12": {
        "upstream": "related to #811 (that one is about >860-char truncation; ours is short instructions)",
        "title": "Agent(instructions=...) is weak against the built-in system prompt",
        "block": "execution",
        "severity": "low",
        "kind": "behaviour",
        "tests": ["exe.instructions"],
        "expected": "'Every reply is one JSON object' in instructions is followed.",
        "actual": "None of the three models followed it (plain 'Abuja' / prose). Putting the same rule in the "
                  "user message works (exe.structured_described).",
        "where": "openminion/api/agent.py (override_system_prompt placement)",
        "fix": "Document where instructions land in the prompt, or add a high-priority 'response contract' slot.",
    },
    "F-13": {
        "upstream": "new",
        "title": "skill.ingest prints an admit command that the CLI then rejects",
        "block": "skills",
        "severity": "low",
        "kind": "UX/docs",
        "tests": ["skill.lifecycle"],
        "expected": "The operator can paste the admit command that skill.ingest returns.",
        "actual": "`openminion skill admit --skill-id ... --version-hash ... --expected-active-version-hash none "
                  "--target-status verified --reason ...` fails with SKILL_ADMISSION_VALIDATION_FAILED "
                  "(blockers: status.requires_verification). It only works after adding --verification-check, "
                  "--verification-result passed and --verification-evidence-ref, which the message never mentions.",
        "where": "openminion/tools/skill (ingest result) and cli skill admit",
        "fix": "Include the verification flags in the suggested command, or explain the blocker in the ingest reply.",
    },
}
