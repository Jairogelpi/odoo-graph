# Feature Specification: Odoograph Capability Studio v0.2

**Feature Branch**: `004-capability-studio-v02`
**Created**: 2026-12-11
**Status**: Approved for local laboratory implementation; A/B/C benchmark and user study remain pending.
**Input**: Turn a business intention into a permanent, editable, reusable and verifiable Odoo capability.
**Constitutional basis**: Odoograph Constitution v1.0.0 (ratified 2026-12-10). This draft derives requirements from Principles I–XIV, with particular gates for native Odoo reuse, structured knowledge, deterministic validation, human control, least privilege, traceability, versioning, accessibility, measurable differentiation, real Odoo evidence and spec-to-task traceability.

**Native capability observation (verified in research)**: Odoo 20 source in the laboratory contains persistent `ai.agent` and `ai.skill` records, skill-to-server-action tools, configured allowed subagents, `base.automation`, `ir.access`, and `ai.session` execution state. The inspected primitives do not by themselves provide one user-owned, versioned business capability spanning objective, inputs, data/dependencies, tools, policy, workflow, interface and verification; the comparative value remains to be measured.

## User Scenarios & Testing

### User Story 1 — Describe an operational need (Priority: P1)

An internal Odoo user describes a recurring business need in natural language and receives a structured capability proposal grounded in the live Odoo model graph and the native capabilities installed in this database.

**Why this priority**: Without a usable proposal flow, Capability Studio does not transform an intention into a capability.

**Independent Test**: With a synthetic Odoo dataset and a fixed intent, produce a proposal whose models, fields, dependencies and allowed actions all resolve against the declared Odoo version and current database.

**Acceptance Scenarios**:

1. **Given** the lab database and synthetic overdue invoices, **When** an authorized user enters the collections intent, **Then** Studio proposes discovery, transparent prioritization, draft communications, human approval, activity creation and result verification.
2. **Given** the graph lacks a required model, field or native capability, **When** a proposal references it, **Then** Studio labels the gap as unknown or unsupported and does not invent a valid reference.
3. **Given** the proposal generator is unavailable, **When** the user supplies a complete valid structured proposal, **Then** deterministic validation and the rest of the workflow remain usable without an LLM.

### User Story 2 — Inspect and edit a declarative contract (Priority: P1)

The user inspects and edits the proposed objective, inputs, data, dependencies, tools, permissions, workflow, interface, expected results and verification criteria before any publication.

**Why this priority**: The user must understand and control what the capability will do; a chat answer or opaque automation is not sufficient.

**Independent Test**: Edit one field, dependency, ranking rule and approval step, then verify the preview and validation report reflect exactly those edits.

**Acceptance Scenarios**:

1. **Given** a proposed capability, **When** the user opens its contract, **Then** the interface distinguishes inferred facts, declared policies, unresolved assumptions and unsupported elements with provenance.
2. **Given** an invalid model, field, dependency, tool, permission or workflow transition, **When** the user validates the draft, **Then** the deterministic validator rejects it with a location-specific reason before publication or execution.
3. **Given** a capability that would send a communication, post accounting entries, register a payment or exceed the user's effective access, **When** the draft is validated, **Then** it is rejected for this v0.2 pilot.

### User Story 3 — Approve, publish and reuse a capability (Priority: P1)

The user approves a validated version, publishes it as a persistent Odoo capability, and runs it again later without reconstructing the procedure from the conversation.

**Why this priority**: Persistence and reuse distinguish an operational capability from an agent response or one-off automation.

**Independent Test**: Publish a validated capability, end the browser session, return as an authorized user, run the same published version again, and show that its identifier and configuration are unchanged.

**Acceptance Scenarios**:

1. **Given** a valid draft, **When** its owner reviews and approves the exact version, **Then** that version becomes publishable and records who approved it and which contract digest was reviewed.
2. **Given** a published version, **When** a user edits it, **Then** Studio creates a new draft version and preserves the published version and its past execution records.
3. **Given** a capability published by an authorized user, **When** another user without the required model or company access attempts to run it, **Then** Odoo denies the operation under that user's effective identity and records a denied outcome without leaking protected data.

### User Story 4 — Run the collections workspace and verify effects (Priority: P1)

An authorized accounting user reviews overdue invoices and a transparent priority order, prepares unsent communications, selects proposed activities, approves their creation, and verifies the resulting Odoo records.

**Why this priority**: This is the first end-to-end business case and tests the contract, UI, approval, execution and verification together.

