# Explorer v0.1 publication review

**Reviewed:** 2026-12-11 (Europe/Madrid)
**Scope:** Explorer v0.1 commit before any push to the public `origin` repository.

## Findings

- No screenshot, browser profile, database dump, customer record values, credential, or raw Enterprise source file is included in the proposed commit.
- `addons/odoograph_explorer/data/structural_graph.json` is a reduced structural projection (1,674 nodes, 4,018 relations). It contains addon/model/field identifiers, relationships, version and installed-state labels, and relative provenance references. It excludes source code and business values.
- The projection is generated from `specs/001-mapa-agentes-odoo/semantic/graph.json`, which derives from Enterprise installation inventory.
- The existing `specs/001-mapa-agentes-odoo/closure/publication-review.json` marks the Enterprise inventory and derived graph groups `awaiting_rights_review`, with no authorization reference.
- Odoo's published Enterprise license forbids publishing or distributing copies of the Software and permits distribution of compatible modules. The published text does not expressly resolve whether this reduced, Enterprise-derived structural index can be republished.

## Decision

**Local commit: accepted. Public redistribution: pending rights review.** No public push should include the snapshot unless project ownership records a valid authorization or approves and documents a reduced projection whose provenance is cleared. This review is a technical publication gate, not a legal opinion.

## Private captures

The validation report describes browser captures shown inline in the Codex chat; no screenshot files were materialized in the repository or included in the commit.
