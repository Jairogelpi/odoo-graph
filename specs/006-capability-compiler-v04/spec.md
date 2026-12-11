# Capability Compiler v0.4

Baseline: commit `d9a29e11bdec226577b9e9df7fa107fbfba4b594` (v0.3). The original holdout scores remain 15/100 for the first contract and 90/100 for the corrected contract. Any run with v0.4 is a regression, not another independent holdout evaluation.

## Scope

The seven read, pure and render primitives remain the only executable primitives. Business writes and communications are disabled. The v0.4 change adds authorized type discovery, operator-aware diagnostics, and explicit multi-company read scope. It does not add a purchasing executor.

## Versioning

- Source 1.0 remains accepted with `company_scope: active_company` and its previous keys.
- Source 1.1 adds `company_scope: explicit_allowed_companies` with 1–16 distinct positive `company_ids` on `query.records`. The requested set is sorted during compilation and included in canonical source and IR. Active-company queries in Source 1.1 use the Source 1.0 shape.
- Compiler 0.4.0 emits IR 1.1 under policy `readonly-v2`. Previously compiled IR must be recompiled; it is not an authorization grant.
- The closed Source 1.1 and IR 1.1 schemas live beside this specification. Source 1.0 remains described by the v0.3 schema.

## Type discovery and predicates

`discover_compiler_types(model_names)` is a bounded Capability Studio ORM method. It requires the Studio role and resolves up to 16 requested model names through `OdooReadAdapter.resolve_model`. An absent or unreadable model gets the same generic denial. Only readable, supported fields are returned. Each field includes the normalized compiler type and capabilities derived from compiler operator checks; no duplicate type map exists.

Membership supports `in` and `not_in`. Lists may be empty: `in []` is false and `not_in []` is true. Null list items are rejected. `eq null` and `ne null` are allowed only for compatible optional fields, with explicit null semantics. Non-null `Enum` subsets are compatible with an optional Enum field when the operator permits that comparison; values outside the field's selection are rejected. Diagnostic errors carry code, path and message; type mismatch messages include the expected and provided types only after the field has passed the compiler's read check.

Source 1.0 uses the v0.4 predicate rules for existing operators. In particular, membership lists with null elements are now rejected and `ne` against a non-null literal includes optional fields whose value is missing. `not_in` requires Source 1.1.

## Company scope and access

`active_company` retains the v0.3 one-company behavior. For `explicit_allowed_companies`, compilation and execution require every requested company to belong to the initiating user's allowed company set and to be readable. The requested model must have a readable, direct `company_id` reference to `res.company`. The full request is denied if any company is unauthorized. A fresh adapter is expected at each request boundary.

The first sorted requested company is the deterministic primary company for company-dependent environment behavior. `search_read` executes as the initiating user under exactly the requested `allowed_company_ids` and a mandatory `company_id in requested_ids` domain. Odoo ACLs and record rules still apply. Shared records (`company_id=False`) are excluded. Models without a direct, readable company owner are rejected for explicit scope. The requested set and current identity/permissions enter the plan fingerprint. Execution recompiles and reauthorizes before reading.

The query limit applies once to the complete multi-company result, never once per company. The compiler's existing query and graph cost ceilings remain global. Monetary fields are rejected under explicit scope pending a versioned cross-company currency policy; this avoids summing or comparing incompatible currencies.

## Evidence gates

Local and CI offline suites must run with the pinned development dependency and zero skipped tests. Odoo 20 tests must exercise two authorized companies, shared-record exclusion, full denial for a missing company permission, revocation after compilation, and unchanged legacy behavior. The original holdout may be rerun only as regression; its old scores remain frozen. No Enterprise source, private holdout fixture or rubric is published.

The next independent holdout remains under separate custody. Its enunciation may be revealed to a contract author, but fixtures and rubric remain private until the first contract is frozen. This release neither prepares nor inspects that case.
