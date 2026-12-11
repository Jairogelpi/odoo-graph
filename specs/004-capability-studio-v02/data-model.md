# Data Model and Contract Mapping

**Status**: Planning design; subject to the plan review gate.
**Scope**: Persistent capability definition/version, human approvals, bounded execution evidence and the v0.2 collections example.

## Relationships

```text
Capability 1 ── * CapabilityVersion 1 ── * Approval
                           │
                           └── 1 ── * CapabilityRun 1 ── * RunEffect
                                                    └── * EvidenceReference

CapabilityRun references one immutable published CapabilityVersion.
RunEffect references a declared allow-listed target and an explicit approval decision.
```

## Entities

| Entity | Purpose | Proposed attributes | Lifecycle / constraints |
|---|---|---|---|
| `odoograph.capability` | Stable identity and access scope for a reusable business function. | `name`, `description`, `owner_id`, `active`, `current_published_version_id`, `company_scope`, `create_uid/create_date`, `write_uid/write_date`. | Remains available after the originating conversation; root record contains no executable instructions. Access is restricted by Odoo permissions and company scope. |
| `odoograph.capability.version` | One declarative revision of the capability. | `capability_id`, monotonic `revision`, `schema_version`, `contract_json`, `contract_digest`, `target_odoo_version`, `validation_state`, `validation_report`, `state`, `source_version_id`, `published_by/date`. | Draft may be edited. Validated/approved/published versions are immutable. Edit creates a new draft. Digest is calculated over canonical JSON and binds approval/publication. No arbitrary Python, shell, SQL or unrestricted expression field. |
| `odoograph.capability.approval` | Durable decision about a precise version or effect selection. | `capability_version_id`, `contract_digest`, `run_id?`, `effect_set_digest?`, `actor_id`, `decision` (`approve`, `reject`, `revoke`), `reason`, `approved_at`. | Approval is invalid if its digest differs from the current validated contract, the data preview changed materially, or the user's permission was revoked. Publication and execution require separate approvals. |
| `odoograph.capability.run` | One attempt to execute a published version. | `capability_id`, `version_id`, `actor_id`, `company_id`, `request_key`, `input_fingerprint`, `started_at`, `finished_at`, `run_state`, `verification_state`, `summary_json`, `evidence_ids`. | Run record identifies the exact revision and actor. Durable run details use seven-day retention in the lab; reusable capability and published versions remain until explicitly retired/deleted per access policy. |
| `odoograph.capability.run.effect` | Itemized intended/actual effect for a run. | `run_id`, `effect_kind`, `target_model`, `target_record_id`, `before_reference`, `proposed_values_digest`, `approval_state`, `effect_state`, `after_reference`, `error_code`, `evidence_ids`. | The pilot permits only approved activity creation. Email, SMS, account move, payment and reconciliation effects are not expressible by the v1 contract. Record values and message bodies are not duplicated into long-lived traces. |
| `EvidenceReference` | Typed pointer to provenance or observed state. | `kind` (`graph`, `orm`, `causal`, `postcondition`, `documentation`), `source_version`, `reference`, `digest`, `observed_at`, `certainty`. | Reference and digest are retained; do not copy source code or full business values. `unknown` is a valid certainty and must not be presented as confirmed. |

## Contract terms

- **Objective**: the business outcome in plain language and a stable key.
- **Inputs**: explicit run parameters such as business date, company, user and optional selection. Defaults and allowed ranges are typed.
- **Data references**: Odoo model/field paths, intended operation, graph evidence, current Odoo registry status and company scope.
- **Dependencies**: required addons, model/field references, native agent/skill/tool identifiers and supported Odoo build range.
- **Tools**: references to known native agents, skills, AI-enabled server actions or finite internal operations. A reference never grants access by itself.
- **Permissions**: read/write allow-list, current user/company constraints and required human approvals. Actual ACL and record-rule decisions remain Odoo's responsibility at run time.
- **Workflow**: ordered finite `step_type` values; each step has typed inputs/outputs and explicit failure behavior.
- **UI**: finite, declared display components bound to contract data; no generated component code or executable template.
- **Expected results**: typed record/effect counts and invariants.
- **Verification**: deterministic postconditions and evidence sources; an absent or inaccessible witness yields `unknown`, not success.
- **Provenance**: request, author, source graph/build versions, references, model generation method, editor and approval identities.
- **Publication state**: draft, validated, approved, published or retired, bound to the revision digest.

## Collections-specific data

Read `account.move` fields after live ORM validation: `move_type`, `state`, `invoice_date_due`, `amount_residual`, `payment_state`, `partner_id`, `company_id` and `currency_id`. Include only posted customer invoices with a positive residual and a due date earlier than the approved business date. For the ranking benchmark, use one operating company and one currency. Proposed priority order is overdue days descending, residual descending, then stable invoice identifier ascending, subject to accounting-user approval. Show the factors beside each row.

Read customer identity from `res.partner` subject to access and company rules. A proposed follow-up `mail.activity` includes target record, activity type, summary, note, deadline and responsible user. Each activity item is previewed and individually selectable. No `mail.mail`, SMS, journal entry, payment, reconciliation or invoice mutation is allowed.

## State rules

```text
Draft --deterministic validation passes--> Validated
Validated --authorized human approves digest--> Approved
Approved --publish approved digest--> Published
Published --explicit retirement--> Retired
Draft/Validated --edit--> new Draft revision (old revision retained)
Published --edit--> new Draft revision (published revision remains immutable)
```

A run follows a separate lifecycle: `preview → awaiting_effect_approval → executing → completed | denied | failed | partial | unverified`. A user may cancel before execution. Permission and target state are checked again after approval and immediately before each write. An effect can be confirmed only with a postcondition witness for the target record. Restoring an older release restores configuration only; it does not reverse prior business records.

## Access and retention

- Capability owner and designated administrators may edit drafts and request publication; only authorized reviewers can approve/publish.
- Runtime readers see only records allowed by their Odoo user and allowed companies. Access revocation between preview and effect blocks the write.
- Business writes run as the initiating user, with no `sudo` path. Any metadata-only privileged lookup must be justified and cannot retrieve business values outside that identity.
- Store contract/version/provenance needed for reuse and audit. Store only input fingerprints, record references and effect summaries in run evidence. Keep detailed run/effect records for seven days in the laboratory, matching the retained Explorer capture policy; make any later retention policy a separate product decision.
- Draft communication text is ephemeral to the reviewed workspace and is not dispatched or copied into a queue.
