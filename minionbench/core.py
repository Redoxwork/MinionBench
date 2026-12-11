"""Core types for MinionBench: test registry, results, and the per-run context."""

from __future__ import annotations

import re
import secrets
import time
import traceback
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

BLOCKS = [
    "execution",
    "models",
    "tools",
    "permissions",
    "sessions",
    "memory",
    "skills",
    "tasks",
    "delegation",
    "diagnostics",
]

# "<agent>: " envelope that OpenMinion 0.1.x prepends to AgentRunResult.text
_PREFIX = re.compile(r"^[A-Za-z0-9_.-]{1,40}: ")
# raw tool-call markup that should never reach the user
_LEAK = re.compile(r"<\|?tool_call|<tool_call\|?>|call:[a-z_]+\(|<\|channel\|>|<\|message\|>")


@dataclass
class Check:
    name: str
    ok: bool
    detail: str = ""


@dataclass
class TestResult:
    __test__ = False  # not a pytest class
    test_id: str
    block: str
    title: str
    agent: str
    status: str  # pass | fail | error | skip
    duration_s: float
    checks: list[Check] = field(default_factory=list)
    error: str = ""
    model: str = ""
    provider: str = ""
    llm_calls: int = 0
    tool_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    run_ids: list[str] = field(default_factory=list)
    evidence: dict[str, Any] = field(default_factory=dict)
    finding: str = ""  # finding id this test is linked to, if any

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class BenchTest:
    test_id: str
    block: str
    title: str
    fn: Callable[["Ctx"], None]
    expensive: bool = False
    finding: str = ""


REGISTRY: dict[str, BenchTest] = {}


def bench(test_id: str, block: str, title: str, *, expensive: bool = False, finding: str = ""):
    """Register a function as a MinionBench test."""

    if block not in BLOCKS:
        raise ValueError(f"unknown block {block}")

    def deco(fn: Callable[["Ctx"], None]):
        REGISTRY[test_id] = BenchTest(test_id, block, title, fn, expensive, finding)
        return fn

    return deco


class Ctx:
    """Everything a test needs: the shared runtime, the agent profile, helpers.

    Tests call ``ctx.check(...)`` for each assertion. A test passes when every
    check passes. ``ctx.record(result)`` folds an AgentRunResult's stats into
    the test result so the report can show cost and latency per block.
    """

    def __init__(self, runtime: Any, agent_id: str, result: TestResult):
        self.runtime = runtime
        self.agent_id = agent_id
        self.result = result
        self.nonce = secrets.token_hex(3)

    # -- helpers -------------------------------------------------------
    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        self.result.checks.append(Check(name, bool(ok), str(detail)[:500]))
        return bool(ok)

    def evidence(self, key: str, value: Any) -> None:
        if isinstance(value, str):
            value = value[:1200]
        self.result.evidence[key] = value

    def record(self, run: Any) -> Any:
        stats = getattr(run, "stats", {}) or {}
        meta = getattr(run, "metadata", {}) or {}
        self.result.llm_calls += int(stats.get("llm_calls") or 0)
        self.result.tool_calls += int(stats.get("tool_calls") or 0)
        self.result.input_tokens += int(stats.get("input_tokens") or 0)
        self.result.output_tokens += int(stats.get("output_tokens") or 0)
        if getattr(run, "run_id", None):
            self.result.run_ids.append(run.run_id)
        if meta.get("model"):
            self.result.model = str(meta.get("model"))
        if meta.get("provider"):
            self.result.provider = str(meta.get("provider"))
        return run

    @staticmethod
    def norm(text: str) -> str:
        """Fold the unicode dashes/spaces some models emit (gpt-oss loves U+2011)."""
        table = {0x2010: "-", 0x2011: "-", 0x2012: "-", 0x2013: "-", 0x2014: "-", 0x2212: "-",
                 0x00A0: " ", 0x202F: " ", 0x2009: " ", 0x200B: ""}
        return (text or "").translate(table)

    @classmethod
    def has(cls, text: str, needle: str) -> bool:
        return cls.norm(needle).lower() in cls.norm(text).lower()

    @staticmethod
    def clean(text: str) -> str:
        """Strip the '<agent>: ' envelope so checks look at the model's words."""
        return _PREFIX.sub("", text or "", count=1).strip()

    @staticmethod
    def has_prefix(text: str) -> bool:
        return bool(_PREFIX.match(text or ""))

    @staticmethod
    def leaks_markup(text: str) -> bool:
        return bool(_LEAK.search(text or ""))

    @staticmethod
    def is_confirmation_prompt(run: Any) -> bool:
        return (getattr(run, "metadata", {}) or {}).get("respond_kind") == "policy_confirmation_prompt"


def run_test(test: BenchTest, runtime: Any, agent_id: str) -> TestResult:
    res = TestResult(
        test_id=test.test_id,
        block=test.block,
        title=test.title,
        agent=agent_id,
        status="pass",
        duration_s=0.0,
        finding=test.finding,
    )
    ctx = Ctx(runtime, agent_id, res)
    started = time.monotonic()
    try:
        test.fn(ctx)
        if not res.checks:
            res.status = "error"
            res.error = "test made no checks"
        elif not all(c.ok for c in res.checks):
            res.status = "fail"
    except SkipTest as exc:
        res.status = "skip"
        res.error = str(exc)
    except Exception as exc:  # noqa: BLE001 - every failure is data here
        res.status = "error"
        tb = traceback.format_exc(limit=4)
        res.error = f"{type(exc).__name__}: {exc}"[:600]
        res.evidence["traceback"] = tb[-1500:]
        code = getattr(exc, "code", None)
        if code:
            res.evidence["error_code"] = str(code)
    res.duration_s = round(time.monotonic() - started, 2)
    from . import hooks

    swallowed = hooks.drain()
    if swallowed:
        res.evidence["swallowed"] = swallowed
    if res.status in ("fail", "error"):
        res.evidence["cause"] = hooks.classify(res.to_dict())
    return res


class SkipTest(Exception):
    pass
