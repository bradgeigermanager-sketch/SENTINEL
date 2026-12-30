# Copyright 2026 Sentinel Foundation. All Rights Reserved.
#
# Licensed under the SENTINEL License Agreement. See LICENSE file in the project
# root for full terms.


import pytest
from pydantic import ValidationError

from shared.observability.value_state import (
    ValueDisposition,
    ValueState,
    ValueStateRecord,
)


@pytest.mark.parametrize(
    ("state", "value"),
    [
        (ValueState.KNOWN, "observed"),
        (ValueState.EXPLICIT_ZERO, 0),
        (ValueState.EXPLICIT_FALSE, False),
        (ValueState.EXPLICIT_EMPTY, ""),
    ],
)
def test_explicit_values_are_decision_eligible(
    state: ValueState, value: object
) -> None:
    record = ValueStateRecord(state=state, value=value)
    assert record.decision_eligible is True
    assert record.review_required is False


@pytest.mark.parametrize(
    "state",
    [
        ValueState.NOT_OBSERVED,
        ValueState.NOT_COLLECTED,
        ValueState.UNAVAILABLE,
        ValueState.UNDEFINED,
        ValueState.UNKNOWN,
        ValueState.STALE,
        ValueState.PENDING,
        ValueState.FAILED,
        ValueState.NOT_REPORTED,
    ],
)
def test_non_value_states_require_review_and_are_not_decision_eligible(
    state: ValueState,
) -> None:
    record = ValueStateRecord(state=state, reason="source evidence absent")
    assert record.review_required is True
    assert record.decision_eligible is False


def test_not_applicable_requires_reason_and_reviewed_disposition() -> None:
    with pytest.raises(ValidationError):
        ValueStateRecord(state=ValueState.NOT_APPLICABLE)
    with pytest.raises(ValidationError):
        ValueStateRecord(
            state=ValueState.NOT_APPLICABLE,
            reason="field does not apply",
        )
    record = ValueStateRecord(
        state=ValueState.NOT_APPLICABLE,
        reason="contract condition is false",
        disposition=ValueDisposition.EXPECTED_NOT_APPLICABLE,
        contract_ref="schema://example/field",
    )
    assert record.review_required is True
    assert record.decision_eligible is False


def test_suppression_requires_privacy_disposition() -> None:
    with pytest.raises(ValidationError):
        ValueStateRecord(state=ValueState.SUPPRESSED, reason="privacy restriction")
    record = ValueStateRecord(
        state=ValueState.SUPPRESSED,
        reason="privacy restriction",
        disposition=ValueDisposition.PRIVACY_SUPPRESSED,
    )
    assert record.review_required is True
    assert record.decision_eligible is False


def test_non_value_state_cannot_carry_a_substitute_result() -> None:
    with pytest.raises(ValidationError):
        ValueStateRecord(
            state=ValueState.UNDEFINED,
            value=0,
            reason="zero denominator",
        )


def test_explicit_zero_is_not_undefined() -> None:
    observed_zero = ValueStateRecord(state=ValueState.EXPLICIT_ZERO, value=0)
    undefined = ValueStateRecord(
        state=ValueState.UNDEFINED,
        reason="zero denominator",
    )
    assert observed_zero.value == 0
    assert observed_zero.decision_eligible is True
    assert undefined.value is None
    assert undefined.decision_eligible is False


def test_invalid_requires_reason() -> None:
    with pytest.raises(ValidationError):
        ValueStateRecord(state=ValueState.INVALID)
    record = ValueStateRecord(
        state=ValueState.INVALID,
        reason="count total does not match component counts",
        disposition=ValueDisposition.INVALID_INPUT,
    )
    assert record.review_required is True


@pytest.mark.parametrize(
    ("state", "value"),
    [
        (ValueState.EXPLICIT_ZERO, 2),
        (ValueState.EXPLICIT_ZERO, False),
        (ValueState.EXPLICIT_FALSE, 0),
        (ValueState.EXPLICIT_EMPTY, "not empty"),
    ],
)
def test_explicit_state_must_match_its_value(
    state: ValueState, value: object
) -> None:
    with pytest.raises(ValidationError):
        ValueStateRecord(state=state, value=value)
