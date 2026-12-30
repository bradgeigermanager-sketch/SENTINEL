# Copyright 2026 Sentinel Foundation. All Rights Reserved.
#
# Licensed under the SENTINEL License Agreement. See LICENSE file in the project
# root for full terms.


from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from shared.audit import events
from shared.observability.value_state import ValueState, ValueStateRecord


@pytest.mark.asyncio
async def test_review_audit_records_state_without_raw_value_or_reason(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    append = AsyncMock(return_value="audit-entry")
    monkeypatch.setattr(events, "append_entry", append)
    record = ValueStateRecord(
        state=ValueState.UNDEFINED,
        reason="sensitive free-text explanation",
        source="risk-score-service",
        contract_ref="schema://risk/score",
    )

    result = await events.record_value_state_review_required(
        object(),  # type: ignore[arg-type]
        tenant_id=uuid4(),
        field_path="risk.score",
        record=record,
        actor_id=None,
        timestamp=datetime.now(UTC),
    )

    assert result == "audit-entry"
    details = append.await_args.kwargs["details"]
    assert details["state"] == "undefined"
    assert details["review_required"] is True
    assert details["decision_eligible"] is False
    assert "value" not in details
    assert "reason" not in details
    assert details["source"] == "risk-score-service"


@pytest.mark.asyncio
async def test_explicit_value_cannot_be_recorded_as_anomaly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    append = AsyncMock()
    monkeypatch.setattr(events, "append_entry", append)
    record = ValueStateRecord(state=ValueState.EXPLICIT_ZERO, value=0)

    with pytest.raises(ValueError, match="only non-value states"):
        await events.record_value_state_review_required(
            object(),  # type: ignore[arg-type]
            tenant_id=uuid4(),
            field_path="metrics.count",
            record=record,
            actor_id=None,
            timestamp=datetime.now(UTC),
        )
    append.assert_not_awaited()
