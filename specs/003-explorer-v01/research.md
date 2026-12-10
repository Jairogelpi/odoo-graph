# Research and decisions

## Native integration decision

Odoo's `ir.actions.client`, backend asset bundles, ORM service and registry are native extension points already used by the installed Odoo 20 web client. The reference frontend uses Owl 3 `Component`, `proxy`, `useService` and action registry. A separate web service would duplicate authentication and make local data leave the Odoo security boundary. Decision: client action in an isolated addon.

## Reuse

- Causal events, marker reconciliation, current permission checks and evidence references remain in `odoograph_causal_lab`.
- The Explorer API is a read-only façade with explicit page size and current-user/company scope.
- Existing `specs/001-mapa-agentes-odoo` is linked as the structural/semantic research source; the product does not import historical fixtures as live nodes.
- The Graph view consumes a generated, sanitized structural projection of `semantic/graph.json`: 1,674 addon/model/web-extension nodes and 4,018 declared/registered edges. It excludes configured/observed AI identities, execution traces, effects, values and raw paths; source SHA-256 and Odoo version appear in the UI.
- Live `ai.agent`/`ai.tool` models are discovered only if installed and readable. Model counts are not presented as an agent inventory.

## Engineering decisions

- Native session ID is the only supported session linkage. Correlation is a grouping hint, never a proof that callbacks are one turn.
- In session callbacks, requester is the native session creator while execution actor is the effective worker. Old events lacking this distinction remain historically ambiguous.
- Recent event feed uses stable `(created_at, id)` ordering and bounded offset pages. Execution operations/effects expose page offsets and truncation flags.
- The causal capture layer uses explicit ORM flushes to establish before/after SQL witnesses. Their timing and latency impact are retained as a known observer effect; the Explorer itself never invokes those write paths.
- UI reference resolution calls the existing access-checked resolver and returns only identifiers/field names, not values or raw journal payload.
- A deleted record cannot be resolved through current record ACL and remains unavailable to ordinary readers.

## Evidence boundary

The INV-00.13.3 report documents isolated synthetic tests, not production behavior. The user-provided review indicates its private lab was independently reproduced, but this implementation will separately verify only the read-only UI/API flows that are authorized here. No cloud or commercial-hosting compatibility claim is made.
