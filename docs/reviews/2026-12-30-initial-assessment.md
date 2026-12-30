# SENTINEL Initial Repository Assessment

- Review date: 2026-12-30
- Reviewed ref: `main` at `f3f0724541ab7502a71ecde458902f6c76ed6b6f`
- Review branch: `review/initial-assessment-2026-12-30`
- Scope: repository metadata, root inventory, README, architecture/compliance documentation, CI workflow, selected scoring/ingestion/audit/fairness/federation code, selected tests, synthetic dataset documentation, licensing.
- Status: initial static review; not a runtime, legal, privacy, security, or independent model-validation certification.

## Repository identity and activity

SENTINEL is a child-safety behavioral intelligence platform intended for platforms hosting minors. It is distinct from any group-wide repository monitoring function.

The repository is public, non-archived, and uses `main` as its default branch. The branch listing returned only `main`, and it is not protected. The PR and issue collection endpoints returned empty results. The latest commit visible in the inspected history was dated 2026-04-26. The combined commit-status endpoint returned no status entries; this does not establish whether GitHub Actions ran or passed.

## What is present

The repository has a substantial Python 3.12/FastAPI monorepo with PostgreSQL/Apache AGE, Redis, Qdrant, Docker Compose, migrations, SDK directories, compliance modules, a web dashboard, and a broad test tree. It includes modules for ingestion, scoring, memory, graph analysis, patterns, response, explainability, federation, and a honeypot component.

The documented signal model includes linguistic, graph, temporal, and fairness dimensions. The architecture describes tenant isolation, row-level security, event ingestion, scoring, moderator actions, federation, and a hash-chained audit log. Tests are present for unit, integration, smoke, and security areas. The adversarial test directory currently contains only its package initializer in the inspected tree.

## Findings requiring follow-up

### F-01 — Fairness gate can treat undefined rates as zero
**Priority: High | Evidence: `shared/compliance/bias_gate.py`; `tests/unit/shared/compliance/test_bias_gate.py`**

The FPR/FNR properties return 0.0 when their respective denominators are zero. A group with no negative cases or no positive cases therefore contributes a seemingly valid zero rate instead of an unevaluable result. The gate can also accept confusion-matrix counts that do not sum to `total_cases`. Its tests do not cover these cases.

**Recommended action:** represent undefined rates explicitly; fail closed or mark the audit inconclusive when a required denominator is zero; validate count consistency and non-negative parity thresholds; include sample-size and uncertainty reporting; test missing/rare groups and subgroup coverage. Do not describe the current gate as proof of fairness.

### F-02 — Fairness terminology is inaccurate or underspecified
**Priority: High | Evidence: README; `shared/compliance/bias_gate.py`**

The README describes demographic parity, while the implementation compares false-positive-rate and false-negative-rate spreads. Those are error-rate parity measures, not demographic parity. A single 0.10 absolute spread threshold is not a complete fairness assessment.

**Recommended action:** align terminology across documentation, reports, and code; state the exact metric, threshold rationale, populations, labels, confidence intervals, subgroup intersections, and known limitations. Require a documented human review of trade-offs before a model or pattern update is approved.

### F-03 — Audit chain is tamper-evident, not independently tamper-proof
**Priority: High | Evidence: `shared/audit/chain.py`; `shared/audit/hashing.py`; ADR-0007**

The SHA-256 chain detects row changes when verified, and per-tenant advisory locks serialize appends. However, the ADR explicitly defers external notarization/checkpointing. A sufficiently privileged actor able to rewrite the database and recompute the full chain could potentially replace history without an independently held anchor.

**Recommended action:** qualify claims as tamper-evident; add independently controlled, append-only checkpoints or signed periodic exports; document key custody, verification cadence, alerting, backup/restore checks, and privileged-administrator threat assumptions. Test full-chain rewrite scenarios against the chosen anchoring mechanism.

### F-04 — Architecture and deployment inventory drift
**Priority: High | Evidence: `docs/architecture.md`; `docker-compose.yml`; `tests/_services.py`**

The architecture table assigns port 8009 to `dashboard_bff`; Docker Compose assigns port 8009 to `explainability` and does not list `dashboard_bff` in the inspected service definitions. The README, architecture table, compose file, and test service registry should be reconciled.

**Recommended action:** establish one machine-readable service registry (name, module, port, dependencies, health endpoint, deployment profile) and generate or validate documentation, Compose configuration, and smoke-test service lists from it.

### F-05 — Compliance and legal claims need independent, current validation
**Priority: High | Evidence: README; `docs/compliance.md`; `compliance/retention_policies/policies.py`; GDPR erasure integration test**

The repository contains useful compliance-oriented types and workflows, but hard-coded retention defaults and passing unit/integration tests do not establish legal compliance. The documentation's broad statements about COPPA, DSA, UK Online Safety Act, GDPR, and mandatory reporting need jurisdiction- and use-case-specific legal review. Seven-year audit retention and pseudonymisation choices require documented lawful-basis, necessity, proportionality, and conflict analysis rather than being treated as universally appropriate.

