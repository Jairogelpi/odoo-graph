# Internal ORM contract

All calls run through Odoo's authenticated ORM service; no external HTTP endpoint is added.

- `odoograph.explorer.overview()` → execution count, last timestamp, recorded loss count, enabled boolean, retention days, coverage boundary.
- `odoograph.explorer.activity(offset, limit)` → current-user/company items, `has_more`, `next_offset`, effective limit. Limit is clamped to 1–50.
- `odoograph.explorer.execution(id, operation_offset, effect_offset, page_size)` → existing causal reconciliation plus per-list `*_truncated` and next offsets. Page size is clamped 1–100 by the causal store.
- `odoograph.explorer.resolve(reference)` → minimized reference projection or null; no raw values.
- `odoograph.explorer.catalog()` → permitted live model availability and counts, not a fictional graph.
- `odoograph.explorer.structure_graph(query, node_id, offset, limit)` → searched/paged structural snapshot nodes, neighborhood edges, declared/registered provenance and source version/hash.

Every method requires the lab database, non-superuser execution, and the causal reader group. Execution and evidence authorization is delegated to the established causal store.
