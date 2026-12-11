# Implementation Plan: Odoograph Capability Studio v0.2

**Branch**: `codex/capability-studio-v02` | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

## Summary

Turn a collections intention into a persistent Odoo capability whose declarative contract can be edited, deterministically validated, approved, published as an immutable revision, run by an authorized user and checked against observed Odoo effects. The capability layer should reuse `ai.agent`, `ai.skill`, AI-enabled server actions, `account_followup`, the Explorer graph and causal/evidence capture where they pass the contract and security checks.

The collections workflow already has strong native coverage: the installed `account_followup` module supports overdue follow-up levels, email/SMS settings and activity creation, and Odoo provides Aged Receivable. Therefore the custom feature proceeds only if its end-to-end capability lifecycle demonstrates a measured advantage over both conventional Odoo and an equivalently configured native AI agent. If it cannot meet the pre-registered comparison threshold, narrow or stop the custom collections functionality.

The user approved this plan for local implementation and deployment on an isolated laboratory clone. That approval does not authorize real communication or clear the separate public redistribution rights review.

## Technical Context

**Language/Version**: Python 3.14; JavaScript/TypeScript-free Owl 3 (Odoo 20 web client); XML/QWeb.
**Primary Dependencies**: Odoo 20 Enterprise (`ai`, `account`, `account_followup`, `account_reports`, `base_automation`, `mail`, `web`), `odoograph_causal_lab`, `odoograph_explorer`; no new Python/JS package planned.
**Storage**: Existing PostgreSQL 17 database and Odoo ORM. Capability versions and approvals are persistent; run details are bounded/minimized.
**Testing**: Odoo module install/upgrade and model tests on an isolated DB clone; contract validator tests; visual walkthrough attempted but blocked by the connected browser remaining at `about:blank`. See [validation-report.md](validation-report.md).
**Target Platform**: Local Odoo 20 Enterprise Docker laboratory only. No compatibility claim for other versions, Odoo Online or Odoo.sh.
**Project Type**: Odoo addon inside the existing Odoograph repository.
**Performance Goals**: Measure resource and latency for the frozen laboratory workload; set production targets only after representative baselines.
**Constraints**: No real customer records, outbound communications, financial writes, generated executable code, implicit privilege elevation or external AI spend without a separately approved budget. All live writes in the pilot create only approved `mail.activity` records.
**Scale/Scope**: One collections workflow; one operating company and currency for ranking; 24 synthetic invoice cases plus isolated cross-company and boundary cases; at least five representative users for formative comprehension.

## Constitution Check

### Initial check — before Phase 0 research

Status uses the constitution's permitted `pending` state because the specification alone did not yet provide source evidence for these checks. This is the recorded pre-research gate; source evidence and the decision made from it are in [research.md](research.md).

| Principle | Initial status | Specification trace | Required evidence / owner task |
|---|---|---|---|
| I. Research before implementation | Pending | FR-008, FR-019–023 | Inspect the live Odoo 20 source and compare native collections/AI alternatives; R-01. |
| II. Native Odoo foundation | Pending | FR-008, FR-019 | Inventory native agents, skills, actions, follow-up, UI and permissions; R-01/R-02. |
| III. Structured knowledge | Pending | FR-002–005, FR-018 | Define provenance-bearing graph references and live freshness checks; D-01. |
| IV. Determinism before AI | Pending | FR-004–006, FR-014 | Define LLM-independent schema/reference/policy validation; D-02. |
| V. AI efficiency | Pending | FR-001, FR-006, FR-020 | Measure an LLM-free baseline and any model use/cost before comparing; R-03. |
| VI. Human control | Pending | FR-007, FR-011, FR-015 | Bind publication and effect approval to exact immutable contract/data digests; D-03. |
| VII. Security by design | Pending | FR-012, FR-016, FR-018 | Specify effective-user/company checks, denial defaults and prohibited writes; D-03. |
| VIII. Traceability | Pending | FR-017–018 | Distinguish proposal, approval, attempt, persistence and verified effect; D-04. |
| IX. Versioning and recovery | Pending | FR-010–011 | Define immutable revisions, activation/retirement and safe restoration; D-01/D-03. |
| X. Excellent user experience | Pending | FR-007, FR-022, SC-008 | Specify reviewable workspace and formative accessibility/comprehension evidence; R-04. |
| XI. Interoperability and extension | Pending | FR-002, FR-005, FR-008 | Version the contract and permit only declared native component references; D-02. |
| XII. Engineering quality | Pending | FR-004, FR-012, FR-017, SC-002–006 | Plan contract, integration, security and failure-mode checks; T phase after plan approval. |
| XIII. Business value and differentiation | Pending | FR-019–020, SC-007 | Compare the three arms on a frozen dataset and preregister a decision threshold; R-03. |
| XIV. Spec-driven development | Pending | All requirements and criteria | Preserve requirement-to-contract-to-task-to-evidence traceability and gates; tasks phase. |

