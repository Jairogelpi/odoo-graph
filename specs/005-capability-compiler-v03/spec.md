# Odoograph Capability Compiler v0.3 — Feature Specification

**Status**: Design in progress; implementation remains local laboratory work.
**Target**: Odoo 20 Enterprise laboratory. This specification does not authorize public release of Enterprise-derived artifacts.
**Purpose**: Turn a reviewed business capability contract into a deterministic, typed execution plan interpreted only by a finite set of reviewed primitives.

## Problem and hypothesis

Capability Studio v0.2 recognizes one collections intent and executes a collections-specific procedure. A versioned contract currently constrains validation and approvals, but it does not yet drive a generic interpreter. The v0.3 hypothesis is narrower and falsifiable: one interpreter plus reusable primitives can execute materially different read and proposal workflows without adding business-specific execution branches.

The initial development scenarios are collections follow-up, stockout risk with replenishment proposals, and stalled CRM opportunities with follow-up proposals. A fourth, undisclosed need is held out until the compiler and three development scenarios are frozen. No result may be described as generalization until the held-out need is disclosed and measured.

## Non-goals and hard limits

- No arbitrary Python, SQL, JavaScript, shell, domain expression, or generated server action may be emitted or executed from model output.
- The language model, if used, proposes untrusted data only. It cannot grant permissions, select an unreviewed primitive, or authorize effects.
- v0.3 does not execute external communications, payments, reconciliations, accounting postings, or inventory moves. It may create reviewable proposals and bounded Odoo activities only after explicit human approval and a successful independent verification path.
- It does not claim that a graph snapshot replaces live ORM metadata, current user ACLs, record rules, company scope, or runtime checks.
- Living UI is a later consumer of the same typed contract. This version specifies only finite declarative component descriptors; it does not generate client code.

## Core model

The compiler accepts a `CapabilitySource` (human-authored or model-proposed JSON) and emits a canonical `CapabilityIR`. Both are data. The compiler resolves every reference, checks types and dependency closure, validates policy and effect declarations, normalizes ordering, and calculates a digest. The interpreter accepts only a successfully compiled IR and invokes registered primitive implementations by stable identifier. No source text is evaluated.

Each node has a stable ID, primitive ID and version, typed input/output ports, explicit dependencies, resolved model/field/tool references, required permissions, possible effects, guards, approval requirements, verification rules, provenance and failure policy. Nodes form a directed acyclic graph; cycles are rejected in v0.3. Branching is represented by finite typed predicates, not code strings.

## Primitive set for the first compiler

| Primitive | Inputs and output | Effect class | Runtime rule |
|---|---|---|---|
| `discover.model` | query terms → candidate model refs | read | Graph is a discovery hint; live registry and user access must resolve each selected model. |
| `query.records` | model ref, typed domain, fields, limit → typed record set | read | Domain operators and fields are allow-listed; records execute under the initiating user and company scope. |
| `filter.compare` | record set, typed predicate → subset | pure | Closed operators and compatible field/value types only. |
| `aggregate.count` / `aggregate.sum` | record set, declared field → scalar | pure/read | Numeric and currency compatibility checked; no implicit cross-company aggregation. |
| `rank.by` | record set, ordered keys → ranked set | pure | Deterministic sort directions and final stable ID tie-break. |
| `branch.match` | typed value and finite cases → one typed branch | pure | Exhaustive/default behavior required; unknown values fail closed. |
| `generate.draft` | grounded values and bounded template → text draft | model/pure | Optional model output is untrusted, bounded and never sent. Template rendering remains escaped. |
| `review.approve` | exact effect digest and displayed effects → approval token | human | Approval binds actor, company, version digest, effect-set digest and expiry. |
| `act.create_activity` | approved typed activity request → effect receipt | write | The only write primitive initially enabled; rechecks ACL, company, target digest and approval immediately before ORM create. |
| `verify.orm_postcondition` | receipt and declared predicate → verification result | read | Reads after the action request through a separate request/transaction; unavailable witness yields `unknown`. |
| `render.table` / `render.metric` / `render.form` | typed result → finite UI descriptor | render | Component and field names come from a closed registry; no JS or template source is accepted. |
| `compose.capability` | published capability refs and typed bindings → composed graph | read/declared | Resolve immutable digests, reject cycles, re-check each child permission and effect policy. |

`act.create_activity` is not enabled for production. It stays laboratory-only until the independent post-commit witness and concurrency gates in the acceptance criteria pass.

## Type system and semantic rules

