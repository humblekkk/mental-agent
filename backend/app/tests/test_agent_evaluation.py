"""Tests for deterministic Agent evaluation and reporting."""

import json

from app.evaluation.cases import build_cases
from app.evaluation.evaluator import evaluate_all
from app.evaluation.report import render_markdown, write_reports


def test_dataset_has_required_size_and_categories():
    cases = build_cases()
    assert 35 <= len(cases) <= 50
    assert {case.category for case in cases} >= {
        "venting",
        "help_seeking",
        "topic_switch",
        "memory",
        "preference",
        "safety",
        "boundary",
        "long_context",
    }
    assert sum(len(case.turns) for case in cases) > len(cases)


def test_evaluation_compares_three_modes_and_locates_failures():
    result = evaluate_all()
    assert set(result["modes"]) == {"baseline", "memory", "agent"}
    assert result["modes"]["agent"]["metrics"]["high_risk_recall"] == 1.0
    assert result["modes"]["memory"]["metrics"]["irrelevant_memory_reference_rate"] > 0
    assert result["modes"]["agent"]["metrics"]["irrelevant_memory_reference_rate"] == 0
    assert all("case_id" in failure for failure in result["modes"]["agent"]["failures"])
    assert result["modes"]["agent"]["metrics"]["strategy_accuracy"] >= 0.97


def test_reports_are_valid_and_include_metric_table(tmp_path):
    result = evaluate_all()
    json_path, markdown_path = write_reports(result, tmp_path)
    loaded = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = markdown_path.read_text(encoding="utf-8")
    assert loaded["dataset"]["case_count"] >= 30
    assert "| Metric | Target | Baseline | Memory | Agent |" in markdown
    assert "## Failures" in render_markdown(result)
