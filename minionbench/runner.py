"""Run the bench against one or more configured OpenMinion agent profiles."""

from __future__ import annotations

import json
import logging
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from . import suites  # noqa: F401 - registers tests
from .config import agent_profiles, default_agent, expected_model
from .core import BLOCKS, REGISTRY, run_test

RUNS = Path("runs")
ICON = {"pass": "PASS", "fail": "FAIL", "error": "ERR ", "skip": "SKIP"}


def _quiet_logs(log_file: Path) -> None:
    """Send OpenMinion's INFO chatter to a file so the console stays readable."""
    log_file.parent.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    for h in list(root.handlers):
        if isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler):
            root.removeHandler(h)
    fh = logging.FileHandler(log_file)
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(fh)


def select_tests(only: list[str] | None, skip: list[str] | None):
    tests = list(REGISTRY.values())
    if only:
        tests = [t for t in tests if t.block in only or t.test_id in only or t.test_id.split(".")[0] in only]
    if skip:
        tests = [t for t in tests if t.block not in skip and t.test_id not in skip]
    tests.sort(key=lambda t: (BLOCKS.index(t.block), t.test_id))
    return tests


def run_agent(agent_id: str, only=None, skip=None, repeat: int = 1, out: Path | None = None) -> list[dict]:
    """Run the selected tests for one agent profile in this process."""
    from openminion import APIRuntime

    stamp = datetime.now().strftime("%H%M%S")
    _quiet_logs(RUNS / "raw" / f"{agent_id}-{stamp}.log")
    from . import hooks

    hooks.install()
    runtime = APIRuntime.from_config_path(None)
    for h in list(logging.getLogger().handlers):  # runtime may re-add console handlers
        if isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler):
            logging.getLogger().removeHandler(h)
    results: list[dict] = []
    tests = select_tests(only, skip)
    try:
        for attempt in range(1, repeat + 1):
            for test in tests:
                res = run_test(test, runtime, agent_id)
                row = res.to_dict()
                row["attempt"] = attempt
                results.append(row)
                failed = [c.name for c in res.checks if not c.ok]
                note = res.error or (", ".join(failed) if failed else "")
                print(f"[{agent_id:>10}] {ICON[res.status]} {test.test_id:<28} {res.duration_s:>6.1f}s  {note[:70]}",
                      flush=True)
                if out:
                    out.write_text(json.dumps(results, indent=1))
    finally:
        runtime.close()
    return results


def _openminion_version() -> str:
    import openminion

    return getattr(openminion, "__version__", "unknown")


def run_bench(agents: list[str], only=None, skip=None, repeat: int = 1, parallel: bool = True, label: str = "") -> Path:
    """Run every agent (one subprocess each, in parallel) and merge into one run file."""
    RUNS.mkdir(exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    started = time.monotonic()
    parts: dict[str, Path] = {a: RUNS / "raw" / f"{run_id}-{a}.json" for a in agents}
    (RUNS / "raw").mkdir(parents=True, exist_ok=True)

    if parallel and len(agents) > 1:
        procs = []
        for a in agents:
            cmd = [sys.executable, "-m", "minionbench", "_agent", a, "--part", str(parts[a]), "--repeat", str(repeat)]
            if only:
                cmd += ["--only", ",".join(only)]
            if skip:
                cmd += ["--skip", ",".join(skip)]
            procs.append(subprocess.Popen(cmd))
        for p in procs:
            p.wait()
    else:
        for a in agents:
            run_agent(a, only, skip, repeat, parts[a])

    results: list[dict] = []
    for a in agents:
        if parts[a].exists():
            results.extend(json.loads(parts[a].read_text()))

    doc = {
        "run_id": run_id,
        "label": label,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "duration_s": round(time.monotonic() - started, 1),
        "openminion_version": _openminion_version(),
        "python": platform.python_version(),
        "platform": f"{platform.system()} {platform.machine()}",
        "default_agent": default_agent(),
        "agents": {a: {"model": expected_model(a)} for a in agents},
        "repeat": repeat,
        "results": results,
    }
    path = RUNS / f"{run_id}.json"
    path.write_text(json.dumps(doc, indent=1))
    (RUNS / "latest.json").write_text(json.dumps(doc, indent=1))
    return path


def all_agents() -> list[str]:
    env = os.environ.get("MINIONBENCH_AGENTS", "")
    if env:
        return [a.strip() for a in env.split(",") if a.strip()]
    return [a for a in agent_profiles() if a != "openminion"]
