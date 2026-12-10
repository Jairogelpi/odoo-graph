# Odoograph Explorer v0.1

**Feature Branch**: `003-explorer-v01`
**Created**: 2026-12-10
**Status**: Implemented prototype
**Input**: Build a local, read-only Odoo product experience over verified Odoograph inventories and causal evidence.

## User journeys

### US1 Overview and live activity (P1)
An employee opens Odoograph in Odoo, sees real enrolled activity, coverage limits and recorded losses, refreshes the feed, and opens an execution. Empty capture is explained without fabricated data. Test: an authorized lab reader uses Overview and opens a real execution; a user without the reader role is denied.

### US2 Inspect execution and evidence (P1)
A reader follows an execution through operations, business effects, current continuity and evidence references. Unknown/refuted/attributed states remain distinct. The UI never exposes raw payloads or values. Test: inspect a real MCP execution, resolve a visible evidence reference under current access, then verify access denial after switching to an unauthorized user.

### US3 Explore the real graph and agent catalog (P2)
A reader browses declared model/module relationships and discovered AI agents/tools where installed; every edge carries source and status. Test: navigate an installed agent/tool relation or see an explicit unavailable state if a dependency is absent.

### US4 Diagnose coverage and configure capture (P2)
An operator sees active enrollment, retention, dropped-evidence counters, truncation and known capture gaps. Enrollment remains off until explicitly configured. Test: inspect disabled policy and diagnostics, and confirm the screen performs no write.

## Requirements

- **FR-001**: Ship as an installable Odoo 20 addon with a native OWL client action and menu.
- **FR-002**: Reuse the causal store and existing structural/semantic inventories; do not copy research data into a duplicate graph.
- **FR-003**: Overview and Live show paginated current-user executions, activity counts, recorded losses and limitations; all queries are bounded and indicate truncation.
- **FR-004**: Timeline and inspector distinguish origin, attempted operation, authorization, persistence, attribution, current continuity, and external effect; unknown is first-class.
- **FR-005**: Evidence resolution reuses current actor, company, record and field checks; references do not grant access. Deleted-record evidence remains unavailable to ordinary readers.
- **FR-006**: Agents and graph show only actual declared/discovered nodes and relationships, source and confidence. Missing integrations are visibly unavailable, never synthesized.
- **FR-007**: Diagnostics report partial coverage, observer losses and enrolled boundaries; no claim of universal detection.
- **FR-008**: Settings report retention and enrollment state. This v0.1 screen is read-only; policy changes remain an explicit operator configuration step.
- **FR-009**: No secret, prompt, or unnecessary business value is returned to the frontend. No external network or provider transmission.
- **FR-010**: Fix execution identity: distinguish original requester from effective principal and correlate callbacks/resumes only where a verified native session identity supports it; never merge solely by similar timestamps.
- **FR-011**: Avoid behavior-changing explicit ORM flushes in observation paths unless required and documented; preserve a feature-gated conservative fallback.
- **FR-012**: Mark result truncation explicitly and provide stable offset/cursor pagination for execution and operation/effect lists.
- **FR-013**: Validate UI queries and references against Odoo group, company, model, record, and field permissions; default deny.
- **FR-014**: Display unsupported origin families, unobserved side effects and instrumentation scope.
- **FR-015**: Support local Docker only; no Odoo Online/Odoo.sh compatibility claim.
- **FR-016**: Do not alter prior research artifacts or unlock confirmatory reserve.

## Edge cases

- No captures, policy disabled, expired evidence, deleted record, inaccessible field, changed current state, unknown external effect, recorded loss, unknown source session, offset beyond end, malformed reference, absent AI models, oversized page request, and partial/truncated legacy execution.

## Success criteria

- **SC-001**: A reader completes agent/capability → tool → execution → operation → effect → evidence in under 3 minutes on lab data.
- **SC-002**: Every rendered graph edge and evidence card has a source and epistemic state; zero decorative or invented execution nodes.
- **SC-003**: Every list indicates continuation or end; no silent cap at 100/300.
- **SC-004**: A different user cannot resolve or inspect an unauthorized execution/evidence reference.
- **SC-005**: Disabled capture remains disabled after installation; Explorer never mutates business data.
- **SC-006**: Local Odoo health is 200, browser action loads, and server logs contain no ERROR/CRITICAL/Traceback after deployment.

## Assumptions

- Odoo 20 Enterprise Docker, `inv00_lab`, `odoograph_causal_lab`, and its reader group are the supported prototype environment.
- Existing research artifacts are source material and remain unchanged.
- Some causal-store fields and native AI metadata depend on local Odoo modules and may be reported unavailable.
- Product validation uses synthetic/authorized lab records only; no private capture is published.

