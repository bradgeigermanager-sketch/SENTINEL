# Fairness-Gate Undefined-Value Implementation Follow-up

- Date: 2026-12-30
- Branch: `review/initial-assessment-2026-12-30`
- Pull request: #1 (draft)
- Core implementation: `shared/compliance/bias_gate.py`
- CLI/deployment gate: `scripts/verify_model_update.py`
- Tests: `tests/unit/shared/compliance/test_bias_gate.py` and `tests/unit/scripts/test_verify_model_update.py`

## Changes made

1. FPR and FNR return `None` when their denominator is zero; they no longer return a favorable `0.0`.
2. Gate reports expose `status`: `passed`, `failed`, or `inconclusive`. The legacy boolean `passed` is true only when status is `passed`.
3. A group with an undefined required rate is identified in `unevaluable_groups`; the corresponding spread is `None`.
4. A known parity violation still produces a failed gate even if another metric is unevaluable. If no observed metric fails but required metrics cannot be evaluated, the result is inconclusive.
5. Group confusion-matrix counts must be non-negative strict integers and sum to `total_cases`.
6. The dictionary wrapper requires all five count fields rather than defaulting omitted fields to zero.
7. The parity threshold must be finite and in the inclusive interval [0, 1].
8. The model-update CLI now emits explicit status and nullable spreads. It exits 0 for passed, 1 for evaluable parity failure, 2 for missing/invalid audit input, and 3 for inconclusive evidence. Every nonzero result blocks an update; inconclusive is separately labelled for review.
9. Regression tests cover undefined denominators, empty/single-group audits, insufficient sample size, count mismatch, missing dictionary fields, threshold validation, and CLI exit/report behavior.

## Validation evidence

- An isolated local Pydantic/pytest harness using the revised model, evaluator, and CLI passed **12 focused checks**.
- This was not a run of the complete repository test suite.
- GitHub reports no Actions workflow runs or commit check-runs for the draft PR head. CI status is therefore **unavailable/unverified**, not passed.
- Ruff formatting/linting and mypy have not been run in the repository environment.

## Remaining review items

- Verify all callers and serialized API consumers handle `status`, nullable spreads, and optional group rates.
- Run the full repository CI and inspect its actual logs.
- Revisit the fixed 0.10 threshold and 30-case minimum with statistical justification; add confidence intervals, sample-size adequacy, and subgroup/intersectional coverage.
- Confirm that all model/pattern update paths invoke `scripts/verify_model_update.py` or enforce the same fail-closed contract. The CLI is now safe when invoked, but this review has not established that every release path invokes it.

No merge, deployment, release, or production-data operation was performed.
