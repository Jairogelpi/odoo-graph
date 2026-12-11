# Tasks: Capability Compiler v0.3

Status labels: `[ ]` not started, `[~]` in progress, `[x]` evidenced complete. No task is marked complete without a linked artifact or test result.

## A. Capability Studio v0.2.1 stabilization

- [x] A01 Replace existing-invoice lookup with deterministic synthetic invoice fixtures.
- [x] A02 Test exact subset approval, target mutation, access revocation and multi-company denial.
- [~] A03 Add separate-request post-commit activity witness and negative witnesses for outbound mail, SMS, accounting and payment effects. Activity/mail/SMS/account-move witnesses pass; payment-table-wide observation remains open.
- [x] A04 Add concurrent confirm/retry/cancel/retire requests with separate cursors and assert single-effect/no-effect invariants.
- [~] A05 Add isolated Playwright walkthrough for draft, validation, publication, preview, approval and result verification. One full walkthrough passed; repeatability failed at login visibility.
- [x] A06 Add the local runner procedure and machine-readable evidence report; Enterprise image/data remain outside public CI.
- [x] A07 Refresh v0.2 tasks and validation report with commit `95b954a`, branch/CI state and honest coverage.

## B. Compiler specification and pure compiler

- [x] B01 Draft language goals, non-goals, stages, primitives, threat boundaries and acceptance gates in `spec.md`.
- [x] B02 Draft closed structural IR schema v1 in `ir-v1.schema.json`.
- [x] B03 Define delivery boundaries, risk controls and exit criteria in `plan.md`.
- [x] B04 Freeze source/IR v1 semantics: typed finite predicates, direct model fields, explicit bindings, derived dependencies and canonical digest rules (`spec.md`, both schemas and conformance examples).
- [x] B05 Implement bounded parser, duplicate-key rejection and canonical serialization in a pure-Python package (`compiler_core/parser.py`, `canonical.py`; 18 offline tests pass).
- [x] B06 Implement type checker, dependency resolver, cycle detection and deterministic topological ordering (`compiler_core/compiler.py`, `typesys.py`; offline conformance tests pass).
- [x] B07 Implement closed seven-primitive registry and pure interpreter with fake adapters (`compiler_core/compiler.py`, `interpreter.py`; offline conformance tests pass).
- [x] B08 Implement Odoo resolver/read adapter with live ORM/access checks (`services/compiler_adapter.py`, `tests/test_compiler_adapter.py`; local Odoo 20 module tests pass).
- [x] B09 Compile and interpret the read-only collections contract with the generic interpreter (offline fixture and live Odoo adapter smoke test). Inventory and CRM remain gated on B10.
- [ ] B10 Seal held-out need and evaluator rubric before inventory/CRM implementation; preserve custodian-only answer.
- [ ] B11 Run held-out evaluation and count scenario-specific changes; report failures and unknowns.
- [ ] B12 Integrate causal evidence and independent post-commit verification before enabling any write primitive.
- [ ] B13 Specify Living UI descriptors and implement only after compiler contract stabilizes.
- [ ] B14 Keep all derived Enterprise artifacts local until rights clearance is recorded.

## Gates

Gate A: no effectful execution enabled until A01–A06 pass. Gate B: collections only until B09 is complete; no inventory/CRM claims. Gate C: no inventory/CRM work until user-custodian supplies the held-out seal; no generalization claim before B10–B11. Gate D: no public release before B14 is cleared by an authorized rights decision.