### Final check — after Phase 1 design

| Principle | Design status | Evidence in design | Verification still required and phase |
|---|---|---|---|
| I. Research before implementation | Conformant for this bounded design; later source changes pending | [research.md](research.md) records local build, installed module versions, hashes, official docs and bounded negative findings. | Recheck build/source compatibility before implementation and capture reproducible lab preflight; Phase 2 T001–T004. |
| II. Native Odoo foundation | Conformant for this design; runtime compatibility pending | Native `account_followup`, agents, skills, tools, actions and access are benchmark arms or allow-listed references; core is not modified. | Prove same Odoo build and compare relevant native behavior; Phase 2 T005–T010. |
| III. Structured knowledge | Conformant for the proposed contract; graph freshness pending | `data-model.md` and schema require source/version/evidence and live ORM checks. | Stale/partial/unknown graph cases; Phase 2 T014–T018. |
| IV. Determinism before AI | Conformant for the proposed validation boundary | `capability-v1.schema.json` + workflow contract define validators without LLM. | Run invalid and model-free fixtures; Phase 2 T014–T017. |
| V. AI efficiency | Pending measurement | The design requires provider-free operation and comparison; no IAP call is assumed. | Measure zero-model baseline, then only an approved same-provider AI arm; Phase 2 T005/T024–T027. |
| VI. Human control | Conformant in design | Separate publication approval and per-effect run approval bind to exact digests. | Stale digest, edit/revoke and rejection scenarios; Phase 2 T019–T023. |
| VII. Security by design | Conformant in design; execution proof pending | User/company identities, denial by default and prohibited writes are explicit; no `sudo` business execution. | Cross-company, permission revocation and untrusted-content scenarios; Phase 2 T019–T023. |
| VIII. Traceability | Conformant in design; observed effects pending | Execution/effect/evidence entities distinguish proposal, attempt and committed/unknown effects. | Verify commit, denial, partial failure and rollback against Odoo; Phase 2 T019–T023. |
| IX. Versioning and recovery | Conformant in design; recovery proof pending | Published revisions are immutable; edits create drafts; previous valid release can be reactivated without claiming reversal of business effects. | Prove immutable version, digest approval and release reactivation; Phase 2 T011–T013/T019–T023. |
| X. User experience | Pending accessibility and user evidence | `quickstart.md` describes an editable, preview-first Odoo workspace and five-user formative session. | Keyboard/contrast/screen-reader review and user session; Phase 2 T028–T030. |
| XI. Interoperability and extension | Conformant in design | Versioned JSON contract references stable model/field/native identifiers and allow-listed UI/step types. | Contract evolution and removed reference cases; Phase 2 T014–T018. |
| XII. Engineering quality | Pending implementation evidence | Plan calls for isolated Odoo install, deterministic fixtures, integration, authorization and failure checks. | Install/upgrade, idempotency, concurrency, partial failure and performance evidence; Phase 2 T001–T030. |
| XIII. Business value and differentiation | Pending benchmark outcome | A/B/C protocol and provisional 20% threshold are in [research.md](research.md); no novelty claim is made. | Execute preregistered comparison and retain/reduce/stop decision; Phase 2 T005–T010/T024–T030. |
| XIV. Spec-driven development | Conformant for the current planning artifacts; task gate pending | This spec, this plan, research, data model, JSON schema, workflow and quickstart map to T001–T030. | Generate and audit tasks only after plan review; verify requirement/criterion traceability before implementation. |

