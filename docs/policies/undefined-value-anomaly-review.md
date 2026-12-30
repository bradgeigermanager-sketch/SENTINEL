# Undefined-Value Anomaly and Review Protocol

**Status:** Proposed review standard  
**Originating example:** SENTINEL fairness-gate assessment, 2026-12-30  
**Scope:** SENTINEL and, where appropriate, the coordinated Repository Registry review process.

## 1. Core principle

An undefined, unavailable, unobserved, uncomputed, omitted, or indeterminate value is not automatically equivalent to zero, false, normal, safe, compliant, empty, or not applicable.

Undefined is an explicit epistemic and operational state. Depending on the field and context, it may be expected, harmless, or genuinely inapplicable—but it may also indicate missing evidence, a broken data path, an invalid assumption, a coverage gap, an unexpected system state, or an attempt to conceal a failure. It therefore requires classification and, when material, review.

**Default rule:** never silently coerce an undefined or unavailable value into a favorable, neutral, or ordinary value.

## 2. Distinguish value states

Systems and reports should distinguish at least these states:

| State | Meaning | Default treatment |
|---|---|---|
| Known value | Valid value observed or calculated | Evaluate normally |
| Explicit zero/false/empty | The value is known and genuinely equals zero, false, or empty | Preserve as a real value |
| Not applicable | The metric or field does not apply under a documented rule | Record rationale and rule |
| Not observed | Required observation was not made | Coverage gap; review if material |
| Not collected | Collection was not attempted or is disabled | Review against expected collection policy |
| Unavailable | Source or service could not provide the value | Operational/data-quality anomaly candidate |
| Undefined | The value cannot be mathematically or semantically determined | Do not substitute a numeric/default value |
| Unknown | Evidence is insufficient to decide | Preserve uncertainty; seek evidence |
| Invalid | Input violates schema, domain, or consistency constraints | Validation failure; quarantine/reject as appropriate |
| Stale | Value exists but exceeds its validity/freshness window | Revalidation required |
| Suppressed/redacted | Value intentionally withheld for privacy, security, or policy | Preserve reason and access boundary |
| Pending | Computation or validation has not reached a terminal state | Not a pass or a failure yet |
| Failed | An attempted operation failed | Record failure and impact |
| Not reported | Expected reporting artifact is absent | Check pipeline and reporting obligations |

Do not collapse these states into a single null bucket when their causes or required actions differ.

## 3. Detecting undefined-value anomalies

For each field or metric, define:

- Whether a value is required, optional, conditional, or prohibited.
- The conditions under which it is mathematically or semantically defined.
- The expected source, collection path, computation, and freshness window.
- Whether absence is legitimate and the exact conditions for treating it as not applicable.
- The impact of missingness on downstream calculations, decisions, safety, compliance, and reporting.
- The correct handling rule and escalation threshold.

Trigger a review candidate when, for example:

1. A required value is missing, null, blank, malformed, or outside its defined domain.
2. A denominator is zero or absent for a rate that requires that denominator.
3. A field is absent where peer records, prior versions, schemas, or policy require it.
4. A value becomes undefined after a software, schema, policy, configuration, or source change.
5. Missingness is clustered by tenant, subgroup, geography, time, source, version, service, or processing path.
6. A metric is reported as zero despite no valid observations.
7. A validation, monitoring, or telemetry source is itself unavailable.
8. A result is marked passed even though required inputs or checks were skipped, pending, unavailable, or unevaluable.
9. Missingness is inconsistent with a claimed coverage rate or completeness statement.
10. An operator or process repeatedly overrides, suppresses, or reclassifies undefined states without a documented rationale.

An anomaly candidate is a request for investigation, not proof of wrongdoing, a defect, or a particular cause.

## 4. Review and disposition workflow

1. **Preserve the raw state.** Retain the original null/undefined/omitted/invalid representation and its source context. Do not overwrite it with a default.
2. **Identify the contract.** Locate the schema, metric definition, policy, data contract, or business rule that determines whether the value is required or defined.
3. **Check provenance and path.** Determine where the value should originate, which transformations were applied, and whether collection, transmission, storage, computation, or reporting failed.
4. **Test semantic validity.** Determine whether the value is genuinely inapplicable, mathematically undefined, unknown due to insufficient evidence, unavailable due to operational failure, stale, suppressed, or invalid.
5. **Assess scope and impact.** Identify affected records, populations, time ranges, tenants, services, metrics, decisions, and downstream consumers. Consider whether the missingness is systematic or correlated with a subgroup or outcome.
6. **Prevent unsafe interpretation.** Block, qualify, or mark dependent outputs inconclusive where missing data could create a misleading favorable result. Do not automatically fail every missing value if the contract explicitly permits it.
7. **Assign a disposition.** Use explicit states such as expected-not-applicable, accepted-with-rationale, needs-investigation, data-quality-defect, computation-defect, operational-outage, policy-gap, stale-needs-refresh, privacy-suppressed, invalid-input, or resolved.
8. **Record evidence and owner.** Include evidence, confidence, severity, affected scope, accountable owner, action, due/trigger condition, and validation required.
9. **Verify resolution.** Confirm the source of missingness was addressed and that dependent outputs are recalculated or revalidated. Keep the original anomaly and its disposition in history.
10. **Review recurrence.** Link recurring anomalies to shared root causes, earlier incidents, schema/policy changes, or known limitations.

## 5. Fairness-gate application

