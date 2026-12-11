"""The Bench Analyst: an OpenMinion agent that triages a bench run.

It reads the run through read-only tools, compares it with the previous run,
and proposes GitHub issue drafts. Writing a draft is a write tool, so the
OpenMinion action policy pauses for the operator, who approves each one.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from openminion import Agent, AgentOutputValidationError, APIRuntime, ProviderError, tool
from pydantic import BaseModel, Field

from .findings import FINDINGS
from .hooks import CAUSE_TO_FINDING
from .core import Ctx
from .issues import render_issue

ISSUES = Path("issues")


class Triage(BaseModel):
    headline: str = Field(description="One sentence: overall health of this OpenMinion build")
    regressions: list[str] = Field(default_factory=list, description="test ids that passed last run and fail now")
    top_findings: list[str] = Field(default_factory=list, description="finding ids, most important first")
    drafted: list[str] = Field(default_factory=list, description="finding ids you wrote issue drafts for")


def _previous(run_path: Path) -> dict | None:
    runs = sorted(p for p in Path("runs").glob("2*.json"))
    current = json.loads(run_path.read_text())["run_id"]
    older = [p for p in runs if p.stem < current]
    return json.loads(older[-1].read_text()) if older else None


def build_tools(doc: dict, prev: dict | None, written: list[str]):
    results = doc["results"]

    @tool(min_scope="READ_ONLY", idempotent=True)
    def list_failures(agent: str = "") -> str:
        """List failed bench tests as 'test_id | agent | cause | finding'. Optionally filter by agent."""
        rows = [r for r in results if r["status"] in ("fail", "error") and (not agent or r["agent"] == agent)]
        if not rows:
            return "no failures"
        lines = []
        for r in rows:
            cause = r["evidence"].get("cause", "")
            fid = r.get("finding") or CAUSE_TO_FINDING.get(cause, "")
            lines.append(f"{r['test_id']} | {r['agent']} | {cause} | {fid}")
        totals = Counter(r["status"] for r in results)
        return f"{len(rows)} failing of {len(results)} ({dict(totals)})\n" + "\n".join(lines)

    @tool(min_scope="READ_ONLY", idempotent=True)
    def get_result(test_id: str, agent: str) -> str:
        """Return checks and evidence for one test on one agent profile."""
        for r in results:
            if r["test_id"] == test_id and r["agent"] == agent:
                slim = {k: r[k] for k in ("status", "checks", "error", "duration_s", "llm_calls", "tool_calls")}
                slim["evidence"] = {k: v for k, v in r["evidence"].items() if k != "traceback"}
                return json.dumps(slim)[:3000]
        return "not found"

    @tool(min_scope="READ_ONLY", idempotent=True)
    def get_finding(finding_id: str) -> str:
        """Return the registered writeup for a finding id such as F-02."""
        f = FINDINGS.get(finding_id.strip().upper())
        return json.dumps(f) if f else "unknown finding id"

    @tool(min_scope="READ_ONLY", idempotent=True)
    def compare_with_previous_run() -> str:
        """List tests that changed status since the previous bench run (regressions and fixes)."""
        if not prev:
            return "no previous run"
        before = {(r["agent"], r["test_id"]): r["status"] == "pass" for r in prev["results"]}
        now = {(r["agent"], r["test_id"]): r["status"] == "pass" for r in results}
        reg = [f"{t} on {a}" for (a, t), ok in now.items() if before.get((a, t)) is True and not ok]
        fix = [f"{t} on {a}" for (a, t), ok in now.items() if before.get((a, t)) is False and ok]
        return json.dumps({"previous_run": prev["run_id"], "previous_version": prev["openminion_version"],
                           "regressions": reg, "newly_passing": fix})

    @tool(name="write_issue_draft")
    def write_issue_draft(finding_id: str, why_now: str) -> str:
        """Write a GitHub issue draft for one finding to issues/<id>.md. why_now: one sentence on impact."""
        fid = finding_id.strip().upper()
        if fid not in FINDINGS:
            return "unknown finding id"
        ISSUES.mkdir(exist_ok=True)
        path = ISSUES / f"{fid}.md"
        path.write_text(render_issue(fid, doc, why_now))
        written.append(fid)
        return f"wrote {path}"

    return [list_failures, get_result, get_finding, compare_with_previous_run, write_issue_draft]


PROMPT = """You triage MinionBench results for the OpenMinion maintainers.
1. Call list_failures, then compare_with_previous_run.
2. Group failures by finding id. Use get_finding / get_result to check the evidence.
3. Call write_issue_draft for the {n} most important findings that are real OpenMinion problems
   (not model quirks). One call per finding.
