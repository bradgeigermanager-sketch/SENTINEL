# Copyright 2026 Sentinel Foundation. All Rights Reserved.
#
# Licensed under the SENTINEL License Agreement. See LICENSE file in the project
# root for full terms.


"""CI gate: refuse to deploy a pattern/model update without an evaluable bias audit.

Exit codes:
    0: audit passed
    1: audit was evaluable and parity failed
    2: audit input is missing or invalid
    3: audit is inconclusive and requires review

Every non-zero result blocks the model/pattern update. Inconclusive is not
reported as a fairness failure, but it is never accepted as a pass.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from shared.compliance.bias_gate import evaluate_bias_gate_from_dict


def main() -> int:
    parser = argparse.ArgumentParser(description="Model-update bias gate")
    parser.add_argument("--audit", required=True, help="Path to bias audit JSON file")
    parser.add_argument("--parity-delta", type=float, default=0.10)
    args = parser.parse_args()

    audit_path = Path(args.audit)
    if not audit_path.exists():
        print(f"ERROR: audit file {audit_path} does not exist", file=sys.stderr)
        return 2

    try:
        payload = json.loads(audit_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("audit JSON root must be an object")
        groups = payload.get("groups", payload)
        if not isinstance(groups, dict):
            raise ValueError("audit 'groups' value must be an object")
        report = evaluate_bias_gate_from_dict(groups, parity_delta=args.parity_delta)
    except (OSError, json.JSONDecodeError, TypeError, ValueError, ValidationError) as exc:
        print(f"ERROR: invalid bias audit: {exc}", file=sys.stderr)
        return 2

    print(
        json.dumps(
            {
                "status": report.status,
                "passed": report.passed,
                "review_required": report.status != "passed",
                "parity_delta": report.parity_delta,
                "fpr_spread": (
                    round(report.fpr_spread, 4) if report.fpr_spread is not None else None
                ),
                "fnr_spread": (
                    round(report.fnr_spread, 4) if report.fnr_spread is not None else None
                ),
                "unevaluable_groups": list(report.unevaluable_groups),
                "reasons": list(report.reasons),
            },
            indent=2,
        )
    )
    if report.status == "passed":
        return 0
    if report.status == "inconclusive":
        return 3
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
