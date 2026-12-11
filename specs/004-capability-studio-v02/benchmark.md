# Capability Studio v0.2 — Benchmark protocol and measurement sheet

## Status

Protocol prepared; comparative runs not yet conducted. No user study or timed A/B/C task has run. The local validation clone contains 180 invoice records (138 posted customer invoices; 128 currently meet a simple posted/positive-residual/past-due SQL predicate). This is only an inventory count, not a validated frozen 24-case benchmark fixture.

## Frozen scenario still required

Before timing, create and version a synthetic 24-case fixture covering: overdue posted residuals, multiple invoices, paid, draft, credit note, not due, missing due date, equal days/different residual, exact tie, business-date boundary, second company, and permission revocation. Keep one company currency for ranking. Record fixture hash and reset from the same snapshot between arms. No real customer data is allowed.

## Arms and controls

| Arm | Configuration | Egress / writes |
|---|---|---|
| A — Native follow-up | Aged Receivable + `account_followup` levels and a fixed manual activity setup | Email and SMS disabled; no financial writes |
| B — Native AI | `ai.agent`, `ai.skill`, and only reviewed tools | Provider/IAP disabled pending budget; no unreviewed action |
| C — Capability Studio | Create, edit, validate, approve, publish, reuse, preview, approve a subset | Only exact approved `mail.activity` records; no messages or financial writes |

Use the same frozen fixture, policy, permissions, success criteria, and user task. Randomize arm order and record a reset between runs.

## Measures to record for every arm

| Measure (FR-020) | Unit / evidence | Result |
|---|---|---|
| Creation/setup time | Minutes, start/stop timestamps | Not measured |
| Human interventions | Count and reason | Not measured |
| Functional correctness | Eligible/ineligible IDs and expected set | Not measured |
| Repeatability | Same-input result-set/order equality | Not measured |
| Later modification effort | Minutes and edits to change ranking/policy | Not measured |
| Security outcomes | Allowed/denied attempts, stale approval and cross-company cases | Not measured |
| Resource use | CPU/RAM samples | Not measured |
| Execution time | Seconds from action to verified result | Not measured |
| User comprehension | Correct answers to effect/risk questions | Not measured |
| Bounded business outcome | Approved activity count, workload proxy; no collection/payment claim | Not measured |

For every measurement, preserve failures and uncertainty; do not infer missing values. Report zero email/SMS sends and zero financial writes as hard acceptance criteria, not as a comparative advantage.

## Decision rule

First require zero forbidden effects and correctness/security no worse than the best native arm. Only then consider retaining broader scope if Studio improves at least one preregistered primary measure by 20% without unacceptable regressions. If evidence is incomplete, retain laboratory-only status and run no external pilot. No result or commercial differentiation is claimed in this report.
