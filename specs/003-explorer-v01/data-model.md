# Explorer data model

Explorer persists no new business facts. It projects existing Odoo metadata and the causal journal.

| Projection | Source | Identity | Access and state |
|---|---|---|---|
| Execution | `odoograph_causal_event` origin event | immutable execution ID; optional native session | requester + allowed company; partial observation |
| Operation | prepared/attempt/returned/denied journal events | operation ID | visible only when an associated effect/record is currently readable |
| Effect | prepared event plus transaction marker and present SQL witness | `causal:<event id>` | current model, record and field access; attributed/refuted/unknown and continuity |
| Agent/tool catalog | live `ai.agent`/`ai.tool` models | Odoo model and record ID when exposed | ordinary ORM access; unavailable if absent/denied |
| Diagnostics | event/loss counts, enrollment config, retention | current user/company aggregate | no payload or configuration secrets exposed |
| Structural graph | generated allowlisted projection of `semantic/graph.json` | snapshot node ID and source hash | declared/registered addon/model/web-extension structure only; not live configuration |

No graph edge is synthesized from temporal proximity. Structural edges have declared/registered provenance and source references. Live agents/skills and their readable ORM relations appear separately in the catalog; the snapshot is versioned and hashed so staleness is visible.