4. Finish with a short summary: one headline sentence, any regressions, and the finding ids
   you consider most important, in order."""


def _operator(auto_yes: bool):
    def decide(tool_name: str, args: dict, approval_id: str) -> bool:
        if tool_name != "write_issue_draft":
            print(f"  operator: deny {tool_name}")
            return False
        if auto_yes:
            print(f"  operator: approve draft {args.get('finding_id')}")
            return True
        answer = input(f"  approve issue draft {args.get('finding_id')} ({args.get('why_now', '')[:80]})? [y/N] ")
        return answer.strip().lower() in ("y", "yes")

    return decide


def analyze(run_path: Path, agent_id: str | None = None, auto_yes: bool = False, drafts: int = 3) -> int:
    doc = json.loads(run_path.read_text())
    prev = _previous(run_path)
    written: list[str] = []
    print(f"Bench Analyst on run {doc['run_id']} (openminion {doc['openminion_version']})")
    from . import hooks

    hooks.install()
    runtime = APIRuntime.from_config_path(None)
    try:
        # Stage 1: the analyst works the tools (human approves every draft write).
        with Agent(
            runtime=runtime,
            agent_id=agent_id,
            name="bench-analyst",
            instructions="You are a careful QA lead. Use the tools; do not guess.",
            tools=build_tools(doc, prev, written),
            forced_tools=["list_failures"],
            session_id=f"analyst-{doc['run_id']}",
        ) as analyst:
            run = analyst.run(PROMPT.format(n=drafts), approval_callback=_operator(auto_yes),
                              timeout_seconds=300)
        notes = Ctx.clean(run.text)
        print(f"\nanalyst ({run.stats.get('llm_calls')} llm calls, {run.stats.get('tool_calls')} tool calls):")
        print("  " + notes[:700].replace("\n", "\n  "))
        # Stage 2: a second agent turns the notes into a typed Triage (schema spelled out,
        # because output_type alone does not reach the model: finding F-05).
        triage = None
        with Agent(runtime=runtime, agent_id=agent_id, name="triage-formatter", output_type=Triage) as fmt:
            try:
                triage = fmt.run(
                    "Convert these QA notes to one JSON object with keys headline (string), "
                    "regressions (list of test ids), top_findings (list of finding ids like F-10), "
                    f"drafted (list of finding ids). Drafts actually written: {written}. No prose.\n\n{notes}",
                    timeout_seconds=120,
                ).output
            except (AgentOutputValidationError, ProviderError) as exc:
                print(f"formatter failed ({type(exc).__name__}); falling back to the drafts list")
        triage = triage or Triage(headline=notes.split("\n")[0][:200], drafted=list(written))
        out = Path("issues") / "TRIAGE.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(triage.model_dump_json(indent=1))
        print(f"\nheadline: {triage.headline}")
        print(f"top findings: {', '.join(triage.top_findings) or '-'}  regressions: {triage.regressions or 'none'}")
    finally:
        runtime.close()
    for event in hooks.drain():
        print(f"swallowed by OpenMinion: {event['error_type']}: {event['message']} at {event['where'][-1]}")
    print(f"drafts written: {', '.join(written) or 'none'}")
    return 0
