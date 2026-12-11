# Research: Odoo native capability composition and first-case baseline

**Feature**: `004-capability-studio-v02`
**Date**: 2026-12-11 (Europe/Madrid)
**Research status**: Direct source and installed-database inspection complete for the bounded questions below; user evaluation, comparative timing and the proposed Studio architecture remain untested.

## Questions

1. Which Odoo 20 native mechanisms can be composed and reused for the collections case?
2. Does Odoo already provide enough of this case that a Studio implementation would duplicate it?
3. What boundary can safely distinguish a reusable capability from an agent, skill, server action, automation or a chat session?

## Method and environment

Inspected the running local Odoo 20 Enterprise container and the installed `inv00_lab` database. `/web/webclient/version_info` in the preserved Explorer research identified the build as `20.0+e-20261202`. A read-only query on 2026-12-11 found these modules installed: `ai` 20.0.1.0, `account_followup` 20.0.1.1, `account_reports` 20.0.1.0, `base_automation` 20.0.1.0 and `web` 20.0.1.0. No Odoo source file was copied into the repository. Hashes below identify the exact local source that was inspected.

The checks were scoped to native models and UI/extension points relevant to AI agents, skills, actions, automation, access and collections. They do not establish that no equivalent exists in every Odoo Enterprise addon or future build. The prior INV-00 research remains the wider index; this pass verifies only the points needed for v0.2.

The existing Explorer RPC `_check_reader` is intentionally restricted to the configured `inv00_lab` database and `odoograph_causal_lab.group_reader`. It is therefore not a usable graph RPC in the separate validation database. The capability module will reuse only Explorer's local, sanitized `structural_snapshot()` projection behind its own Capability Studio access check, then revalidate live model/field metadata as the current Odoo user. This does not broaden the Explorer RPC or its causal-capture database guard.

## Findings

### Native AI and workflow primitives

| Concern | Observed in the local Odoo 20 source | Consequence for Capability Studio |
|---|---|---|
| Agents | `ai.agent` stores a system prompt, skills, sources, active state and allowed agent relations. Agent configuration is persistent. | Reuse the native agent as an execution component where suitable. An agent record alone is not the complete business capability contract. |
| Skills | `ai.skill` stores instructions and references `ir.actions.server` records exposed as AI tools. Skills can be guidance-only or executable. Native skills are immutable. | Reference compatible native skills; keep a Studio contract version separate from native skill records. |
| Tools | AI-enabled server actions expose a name/schema/description and are dispatched through Odoo AI tool methods. Standard server actions can also execute code, create/write records and chain actions. | Use only explicitly allow-listed, inspected tools. Do not generate or run arbitrary Python as the default capability mechanism. |
| Delegation | `ai.agent.allowed_agent_ids` controls configured agent delegation; `ai.session` retains parent linkage and runtime state. | Delegation is a reusable native mechanism, but session state is run-time state, not a published business capability. Full automatic delegation remains an Explorer limitation. |
| Automation | `base.automation` persists trigger and action-server configuration, including on-create/write, date, message and webhook trigger families. | Automation is available as an optional future trigger. The first pilot should start on explicit user action so review/approval remains visible. |
| Access | Odoo 20 uses `ir.access` for model permissions and restrictions; calls execute within an environment containing an effective user and company context. | Contract-declared access is descriptive and restrictive; actual permissions must be checked again as the initiating user at run time. |
| UI | Native Odoo includes action/form/menu mechanisms and Owl-based web client components. The AI app provides agent interactions; AI server actions and agent triggers are configured in Odoo. | Reuse normal Odoo navigation, actions, components and views; add only the collections workspace and contract/editor UI needed for the hypothesis. |
| Version/publication | No capability-wide version, approval-digest or publish/retire lifecycle was found in the inspected `ai.agent`, `ai.skill`, AI action and automation models. This is a bounded negative finding, not proof of absence across all addons. | A small versioned Studio layer may add value if further investigation confirms no native lifecycle already covers the user journey. |

### Collections baseline already exists

The conventional Odoo baseline is specifically the installed `account_followup` app plus the Aged Receivable report, not a blank spreadsheet. In the inspected source, `account_followup.followup.line` persists reminder delays, email and SMS template settings, and activity scheduling fields (`create_activity`, summary, note, type and responsible person). Partner and invoice extensions calculate follow-up state and outstanding amounts. The follow-up processing path can send email/SMS and can create activities, so the benchmark must explicitly disable outbound communications.

The Odoo 20 documentation says payment follow-up levels trigger based on overdue days, and points users to Aged Receivable for outstanding invoices and due dates. It also documents AI agents configured with system prompts, skills and sources, and AI server actions that select tools; automatic and scheduled agent triggers are supported. These facts mean the core collections workflow is not novel. The proposed Studio contribution must be demonstrated as the integrated, inspectable, editable, versioned and verifiable capability lifecycle, not as basic aging, reminders or activity creation.

The local `account.move` implementation exposes `move_type`, `state`, `invoice_date_due`, `amount_residual` and `payment_state`; the implementation plan must verify the live model access and date/residual semantics in the pilot database. First benchmark data should use one company and one currency for deterministic amounts, with a second company used only as a denial/isolation case.