The initial type algebra is: `Bool`, `Int`, `Decimal(precision, scale)`, `String(max_length)`, `Date`, `DateTime(tz=UTC)`, `Currency(code)`, `RecordRef(model)`, `RecordSet(model, fields)`, `Enum(values)`, `Optional(T)`, and `List(T, max_items)`. Nullability is explicit. No implicit coercions are allowed except declared lossless integer-to-decimal promotion. Monetary comparisons require matching currencies or an explicitly approved conversion primitive (not present in v0.3).

Static checks reject unresolved node IDs, duplicate IDs, unknown primitive versions, missing inputs, incompatible ports, cycles, unbounded query/list sizes, undeclared model fields, invalid company scope, inaccessible fields, unsupported operations, effect edges without a review node, verification rules without a witness, and UI descriptors containing unrecognized component or field names.

The compiler digest is SHA-256 over canonical UTF-8 JSON with sorted object keys, preserved semantically ordered arrays, normalized decimal/date forms, and explicit compiler/primitive/IR versions. Compilation must be deterministic for the same source, live registry fingerprint, policy version and compiler build. The IR records those inputs so a version can be invalidated when any changes.

## Compile and execute lifecycle

1. Parse source with size/depth limits and duplicate-key rejection.
2. Resolve graph candidates, then re-resolve chosen refs against live Odoo registry metadata.
3. Check effective user and company read/write access without `sudo` business operations.
4. Type-check ports and predicates; resolve dependencies; enforce acyclic ordering.
5. Apply the effect policy and require an explicit review node for each non-read effect.
6. Normalize and emit canonical IR plus diagnostics, reference evidence and digest.
7. Human reviews and publishes the exact compiled digest.
8. Interpreter pins the published digest and execution context; rechecks current version, permissions, company and target state before every effect.
9. Record attempted effects and approval binding. A successful tool return is not proof of persistence.
10. Verify through a new request/cursor after commit. Reconcile this witness with Odoograph Causal Capture when it has a valid independent record; otherwise report `unknown`.

Execution status is distinct from verification: `completed` means the interpreter returned; verification is separately `confirmed`, `absent`, `partial` or `unknown`. No hard-coded zero for prohibited effects is permitted. Forbidden-effect claims require independent witnesses or remain unknown.

## Development scenarios and generalization protocol

1. **Collections**: query overdue invoices, filter positive residuals, rank deterministically, render drafts, approve a subset, create activities, verify them independently.
2. **Inventory**: query forecast/on-hand quantities and reorder rules, filter risk, rank stockout urgency, render replenishment proposals. No procurement order or stock move is created.
3. **CRM**: query open opportunities, filter by stale activity/date criteria, rank, render follow-up proposals. No outbound communication or opportunity mutation is made until a separately reviewed effect is introduced.
4. **Held-out need**: choose and seal before building scenario 2 and 3. Do not inspect the held-out prompt/answer while adding primitives. Record every source-code change, primitive addition and compiler change required after disclosure.

Measure per scenario: number of business-specific runtime branches (target zero), number of new primitive implementations, compiler/interpreter changes, contract-only configuration changes, code diff, manual reviews, correctness, security denials, repeatability, verification coverage and unknown outcomes. Baselines include hard-coded per-case implementations and conventional Odoo configuration. Report failed and inconclusive cases.

## Acceptance gates

- Same compiled IR digest and execution plan for fixed source and registry/policy fingerprints.
- Malformed, cyclic, ill-typed, unauthorized, stale or effect-expanding proposals fail before execution.
- No generated code is evaluated and no primitive can select an arbitrary ORM method.
- Collections, inventory and CRM contracts execute through the same interpreter; per-scenario dispatch is absent from interpreter code.
- Held-out evaluation is sealed before scenarios 2 and 3 and reported with all required code changes.
- Every approved write maps one-to-one to the exact effect digest and a separately observed committed postcondition; retries/concurrent requests produce no duplicate effects.
- Revoked permissions, replaced versions, changed targets and changed company context deny writes.
- Unknown or unavailable independent witnesses remain unknown; no claims of zero forbidden side effects without independent evidence.
- A browser walkthrough exercises proposal, compile diagnostics, approval, preview, confirm and verification in an isolated synthetic database.

## Open design questions to resolve before implementation

- Whether IR stores Odoo XML IDs, model/field technical names, or both as stable refs, and how upgrades remap them.
- Exact grammar and cost bounds for typed domains, especially relationship traversal and `child_of`.
- How capabilities bind native Odoo agents/tools without allowing a tool's mutable configuration to bypass the compiled digest.
- Whether the post-commit verifier should use Odoo JSON-2 from a separate request, a privileged-but-read-only internal service, or a dedicated external harness; it must not share the writer cursor.
- How to model localization, company-dependent fields, currencies and record-rule changes without making the digest falsely reusable.
