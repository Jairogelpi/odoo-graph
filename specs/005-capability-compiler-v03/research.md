# Research notes: Capability Compiler v0.3

## Existing project evidence

- Capability Studio v0.2 persists capability/version/approval/run/effect records, validates a closed collections contract, and now blocks stale/retired versions before effect execution. Its executor still calls the collections-specific services directly; this is a fixed workflow, not a generic interpreter. See `specs/004-capability-studio-v02/analysis.md` and `addons/odoograph_capability_studio/services/execution_service.py`.
- Explorer provides graph discovery and an installed Odoo registry catalogue. Existing project research documents native `ai.agent`, `ai.skill`, tools, server actions and automations, but does not establish that these alone represent a complete reusable business capability. See `specs/004-capability-studio-v02/research.md`.
- Causal Capture records enrolled ORM attempts and effects, a transaction marker, and a deferred commit-time terminal version comparison. Its current policy and graph-facing reader are scoped to `inv00_lab`, while Capability Studio validation uses a separate clone. Therefore it cannot currently be treated as an independent witness for Studio's validation database without a deliberate, reviewed scope change.
- `tools/inv00_causal_client.py` demonstrates an authenticated JSON-2 client restricted to localhost and a distinct database header. The verifier may use the same local-only boundary, but must authenticate with a test identity and make a separate committed request.
- The Capability Studio branch has an offline GitHub Actions workflow for source parsing, schema artifacts and pure compiler tests. It does not run Odoo module tests and must not download licensed Enterprise source or receive a database snapshot.

## Design consequences

1. Keep compiler core independent of Odoo so schema/type/determinism tests can run in public offline CI.
2. Put live registry, access, company and record-rule decisions in a narrow Odoo adapter; never treat graph declarations as authorization.
3. Keep the existing collections runner as the v0.2.1 baseline while the pure compiler is built beside it. Do not replace it until conformance tests show the same behavior and the interpreter proves scenario-independent execution.
4. Use the causal add-on's post-commit marker only where its explicit database, actor and target policy permits. For other local databases, the separate-request Odoo verifier is the available witness.
5. Preserve unknown as a first-class outcome when a verifier is unavailable, visibility changes, event capture is incomplete, or a negative-effect witness is absent.

## Open evidence needed

- Decide whether a later compiler version needs stable XML ID remapping across module upgrades; v1 intentionally uses live technical model/field names.
- Prove locks and idempotency with two committed database sessions before adding any write primitive.
- Repeat the isolated Playwright walkthrough until the login step is reliable.
- Freeze the three scenarios and their evidence, then request the held-out content/rubric for evaluation.
- Obtain rights clearance before publishing Enterprise-derived artifacts or claiming release readiness.

## Local implementation evidence (2026-12-11)

- Pure compiler core is implemented in `addons/odoograph_capability_studio/compiler_core/` and imports no Odoo. It provides bounded JSON parsing, canonical digests, typed ports, dependency ordering, closed primitive dispatch and a read-only interpreter.
- The initial registry contains `query.records`, `filter.compare`, `aggregate.count`, `aggregate.sum`, `rank.by`, `render.table` and `render.metric`. No write, branch, discovery, model-generation or arbitrary template primitive is registered.
- The Odoo boundary in `services/compiler_adapter.py` re-resolves model/field metadata and checks current-user access, company scope and bounded reads. It uses no `sudo` for business reads. `tests/test_compiler_adapter.py` exercises synthetic company-scoped partner data.
- Baseline v0.3 offline suite: 18 tests passed; the expanded scenario suite now passes 21 tests. Initial Odoo 20 adapter smoke: 18 post-tests passed (22 total module test count).
- Before scenario work, the user-custodian supplied protocol odoograph-v0.3-holdout-v1 and SHA-256 commitment d884bcecc11a15f363a5da152b5fb7b675dddf0a132b00e86043cfb7298d3919; commit 8258833 records it without the private prompt or rubric.
- Inventory and CRM now have JSON contracts, synthetic offline coverage and Odoo 20 TransactionCase integration against synthetic records. Their source and IR use the existing registry; no scenario executor or new primitive was added.
- Odoo 20 inspection showed float metadata is exposed through field.get_digits(env) and datetime search_read values can be Python datetime objects. The generic adapter now resolves named decimal precision through that supported field API and normalizes dates/datetimes to canonical output. This is general adapter compatibility work, not inventory/CRM dispatch.
- The final local offline suite passed 21 tests. Odoo 20 inv00_capability_studio_validation completed 19 post-tests (23 total module test count), 0 failures/errors; health returned 200 and recent app logs contained no ERROR/CRITICAL/Traceback.
- Contract limits: inventory uses stored quants and a fixed declarative threshold, not non-stored forecasts or computed replenishment amounts; CRM uses stored write_date, not non-stored activity deadline/history. The compiler scenarios have no write primitives. Holdout disclosure/evaluation is still pending.
- Only code, synthetic contracts and evidence are candidates for publication; no Enterprise source, database snapshot or filestore artifact is included. Rights clearance for those excluded artifacts remains unresolved.
