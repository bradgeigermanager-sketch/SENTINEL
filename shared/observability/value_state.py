# Copyright 2026 Sentinel Foundation. All Rights Reserved.
#
# Licensed under the SENTINEL License Agreement. See LICENSE file in the project
# root for full terms.


"""Typed value-state contract for missing, unavailable, and unevaluable evidence.

This module records the epistemic state of a value without coercing it into a
business result. It is domain-neutral: callers must define permitted states for
each field and the downstream action appropriate to each state.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import Field, model_validator

from shared.schemas.base import FrozenModel


class ValueState(StrEnum):
    KNOWN = "known"
    EXPLICIT_ZERO = "explicit_zero"
    EXPLICIT_FALSE = "explicit_false"
    EXPLICIT_EMPTY = "explicit_empty"
    NOT_APPLICABLE = "not_applicable"
    NOT_OBSERVED = "not_observed"
    NOT_COLLECTED = "not_collected"
    UNAVAILABLE = "unavailable"
    UNDEFINED = "undefined"
    UNKNOWN = "unknown"
    INVALID = "invalid"
    STALE = "stale"
    SUPPRESSED = "suppressed"
    PENDING = "pending"
    FAILED = "failed"
    NOT_REPORTED = "not_reported"


class ValueDisposition(StrEnum):
    UNREVIEWED = "unreviewed"
    EXPECTED_NOT_APPLICABLE = "expected_not_applicable"
    ACCEPTED_WITH_RATIONALE = "accepted_with_rationale"
    NEEDS_INVESTIGATION = "needs_investigation"
    DATA_QUALITY_DEFECT = "data_quality_defect"
    COMPUTATION_DEFECT = "computation_defect"
    OPERATIONAL_FAILURE = "operational_failure"
    POLICY_GAP = "policy_gap"
    STALE_REQUIRES_REFRESH = "stale_requires_refresh"
    PRIVACY_SUPPRESSED = "privacy_suppressed"
    INVALID_INPUT = "invalid_input"
    RESOLVED = "resolved"


_VALUE_REQUIRED_STATES = {
    ValueState.KNOWN,
    ValueState.EXPLICIT_ZERO,
    ValueState.EXPLICIT_FALSE,
    ValueState.EXPLICIT_EMPTY,
}
_REASON_REQUIRED_STATES = {
    ValueState.NOT_APPLICABLE,
    ValueState.INVALID,
    ValueState.SUPPRESSED,
}


class ValueStateRecord(FrozenModel):
    """Auditable representation of one value's state."""

    state: ValueState
    value: Any = None
    reason: str | None = Field(default=None, min_length=1, max_length=1000)
    source: str | None = Field(default=None, min_length=1, max_length=500)
    disposition: ValueDisposition = ValueDisposition.UNREVIEWED
    evidence_refs: tuple[str, ...] = ()
    contract_ref: str | None = Field(default=None, min_length=1, max_length=500)

    @model_validator(mode="after")
    def validate_state_contract(self) -> ValueStateRecord:
        if self.state in _VALUE_REQUIRED_STATES and self.value is None:
            raise ValueError(f"state '{self.state.value}' requires an explicit value")
        if self.state not in _VALUE_REQUIRED_STATES and self.value is not None:
            raise ValueError(
                f"state '{self.state.value}' cannot carry a business value; "
                "preserve it in evidence, not as a substitute result"
            )
        if self.state == ValueState.EXPLICIT_ZERO and (
            isinstance(self.value, bool)
            or not isinstance(self.value, (int, float))
            or self.value != 0
        ):
            raise ValueError("explicit_zero requires a numeric value equal to zero")
        if self.state == ValueState.EXPLICIT_FALSE and self.value is not False:
            raise ValueError("explicit_false requires the boolean value false")
        if self.state == ValueState.EXPLICIT_EMPTY and self.value not in (
            "", [], {}, (), set()
        ):
            raise ValueError("explicit_empty requires an empty string or collection")
        if self.state in _REASON_REQUIRED_STATES and not self.reason:
            raise ValueError(f"state '{self.state.value}' requires a reason")
        if self.state == ValueState.NOT_APPLICABLE and (
            self.disposition == ValueDisposition.UNREVIEWED
        ):
            raise ValueError(
                "not_applicable requires an explicit reviewed disposition"
            )
        if self.state == ValueState.SUPPRESSED and (
            self.disposition != ValueDisposition.PRIVACY_SUPPRESSED
        ):
            raise ValueError(
                "suppressed values require privacy_suppressed disposition"
            )
        return self

    @property
    def review_required(self) -> bool:
        """Whether this state must not be silently treated as an ordinary value."""
        return self.state not in _VALUE_REQUIRED_STATES

    @property
    def decision_eligible(self) -> bool:
        """Only a present, explicit value is eligible for ordinary evaluation."""
        return self.state in _VALUE_REQUIRED_STATES
