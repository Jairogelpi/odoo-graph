# Capability Studio v0.2 Laboratory Quickstart

**Purpose**: Operate the local Capability Studio prototype and prepare the separate A/B/C benchmark. This document never enables provider calls or outbound communication.

## Preconditions

- Windows workspace: `C:\Users\User\Desktop\odoo-enterprise-docker`.
- Local Odoo 20 Enterprise stack is the only supported target (`odoo20_app`, HTTP `http://localhost:8070`, database port `5440`).
- Current build was inspected as `20.0+e-20261202`; module versions must be rechecked before a run.
- Use the isolated validation database `inv00_capability_studio_validation`, cloned from the existing `inv00_explorer_validation` lab clone; do not use `inv00_lab` for prototype writes. Do not copy real customer data into the test database.
- Enable Mailpit as an additional sink if needed. Keep email/SMS follow-up switches off and do not call any send methods.
- No IAP/paid provider calls are part of preflight. Obtain a budget decision before enabling the native AI benchmark arm.

## Preflight after implementation

```powershell
(Invoke-WebRequest -Uri 'http://localhost:8070/web/health' -UseBasicParsing -TimeoutSec 10).StatusCode
docker ps --format '{{.Names}} {{.Status}}'
```

The current validation database has the Odoo 20 module installed. Keep it as a laboratory clone; the frozen 24-case benchmark fixture has not yet been created. Recheck command credentials against the local workspace instructions before use; never print passwords into logs.

The fixture matrix should include: overdue posted invoice with residual; multiple overdue invoices for one customer; paid invoice; draft invoice; credit note; not-yet-due invoice; missing due date; same overdue days with different residual; exact tie; date-boundary case; out-of-scope company invoice; and invoice/customer whose access is revoked after preview. Keep the ranking data in one operating currency; use one second company only for denial/isolation.

## Three arms

1. **A — Conventional**: configure Aged Receivable and `account_followup` levels, with email/SMS disabled; use a fixed activity setup. Record setup and review time.
2. **B — Native agent**: configure `ai.agent`, `ai.skill` and only approved tools; use the same policy and per-effect confirmation. Keep external AI disabled unless its budget is approved.
3. **C — Capability Studio**: create, edit, validate, approve and publish one contract; run and reuse that published revision; approve a subset of proposed activities.

Reset to the same synthetic snapshot between arms. Randomize the order for timed user tasks. Record every intervention, correctness result, denied attempt, committed activity, resource/latency measurement and comprehension response. Compare the measured results to the preregistered 20% decision threshold in [research.md](research.md) and [plan.md](plan.md).

## Deploy only after task review and implementation approval

The Odoo 20 deploy script now assigns an ephemeral HTTP port during `-RunTests`; this avoids collision with the live service because Odoo 20 starts HTTP even with `--no-http` while tests run. Install on the isolated database with:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\User\Desktop\odoo-enterprise-docker\odoosh\deploy.ps1" -Version 20 -Database "inv00_capability_studio_validation" -Modules "odoograph_capability_studio" -RepoPath "C:\Users\User\Desktop\odoo-enterprise-docker\odoo-graph\addons" -InstallNew -RunTests
```

After an upgrade or restart, verify HTTP health and inspect recent `odoo20_app` logs for `ERROR`, `CRITICAL` or Python `Traceback` per the parent workspace `AGENTS.md`. Keep the test database and evidence. Never drop it without an explicit request.

## Current state and limits

Capability Studio is installed locally on Odoo 20 build `20.0+e-20261202`; eight module tests pass. Health is 200 and recent app logs are clean. The visual walkthrough did not complete because the connected Chrome controller remained on `about:blank` when navigating to local Odoo. The synthetic runtime edge-case matrix, A/B/C measurements, five-user study, accessibility and performance review remain outstanding. The user subsequently instructed pushing this branch. This does not clear the pending rights review for Explorer's Enterprise-derived snapshot.
