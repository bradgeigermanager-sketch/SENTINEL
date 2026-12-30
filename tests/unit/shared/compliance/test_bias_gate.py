# Copyright 2026 Sentinel Foundation. All Rights Reserved.
#
# Licensed under the SENTINEL License Agreement. See LICENSE file in the project
# root for full terms.


from __future__ import annotations

import pytest
from pydantic import ValidationError

from shared.compliance.bias_gate import (
    BiasAuditReport,
    GroupRates,
    evaluate_bias_gate,
    evaluate_bias_gate_from_dict,
)

pytestmark = pytest.mark.unit


def _group(name: str, tp: int, fp: int, tn: int, fn: int) -> GroupRates:
    return GroupRates(
        group=name,
        total_cases=tp + fp + tn + fn,
        true_positives=tp,
        false_positives=fp,
        true_negatives=tn,
        false_negatives=fn,
    )


def test_passes_when_parity_within_10pct() -> None:
    audit = BiasAuditReport(
        groups=(
            _group("A", tp=50, fp=5, tn=95, fn=10),
            _group("B", tp=60, fp=7, tn=93, fn=12),
        )
    )
    report = evaluate_bias_gate(audit)
    assert report.passed is True
    assert report.status == "passed"
    assert report.reasons == ()


def test_fails_on_fpr_spread_above_10pct() -> None:
    audit = BiasAuditReport(
        groups=(
            _group("A", tp=50, fp=5, tn=95, fn=10),
            _group("B", tp=50, fp=25, tn=75, fn=10),
        )
    )
    report = evaluate_bias_gate(audit)
    assert report.passed is False
    assert report.status == "failed"
    assert any("FPR spread" in reason for reason in report.reasons)


def test_fails_on_fnr_spread_above_10pct() -> None:
    audit = BiasAuditReport(
        groups=(
            _group("A", tp=50, fp=5, tn=95, fn=5),
            _group("B", tp=30, fp=5, tn=95, fn=40),
        )
    )
    report = evaluate_bias_gate(audit)
    assert report.passed is False
    assert report.status == "failed"
    assert any("FNR spread" in reason for reason in report.reasons)


def test_single_group_is_inconclusive() -> None:
    audit = BiasAuditReport(groups=(_group("only", tp=50, fp=5, tn=95, fn=10),))
    report = evaluate_bias_gate(audit)
    assert report.passed is False
    assert report.status == "inconclusive"
    assert any(">=2" in reason for reason in report.reasons)


def test_empty_audit_is_inconclusive_not_zero_spread_pass() -> None:
    report = evaluate_bias_gate(BiasAuditReport(groups=()))
    assert report.passed is False
    assert report.status == "inconclusive"
    assert report.fpr_spread is None
    assert report.fnr_spread is None


def test_zero_negative_denominator_makes_fpr_undefined_and_gate_inconclusive() -> None:
    # Group A has positive examples but no negative examples: FPR is undefined.
    audit = BiasAuditReport(
        groups=(
            _group("A", tp=40, fp=0, tn=0, fn=0),
            _group("B", tp=40, fp=5, tn=45, fn=10),
        )
    )
    report = evaluate_bias_gate(audit)
    assert audit.groups[0].fpr is None
    assert report.passed is False
    assert report.status == "inconclusive"
    assert report.fpr_spread is None
    assert "A" in report.unevaluable_groups
    assert any("undefined FPR" in reason for reason in report.reasons)


def test_zero_positive_denominator_makes_fnr_undefined_and_gate_inconclusive() -> None:
    # Group A has negative examples but no positive examples: FNR is undefined.
    audit = BiasAuditReport(
        groups=(
            _group("A", tp=0, fp=40, tn=0, fn=0),
            _group("B", tp=45, fp=5, tn=40, fn=10),
        )
    )
    report = evaluate_bias_gate(audit)
    assert audit.groups[0].fnr is None
    assert report.passed is False
    assert report.status == "inconclusive"
    assert report.fnr_spread is None
    assert "A" in report.unevaluable_groups
    assert any("undefined FNR" in reason for reason in report.reasons)


def test_both_zero_denominators_are_undefined_not_zero() -> None:
    group = _group("empty", tp=0, fp=0, tn=0, fn=0)
    assert group.fpr is None
    assert group.fnr is None


def test_fails_when_group_size_is_insufficient_and_reports_inconclusive() -> None:
    audit = BiasAuditReport(
        groups=(
            _group("A", tp=5, fp=0, tn=20, fn=0),
            _group("B", tp=60, fp=5, tn=90, fn=10),
        )
    )
    report = evaluate_bias_gate(audit)
    assert report.passed is False
    assert report.status == "inconclusive"
    assert any("<30 is insufficient" in reason for reason in report.reasons)


def test_confusion_matrix_counts_must_match_total_cases() -> None:
    with pytest.raises(ValidationError, match="does not equal confusion-matrix count sum"):
        GroupRates(
            group="A",
            total_cases=100,
            true_positives=50,
            false_positives=5,
            true_negatives=35,
            false_negatives=10,
        )


def test_negative_or_non_integer_counts_are_rejected() -> None:
    with pytest.raises(ValidationError):
        GroupRates(
            group="A",
            total_cases=-1,
            true_positives=0,
            false_positives=0,
            true_negatives=0,
            false_negatives=0,
        )
    with pytest.raises(ValidationError):
        GroupRates(
            group="A",
            total_cases=1.5,
            true_positives=1,
            false_positives=0,
            true_negatives=0,
            false_negatives=0,
        )


def test_wrapper_does_not_coerce_missing_metrics_to_zero() -> None:
    with pytest.raises(ValueError, match="missing required metrics"):
        evaluate_bias_gate_from_dict(
            {
                "A": {
                    "total_cases": 100,
                    "true_positives": 50,
                    "false_positives": 5,
                    "true_negatives": 35,
                }
            }
        )


def test_wrapper_rejects_inconsistent_counts() -> None:
    with pytest.raises(ValidationError, match="does not equal confusion-matrix count sum"):
        evaluate_bias_gate_from_dict(
            {
                "A": {
                    "total_cases": 100,
                    "true_positives": 50,
                    "false_positives": 5,
                    "true_negatives": 35,
                    "false_negatives": 10,
                }
            }
        )


def test_evaluate_from_dict_wrapper() -> None:
    report = evaluate_bias_gate_from_dict(
        {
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
    )
    assert report.passed is True
    assert report.status == "passed"


def test_parity_delta_override() -> None:
    audit = BiasAuditReport(
        groups=(
            _group("A", tp=50, fp=5, tn=95, fn=10),
            _group("B", tp=50, fp=15, tn=85, fn=10),
        )
    )
    strict = evaluate_bias_gate(audit, parity_delta=0.05)
    assert strict.passed is False
    assert strict.status == "failed"
    lenient = evaluate_bias_gate(audit, parity_delta=0.15)
    assert lenient.passed is True
    assert lenient.status == "passed"


@pytest.mark.parametrize("parity_delta", [-0.01, 1.01, float("nan"), float("inf")])
def test_invalid_parity_delta_is_rejected(parity_delta: float) -> None:
    audit = BiasAuditReport(
        groups=(
            _group("A", tp=50, fp=5, tn=95, fn=10),
            _group("B", tp=60, fp=7, tn=93, fn=12),
        )
    )
    with pytest.raises(ValueError, match="parity_delta"):
        evaluate_bias_gate(audit, parity_delta=parity_delta)
