"""Scorecards: console summary and REPORT.md."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from .core import BLOCKS
from .findings import FINDINGS
from .hooks import CAUSE_TO_FINDING

PRICE_PER_M = {  # USD per 1M tokens on OpenRouter (input, output), Dec 2026
    "openai/gpt-4.1-mini": (0.40, 1.60),
    "openai/gpt-oss-20b": (0.018, 0.09),
    "google/gemma-4-31b-it": (0.20, 0.40),
}


def _agents(doc):
    return list(doc.get("agents") or sorted({r["agent"] for r in doc["results"]}))


def cost(doc, agent: str) -> float:
    model = (doc.get("agents") or {}).get(agent, {}).get("model", "")
    pin, pout = PRICE_PER_M.get(model, (0, 0))
    rows = [r for r in doc["results"] if r["agent"] == agent]
    return sum(r["input_tokens"] * pin + r["output_tokens"] * pout for r in rows) / 1e6


def matrix(doc):
    """block -> agent -> (passed, total)"""
    m: dict = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in doc["results"]:
        if r["status"] == "skip":
            continue
        cell = m[r["block"]][r["agent"]]
        cell[1] += 1
        cell[0] += r["status"] == "pass"
    return m


def agent_totals(doc, agent):
    rows = [r for r in doc["results"] if r["agent"] == agent and r["status"] != "skip"]
    passed = sum(r["status"] == "pass" for r in rows)
    lat = sorted(r["duration_s"] for r in rows) or [0]
    return {
        "passed": passed,
        "total": len(rows),
        "rate": passed / len(rows) if rows else 0,
        "median_s": lat[len(lat) // 2],
        "llm_calls": sum(r["llm_calls"] for r in rows),
        "tokens_in": sum(r["input_tokens"] for r in rows),
        "tokens_out": sum(r["output_tokens"] for r in rows),
        "cost": cost(doc, agent),
    }


def flaky(doc):
    """Tests that both passed and failed for the same agent across repeats."""
    seen = defaultdict(set)
    for r in doc["results"]:
        seen[(r["agent"], r["test_id"])].add(r["status"] == "pass")
    return sorted(k for k, v in seen.items() if len(v) == 2)


def causes_by_agent(doc):
    out: dict = defaultdict(lambda: defaultdict(int))
    for r in doc["results"]:
        if r["status"] in ("fail", "error"):
            out[r["evidence"].get("cause", "unknown")][r["agent"]] += 1
    return out


def print_summary(doc) -> None:
    agents = _agents(doc)
    m = matrix(doc)
    print("\n" + "block".ljust(13) + "".join(a[:12].rjust(13) for a in agents))
    for b in BLOCKS:
        if b not in m:
            continue
        cells = []
        for a in agents:
            p, t = m[b].get(a, [0, 0])
            cells.append(f"{p}/{t}".rjust(13))
        print(b.ljust(13) + "".join(cells))
    print("-" * (13 + 13 * len(agents)))
    for a in agents:
        t = agent_totals(doc, a)
        print(f"{a:<12} {t['passed']}/{t['total']} pass ({t['rate']:.0%})  median {t['median_s']}s  "
              f"{t['llm_calls']} llm calls  {t['tokens_in'] + t['tokens_out']:,} tokens  ~${t['cost']:.3f}")


def write_report(doc, out: Path = Path("REPORT.md")) -> Path:
    agents = _agents(doc)
    m = matrix(doc)
    lines = [
        f"# MinionBench report: {doc['run_id']}",
        "",
        f"OpenMinion **{doc['openminion_version']}** · Python {doc['python']} · {doc['platform']} · "
        f"repeat x{doc.get('repeat', 1)} · {doc['duration_s']}s wall",
        "",
        "## Scorecard",
        "",
        "| Agent | Model | Pass | Median latency | LLM calls | Tokens | Est. cost |",
        "|---|---|---|---|---|---|---|",
    ]
    for a in agents:
        t = agent_totals(doc, a)
        model = doc["agents"].get(a, {}).get("model", "")
        lines.append(f"| {a} | `{model}` | {t['passed']}/{t['total']} ({t['rate']:.0%}) | {t['median_s']}s | "
                     f"{t['llm_calls']} | {t['tokens_in'] + t['tokens_out']:,} | ${t['cost']:.3f} |")
    lines += ["", "## Building blocks", "", "| Block | " + " | ".join(agents) + " |",
              "|---|" + "---|" * len(agents)]
    for b in BLOCKS:
        if b not in m:
            continue
        cells = []
        for a in agents:
            p, t = m[b].get(a, [0, 0])
            cells.append(f"{p}/{t}")
        lines.append(f"| {b} | " + " | ".join(cells) + " |")

    lines += ["", "## Failures", ""]
    fails = [r for r in doc["results"] if r["status"] in ("fail", "error")]
    if not fails:
        lines.append("None.")
    for r in fails:
        why = r["error"] or "; ".join(f"{c['name']} ({c['detail'][:90]})" for c in r["checks"] if not c["ok"])
        fid = CAUSE_TO_FINDING.get(r["evidence"].get("cause", "")) or r.get("finding", "")
        cause = r["evidence"].get("cause", "")
        tag = f" · cause `{cause}`" + (f" → **{fid}**" if fid else "")
        lines.append(f"- `{r['test_id']}` on **{r['agent']}**: {why}{tag}")

    fl = flaky(doc)
    if fl:
        lines += ["", "## Flaky (passed and failed across repeats)", ""]
        lines += [f"- `{t}` on {a}" for a, t in fl]

    causes = causes_by_agent(doc)
    if causes:
        lines += ["", "## Root causes of failures", "", "| Cause | " + " | ".join(agents) + " |",
                  "|---|" + "---|" * len(agents)]
        for cause, per in sorted(causes.items(), key=lambda kv: -sum(kv[1].values())):
            lines.append(f"| `{cause}` | " + " | ".join(str(per.get(a, 0)) for a in agents) + " |")

    hit = sorted({CAUSE_TO_FINDING.get(r["evidence"].get("cause", "")) or r.get("finding", "") for r in fails} - {""})
    if hit:
        lines += ["", "## Linked findings", ""]
        for fid in hit:
            f = FINDINGS.get(fid)
            if f:
                lines.append(f"- **{fid}: {f['title']}** ({f['severity']})")
    out.write_text("\n".join(lines) + "\n")
    return out
