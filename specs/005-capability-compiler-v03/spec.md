# Odoograph Capability Compiler v0.3 — Feature Specification

**Status:** Source v1 and read-only IR v1 are frozen for conformance; scenario execution remains laboratory-only. Generic authored code and synthetic contracts/tests may be published; Enterprise-derived artifacts require rights clearance.
**Target:** Odoo 20 Enterprise laboratory. Enterprise-derived snapshots remain local pending rights clearance.

## Goal and scope

Turn reviewed declarative capability data into a deterministic typed plan that a generic interpreter can execute through a finite registry of reviewed primitives. The compiler does not generate or evaluate code. Collections, inventory review and stalled-opportunity review are now expressed as data contracts. The fourth need and evaluator remain sealed by the user-custodian under odoograph-v0.3-holdout-v1; only its SHA-256 commitment is tracked in holdout-commitment-v1.json. Do not inspect or implement against its content until the three development scenarios and evidence are frozen.

The v0.3 implementation is read-only. Proposals and render descriptors are inert data. No payments, accounting postings, inventory moves, external communication, or other write primitives are registered. Capability Studio v0.2.1 remains the separate workflow baseline.

## Frozen source and IR contract

The source is bounded JSON with a version, closed parameter declarations, nodes, explicit bindings and a selected output. Node identifiers are unique. Each node selects a registered primitive/version and provides only that primitive's declared configuration. Inputs must be bound explicitly to a parameter or node output; dependencies are derived from bindings and cannot be asserted independently. The compiler derives outputs, dependencies, topological order, model/field references, permissions, effects and execution class from the registry and live resolver. A source contract cannot expand them.

The finite initial registry contains exactly:

| Primitive | Contract |
|---|---|
| `query.records` | Bounded read under current user and active-company scope; declared readable fields only. |
| `filter.compare` | Pure filtering with a closed set of typed comparison operators. |
| `aggregate.count` | Count a bounded record set. |
| `aggregate.sum` | Sum a declared numeric field; currency must be compatible. |
| `rank.by` | Stable sorting with explicit direction and deterministic record-ID tie-break. |
| `render.table` | Produce an inert, bounded table descriptor. |
| `render.metric` | Produce an inert, bounded scalar descriptor. |

No discovery, branching, proposal, approval, write, arbitrary template, or UI-code primitive is registered in v1. Graph evidence may inform model discovery, but is not authorization. Runtime model, field and access resolution is authoritative.

### Types and expressions

Supported types are Bool, Int, bounded String, Date, UTC DateTime, fixed-scale Decimal, Currency, Enum, Optional(T), bounded List(T), RecordRef(model), RecordSet(model, fields), and finite output descriptors. No implicit coercions are allowed. Decimal values are strings and JSON floating-point values are rejected. Dates use ISO form; datetimes normalize to UTC. The predicate grammar is finite and typed. Relationship traversal, free-form domains and arbitrary ORM methods are unsupported. Field names are technical names resolved directly on the selected model; there is no dotted field traversal.

`query.records` applies the current active company scope when the model exposes company ownership. Each read is performed with the initiating user's ORM environment and access checks, without `sudo`. The adapter enforces model/field readability, allowed operators and bounded ordering. It does not claim the graph snapshot captures record rules; ORM access remains in force at execution.

### Bounds

The v1 implementation enforces: source at most 1 MiB; nesting depth 32; 64 nodes; 16 outputs; 256 predicate nodes; 64 selected fields; 500 returned rows per query; query cost at most 20,000; aggregate plan cost at most 40,000. Limits are versioned compiler policy, fail closed, and may be lowered by deployment policy.

### Canonicalization and digests

Canonical UTF-8 JSON sorts object keys, rejects duplicate keys and non-finite numbers, preserves semantically ordered arrays, and uses no floating point. A SHA-256 digest covers canonical source and a separate digest covers canonical IR. Compilation records source/IR/compiler/registry/policy versions and the resolver fingerprint, which includes relevant Odoo model/field metadata plus current user, groups and company scope. Same source and same fingerprints must produce identical IR bytes and digest. A changed fingerprint requires recompilation.

