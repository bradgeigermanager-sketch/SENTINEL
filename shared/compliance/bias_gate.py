# Copyright 2026 Sentinel Foundation. All Rights Reserved.
#
# Licensed under the SENTINEL License Agreement. See LICENSE file in the project
# root for full terms.


"""Model-update bias gate with explicit unevaluable outcomes.

A metric whose denominator is zero or unavailable is undefined, not zero.
The gate therefore distinguishes passed, failed, and inconclusive outcomes.
An inconclusive audit must never be treated as a successful parity check.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Final, Literal

from pydantic import Field, model_validator

from shared.schemas.base import FrozenModel

_DEFAULT_PARITY_DELTA: Final[float] = 0.10
"""Maximum allowed absolute FPR or FNR spread across evaluated groups."""


class GroupRates(FrozenModel):
    group: str = Field(min_length=1, max_length=120)
    total_cases: int = Field(ge=0, strict=True)
    true_positives: int = Field(ge=0, strict=True)
    false_positives: int = Field(ge=0, strict=True)
    true_negatives: int = Field(ge=0, strict=True)
    false_negatives: int = Field(ge=0, strict=True)

    @model_validator(mode="after")
    def counts_match_total(self) -> GroupRates:
        counts = (
            self.true_positives
            + self.false_positives
            + self.true_negatives
            + self.false_negatives
        )
        if counts != self.total_cases:
            raise ValueError(
                f"group '{self.group}' total_cases ({self.total_cases}) "
                f"does not equal confusion-matrix count sum ({counts})"
            )
        return self

    @property
    def fpr(self) -> float | None:
        """Return None when no negative examples exist for this group."""
        denom = self.false_positives + self.true_negatives
        return self.false_positives / denom if denom else None

    @property
    def fnr(self) -> float | None:
        """Return None when no positive examples exist for this group."""
        denom = self.false_negatives + self.true_positives
        return self.false_negatives / denom if denom else None


class BiasAuditReport(FrozenModel):
    groups: tuple[GroupRates, ...]


class BiasGateReport(FrozenModel):
    status: Literal["passed", "failed", "inconclusive"]
    passed: bool
    parity_delta: float
    fpr_spread: float | None
    fnr_spread: float | None
    unevaluable_groups: tuple[str, ...] = ()
    reasons: tuple[str, ...]


def _spread(values: list[float | None]) -> float | None:
    if not values or any(value is None for value in values):
        return None
    defined = [value for value in values if value is not None]
    return max(defined) - min(defined)


def evaluate_bias_gate(
    audit: BiasAuditReport, *, parity_delta: float = _DEFAULT_PARITY_DELTA
) -> BiasGateReport:
    if not math.isfinite(parity_delta) or not 0.0 <= parity_delta <= 1.0:
        raise ValueError("parity_delta must be a finite value between 0.0 and 1.0")

    reasons: list[str] = []
    if len(audit.groups) < 2:
        reason = (
            "bias audit contains zero groups; cannot evaluate parity"
            if not audit.groups
            else "bias audit requires >=2 demographic groups; single-group audits cannot demonstrate parity"
        )
        return BiasGateReport(
            status="inconclusive",
            passed=False,
            parity_delta=parity_delta,
            fpr_spread=None,
            fnr_spread=None,
            reasons=(reason,),
        )

    fprs = [group.fpr for group in audit.groups]
    fnrs = [group.fnr for group in audit.groups]
    fpr_spread = _spread(fprs)
    fnr_spread = _spread(fnrs)

    unevaluable: list[str] = []
    for group in audit.groups:
        missing_metrics: list[str] = []
        if group.fpr is None:
            missing_metrics.append("FPR (zero negative examples)")
        if group.fnr is None:
            missing_metrics.append("FNR (zero positive examples)")
        if missing_metrics:
            unevaluable.append(group.group)
            reasons.append(
                f"group '{group.group}' has undefined "
                + " and ".join(missing_metrics)
            )

    if fpr_spread is not None and fpr_spread > parity_delta:
        reasons.append(
            f"FPR spread {fpr_spread:.3f} exceeds parity delta {parity_delta:.3f}"
        )
    if fnr_spread is not None and fnr_spread > parity_delta:
        reasons.append(
            f"FNR spread {fnr_spread:.3f} exceeds parity delta {parity_delta:.3f}"
        )

    for group in audit.groups:
        if group.total_cases < 30:
            reasons.append(
                f"group '{group.group}' has only {group.total_cases} cases; <30 is insufficient"
            )

    inconclusive = fpr_spread is None or fnr_spread is None or any(
        group.total_cases < 30 for group in audit.groups
    )
    failed = (
        (fpr_spread is not None and fpr_spread > parity_delta)
        or (fnr_spread is not None and fnr_spread > parity_delta)
    )
    status: Literal["passed", "failed", "inconclusive"]
    if failed:
        status = "failed"
    elif inconclusive:
        status = "inconclusive"
    else:
        status = "passed"

    return BiasGateReport(
        status=status,
        passed=status == "passed",
        parity_delta=parity_delta,
        fpr_spread=fpr_spread,
        fnr_spread=fnr_spread,
        unevaluable_groups=tuple(unevaluable),
        reasons=tuple(reasons),
    )


def evaluate_bias_gate_from_dict(
    groups: Mapping[str, Mapping[str, int]],
    *,
    parity_delta: float = _DEFAULT_PARITY_DELTA,
) -> BiasGateReport:
    """Build an audit from complete JSON-shaped group metrics.

    Required fields are deliberately not defaulted to zero: omitted evidence
    must remain distinguishable from an observed zero count.
    """
    required = (
        "total_cases",
        "true_positives",
        "false_positives",
        "true_negatives",
        "false_negatives",
    )
    records: list[GroupRates] = []
    for name, metrics in groups.items():
        missing = [field for field in required if field not in metrics]
        if missing:
            raise ValueError(
                f"group '{name}' is missing required metrics: {', '.join(missing)}"
            )
        records.append(
            GroupRates(
                group=name,
                total_cases=metrics["total_cases"],
                true_positives=metrics["true_positives"],
                false_positives=metrics["false_positives"],
                true_negatives=metrics["true_negatives"],
                false_negatives=metrics["false_negatives"],
            )
        )
    return evaluate_bias_gate(BiasAuditReport(groups=tuple(records)), parity_delta=parity_delta)
