"""MinionBench command line.

    python -m minionbench list
    python -m minionbench run [--agents a,b] [--only tools,sessions] [--repeat 2]
    python -m minionbench report [runs/latest.json]
    python -m minionbench analyze [runs/latest.json]   # OpenMinion analyst agent
    python -m minionbench dashboard
    python -m minionbench watch                        # release watch
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _load_env() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass


def _csv(value: str | None) -> list[str] | None:
    return [v.strip() for v in value.split(",") if v.strip()] if value else None


def main(argv: list[str] | None = None) -> int:
    _load_env()
    p = argparse.ArgumentParser(prog="minionbench", description="Test lab for OpenMinion building blocks")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List every test and the block it covers")

    r = sub.add_parser("run", help="Run the bench")
    r.add_argument("--agents", help="Comma list of agent profiles (default: all non-default profiles)")
    r.add_argument("--only", help="Blocks or test ids to run")
    r.add_argument("--skip", help="Blocks or test ids to skip")
    r.add_argument("--repeat", type=int, default=1, help="Run each test N times to measure flakiness")
    r.add_argument("--serial", action="store_true", help="Run agents one after another")
    r.add_argument("--label", default="")

    a = sub.add_parser("_agent", help=argparse.SUPPRESS)
    a.add_argument("agent")
    a.add_argument("--part", required=True)
    a.add_argument("--only")
    a.add_argument("--skip")
    a.add_argument("--repeat", type=int, default=1)

    rp = sub.add_parser("report", help="Write REPORT.md from a run file")
    rp.add_argument("run", nargs="?", default="runs/latest.json")

    an = sub.add_parser("analyze", help="Let the OpenMinion analyst agent triage failures into issue drafts")
    an.add_argument("run", nargs="?", default="runs/latest.json")
    an.add_argument("--agent", default=None, help="Agent profile the analyst runs on")
    an.add_argument("--yes", action="store_true", help="Approve every draft write without asking")

    sub.add_parser("dashboard", help="Build dashboard/index.html from every run in runs/")

    w = sub.add_parser("watch", help="Re-run the bench when a new OpenMinion release ships")
    w.add_argument("--force", action="store_true")
    w.add_argument("--agents")

    args = p.parse_args(argv)

    if args.cmd == "list":
        from . import suites  # noqa: F401
        from .core import BLOCKS, REGISTRY

        for block in BLOCKS:
            tests = [t for t in REGISTRY.values() if t.block == block]
            print(f"\n{block}  ({len(tests)})")
            for t in sorted(tests, key=lambda t: t.test_id):
                print(f"  {t.test_id:<28} {t.title}")
        print(f"\n{len(REGISTRY)} tests across {len(BLOCKS)} building blocks")
        return 0

    if args.cmd == "_agent":
        from .runner import run_agent

        run_agent(args.agent, _csv(args.only), _csv(args.skip), args.repeat, Path(args.part))
        return 0

    if args.cmd == "run":
        from .runner import all_agents, run_bench
        from .report import print_summary

        agents = _csv(args.agents) or all_agents()
        print(f"MinionBench: {len(agents)} agent(s): {', '.join(agents)}")
        path = run_bench(agents, _csv(args.only), _csv(args.skip), args.repeat, not args.serial, args.label)
        print_summary(json.loads(path.read_text()))
        print(f"\nsaved {path}")
        return 0

    if args.cmd == "report":
        from .report import write_report

        out = write_report(json.loads(Path(args.run).read_text()))
        print(f"wrote {out}")
        return 0

    if args.cmd == "analyze":
        from .analyst import analyze

        return analyze(Path(args.run), agent_id=args.agent, auto_yes=args.yes)

    if args.cmd == "dashboard":
        from .dashboard import build

        print(f"wrote {build()}")
        return 0

    if args.cmd == "watch":
        from .watch import watch

        return watch(force=args.force, agents=_csv(args.agents))

    return 1


if __name__ == "__main__":
    sys.exit(main())
