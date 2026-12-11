# Capability Studio v0.2 — Local validation report

## Environment and deployment

- Odoo Enterprise `20.0+e-20261202`, local Docker stack `odoo20_app`.
- Database `inv00_capability_studio_validation`, an isolated clone of `inv00_explorer_validation`; the source database was left untouched.
- Addon `odoograph_capability_studio` installed and upgraded locally. Commit `95b954a` was pushed to `codex/capability-studio-v02` using Jairogelpi; the user explicitly requested pushing this stabilization/compiler follow-up while Enterprise snapshot redistribution rights remain unresolved. Neither push resolves those rights.
- Automated fixtures and the independent integration harness create synthetic invoices and customers in the validation clone. They do not use existing customer invoices as fixtures.
- No provider, email/SMS send, payment, reconciliation, stock move, or accounting-posting method was called.

## Automated checks

- Latest local Odoo post-install run: 17 post-tests, 0 failures, 0 errors (19 in Odoo test statistics) on `inv00_capability_studio_validation`.
- Deterministic fixtures cover partial selection, stale target, company scope, role revocation, actual `mail.activity` create-ACL revocation, approval boundaries, sequential idempotency, and retired-version denial.
- `tests/integration_concurrency.py` passed with separate PostgreSQL cursors and independent commits. Concurrent approval produced one approval; concurrent confirm/retry left exactly one activity; confirm versus version activation denied the stale run; confirm versus retirement left the old version retired and stale run denied; confirm versus cancellation ended cancelled with no activity. Serialization failures were retried up to the request retry limit.
- Separate-cursor verification and a Playwright follow-up HTTP request independently observed the committed activity. The harness observed unchanged mail/SMS queues, account-move count, and invoice residual/payment state. It does not claim a direct witness over every possible payment table.
- One full Playwright walkthrough passed from proposal through independent activity observation: run `completed`, verification `confirmed`, zero page errors. A later repeat attempt timed out at the login visibility step, so reliable repeatability remains open.
- `.github/workflows/capability-studio.yml` adds offline Python/XML/JSON checks and is included in this push; its GitHub run is pending. The existing GitHub `INV-00 integrity` workflow passed for published commit `95b954a` only: [run 48745637051](https://github.com/Jairogelpi/odoo-graph/actions/runs/48745637051).
- `git diff --check` and local Python/XML/JSON/JavaScript syntax checks passed.
- After repairing missing cloned filestore assets from the local source clone and recreating only `odoo20_app`, `/web/health` returned HTTP 200 and `docker logs --tail 60 odoo20_app` contained no `ERROR`, `CRITICAL` or `Traceback`.
- Odoo 20 starts HTTP during tests even with `--no-http`; `odoosh/deploy.ps1` uses `--http-port=0` for test runs to prevent collision with the live service.

## UI and usability

The isolated Playwright walkthrough covered proposal, validation, approval, publication, preview, confirmation, and an independent follow-up read of the created activity. The first complete run passed; the repeat run failed at a hidden login input and needs harness/UI investigation. No browser tabs belonging to the user were changed. A five-user formative study, accessibility review, and performance assessment were not conducted.

## Limits

- Integration checks are local lab harnesses, not CI tests. Post-commit evidence covers the approved activity and selected negative-effect counters; payment-table-wide absence is not independently established.
- The Playwright walk passed once but did not yet pass repeatedly. Accessibility, performance, comprehension and five-user formative research remain open.
- The frozen 24-case benchmark dataset is not prepared; see [benchmark.md](benchmark.md). Comparative A/B/C measures and business outcomes are unmeasured; no superiority claim is supported.
- Native MCP use and Odoo.sh/Online hosting remain unverified.
- Explorer's Enterprise-derived structural inventory remains under rights review; local lab use is retained. This follow-up push is explicitly user-directed and does not clear rights or authorize any later release.

## Compiler v0.3 specification started

The separate [Capability Compiler v0.3 specification](../005-capability-compiler-v03/spec.md) defines a typed bounded IR, finite primitive registry, graph-hint plus live-metadata resolution, dependency/type checks, deterministic digest, controlled interpreter, independent causal verification, and finite declarative UI descriptors. Collections, inventory and CRM are development scenarios; a fourth need is held out. The compiler implementation and held-out evaluation have not started. No generated code is evaluated.
