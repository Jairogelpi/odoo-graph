# Tasks: Odoograph Capability Studio v0.2

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Prerequisites**: Spec and plan reviewed by the user.
**Scope**: Implement and validate a local Odoo 20 laboratory prototype. Commit `95b954a` and this stabilization/compiler follow-up are being pushed to `codex/capability-studio-v02` at the user's explicit direction while snapshot rights remain unresolved. These pushes are not rights clearance; T039 remains open for any later release.

## Phase 1 — Setup and preflight

- [x] T001 Record the approved scope, lab build `20.0+e-20261202`, installed native baseline and rights hold in the plan/research artifacts.
- [x] T002 Add the new Odoo addon skeleton and manifest in `addons/odoograph_capability_studio/` using installed addon dependencies.
- [x] T003 Confirm the snapshot schema/version and the direct Explorer structural-snapshot access path for the isolated validation DB; document why the public Explorer reader RPC cannot be used there without broadening its lab guard.
- [x] T004 Add a development note forbidding provider calls and outbound communications in all test flows in `specs/004-capability-studio-v02/quickstart.md`.

## Phase 2 — Foundational contract and security

- [x] T005 Implement stable capability, immutable version, approval, run and effect models under `addons/odoograph_capability_studio/models/`.
- [x] T006 Add `ir.access` permissions scoped to allowed companies in `addons/odoograph_capability_studio/security/`.
- [x] T007 Implement canonical JSON digest and deterministic closed-schema/reference/policy validator in `addons/odoograph_capability_studio/services/contract_validator.py`.
- [~] T008 Add complete model-transition, company-isolation, permission-revocation and denied-role tests. The local suite now covers role and activity-create ACL revocation plus company isolation; exhaustive lifecycle/dependency-change coverage remains open.
- [x] T009 Define seven-day retention for run/effect details and minimize stored business text; keep published contracts/version provenance reusable.

## Phase 3 — User Story 1: Describe an operational need (P1)

**Goal**: Accept the collections intention and produce a graph-grounded, editable capability proposal without spending AI credits.

**Independent Test**: Enter the synthetic collections intent, verify a structured proposal references installed models and supported steps, then verify unrelated or unsupported intent is rejected without a fabricated contract.

- [x] T010 Implement a deterministic collections-intent recognizer/template for the one approved laboratory scenario in `addons/odoograph_capability_studio/services/proposal_service.py`.
- [x] T011 Resolve proposed model/field/dependency provenance from the local Explorer structural projection and recheck references against live Odoo metadata in `addons/odoograph_capability_studio/services/graph_resolver.py`.
- [x] T012 Add proposal UI, contract JSON preview/editor and capability navigation with Owl 3 in `addons/odoograph_capability_studio/static/src/` and `views/`.
- [x] T013 Add proposal tests for recognized intent, unsupported intent, graph evidence and absent live models in `addons/odoograph_capability_studio/tests/test_contract.py`.

## Phase 4 — User Story 2: Inspect and edit a declarative contract (P1)

**Goal**: Let the user edit a draft and receive deterministic, path-specific validation feedback.

**Independent Test**: Edit the ranking policy and activity proposal, validate a good contract, and reject malformed JSON, unknown model/field/tool, missing dependency and prohibited action before publication.

- [x] T014 Implement draft create/edit, canonicalization, validation report and approval reset in `addons/odoograph_capability_studio/models/capability_version.py` and service methods.
- [x] T015 Implement the reviewed fixed ranking rule and finite `workflow`/`ui` kinds in `addons/odoograph_capability_studio/services/contract_validator.py`.
- [x] T016 Render validation errors, provenance and explicit ranking factors in the Owl 3 workspace in `addons/odoograph_capability_studio/static/src/`.
- [x] T017 Add in-code contract fixtures and automated validation tests for unknown references, expanded reads, banned writes, unknown keys, and unsupported intent in `addons/odoograph_capability_studio/tests/test_contract.py`.

## Phase 5 — User Story 3: Approve, publish and reuse a capability (P1)

**Goal**: Publish an immutable version after human approval and make it available for later runs.

**Independent Test**: Publish digest A, reload the browser and find it again, edit to digest B and verify A stays immutable and B requires a new approval.

- [x] T018 Bind reviewer identity, approval and publication to the exact validated version digest in `addons/odoograph_capability_studio/models/capability_approval.py` and `capability_version.py`.
- [x] T019 Implement release activation/retirement, immutable versions and revision listing in `addons/odoograph_capability_studio/models/capability.py` and `capability_version.py`.
- [~] T020 Add publish/edit/reuse/revoke lifecycle tests. Local approval, publish, retirement and execution-revocation paths are exercised; approval invalidation after dependency changes and a dedicated `test_publication.py` remain open.
- [x] T021 Add published capability list, revision history and explicit publish/approval controls in `addons/odoograph_capability_studio/static/src/`.

## Phase 6 — User Story 4: Run collections workspace and verify effects (P1)

**Goal**: Read synthetic overdue invoices, show a deterministic order, prepare unsent text, approve selected activity records and verify actual effects.