**Gate result**: The design is reviewable and has no known constitutional exception. V. and X. remain pending evidence; they do not justify bypassing measurement or user evaluation. Principle XIII is a stop/reduce gate: if the three-arm benchmark misses the proposed threshold or regresses safety/correctness, do not expand Studio as a differentiated collections feature.

## Architecture and Design Decisions

1. **Keep the capability layer narrow.** Add a persistent capability identity, immutable revision, approval and run/effect records. Do not build a generic agent framework, code generator, workflow DSL or new graph database.
2. **Use a declarative, closed contract.** The contract schema in `contracts/capability-v1.schema.json` uses explicit allow-listed step and UI component kinds. The Python validator checks structure, graph/ORM references, dependencies, Odoo build compatibility, policy and permission envelope without an LLM. Reject unknown keys and step kinds.
3. **Reuse Odoo's native execution components.** Reference compatible agents, skills and AI-enabled actions by stable database/XML identifiers. For collections reads, query `account.move` under the invoking user's environment. For writes, create only individually approved `mail.activity` records. Do not invoke configured email/SMS actions in the pilot.
4. **Keep publication approval distinct from run approval.** Publication approves the exact validated contract digest. A later write preview requires an itemized approval bound to the selected effects and relevant current-state digest. Recheck user access and state just before each write.
5. **Treat Odoo as authoritative.** Graph evidence proposes and explains references. At validation and execution, inspect live registry/ORM metadata; at execution, check user/company access and current records. Do not trust a stale graph or generated contract as authorization.
6. **Reuse causal evidence.** Link each run and effect to the existing causal capture/evidence mechanism. The run summary distinguishes committed, denied, failed, partial and unverified outcomes. Avoid storing full invoice text or communication bodies in durable run evidence.
7. **Build the collections workspace with native Odoo navigation and Owl 3.** Use an Odoo action, menu and Owl component for contract review, ranking, draft communication and effect approval. Follow the Odoo 20 Owl 3 rules in the local `odoo-20` skill. Use existing JSON-RPC/service boundaries unless research finds a specific need for another endpoint.
8. **Separate benchmark setups.** A uses installed `account_followup` and Aged Receivable with egress disabled; B uses an Odoo-native agent/skill with a reviewed read/tool allow-list; C uses the proposed Studio. All three receive the same frozen policy and dataset. Do not spend IAP credits without explicit approval.
9. **Keep the source snapshot local.** The current Explorer RPC is hard-limited to `inv00_lab` and its reader group, so it cannot serve the separate validation database. Reuse its in-process sanitized `structural_snapshot()` projection only behind the Capability Studio access check, and validate live metadata under the caller's user. Do not broaden Explorer's RPC/database guard, copy the graph into the new addon, or publish it until rights are cleared.

### Proposed entities and lifecycle

- `odoograph.capability`: stable identity, owner, name, active release pointer and access scope.
- `odoograph.capability.version`: sequential revision, schema version, immutable contract JSON/digest after approval, validation result, compatibility and state.
- `odoograph.capability.approval`: actor, version digest, decision, time, scope and optional reason.
- `odoograph.capability.run`: actor/company, version, bounded input fingerprint, request key, timestamps, status, summary and verification classification.
- `odoograph.capability.run.effect`: proposed/approved/attempted outcome per target, with before/after references and evidence link.