**Independent Test**: On a frozen synthetic dataset in an isolated Odoo database, execute once with no approval, once after partial approval and once after approval with access revoked; compare proposed and actual effects.

**Acceptance Scenarios**:

1. **Given** posted customer invoices with a positive residual and a due date before the selected business date, **When** the run starts, **Then** the workspace lists only invoices matching the approved rule, with customer, residual, overdue days and provenance.
2. **Given** a fixed transparent prioritization policy, **When** the same contract version runs against unchanged data, **Then** ranking and tie-break order are deterministic and reproducible.
3. **Given** draft communication text and proposed follow-up activities, **When** the user approves only a subset of activities, **Then** exactly that subset is created as `mail.activity` records and each record links to the intended customer or invoice.
4. **Given** no approval, a stale approval, or an access revocation before execution, **When** a write is requested, **Then** no activity is created and the result explains whether it was denied, rejected as stale or not attempted.
5. **Given** any run, **When** verification completes, **Then** Studio reports confirmed, absent, partial or unknown effects separately from agent completion and retains the capability version, actor, inputs, evidence references and result summary.

## Edge Cases

- No overdue invoices, a fully paid invoice, a draft invoice, a credit note or an invoice without a due date.
- Invoice due dates at a timezone or business-date boundary; deterministic ranking ties.
- Customer or invoice deleted, merged, reassigned or changed after preview and before approval.
- Multi-company records outside the user's active/allowed companies.
- User access or group membership changes between preview and execution.
- Invalid, removed or version-incompatible graph references; stale or incomplete graph evidence.
- A valid contract with a missing native tool, disabled agent, missing dependency or unsupported accommodation.
- Partial failure during activity creation, repeated request, retry, concurrent run or duplicate approval.
- An edited draft differs from the approved digest, or a published version's dependency changes.
- LLM unavailable, malformed output, prompt injection in invoice/customer content, or model output proposing a prohibited action.
- User cancels after preview or after approving only some proposed actions.

## Requirements

### Functional Requirements

- **FR-001**: Studio MUST accept a natural-language business intention and produce a human-readable proposal plus a structured contract.
- **FR-002**: The initial contract MUST be versioned and include objective, inputs, models and fields, dependencies, agents and tools, workflow, permissions and constraints, human interventions, UI components, expected results, verification criteria, provenance, compatibility and publication state.
- **FR-003**: The initial contract MUST implement the proposed dimensions (C=(G,I,D,T,P,W,U,V)); each dimension MUST have a documented schema and validation rule.
- **FR-004**: A deterministic validator MUST verify the contract schema, model and field references, dependency closure, allow-listed tools and UI components, workflow transitions, policy constraints and compatibility with the current Odoo version without calling an LLM.
- **FR-005**: The Odoo semantic graph MUST inform reference discovery and provenance; live ORM metadata and effective permissions MUST be rechecked where graph freshness or access could affect a decision.
- **FR-006**: LLM output MAY draft or explain a proposal but MUST NOT grant permissions, authorize execution or be the sole evidence of validity.
- **FR-007**: Users MUST be able to inspect and edit every supported proposal element and see unresolved assumptions, provenance, validation errors and proposed effects before approval.
- **FR-008**: Studio MUST reuse compatible native Odoo agents, skills, AI tools, server actions, automations, views and permission mechanisms where investigation confirms they meet the contract. Studio MUST document any value that cannot be obtained natively and MUST NOT reimplement overlapping mechanisms without justification.
- **FR-009**: A published capability MUST be a persistent Odoo artifact that can be located and run again independently of the creating chat or request.
- **FR-010**: Published versions MUST remain immutable; editing MUST create a new draft version. Publication and execution MUST record the version identifier and reviewed contract digest.
- **FR-011**: Publication MUST require an explicit authorized human approval of the exact validated version. A material edit or dependency/policy change MUST invalidate the approval.
- **FR-012**: Every execution MUST run under the initiating Odoo user's effective identity and current company/model permissions. The runtime MUST deny by default on a material validation or authorization uncertainty and MUST NOT rely on `sudo` to perform business actions.
- **FR-013**: The v0.2 collections capability MUST identify posted customer invoices with positive residuals that are overdue under an explicit business date and approved rule; it MUST show the customer and outstanding amount.
- **FR-014**: Collections prioritization MUST use an explicit, deterministic, reviewable rule with deterministic tie-breaks. The user must approve the rule before the benchmark; no hidden model-generated risk score is allowed.
- **FR-015**: The workspace MUST prepare communication drafts without sending them and MUST propose follow-up activities. Creating activities MUST require approval of the displayed items and content.
- **FR-016**: This pilot MUST NOT send real communications, create accounting moves, register or reconcile payments, or change invoice/customer financial data.
- **FR-017**: The runtime MUST distinguish proposed, approved, attempted, committed, denied, failed, partial and unverified effects. Verification MUST inspect the bounded Odoo state relevant to the approved action and retain evidence references.
- **FR-018**: Capability definitions, versions, approvals and run summaries MUST retain provenance and actor identifiers with data-minimizing payloads; access MUST be restricted by Odoo permissions and company scope.
- **FR-019**: The benchmark MUST compare A) conventional Odoo, B) an Odoo-native AI agent configured for the same task and C) Capability Studio on the same frozen synthetic data, instructions, user permissions and success criteria.
- **FR-020**: The benchmark report MUST measure creation time, human interventions, functional correctness, repeatability, later modification effort, security outcomes, resource use, execution time, user comprehension and bounded business outcomes. It MUST report negative and inconclusive results and MUST NOT claim commercial differentiation without comparative evidence.
- **FR-021**: The experiment MUST use synthetic records in an isolated, local Odoo 20 Enterprise laboratory. No customer data or real outbound communication may be used.
- **FR-022**: The v0.2 artifact MUST declare itself a laboratory prototype and MUST list unresolved limits, including native MCP, automatic subagent delegation, accessibility, performance, hosting compatibility and user evaluation.
- **FR-023**: Public release of artifacts derived from Odoo Enterprise inventory MUST remain blocked until the project records a rights-cleared source/projection and required notices; the local laboratory deployment may continue.

