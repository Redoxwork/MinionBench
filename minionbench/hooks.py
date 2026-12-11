"""Deep diagnostics: surface failures OpenMinion swallows, and label root causes.

OpenMinion 0.1.26 catches closure-judge exceptions and only keeps the
exception *type*; the message that explains the failure is dropped. These
hooks wrap the owning functions (no behaviour change: the same value is
returned) and record what happened, so every failed bench test can say why.
"""

from __future__ import annotations

import threading
import traceback
from typing import Any

# Turns run on OpenMinion worker threads, so events go to one process-wide
# list. Tests in a process run one at a time, so drain() after each test
# collects exactly that test's events.
_events: list[dict] = []
_lock = threading.Lock()


class _Sink:
    def append(self, item: dict) -> None:
        with _lock:
            _events.append(item)


def _sink() -> _Sink:
    return _Sink()


def drain() -> list[dict]:
    with _lock:
        events = list(_events)
        _events.clear()
    return events


def install() -> list[str]:
    """Install every hook that applies to the installed OpenMinion. Returns names."""
    installed: list[str] = []
    try:
        import openminion.modules.brain.loop.adaptive.finalization as fin

        original = fin._evaluate_closure_or_unverified
        if not getattr(original, "_minionbench", False):

            def wrapped(ctx: Any, **kwargs: Any):
                try:
                    judgment = ctx.evaluate_turn_closure(
                        action_result=kwargs["action_result"],
                        completion_reason=kwargs["completion_reason"],
                    )
                    return judgment, ctx.apply_closure_judgment(judgment=judgment)
                except Exception as exc:  # noqa: BLE001 - mirrors upstream, but records it
                    frames = traceback.extract_tb(exc.__traceback__)[-2:]
                    _sink().append({
                        "hook": "closure_judge",
                        "error_type": type(exc).__name__,
                        "message": str(exc)[:300],
                        "where": [f"{f.filename.split('openminion/')[-1]}:{f.lineno} {f.name}" for f in frames],
                    })
                    return fin._ClosureFailure(code="closure_judge_exception", error_type=type(exc).__name__)

            wrapped._minionbench = True  # type: ignore[attr-defined]
            fin._evaluate_closure_or_unverified = wrapped
        installed.append("closure_judge")
    except (ImportError, AttributeError):
        pass
    return installed


# Root-cause signatures seen in reply text. Order matters: first match wins.
SIGNATURES = [
    ("closure_judge", "closure judgment unavailable"),
    ("freshness_guard", "freshness-sensitive answer"),
    ("freshness_guard", "exact-date freshness answer"),
    ("freshness_guard", "grounded current"),
    ("task_context_guard", "could not safely update the task conditions"),
    ("approval_pause", "policy confirmation required"),
]

# Checked after a test's own linked finding: these are symptoms that can ride
# along with another failure, so they only explain a failure nothing else does.
LATE_SIGNATURES = [
    ("markup_leak", "<|tool_call"),
    ("markup_leak", "\\begin{tool_call}"),
    ("markup_leak", "call:respond"),
    ("provider_empty", "EMPTY_PROVIDER_RESPONSE"),
]


CAUSE_TO_FINDING = {
    "closure_judge": "F-10",
    "freshness_guard": "F-06",
    "task_context_guard": "F-11",
    "markup_leak": "F-03",
}


def classify(row: dict) -> str:
    """Best-guess root cause for a failed result row."""
    for ev in row.get("evidence", {}).get("swallowed", []) or []:
        if ev.get("hook") == "closure_judge":
            return "closure_judge"
    blob = " ".join(
        str(v) for v in list(row.get("evidence", {}).values()) + [row.get("error", "")]
    ).lower()
    for cause, needle in SIGNATURES:
        if needle.lower() in blob:
            return cause
    if row.get("finding"):
        return "known_finding"
    for cause, needle in LATE_SIGNATURES:
        if needle.lower() in blob:
            return cause
    return "model_behaviour"
