# Plan: Odoograph Capability Compiler v0.3

## Decision

Build the smallest typed compiler/interpreter that can express collections, inventory review and CRM review as declarative data through one generic engine. Source v1 and read-only IR v1 are frozen for conformance. The holdout commitment is recorded before scenario work; its content remains private. Generic authored code and synthetic contracts may be pushed. Keep Enterprise source, snapshots, filestore and customer data local until rights clearance. No provider calls, outbound messages or financial/inventory writes are authorized by this plan.

## Architecture boundaries

1. **Proposal front end** — optional LLM or deterministic human input; emits untrusted source data only.
2. **Resolver** — graph-informed candidate discovery and live ORM metadata/access resolution.
3. **Compiler** — parse, type-check, policy-check, dependency-sort and canonicalize source into `CapabilityIR`.
4. **Primitive registry** — fixed mapping from `(primitive_id, version)` to reviewed implementation. Registry is code-owned; contracts cannot register implementations.
5. **Interpreter** — executes topological steps under initiating user/company context, validates each input and effect, supports deterministic stop/unknown behavior.
6. **Approval service** — binds exact version digest and effect-set digest to actor and scope.
7. **Verifier** — reads postconditions in a separate request/transaction and reconciles with causal evidence. Missing witness is `unknown`.
8. **Living UI adapter** — later consumes finite render descriptors from IR. It never evaluates source or markup supplied by a capability.

## Delivery order

### A. Stabilize v0.2.1

- Replace environmental invoice lookup in tests with self-contained synthetic fixtures.
- Add tests for version lifecycle, exact approval, permission revocation, company isolation, partial approval, target mutation, retry and competing requests.
- Add a separate-transaction integration harness that confirms a created activity after the write request commits and verifies absence of prohibited rows. Do not mark post-commit persistence proven from a shared `TransactionCase` cursor.
- Gate any write primitive on independent verification and runtime revocation checks; keep unsupported effect claims unknown.
- Add deterministic Playwright walkthrough in an isolated validation database.
- Add offline CI for schema, syntax, unit policy checks and artifact boundaries. Odoo integration runs only on an authorized local runner; no Enterprise image or data enters public CI.

### B. Specify and implement Compiler foundation

- Ratify the source v1 and IR v1 schemas and primitive semantics in `spec.md` and the schema files.
- Implement a pure-Python compiler package with no Odoo imports for parsing, type checking, cycle detection, dependency sorting, canonical digest and finite predicate validation.
- Implement registry adapters and ACL checks in a thin Odoo boundary, using the current user without `sudo` for business reads/writes.
- Implement read/pure primitives first. Keep write primitive disabled behind a laboratory policy gate until Line A passes.
- Add conformance tests for every primitive, malformed model output, max sizes, type mismatch, hidden fields, company boundaries, stale fingerprints, deterministic output and untrusted text.

### C. Demonstrate reuse

- Complete collections, inventory review and CRM review as declarative contracts using the same generic interpreter and registered primitives.
- Keep all effects disabled; emit read-only tables and metrics only.
- Record the user's holdout commitment before scenario work. Freeze contracts, source changes and measurements before asking for the held-out content.
- Compare against hard-coded scenario handlers and normal Odoo configuration. Count scenario-specific code branches and new primitive implementations.

## Risk controls and evidence

- No SQL from IR. ORM domains compile from a closed typed AST into Odoo domain tuples.
- No arbitrary method names; primitive registry keys must be statically declared.
- Every graph reference is provenance, not permission. Re-resolve model/field/access at compile and execution time.
- Every run pins compiler, schema, primitive registry, graph, policy, source and IR digests.
- Concurrent writes are serialized per run and per target; lock ordering is stable. Lock failure or changed state denies the effect.
- A separate-request verifier records only minimal IDs, digests and bounded result states.
- CI report separates offline pass, local Odoo pass, browser pass, benchmark pass and rights clearance.
- Scenario evidence compares contract-only scenario logic with the zero-branch generic runtime, counts reused primitives and reports limitations rather than claiming unrestricted capability.

## Exit criteria

Exit design when types, primitive inputs/outputs, effect policy, digest inputs, failure semantics and held-out protocol are specified without unresolved blocking ambiguity. Exit implementation only after all v0.3 acceptance gates in [spec.md](spec.md) pass. Do not infer publication clearance from CI or tests.