### Proposed bounded differentiator

Test whether a Studio-managed capability can keep a single reviewable artifact across:

1. business intent and explicit inputs;
2. graph-backed, live-checked model/field/dependency references;
3. a policy with an explainable priority order;
4. native agents/skills/tools and an allow-listed workflow;
5. the purpose-built workspace and human approvals;
6. immutable published revision and later reuse;
7. bounded effect verification and provenance.

The LLM may draft the proposal. A deterministic validator must validate shape, references, compatibility, workflow and constraints independently. Odoo remains the source of truth for invoices, permissions and activity records. The planned evaluator can decide that normal Odoo follow-up is the better solution and reject or reduce Studio's scope.

## Three-arm benchmark design to preregister

- **A — Conventional Odoo**: Configure the existing Aged Receivable / `account_followup` workflow with email and SMS disabled; use its follow-up levels, report and activity handling.
- **B — Native AI agent**: Configure a native `ai.agent` and skill/tool set for the same intent and dataset, with only read tools plus the user-confirmed activity action. Use the same user permissions, reviewed priority policy and explicit confirmation.
- **C — Capability Studio**: Build, publish and reuse a Studio capability, including its workspace and deterministic contract checks.

Keep the frozen synthetic records, company scope, policy, account user, allowed activity, acceptance rubric and starting state equivalent. Randomize arm order for timed tasks. Measure setup time, review/intervention count, eligibility and priority accuracy, prohibited/incorrect operations, repeat runs, later edits, permission revocation behavior, resources, run latency, user comprehension and verified activity outcomes. Report per-task observations and sample limits; no product superiority claim from the laboratory pilot.

**Proposed decision threshold for plan review**: C must have zero prohibited financial/outbound effects and no worse functional correctness/security than the better baseline, while improving at least one of (time to create/revise/reuse, required human interventions, or comprehension) by at least 20% on the preregistered representative tasks. If it does not, retain the native path or narrow the capability lifecycle instead of expanding a duplicate collections product. This is a pilot decision threshold, not a statistically generalizable market claim.

## Source evidence

All paths below refer to `/opt/odoo/odoo/addons` inside the `odoo20_app` container at build `20.0+e-20261202`.

| File | SHA-256 |
|---|---|
| `ai/models/ai_agent.py` | `8aa4519f6b3ff1d80b9646f61329be7415067015221fb244a01c1f3bd2697c53` |
| `ai/models/ai_skill.py` | `0dd31e820897b673a0ad53027fc18cbccf5bf75e83081c62bb0e9456e70f7ebf` |
| `ai/models/ai_tool.py` | `82a53d9006dbe5c331e919376f8a8e8a067ed8072a8d949edd2ad780f5c3ea37` |
| `ai/models/ai_session.py` | `364e5991d2b71d530bfce8471e915b2ab4838ba42d549d73a8b657bad134ba0e` |
| `ai/models/ir_actions_server.py` | `dbcb6512d47aa435ecc7d787baff9e6d5a676fee43abfc8457d8726e3ddbf772` |
| `ai/views/ir_actions_server_views.xml` | `b51ca162631db02551f3160a6ec57e14cf8e538af582bec8dc1f825a47d50daa` |
| `base_automation/models/base_automation.py` | `f9705ba4c9e2a1b2e6ea9c96f95441536b9329cbe55d44847945cc815968a23c` |
| `base/models/ir_access.py` | `e144d6d7fe1700e5937158cedd23c97b1a3b5f6a40821b863e33226198f24a51` |
| `account/models/account_move.py` | `d690dbd40adbad48384494c6570977682629940c5d21da46bf7fdb6f54bb8c1d` |
| `account_followup/models/account_followup.py` | `73a1d1dc8995ce55e8e0bb90409fb603fe864a2200ccb4312159161f4ced8873` |
| `account_followup/models/res_partner.py` | `bb1b1b84e029e9af9653504cfc4f6752f43501fb54488abf2a6b2240afd63bda` |

## External documentation

- [Odoo 20 AI](https://www.odoo.com/documentation/20.0/applications/productivity/ai.html)
- [Odoo 20 AI server actions](https://www.odoo.com/documentation/20.0/applications/productivity/ai/server-actions.html)
- [Odoo 20 customer invoices and payment follow-up](https://www.odoo.com/documentation/20.0/applications/finance/accounting/customer_invoices.html)
- [Odoo 20 backend actions](https://www.odoo.com/documentation/20.0/developer/reference/backend/actions.html)

## Limits and open items

- No comparative benchmark, latency/resource test or user study has been run for v0.2.
- The current `account_followup` configuration and exact menu behavior must be captured in the preflight protocol before benchmark setup.
- Access, multicompanies, date boundaries, currency behavior, duplicate retries and partial activity writes require explicit acceptance cases.
- A live AI benchmark may consume Odoo IAP credits; plan for a provider-free control first and do not spend credits without an explicit budget/authorization.
- MCP HTTP integration, automatic subagent creation, accessibility, graph performance and non-laboratory hosting remain pending from Explorer and must be retested only if the feature depends on them.
- Public redistribution of the Enterprise-derived graph remains on hold per `specs/003-explorer-v01/publication-review.md`; this planning work does not resolve that separate rights review.