## Compiler and interpreter behavior

The pure-Python compiler parses bounded input, validates the closed source shape, resolves every primitive/version and reference, validates typed bindings/predicates, derives dependency closure, rejects cycles and deterministically orders nodes by dependency then stable node ID. It derives permissions/effects from the registry and rejects any source attempt to add them.

The interpreter accepts only the expected IR version, verifies its digest and resolver fingerprint, recompiles the original source against the current resolver, and requires exact IR agreement before execution. It dispatches only through the static registry. Reads remain bounded and use the live adapter. Render output is inert data, never evaluated as markup or code. Unsupported or stale plans fail closed. There is no write path.

The live Odoo adapter is deliberately narrow: metadata/access resolution and bounded `search_read` under the current environment. Synthetic adapters provide deterministic offline conformance. The live smoke test uses synthetic company-scoped records; no existing customer invoice is required.

## Development scenario contracts

All three contracts run through the same generic compiler/interpreter and only use code-owned primitives:

1. **Collections** queries posted customer invoices, filters positive residual balances, ranks by due date and residual, and renders an inert table.
2. **Inventory** queries stored stock.quant fields, selects positive quantities at or below a declarative 5-unit threshold, ranks by quantity/reservations, and renders candidate rows and read-only count/quantity metrics.
3. **CRM** queries active opportunities, filters by a declarative last-change cutoff and probability below 100, ranks by age/probability, and renders an inert table and count.

Offline fixtures contain synthetic rows, including another-company decoys and non-matching states. Odoo integration tests create synthetic products, quants and opportunities in a rolled-back TransactionCase; a record from the second company must not leak into either result. No scenario creates a business effect through the compiler.

These are bounded proof scenarios. Inventory ranks on-hand quants against a fixed contract threshold; it does not calculate replenishment quantities or use non-stored forecast/orderpoint fields. CRM uses write_date as the available stored staleness signal; it does not inspect activity history. Those limitations are recorded rather than hidden behind scenario-specific code.

## Explicitly resolved and open limits

- Resolved: technical model and field names are used and re-resolved against the live registry; no XML ID remapping is part of v1.
- Resolved: source and IR have separate canonical digests; dependency order is derived, with stable node-ID tie-breaking among ready nodes.
- Resolved: initial language has only seven registered read/pure/render primitives; no hidden effect capability.
- Unsupported: dynamic or duplicate selection metadata is treated as unreadable; relationship traversal, `child_of`, arbitrary domains and currency conversion are absent.
- Limitation: the fingerprint does not encode every possible record-rule row change. Every ORM operation still enforces current rules; this is not a reusable authorization grant.
- Pending: held-out content/rubric disclosure and evaluation after the three-scenario baseline is frozen.
- Pending: independent committed-session witness, concurrency/revocation guarantees and any write primitive belong to later gates.
- Pending: rights clearance for Enterprise-derived artifacts; no public publication until recorded by an authorized rights decision.

## Acceptance gates

1. Valid and invalid JSON examples conform to schemas and compiler diagnostics; malformed, duplicate-key, oversized, ill-typed, cyclic, unauthorized, stale or effect-expanding source is rejected.
2. Pure tests prove deterministic canonical output, typed dependencies and all seven primitives with offline adapters.
3. Odoo integration proves bounded read behavior and access enforcement using synthetic fixtures in the supported lab runtime.
4. No model-provided string is evaluated as code and no arbitrary ORM method is selectable.
5. Collections, inventory review and CRM review compile and run through the same generic interpreter, without scenario dispatch or a new primitive.
6. Their digests are deterministic, reads are bounded and active-company-scoped, and each IR derives an empty effect set.
7. Freeze all three scenario contracts, code and evidence before asking the custodian to reveal the holdout. Generalization remains untested until its later evaluation is recorded.
8. All write operations remain disabled until independent post-commit evidence, concurrency, retry, cancellation, target mutation and permission-revocation gates pass.
9. No public release of Enterprise-derived artifacts until their rights are cleared.