Lifecycle: `draft → validated → approved → published → retired`. Editing creates a fresh `draft`; it never mutates a published version. Run states and effect states are separate from publication states. Reactivating an older published capability version restores configuration, not past financial effects.

### Implemented source structure

```text
addons/odoograph_capability_studio/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── capability.py
│   ├── capability_version.py
│   ├── capability_run.py
│   └── capability_effect.py
├── services/
│   ├── contract_validator.py
│   ├── graph_resolver.py
│   ├── proposal_service.py
│   └── execution_service.py
├── security/access.xml
├── views/                 # menus, forms, actions
├── static/src/            # Owl 3 workspace and templates
└── tests/                 # Odoo model/contract tests on isolated DB
```

The user approved this plan and asked to continue through the Spec Kit tasks. The source addon and tests are implemented locally; retain the local-only rights hold.

## Benchmark Protocol and Decision Rule

Use the frozen 24-case synthetic dataset specified in `research.md`, one company/currency for ranking and a second company only for isolation denial. Before timed runs, have an accounting user confirm the ranking rule: overdue days descending, residual in the single base currency descending, then stable invoice identifier ascending. Confirm correct inclusion fields against `account.move` at the live build. Disable email/SMS integrations for all arms.

For each arm, run equivalent creation/setup, review, first execution, repeat execution and one later rule modification. Record task time, intervention count, item-level accuracy, exact approved activity effects, unauthorized effect attempts, resource/latency measures, comprehension task results and user comments. Randomize arm order and keep the task script fixed. Use at least five representative users for formative comprehension; this sample is not a market study.

**Provisional retain/reduce/stop threshold**: retain the Studio lifecycle for further prototyping only if C has zero prohibited outbound/financial effects and no worse correctness/security than the better baseline, and improves at least one of creation/revision/reuse time, intervention count or user comprehension by 20% or more on the predeclared representative tasks. Otherwise keep or improve the native Odoo approach and reduce/stop the custom collections feature. Record baseline values before the first C result is inspected; if the dataset or policy changes, rerun all arms.

## Project Structure

### Documentation (this feature)

```text
specs/004-capability-studio-v02/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── capability-v1.schema.json
    └── capability-workflow.md
```

### Source code (as-built)

```text
addons/odoograph_capability_studio/
├── models/
├── services/
├── security/
├── views/
├── static/src/
└── tests/
```

**Structure decision**: One versioned Odoo addon inside the existing `addons/` tree, with ORM models, deterministic services and Owl 3 UI. Use the existing PostgreSQL/Odoo runtime and causal evidence. Do not add a standalone service or third-party framework.

## Complexity Tracking

| Violation or complexity | Why it is needed | Simpler alternative rejected because |
|---|---|---|
| Capability, immutable revision, approval and run/effect records | The experiment specifically measures permanent reuse, version-bound approval and verified effects. | `account_followup`, `ai.agent` and `base.automation` already cover baseline follow-up/execution, but inspected native models did not expose one reviewed versioned contract and capability lifecycle. Stop if broader inspection or the benchmark disproves this gap/value. |
| Custom Owl workspace | Users need a contract editor, prioritized invoice workspace and per-effect preview/approval. | Native follow-up and AI chat do not present this combined intent-to-published-capability lifecycle in the inspected configuration. Reuse native views/actions and keep the custom component bounded. |
| Local deterministic workflow interpreter | The contract needs a safe allow-list and LLM-independent validation/execution. | Arbitrary generated Python or general workflow engines expand the attack and maintenance surface. Interpret only the finite contract step set. |

## Plan Gate

**Status**: Approved by the user before task generation.
The approved boundaries are the `account_followup` baseline, no provider/egress calls, no financial writes, and a 20% decision threshold only after all three arms have comparable evidence.
