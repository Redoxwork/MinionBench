"""Render a GitHub-ready issue for a finding, with live evidence from a run."""

from __future__ import annotations

from collections import defaultdict

from .findings import FINDINGS
from .hooks import CAUSE_TO_FINDING


def rows_for(fid: str, doc: dict) -> list[dict]:
    """Failed rows that belong to a finding: linked directly or by root cause."""
    out = []
    for r in doc["results"]:
        if r["status"] not in ("fail", "error"):
            continue
        cause_fid = CAUSE_TO_FINDING.get(r["evidence"].get("cause", ""))
        if cause_fid == fid or (not cause_fid and r.get("finding") == fid):
            out.append(r)
    return out


def _sample(r: dict) -> str:
    ev = r["evidence"]
    for key in ("child_text", "text", "raw_text", "search_reply", "save_reply", "list_reply", "schedule_reply"):
        if ev.get(key):
            v = ev[key]
            return (v if isinstance(v, str) else str(v))[:400]
    if ev.get("texts"):
        return str(ev["texts"])[:400]
    return r.get("error", "")[:400]


def render_issue(fid: str, doc: dict, why_now: str = "") -> str:
    f = FINDINGS[fid]
    rows = rows_for(fid, doc)
    per_agent: dict[str, int] = defaultdict(int)
    for r in rows:
        per_agent[r["agent"]] += 1
    tests = sorted({r["test_id"] for r in rows} | set(f["tests"]))
    lines = [
        f"# {f['title']}",
        "",
        f"**Finding:** {fid} · **Block:** {f['block']} · **Severity:** {f['severity']} · **Kind:** {f['kind']}",
        "",
        "## Environment",
        f"- openminion `{doc['openminion_version']}` (pip), Python {doc['python']}, {doc['platform']}",
        "- Providers: OpenRouter (" + ", ".join(f"`{v['model']}`" for v in doc["agents"].values()) + ")",
        f"- Found by MinionBench run `{doc['run_id']}`",
        "",
        "## Steps to reproduce",
        "```bash",
        f"pip install openminion=={doc['openminion_version']}",
        "openminion setup --agent gpt41mini --provider openrouter --model openai/gpt-4.1-mini --no-chat",
        f"python repro/{fid.lower().replace('-', '')}.py   # minimal script, SDK only",
        f"python -m minionbench run --only {','.join(tests[:3])}   # or the bench tests",
        "```",
        "",
        "## Expected",
        f["expected"],
        "",
        "## Actual",
        f["actual"],
        "",
    ]
    if rows:
        lines += ["## Evidence from the bench", "",
                  "Failures in this run: " + ", ".join(f"{a} x{n}" for a, n in sorted(per_agent.items())), ""]
        for r in rows[:4]:
            ids = ", ".join(r["run_ids"][:2]) or "n/a"
            lines += [f"- `{r['test_id']}` on **{r['agent']}** (run_id {ids})", "  ```",
                      "  " + _sample(r).replace("\n", "\n  "), "  ```"]
            swallowed = r["evidence"].get("swallowed")
            if swallowed:
                s = swallowed[0]
                lines.append(f"  swallowed exception: `{s['error_type']}: {s['message']}` at `{s['where'][-1]}`")
        lines.append("")
    lines += [
        "## Impact",
        why_now or "See severity above.",
        "",
        "## Where",
        f"`{f['where']}`",
        "",
        "## Suggested fix",
        f["fix"],
        "",
    ]
    return "\n".join(lines)
