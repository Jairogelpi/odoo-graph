# Explorer v0.1 validation report

**Date:** 2026-12-11 (Europe/Madrid)
**Environment:** Odoo 20 Enterprise local Docker, `inv00_lab`; isolated test clone `inv00_explorer_validation`
**Scope:** Stabilization and validation only. No product features were added.

## Result

Explorer is installable and the core read-only journey works with an authorized reader. An Owl rendering defect in evidence resolution was fixed and redeployed. The seven-section UI, graph search/neighborhood selection, current-user/company visibility, execution inspection and sanitized evidence resolution were exercised.

This is **not a production-readiness approval**. A separate controlled probe exercised the native automation trigger/callback and recorded its causal origin, attempt, prepared effect and marker. A second probe invoked the real Explorer causal callback wrapper on a constructed child `ai.session` linked to a parent; it recorded `subagent_callback`, the parent session ID and one terminal marker match. The child was constructed directly, so automatic delegation/session creation and full provider-driven callback flow remain unproven. The native MCP HTTP route also remains unverified: `/mcp` returned 404 in this active local stack. Full graph performance, accessibility and user comprehension were not measured.

## Automated Odoo tests

Ran against the retained clone `inv00_explorer_validation` with `--http-port=18069 --gevent-port=18072 --workers=0 --stop-after-init`, avoiding the active server's port 8069.

**Result: 7 post-install tests, 0 failures, 0 errors.** Coverage includes reader-group denial, cross-requester isolation, allowed-company filtering, evidence access/minimized payload, missing/unknown execution response shape, graph paging/provenance and read-only capture settings.

## Browser walkthrough

Signed in at `http://localhost:8070` as a temporary internal user with only the internal-user and Odoograph reader groups. Walked through **Overview, Agents, Live, Graph, Evidence, Diagnostics and Settings**. Diagnostics/Settings showed capture disabled and seven-day retention. Console inspection showed the initial evidence rendering error; after the fix and an asset refresh, resolving evidence rendered successfully with no new Owl/JS error.

Graph search for `ir.cron` returned one node. Selecting it opened a 59-node neighborhood with declared/registered provenance; the full snapshot reports 1,674 nodes and the source artifact has 4,018 relations. The UI paginates results, so the browser did not render all nodes and relations at once.

Synthetic activity appeared in Live. A committed, attributed operation showed **Persistence: committed, Attribution: attributed, Current continuity: matches**. Resolve evidence returned model, record, field, verb and reference metadata without exposing stored field values. A second-company record was denied by record rules and no operation/effect details were exposed to the reader. A deliberately rolled-back savepoint retained its attempt but appeared as unknown persistence/attribution, not as a confirmed effect.

The native automation probe completed trigger and callback work before its later MCP request failed on the `/mcp` 404; the callback journal contained `automation_callback` origin, attempt, prepared and returned rows plus a marker. The subagent probe confirmed the child callback wrapper selected `subagent_callback`, retained its parent-session link and produced one matching marker using a synthetic stored field. Creating an AI agent also caused Odoo to request default embedding-model metadata from `ai.api.odoo.com`; no captured business value, secret or prompt was sent for inference.

### Screenshots

Visual captures were taken for the seven sections, graph search/selection, a verified evidence result and the denied execution. They are present inline in this chat's browser-capture outputs; no screenshot files were materialized in the repository.

## Defect found and fixed

Clicking **Resolve evidence** caused `TypeError: Cannot read properties of undefined (reading 'stringify')` because the Owl template referenced the global `JSON` object. The template now calls a component formatter method. The addon was upgraded in `inv00_lab` and in the test clone through `odoosh/deploy.ps1`; the evidence payload then rendered and resolved correctly.

During the direct-host browser session, Odoo also logged two `/websocket` HTTP 500 tracebacks stating the request must use evented port 8072. This is the local stack's direct HTTP mapping (`8070 -> 8069`) without a reverse proxy route to the evented service; normal Explorer JSON-RPC requests remained 200. After the subsequent addon deploy/restart, `/web/health` returned 200 and the last 60 app log lines had no ERROR, CRITICAL or Traceback. The websocket routing behavior remains an environment-level limitation for chat/bus features and was not changed as part of this Explorer-only stabilization.

## Cleanup and preservation

- Removed the temporary reader (user ID 90), five synthetic fixtures, all events/markers for the unique validation epoch and associated loss rows.
- Restored `odoograph.causal.policy` and `odoograph.causal.epoch` to empty; capture is off.
- Verified zero remaining epoch events and markers, `/web/health` 200 and no error/traceback matches in the last 60 app log lines.
- Kept the isolated database clone `inv00_explorer_validation`; it is not the active lab DB and was not dropped.
- No changes were made to earlier research specifications (`specs/001` or `specs/002`).

## Readiness matrix

| Area | Result |
|---|---|
| Install/upgrade and health | Passed locally |
| Explorer Odoo tests | 7 passed, 0 failed/errors |
| Seven-section UI smoke walk | Passed, after formatter fix |
| Reader authorization and company scoping | Passed in tests and synthetic UI denial |
| Graph search, selection, provenance | Passed for search and neighborhood |
| Evidence resolution | Passed for committed synthetic witness |
| Rollback projection | Safely unknown; savepoint rollback is not identified distinctly |
| Native automated subagent delegation/session creation | Pending; callback hook was invoked on a constructed child session |
| Native automation trigger/callback and constructed child-session callback hook | Passed with synthetic local fixture; automatic delegation remains pending |
| Native MCP HTTP route | Pending; `/mcp` returned 404 in active stack |
| Full graph performance/memory, accessibility, comprehension | Not measured |
| Production readiness | Not validated |