For a false-positive rate:

[
FPR = \frac{FP}{FP + TN}
]

For a false-negative rate:

[
FNR = \frac{FN}{FN + TP}
]

If the denominator is zero, the corresponding rate is undefined—not zero. If the denominator is absent, malformed, or inconsistent, the rate is unevaluable.

The fairness gate must not pass by treating an undefined rate as a favorable zero. It should return a typed inconclusive/blocked outcome, identify the affected group and metric, and require review. It should also validate that confusion-matrix counts are non-negative and consistent with the declared sample total.

A fairness audit should separately report:
- evaluated groups and groups not evaluable;
- positive/negative denominator counts;
- metric values and undefined reasons;
- uncertainty/sample-size limitations;
- subgroup and intersectional coverage;
- threshold and metric definitions;
- whether the gate passed, failed, or was inconclusive.

An inconclusive fairness result is not a pass. Nor is it automatically evidence of unfairness: it is evidence that the available data do not support the claimed conclusion.

## 6. Policy for dependent decisions

If an output depends on an undefined or unavailable input, propagate that state unless a documented, validated alternative exists.

Examples:
- A score requiring a missing feature should be marked incomplete or use a documented missing-feature model—not silently impute a favorable score.
- A compliance control without evidence should be unknown or unverified, not compliant.
- A test not run should be skipped/unavailable, not passed.
- An empty search result should distinguish a confirmed zero-result search from an unavailable or incomplete search.
- A missing timestamp should not be replaced with the current time unless the field explicitly means processing time and the distinction is preserved.
- A missing risk signal should not be interpreted as absence of risk.

Any imputation or fallback must be explicit, justified, bounded, observable, versioned, and evaluated for bias and downstream effects.

## 7. Group-level review requirements

The coordinated repository review should inspect undefined-value handling in:
- schemas and required/optional fields;
- metric denominators and aggregations;
- data ingestion and transformation;
- API response contracts;
- dashboards and reporting;
- tests and CI status;
- provenance, evidence, and audit records;
- coverage and completeness claims;
- policy and procedure decision trees;
- automated alerts and suppression rules.

Track rates and counts of undefined/unavailable/invalid/stale/pending values only with clear denominators and definitions. Segment where appropriate to detect concentrated missingness. Never treat a lower anomaly count as improvement if it results from suppression, weakened validation, changed denominators, or reduced coverage.

## 8. Safeguards

- Do not infer malicious intent from missingness alone.
- Do not expose protected or sensitive underlying data in group-level review records.
- Do not let an automated anomaly signal make consequential enforcement decisions without the required human and policy controls.
- Do not treat every optional null as a defect; use the field contract and context.
- Do not allow a default value to erase the distinction between observed and unobserved.
- Preserve raw evidence, transformation history, and the reason for every exception.
- Make alerting proportionate: deduplicate recurring signals, but retain recurrence and impact history.
- Require independent validation before promoting a candidate signal to a confirmed defect.

## 9. Minimum test suite

At minimum, add tests for:
1. Explicit zero remains distinct from undefined.
2. Zero denominator yields undefined/inconclusive, not zero.
3. Missing denominator is not coerced to zero.
4. Missing required field triggers validation/review.
5. Optional and conditionally inapplicable fields are handled according to contract.
6. Invalid and inconsistent counts are rejected.
7. Pending, skipped, unavailable, failed, and passed validation statuses remain distinct.
8. Missingness propagates through dependent calculations.
9. A documented fallback is applied only under its exact preconditions and is auditable.
10. Concentrated missingness is detected across relevant cohorts/time windows.
11. Suppressed/redacted data is not misclassified as absent or noncompliant.
12. Resolution requires evidence and does not erase the historical anomaly.

## 10. Acceptance criteria

The implementation is acceptable only when:
- undefined states remain distinguishable from actual values;
- all relevant contracts define missingness semantics;
- dependent calculations cannot silently convert undefined into favorable outcomes;
- review triggers are traceable and proportionate;
- inconclusive results cannot be reported as passed;
- tests cover both expected and anomalous missingness;
- reports expose coverage and limitations honestly;
- dispositions and corrections are auditable and reversible.


## 11. Implemented fairness-gate behavior

The SENTINEL fairness-gate implementation on this review branch applies this protocol in `shared/compliance/bias_gate.py`:

- `GroupRates.fpr` and `GroupRates.fnr` return an optional numeric value. A zero denominator produces `None`, not `0.0`.
- `GroupRates` validates that all four confusion-matrix counts are non-negative strict integers and sum exactly to `total_cases`.
- The dictionary wrapper requires every metric field. It does not manufacture zero-valued counts for omitted fields.
- `BiasGateReport.status` distinguishes `passed`, `failed`, and `inconclusive`; `passed` is true only for the passed state.
- A missing FPR or FNR in any group makes the corresponding spread unavailable and the overall result inconclusive unless another evaluable metric independently demonstrates a parity failure. Small group samples also remain inconclusive.
- An unevaluable group is named in `unevaluable_groups`, with a reason identifying the missing denominator.
- Parity thresholds must be finite and between 0 and 1 inclusive.

This is a correctness safeguard, not a complete fairness methodology. The current fixed threshold and minimum sample-size policy still require documented justification, uncertainty intervals, subgroup coverage, calibration analysis, and independent review. An inconclusive result means the evidence cannot support a pass; it does not by itself establish unfairness.
