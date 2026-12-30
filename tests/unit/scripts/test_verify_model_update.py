from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from scripts.verify_model_update import main

pytestmark = pytest.mark.unit


def _write_audit(path: Path, groups: dict[str, dict[str, int]]) -> None:
    path.write_text(json.dumps({"groups": groups}), encoding="utf-8")


def _passing_groups() -> dict[str, dict[str, int]]:
    return {
        "A": {
            "total_cases": 160,
            "true_positives": 50,
            "false_positives": 5,
            "true_negatives": 95,
            "false_negatives": 10,
        },
        "B": {
            "total_cases": 172,
            "true_positives": 60,
            "false_positives": 7,
            "true_negatives": 93,
            "false_negatives": 12,
        },
    }


def test_cli_returns_zero_for_passed_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    audit = tmp_path / "audit.json"
    _write_audit(audit, _passing_groups())
    monkeypatch.setattr(sys, "argv", ["verify_model_update", "--audit", str(audit)])

    assert main() == 0
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "passed"
    assert output["passed"] is True


def test_cli_returns_inconclusive_and_serializes_undefined_spread(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    audit = tmp_path / "audit.json"
    _write_audit(
        audit,
        {
            "A": {
                "total_cases": 40,
                "true_positives": 40,
                "false_positives": 0,
                "true_negatives": 0,
                "false_negatives": 0,
            },
            "B": {
                "total_cases": 40,
                "true_positives": 40,
                "false_positives": 0,
                "true_negatives": 0,
                "false_negatives": 0,
            },
        },
    )
    monkeypatch.setattr(sys, "argv", ["verify_model_update", "--audit", str(audit)])

    assert main() == 3
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "inconclusive"
    assert output["passed"] is False
    assert output["review_required"] is True
    assert output["fpr_spread"] is None
    assert output["unevaluable_groups"] == ["A", "B"]


def test_cli_returns_two_for_missing_required_metric(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    audit = tmp_path / "audit.json"
    audit.write_text(
        json.dumps(
            {
                "A": {
                    "total_cases": 40,
                    "true_positives": 40,
                    "false_positives": 0,
                    "true_negatives": 0,
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(sys, "argv", ["verify_model_update", "--audit", str(audit)])

    assert main() == 2
    assert "missing required metrics" in capsys.readouterr().err
