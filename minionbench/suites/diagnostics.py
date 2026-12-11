"""Diagnostics: doctor, per-run stats, and run inspection from the CLI."""

from __future__ import annotations

import json
import subprocess

from openminion import Agent

from ..core import Ctx, bench


def _cli(*args: str, timeout: int = 120) -> tuple[int, str]:
    proc = subprocess.run(["openminion", *args], capture_output=True, text=True, timeout=timeout)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")[-2000:]


def _json_tail(out: str):
    start = out.find("{")
    if start < 0:
        return None
    try:
        return json.JSONDecoder().raw_decode(out[start:])[0]
    except json.JSONDecodeError:
        return None


@bench("diag.doctor", "diagnostics", "`openminion doctor --json` reports a healthy setup")
def doctor(ctx: Ctx) -> None:
    code, out = _cli("doctor", "--json")
    data = _json_tail(out)
    ctx.evidence("exit_code", code)
    ctx.evidence("summary", {k: data.get(k) for k in list(data)[:8]} if isinstance(data, dict) else out[-600:])
    ctx.check("doctor exits 0", code == 0, code)
    ctx.check("doctor returns JSON", isinstance(data, dict))


@bench("diag.run_stats", "diagnostics", "Every run carries usage stats and provider/model metadata")
def run_stats(ctx: Ctx) -> None:
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id) as agent:
        run = ctx.record(agent.run("Reply with the word: stats"))
    stats, meta = run.stats or {}, run.metadata or {}
    ctx.evidence("stats", stats)
    for key in ("llm_calls", "tool_calls", "input_tokens", "output_tokens", "duration_ms"):
        ctx.check(f"stats.{key}", key in stats, list(stats))
    ctx.check("metadata.provider", bool(meta.get("provider")))
    ctx.check("metadata.model", bool(meta.get("model")))


@bench("diag.status_runs", "diagnostics", "`openminion status runs` lists a run made from the SDK")
def status_runs(ctx: Ctx) -> None:
    session = f"mb-diag-{ctx.nonce}"
    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, session_id=session) as agent:
        run = ctx.record(agent.run("Reply with the word: traced"))
    code, out = _cli("status", "runs", "--session-id", session, "--json")
    ctx.evidence("exit_code", code)
    ctx.evidence("output", out[-800:])
    ctx.check("status runs exits 0", code == 0, code)
    ctx.check("run_id visible from CLI", bool(run.run_id) and run.run_id in out, run.run_id)
