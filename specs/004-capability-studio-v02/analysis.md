# Spec Kit analysis — Capability Studio v0.2

## Scope and evidence

The approved specification describes a local Odoo 20 laboratory prototype for a deterministic collections contract, with human approval and no external communication or financial writes. The implementation uses native Odoo ORM, access checks, `ir.access`, `account_followup`/`ai` dependencies, and a bounded Owl client. Full traceability is in [tasks.md](tasks.md); test and deployment evidence is in [validation-report.md](validation-report.md); benchmark protocol and missing results are in [benchmark.md](benchmark.md).

## Requirement-to-evidence review

- FR-001–007: deterministic proposal, contract editor and closed-schema validation implemented; service tests pass. No LLM is called.
- FR-008: native baseline was investigated and documented in [research.md](research.md); comparative fit remains unmeasured.
- FR-009–011: persistent capability/version/approval models and digest-bound publication implemented. End-to-end lifecycle regression tests remain incomplete.
- FR-012–018: current-user access checks, company-scoped `ir.access`, per-item effect approval, stale invoice digest checks, activity postcondition, bounded summaries and seven-day run/effect retention implemented. Full access, multi-company, concurrency and failure matrix remains untested.
- FR-019–020: protocol and all measurement fields exist in [benchmark.md](benchmark.md); no A/B/C values or user-study results are available.
- FR-021–023: local synthetic validation clone used; no provider/outbound calls; Enterprise-derived snapshot publication stays held.

## Constitution and quality review

The implementation remains deterministic and deny-by-default for unsupported intents, model/field/tool references, read expansion, prohibited financial writes and stale invoice state. The runtime has no outbound send call or accounting mutation path in its allow-list. The activity text displayed to the user is regenerated from the current invoice and used as the activity note; invoice and partner names are included in the before-state digest. A row lock serializes repeated confirmation of the same run.

## Decision

Keep the artifact as an **internal laboratory prototype only**. The success threshold cannot be assessed without the frozen scenario and comparative user measurements. Do not start an external pilot, incur IAP/provider spend, or claim performance/commercial differentiation. Complete the remaining lifecycle/runtime integration tests and visual/user evaluation before expanding scope. The user has now explicitly instructed pushing this branch despite the unresolved Enterprise snapshot rights review; record this as an override of the earlier local-only hold, not as rights clearance.
