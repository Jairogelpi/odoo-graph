# Spec Kit analyze

## Requirement trace

| Requirement | Implementation | Evidence / limit |
|---|---|---|
| FR-001 | Isolated addon, action and group-gated menu | Installed in `inv00_lab`; menu row present |
| FR-002 | Calls `odoograph.causal.store`; reads live AI models and a sanitized semantic graph projection | The projection contains only declared/registered structure, source refs and version hash; no configured identities, traces or effects |
| FR-003 | Current-user feed, bounded offset pages, count/loss summary | Two-page transient transaction probe passed; current user has no visible historical captures |
| FR-004 | Timeline/effect state keys, actor identity and unknown labels | Existing causal projection; unavailable browser render in this run |
| FR-005 | Delegated store permission checks and minimized resolution | Missing reference returns null; non-reader denied |
| FR-006 | Live agent/skill/tool records plus searchable declared/registered structural graph | ORM access for live rows; structural graph results carry provenance and snapshot hash |
| FR-007 | Diagnostics disclose partial coverage and recorded-loss limits | Static lab coverage 5/7 newly retested, earlier evidence on remaining 2 |
| FR-008 | Read-only policy and retention view | Probe confirmed capture remains disabled |
| FR-009 | No values/secrets returned by façade | Resolver returns model/id/fields/verb only; no outbound service |
| FR-010 | Session creator vs worker actor in new spans | Newly captured session events use `create_uid`; old records remain unchanged |
| FR-011 | Observation flush timing retained and documented | No additional write path in Explorer; capture off by default; prior load showed up to +29.4% p95 in a small lab sample |
| FR-012 | Activity and execution pages include continuation flags | Activity pagination and unknown-state detail passed; truncation sent by execution API |
| FR-013 | Reader group, company checks, store ACLs | Temporary reader transaction passed; ordinary user denied; no durable membership change |
| FR-014 | Coverage labels and unknown external effects | Inspector/diagnostics copy; no attribution of external effects |
| FR-015 | Local Docker only | Manifest and quickstart restrict claim |
| FR-016 | Prior specs and research unchanged | Existing 001/002 research files untouched; git diff review required |

## Findings and residual limits

- No active account belongs to the reader group; an operator must provision that role for intended users. This access change was not made by the implementation.
- Existing captured events are associated with deleted test identities, so the active administrator sees an empty state. A transactional synthetic probe verified feed and pagination without preserving data.
- The structural projection is a versioned snapshot, not an automatically refreshed live registry. Graph neighborhoods page in batches of 100 relationships; search returns 25 nodes per page and surfaces the 100-edge cap for broad results.
- A browser-authenticated user journey could not be completed without granting a user the reader role. Visual layout and OWL rendering should be confirmed after an authorized reader is provisioned.
- Odoo upgrade with `--test-enable` is incompatible with the already-running HTTP listener in the local deploy script: it emitted `Address already in use` and zero tests. The non-test deployment then completed successfully. JS syntax, XML well-formedness, Python compilation and live ORM probes passed.
- Explicit capture flushes remain a known observer effect. The measured comparison belongs to INV-00.13.3 and is not production characterization.
- Execution pagination is per operations/effects; grouping callbacks by native session is not yet a unified multi-turn session inspector.

## Decision

Conditional GO for a local read-only prototype. Do not enable capture globally. Before user research, provision the reader group deliberately, then complete a browser walkthrough and compare user resolution time/comprehension with native Odoo tools. No commercialization or hosted compatibility claim follows from this prototype.
