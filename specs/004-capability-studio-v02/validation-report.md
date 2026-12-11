# Capability Studio v0.2 — Local validation report

## Environment and deployment

- Odoo Enterprise `20.0+e-20261202`, local Docker stack `odoo20_app`.
- Database `inv00_capability_studio_validation`, created as a separate clone of `inv00_explorer_validation`; source database was left untouched.
- Addon `odoograph_capability_studio` installed and upgraded locally. No push had occurred when this report was first prepared; the user later explicitly requested pushing the branch despite the pending rights review.
- The cloned database contains 180 invoice rows; aggregate inspection showed 138 posted customer invoices and 128 matching a coarse current-date overdue predicate. No invoice or customer values were copied into this report.
- `ir_mail_server` count and `sms_sms` count were both zero in the validation DB at the time checked. Tests and install called no provider, email, SMS, payment, reconciliation, or accounting-posting method. No business execution was run.

## Automated checks

- Python syntax parsing and XML well-formedness: passed.
- `git diff --check`: passed before the latest doc-only edits; rerun at closeout.
- Odoo post-install test run: 8 test cases, 0 failures, 0 errors. Coverage: graph-grounded proposal, deterministic digest, unsupported intent, closed-schema and prohibited-write rejection, unknown model/field rejection, malformed nested JSON values, and denial for a user without the Studio role.
- Addon loaded with Odoo 20 security model `ir.access`; the earlier Odoo 19-style `ir.rule` approach was removed after Odoo 20 registry rejected it.
- Local deploy pipeline: `[BUILD OK]`; it installed/upgraded the module, restarted Odoo, and observed health success.
- Post-restart `/web/health`: HTTP 200. `docker logs --tail 60 odoo20_app` contained no `ERROR`, `CRITICAL`, or `Traceback` after the corrected cron and final deployment.
- Odoo 20 starts HTTP during tests even with `--no-http`; `odoosh/deploy.ps1` now uses `--http-port=0` only for test runs to prevent collision with the live service.

## UI and usability

The requested visual walkthrough was not completed. The connected Chrome controller remained at `about:blank` after the local Odoo navigation request timed out. No browser tabs belonging to the user were changed. A five-user formative study, accessibility review, and performance assessment were not conducted.

## Limits

- The current automated suite does not yet cover the full publication lifecycle, multi-company/access-revocation matrix, stale-preview denial, partial failure, concurrent retries, or exact approved activity postconditions against invoice fixtures.
- The frozen 24-case benchmark dataset is not prepared; see [benchmark.md](benchmark.md).
- Comparative A/B/C measures and business outcomes are all unmeasured; no superiority claim is supported.
- Native MCP use, automatic subagent delegation, Odoo.sh/Online hosting, broader accessibility and performance remain unverified.
- Explorer's Enterprise-derived structural inventory remains under rights review; local lab use is retained and public push remains blocked.
