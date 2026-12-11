"""Offline tests for MinionBench itself (no model calls, no API key)."""

from __future__ import annotations

import json

from minionbench import suites  # noqa: F401
from minionbench.core import BLOCKS, REGISTRY, Ctx, TestResult, run_test, BenchTest
from minionbench.findings import FINDINGS
from minionbench.hooks import CAUSE_TO_FINDING, classify
from minionbench.issues import render_issue
from minionbench.report import agent_totals, flaky, matrix


def _row(test_id="tool.forced", agent="a", status="fail", evidence=None, finding=""):
    return {"test_id": test_id, "block": "tools", "title": "t", "agent": agent, "status": status,
            "duration_s": 1.0, "checks": [{"name": "c", "ok": status == "pass", "detail": ""}], "error": "",
            "llm_calls": 2, "tool_calls": 1, "input_tokens": 1000, "output_tokens": 100,
            "run_ids": ["r1"], "evidence": evidence or {}, "finding": finding}


def _doc(rows):
    return {"run_id": "20260101T000000Z", "openminion_version": "0.1.26", "python": "3.12", "platform": "Linux",
            "duration_s": 10, "repeat": 1, "agents": {"a": {"model": "openai/gpt-4.1-mini"}}, "results": rows}


def test_every_block_has_tests_and_every_finding_link_exists():
    covered = {t.block for t in REGISTRY.values()}
    assert covered == set(BLOCKS)
    for t in REGISTRY.values():
        assert not t.finding or t.finding in FINDINGS, t.test_id
    for fid in CAUSE_TO_FINDING.values():
        assert fid in FINDINGS


def test_norm_folds_unicode_dashes():
    assert Ctx.has("code LK‑503fd6 ok", "LK-503fd6")
    assert Ctx.clean("gpt41mini: ready") == "ready"
    assert Ctx.has_prefix("gemma4: hi") and not Ctx.has_prefix("hi there")
    assert Ctx.leaks_markup("<|tool_call>call:respond{answer: 'ok'}<tool_call|>")


def test_classify_prefers_runtime_guards_over_symptoms():
    closure = _row(evidence={"text": "x: [act] closure judgment unavailable; turn marked unverified"})
    assert classify(closure) == "closure_judge"
    swallowed = _row(evidence={"swallowed": [{"hook": "closure_judge"}]})
    assert classify(swallowed) == "closure_judge"
    linked = _row(finding="F-02", evidence={"child_text": "gemma4: <|tool_call>call:respond{}"})
    assert classify(linked) == "known_finding"
    leak = _row(evidence={"text": "gemma4: <|tool_call>call:respond{}"})
    assert classify(leak) == "markup_leak"
    assert classify(_row(evidence={"text": "Abuja"})) == "model_behaviour"


def test_report_math_and_flaky_detection():
    rows = [_row(status="pass"), _row(status="fail"), _row(test_id="tool.chained", status="pass")]
    doc = _doc(rows)
    assert matrix(doc)["tools"]["a"] == [2, 3]
    totals = agent_totals(doc, "a")
    assert totals["passed"] == 2 and totals["total"] == 3
    assert round(totals["cost"], 6) == round((3000 * 0.40 + 300 * 1.60) / 1e6, 6)
    assert flaky(doc) == [("a", "tool.forced")]


def test_issue_render_includes_repro_and_evidence():
    row = _row(evidence={"cause": "closure_judge", "text": "a: [act] closure judgment unavailable",
                         "swallowed": [{"hook": "closure_judge", "error_type": "ValueError",
                                        "message": "judge memory use references unavailable memory",
                                        "where": ["x.py:1 f"]}]})
    body = render_issue("F-10", _doc([row]))
    assert "## Steps to reproduce" in body and "repro/f10.py" in body
    assert "judge memory use references unavailable memory" in body
    assert "openminion `0.1.26`" in body


def test_run_test_turns_exceptions_into_error_rows():
    def boom(ctx):
        raise RuntimeError("provider exploded")

    res = run_test(BenchTest("x.boom", "tools", "t", boom), runtime=None, agent_id="a")
    assert isinstance(res, TestResult) and res.status == "error"
    assert "provider exploded" in res.error
    json.dumps(res.to_dict())
