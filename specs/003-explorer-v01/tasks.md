# Tasks: Odoograph Explorer v0.1

## specify
- [x] Define independently testable user journeys, edge cases, requirements and success criteria.

## clarify
- [x] Adopt local Odoo Docker as the only target; OWL native UI; read-only settings; no production/Online/Odoo.sh claim.
- [x] Treat native session as a linkage only; historical records missing requester/principal split remain ambiguous.
- [x] Defer visual editing, automatic control, rollback and cloud publication.

## plan
- [x] Compare OWL client action with standalone service.
- [x] Map data model, source permissions and limitations.

## tasks / implement
- [x] Add installable Explorer addon, menu and responsive client action.
- [x] Add current-user/company read façade and bounded execution feed.
- [x] Generate a sanitized, source-hashed projection of the existing semantic graph and expose searchable node neighborhoods.
- [x] Separate session requester from effective worker for newly captured session callbacks.
- [x] Expose per-page truncation metadata for operations/effects.
- [x] Build Overview, Live, catalog availability, execution inspector, Evidence, Diagnostics and read-only Settings.
- [x] Run all seven Explorer sections in Chrome with a temporary least-privilege reader; remove the reader and fixtures after the journey.
- [x] Run the Odoo Explorer suite in an isolated database and alternate HTTP/gevent ports (7 post-install tests, 0 failures/errors).
- [x] Exercise graph search and neighborhood selection, execution inspection, evidence resolution, cross-company denial and rollback uncertainty in the UI.
- [x] Fix the Owl exception raised when rendering a resolved evidence payload.
- [x] Exercise the native AI automation trigger/callback and the subagent callback wrapper on a constructed child session linked to a parent; verify causal origins and a matching marker.
- [ ] Verify native automatic subagent delegation/session creation and the MCP HTTP tool route end to end; delegation is not proven by a constructed child session and `/mcp` returned 404 in the active stack.
- [ ] Measure full-snapshot render cost, memory, accessibility and comprehension with representative users.
- [x] Deploy through mandatory workspace procedure and verify health/logs.
- [x] Review no-interference and latency assumptions; record unmeasured items.
- [x] `analyze` gate: review permissions, pagination, source provenance and preservation of prior research in [analysis.md](analysis.md).
- [x] Record validation evidence and remaining limits in [validation-report.md](validation-report.md).