### Key Entities

- **Capability**: Stable identity and owner for a reusable business function, independent of the conversation that proposed it.
- **Capability Version**: Immutable contract revision with schema version, dependency and provenance snapshot, author, digest, validation state and publication state.
- **Approval**: Human decision bound to a capability version digest, actor, timestamp and scope.
- **Execution**: One run of one published version under an Odoo user, with bounded inputs and lifecycle status.
- **Proposed Effect**: A reviewable intended change, including target, before-state reference, requested operation and approval status.
- **Evidence Reference**: Minimal pointer to graph, ORM state, execution trace or postcondition used to support a claim.
- **Benchmark Case**: Frozen synthetic scenario, arm, user profile, expected results and recorded measurements.

## Success Criteria

### Measurable Outcomes

- **SC-001**: A laboratory user can create a capability draft from the collections intention, inspect and edit it, and obtain a deterministic validation result without requiring generated code.
- **SC-002**: 100% of the invalid references, undeclared operations, missing required dependencies and prohibited side effects in the predeclared validation matrix are rejected before publication or execution.
- **SC-003**: The published capability remains available after browser logout/reload and can be run again by an authorized user with no reconstruction from conversation.
- **SC-004**: On the frozen dataset, repeated runs of the same version and unchanged inputs produce the same eligible invoice set, priority order and proposed activity set.
- **SC-005**: In all benchmark arms, the pilot produces zero real outbound communications, zero accounting moves or payment changes; after partial approval, created activities match the approved selection exactly.
- **SC-006**: An access revocation or approval digest mismatch between preview and execution prevents writes in every defined security case.
- **SC-007**: The three benchmark arms produce a complete report for every measure in FR-020, including uncertainty and failures; no superiority threshold is presumed until baseline measurements are recorded.
- **SC-008**: In a formative usability session with at least five representative Odoo users, at least four can locate the capability, understand its proposed effects and reuse it without an uncontrolled write; all critical misunderstandings are recorded for the next iteration.

## Assumptions

- The first target is Odoo 20 Enterprise in the local Docker laboratory; compatibility with other Odoo versions and Odoo Online/Odoo.sh hosting is not claimed.
- The first users are authenticated internal accounting users with the relevant read access and, only when approved, permission to create activities.
- The initial collections ranking policy will be chosen and frozen with an accounting user before benchmarking; it is not inferred from private financial history.
- The first case uses a dedicated synthetic dataset in an isolated database while exercising real Odoo models (`account.move`, `res.partner`, `mail.activity`).
- Draft communication text is visible for review but remains unsent and is not stored in a real communication queue.
- The graph and causal/evidence infrastructure from Explorer are reused, subject to freshness, access and data-minimization checks.
- The v0.2 specification and implementation remain laboratory-only; unresolved Explorer limitations are carried forward and addressed when they block a specific capability.
