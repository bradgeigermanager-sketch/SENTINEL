# Typed Value-State Contract

**Status:** Proposed reusable contract  
**Implementation:** shared/observability/value_state.py

## Purpose

The fairness-gate incident exposed a general correctness failure: a missing or undefined input can be silently converted into a favorable ordinary value. This contract provides a typed representation that downstream services, reports, and audit records can preserve.

## States

The contract distinguishes known values, explicit zero/false/empty values, not-applicable, not-observed, not-collected, unavailable, undefined, unknown, invalid, stale, suppressed, pending, failed, and not-reported.

These states are not interchangeable:

- An explicit zero is an observed value; an undefined rate is not zero.
- A suppressed value is withheld under a privacy/security rule; it is not evidence of absence or noncompliance.
- Not-applicable requires a reason and an explicit reviewed disposition.
- Invalid, stale, pending, failed, and not-reported states cannot be used as ordinary decision inputs.
- A non-value state cannot carry a substitute business value.

## Required integration behavior

1. Field owners define which states are permitted for each field and document the contract reference.
2. Producers preserve the original state and provenance; they do not fill absent values with favorable defaults.
3. Consumers branch on the state before using a value. Ordinary evaluation is eligible only for explicit values.
4. Dependent decisions propagate uncertainty or become blocked/inconclusive unless a separately validated fallback is documented.
5. Anomaly records should include source, reason, evidence references, contract reference, disposition, scope, owner, and resolution evidence.
6. Dashboards must display unavailable/unknown/pending separately from zero, false, empty, and pass.
7. Audit history records both the original anomaly and its later disposition; resolution must not erase history.

## Scope and limitation

This is a shared data contract, not an automatic incident-management service. It does not create alerts, assign reviewers, infer intent, or decide that every missing value is a defect. Each integration must define detection thresholds, allowed states, privacy boundaries, and escalation rules. Until integrated, existing APIs and workflows retain their current behavior.