**Recommended action:** maintain a dated legal-requirements register with primary-source citations, jurisdiction/scope, effective dates, accountable reviewer, implementation mapping, exceptions, and revalidation triggers. Label controls as implementation support rather than compliance guarantees.

### F-06 — Evaluation evidence is too narrow to substantiate real-world performance
**Priority: High | Evidence: `datasets/synthetic/v1/DATASHEET.md`; `tests/integration/test_phase11_validation_improves_detector.py`**

The released v1 dataset is 50 deterministic synthetic conversations generated with a fake provider, English-only, one communication style, US regional context, and unspecified gender. The cited detector-improvement integration test uses a small hand-authored mock reference set rather than a representative independently governed real-world evaluation corpus.

**Recommended action:** clearly separate synthetic development tests from external validation; document dataset coverage and blind spots; create a governed evaluation protocol with independently sourced, appropriately authorized data, reviewer adjudication, leakage controls, uncertainty intervals, subgroup metrics, calibration, and false-positive/false-negative impact analysis. Do not use synthetic test success as evidence of production detection accuracy.

### F-07 — Licensing metadata is inconsistent
**Priority: Medium | Evidence: `pyproject.toml`; `LICENSE`; `CITATION.cff`; dataset license files**

The package metadata says `license = { text = "Proprietary" }`, while the root license is a custom SENTINEL License Agreement and the citation metadata uses `LicenseRef-SENTINEL-v1`. The synthetic dataset has a separate CC-BY-4.0 license with an additional use restriction.

**Recommended action:** align package metadata, citation metadata, README wording, release artifacts, and SPDX/license-expression treatment with qualified legal review. Keep the software and dataset licenses clearly separate; do not label the software simply open-source without resolving the custom restrictions.

### F-08 — Operational and test evidence needs a reproducible baseline
**Priority: Medium | Evidence: CI workflow; repository status and test-tree inspection**

The CI workflow defines lint/type-check, security audit, unit, smoke, and integration jobs. No combined commit-status entries were returned for the inspected head, and this review did not execute the test suite. The adversarial test directory appeared empty in the inspected tree despite an adversarial marker and Make target.

**Recommended action:** capture actual Actions run results and artifacts; verify all jobs and branch protections; add explicit adversarial cases for evasion, coordinated behavior, benign lookalikes, drift, and subgroup failure; report unexecuted or unavailable validations as unknown rather than passing.

### F-09 — Idempotency and concurrency deserve stronger ingestion tests
**Priority: Medium | Evidence: `services/ingestion/app/intake.py`**

The intake path checks for an existing idempotency key before inserting the event. A concurrent pair of requests can both pass the initial read; correctness then depends on database uniqueness and the route's conflict handling. The current inspection did not establish the full database constraint and race behavior.

**Recommended action:** verify the unique constraint and transaction behavior; add concurrent duplicate-ingestion tests asserting exactly one durable event and stable response semantics, including retries after partial downstream failure.

## Positive design elements worth preserving

- Explicit tenant-scoped data access and row-level-security tests.
- Immutable/frozen cross-boundary schema contracts.
- Structured score history and plain-language reasoning.
- Hash-chain audit implementation with tamper and sequence-gap tests.
- Explicit federation signing and tests that check raw actor identifiers are not emitted in selected payloads.
- A dataset datasheet, reproducible seed/manifest, and separation of the synthetic dataset license.
- CI definitions for linting, type checking, dependency/security scans, unit tests, smoke tests, and integration tests.

## Group-level integration boundary

SENTINEL should be represented in the Repository Registry as a first-class project with its own domain, evidence, risks, and review history. Group-wide oversight may reuse general patterns—evidence provenance, append-only audit records, explainable findings, uncertainty labels, independent validation, and escalation tracking—but must not ingest or expose child-safety subject data, actor identifiers, conversation content, or other sensitive operational records.

Registry integration should be metadata-only by default: repository/ref, artifact path, finding ID, evidence pointer, severity, confidence, review status, and disposition. No direct access to SENTINEL production data, no cross-project identity correlation, and no automatic moderation or enforcement authority.

## Review limitations and next validation steps

1. Run the documented CI/test commands in a controlled environment and capture exact outcomes.
2. Reconcile service registry, Compose, deployment workflows, SDK packaging, and dashboard configuration.
3. Add failing tests for undefined fairness denominators and inconsistent confusion matrices before modifying the gate.
4. Validate audit-chain threat assumptions and external anchoring.
5. Conduct independent legal, privacy, child-safety, and model-evaluation reviews before making deployment or compliance claims.
6. Confirm current branch protection and Actions run history through GitHub settings/workflow endpoints.

No production code, default-branch files, permissions, or deployment settings were changed as part of this assessment.
