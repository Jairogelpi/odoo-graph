# Capability Contract Workflow v1

**Status**: Design proposal for `004-capability-studio-v02`; not executable configuration.

## Proposal and contract validation

1. Authenticate the initiating Odoo user and resolve active company and locale.
2. Record the natural-language intent digest and its origin; do not retain full sensitive prompt/context by default.
3. Discover candidate models, fields, installed addons and native tools from the Explorer graph and live Odoo metadata. Each displayed suggestion carries versioned provenance and an observed/inferred/unknown status.
4. Generate a draft contract. Model output may propose references and explanations but cannot define permissions, approve effects or mark validation successful.
5. Validate locally and deterministically:
   - JSON Schema shape, types, required keys, enums and unknown-key rejection;
   - target Odoo major/build and required installed addons;
   - model/field existence and field type/relationship compatibility in live registry;
   - graph evidence exists, belongs to a compatible graph version and is not stale for a decision that needs it;
   - tool and UI component are on the server-side allow-list and enabled for the user;
   - dependency closure and finite workflow input/output compatibility;
   - read/write allow-list, human approval requirements, company scope and banned effects;
   - no Python, shell, SQL, JavaScript, arbitrary domain expression, dynamically imported name or free-form tool binding.
6. Show errors with path, reason, evidence and suggested correction. Unknown or stale is a validation failure for any write-bearing version.
7. Allow human edits; each edit changes the canonical contract digest and resets validation and approval state.

## Publication

`draft → validated → approved → published`.

- Validation records schema version, source build, digest and deterministic result.
- An authorized reviewer approves the exact digest and compatibility envelope.
- Publication activates the immutable version. It does not execute it.
- Editing or changing a tool, dependency, access policy, UI step or compatibility target creates a new draft revision.
- An administrator can retire a publication or reactivate an earlier valid version. Retiring/reactivating changes configuration availability only; it is not a promise to undo prior business effects.

## Execution

1. User selects a published version and supplies typed inputs. Resolve `company_id` from current effective user and reject out-of-scope values.
2. Execute read-only discovery under the initiating user's environment. No `sudo` reads of invoice/customer values.
3. Filter posted customer invoices with positive residual and due date before the approved business date. Compute `overdue_days = business_date - invoice_date_due`.
4. Rank by the reviewed policy: overdue days descending, residual descending in the single base currency, stable invoice identifier ascending. Display ranking factors; never insert an LLM score.
5. Prepare unsent communication text and an itemized proposed activity for every selected target. A draft can be edited; any edit updates the effect-set digest.
6. Before writes, show exact targets and proposed fields. Require explicit per-item approval. Bind approval to the capability version digest, effect-set digest and current target-state digest.
7. Recheck user access, company scope, target state and version digest immediately before each create. Deny if the approval is stale or effective permissions changed.
8. Create only the selected `mail.activity` records. Do not call native follow-up send, email, SMS, payment, reconciliation or journal-entry actions.
9. Verify activity existence, model/record linkage, owner, type, deadline and selected item count through live ORM/postcondition evidence.
10. Persist a bounded run summary with actor, company, exact version, digest, request key, status and evidence references. Do not store full invoice values or draft communication bodies in durable evidence.

## Run and effect states

- Run: `preview`, `awaiting_effect_approval`, `executing`, `completed`, `denied`, `failed`, `partial`, `unverified`, `cancelled`.
- Effect: `proposed`, `approved`, `denied`, `attempted`, `committed`, `failed`, `partial`, `unknown`.
- A run can be `completed` while an effect remains `unknown`; the interface must not collapse this into a successful business outcome.
- Duplicate submissions use a request key and must not create duplicate activities. The key must permit intentional later runs with new request IDs.
- A permission or state change after preview forces a fresh preview and approval.
- If a transaction rolls back or verification is unavailable, report `failed`/`unknown`; never infer success from a tool return code alone.

## Benchmark isolation

Arms A/B/C share the same frozen synthetic cases, business date, one-company/one-currency ranking policy, user permissions and activity allow-list. Disable all email/SMS settings and never invoke sending routes. Keep provider access off for the provider-free control; call a paid or metered provider only after a separate budget approval. Reset the database to the same snapshot between arms; preserve logs and aggregate measurements only.
