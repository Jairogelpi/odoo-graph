# Implementation Plan: Odoograph Explorer v0.1

**Branch**: `003-explorer-v01` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

## Summary

Deliver a local, read-only Odoo 20 web-client product using an OWL client action. It reads through the existing authorized causal store and live Odoo model metadata. It adds safe pagination, explicit truncation and a real dashboard/inspector; no copied fixture graph, cloud service or business writes.

## Technical Context

- **Language**: Python 3.14; Odoo 20 OWL 3 JavaScript/XML/SCSS.
- **Dependencies**: `odoograph_causal_lab`, `web`; native Odoo ORM and web client.
- **Storage**: existing causal PostgreSQL event journal only.
- **Target**: Odoo Enterprise 20 Docker, database `inv00_lab`.
- **Performance**: read-only pages bounded to 25, offset pagination; no polling faster than 30s.
- **Constraint**: remain off until a lab operator enrolls targets; local Docker only.

## Constitution Check

- Native extension evaluated first; OWL action chosen to reuse authentication, permissions, assets and menu.
- Existing causal store and inventory reports reused; no duplicate event graph.
- Evidence states retain unknown and provenance; no inference from UI appearance.
- ORM permissions and company scope enforced server side. No values, prompts, secrets, or outbound calls.
- Research commits and reserve remain unchanged.
- Performance/no-interference is a measured follow-up gate; no general capture claim.

## Research decisions

See [research.md](research.md). Existing source: INV-00.13.3 report and Odoo 20 Enterprise source. Decision: native client action; no standalone app. New addon separates UI from experimental capture and uses the existing store API. Because existing API caps operations and effects, the inspector must surface truncation until paging is added to the store. User/requester identity and native-session correlation are not silently repaired by presentation logic; the implementation will label unavailable identity explicitly and retain actor checks.

## Project Structure

```text
addons/odoograph_explorer/
  __manifest__.py
  models/explorer.py
  views/explorer_menus.xml
  security/ir.access.csv
  static/src/explorer/{explorer.js,explorer.xml,explorer.scss}
specs/003-explorer-v01/{spec,plan,research,data-model,quickstart,tasks}.md
```

## Implementation sequence

1. Add isolated addon, access group/menu/client action and bounded authorized read façade.
2. Implement Overview/Live and execution inspector with state labels and evidence resolution.
3. Implement agent inventory/graph from live `ir.model`/AI metadata where discoverable, and Diagnostics/Settings limitations.
4. Install/upgrade against `inv00_lab`; validate live route, current-reader access, denied access, evidence resolution, empty state, health and logs.

## Deployment

Copy addon into `odoo20/extra-addons`, run `odoosh/deploy.ps1 -Version 20 -Database inv00_lab -Modules odoograph_explorer -InstallNew`, then health/log verification. Keep capture policy disabled.