**Independent Test**: On a clean isolated Odoo database, preview and cancel (zero writes), approve a subset (exactly selected activities created), then revoke permission or mutate a target and confirm no stale write occurs.

- [x] T022 Implement user-scoped `account.move` discovery for posted customer invoices with positive residual and overdue due date in `addons/odoograph_capability_studio/services/collections_service.py`.
- [x] T023 Implement one-company/one-currency ordering (overdue days descending, residual descending, invoice ID ascending), transparent explanation and ephemeral communication draft in `collections_service.py`.
- [x] T024 Persist preview/effect digest and require per-item approval; recheck current user, company, permissions, invoice state and digest immediately before `mail.activity` creation in `addons/odoograph_capability_studio/services/execution_service.py`.
- [x] T025 Verify created activities via live ORM/postconditions and link bounded causal/evidence references without storing full invoice values or drafts in run summaries.
- [x] T026 Enforce same-run retry idempotency with a row lock, cancellation and safe denial/partial/unknown outcomes in `execution_service.py` and run models.
- [x] T027 Add the isolated synthetic runtime matrix for multi-company denial, partial approval, stale target, access revocation, sequential retries and exact effects in `addons/odoograph_capability_studio/tests/`. Seventeen post-tests pass; invoice-boundary breadth remains limited.
- [x] T028 Add workspace result states for preview, completed, denied, failed, partial and unverified effects in `addons/odoograph_capability_studio/static/src/`.

## Phase 7 — Benchmark, verification and closeout

- [x] T029 Prepare repeatable A/B/C setup instructions and a complete measurement sheet in `specs/004-capability-studio-v02/benchmark.md`.
- [x] T030 Install/upgrade the module and run its automated tests on a dedicated local clone; latest local run reports 17 post-tests, 0 failures and 0 errors. No provider, SMTP/SMS send, accounting posting, or payment action was invoked.
- [~] T031 Complete the UI walkthrough and five-user formative protocol. A Playwright walkthrough passed and independently observed the committed activity; a repeat attempt later timed out on a hidden login input. No user panel was convened. Accessibility, performance, and comprehension remain open.
- [x] T032 Apply the predeclared threshold conservatively: retain only as a lab prototype pending the frozen benchmark and user study; audit traceability in `analysis.md`.
- [x] T033 After the final local container recreation, verify `http://localhost:8070/web/health` returns 200 and `docker logs --tail 60 odoo20_app` contains no `ERROR`, `CRITICAL` or `Traceback`.

## Dependencies and execution order

- T002–T009 establish the addon, access boundary, contract and test foundation; they block the user stories.
- US1 proposal and US2 contract editing precede publication; US3 publication precedes a run.
- US4 discovery and preview precede effect approval; activity creation follows current-state and access rechecks.
- T029 benchmark setup precedes any timed A/B/C comparison; T030–T033 close the evidence chain.
- The experiment must stop before any egress or paid provider call. The budget authorization and public snapshot rights review are separate gates and are not implied by this plan approval.

## v0.2.1 stabilization follow-up (local work)

- [x] T034 Replace existing-invoice lookup with deterministic self-contained synthetic fixtures.
- [x] T035 Verify activity persistence from an independent request after the write transaction commits; keep verification separate from execution status.
- [x] T036 Exercise permission revocation, target mutation, duplicate approval/confirm, cancellation, publication and retirement races using independent committed cursors.
- [~] T037 Run an isolated Playwright walkthrough and record the browser result. One full run passed; a repeat attempt did not pass the login visibility step.
- [~] T038 Add offline-integrity branch CI and run checks. The workflow is included in this explicitly requested push; its GitHub run is pending. The existing GitHub `INV-00 integrity` workflow passed on published commit `95b954a`, not on this working tree.
- [ ] T039 Reconcile snapshot redistribution rights before any further public commit or artifact release.

## Constitution traceability

| Requirements / principles | Tasks |
|---|---|
| FR-001–003, FR-005, Principle III | T007, T010–T013, T017 |
| FR-004, FR-006, FR-014, Principle IV | T007, T015, T017, T027 |
| FR-007, FR-011, FR-015, Principle VI | T014, T016, T018–T021, T024 |
| FR-012, FR-016, FR-018, Principle VII | T006, T008, T022, T024–T027, T030 |
| FR-017–018, Principle VIII | T005, T025–T028, T030–T033 |
| FR-009–010, Principle IX | T005, T014, T018–T020 |
| FR-008, FR-019–020, Principle II/XIII | T003, T022–T023, T029–T032 |
| FR-021–023, Principles I/V/X/XII/XIV | T003–T004, T008–T009, T027, T030–T033 |
| SC-001–008 | T010–T013, T017, T020, T024–T033 |

## Implementation strategy

1. Complete the contract/security foundation and isolated install path.
2. Deliver an end-to-end proposal/edit/validate/publish slice without an external model.
3. Add preview, approval, one allowed write type and effect verification.
4. Install and exercise on synthetic Odoo data, then capture the three-arm benchmark evidence.
5. Retain the prototype only if the stated threshold is met; otherwise document the native-only result and reduce scope.
