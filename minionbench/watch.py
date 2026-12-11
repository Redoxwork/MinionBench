"""Release watch: when PyPI ships a new openminion, upgrade, re-run, diff."""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from pathlib import Path


def latest_on_pypi() -> str:
    with urllib.request.urlopen("https://pypi.org/pypi/openminion/json", timeout=20) as resp:
        return json.load(resp)["info"]["version"]


def installed() -> str:
    out = subprocess.run([sys.executable, "-c", "import openminion;print(openminion.__version__)"],
                         capture_output=True, text=True)
    return out.stdout.strip()


def last_tested() -> str:
    latest = Path("runs/latest.json")
    return json.loads(latest.read_text()).get("openminion_version", "") if latest.exists() else ""


def diff(prev: dict, cur: dict) -> dict:
    before = {(r["agent"], r["test_id"]): r["status"] == "pass" for r in prev["results"]}
    now = {(r["agent"], r["test_id"]): r["status"] == "pass" for r in cur["results"]}
    return {
        "regressions": sorted(f"{t} @ {a}" for (a, t), ok in now.items() if before.get((a, t)) is True and not ok),
        "fixed": sorted(f"{t} @ {a}" for (a, t), ok in now.items() if before.get((a, t)) is False and ok),
    }


def watch(force: bool = False, agents: list[str] | None = None) -> int:
    pypi, inst, tested = latest_on_pypi(), installed(), last_tested()
    print(f"pypi {pypi} · installed {inst} · last benched {tested or 'never'}")
    if pypi == tested and not force:
        print("nothing new; bench is current")
        return 0
    if pypi != inst:
        print(f"upgrading openminion {inst} -> {pypi}")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", f"openminion=={pypi}"], check=True)
    prev = json.loads(Path("runs/latest.json").read_text()) if Path("runs/latest.json").exists() else None
    cmd = [sys.executable, "-m", "minionbench", "run", "--label", f"watch-{pypi}"]
    if agents:
        cmd += ["--agents", ",".join(agents)]
    subprocess.run(cmd, check=True)
    cur = json.loads(Path("runs/latest.json").read_text())
    if prev:
        d = diff(prev, cur)
        print(f"\nvs {prev['openminion_version']}: {len(d['regressions'])} regressions, {len(d['fixed'])} fixed")
        for line in d["regressions"]:
            print(f"  REGRESSED {line}")
        for line in d["fixed"]:
            print(f"  FIXED     {line}")
        Path("runs/watch-diff.json").write_text(json.dumps({"from": prev["run_id"], "to": cur["run_id"], **d}, indent=1))
    subprocess.run([sys.executable, "-m", "minionbench", "report"], check=True)
    subprocess.run([sys.executable, "-m", "minionbench", "dashboard"], check=True)
    return 0
