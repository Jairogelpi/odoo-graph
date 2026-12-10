# Quickstart

1. Copy `addons/odoograph_explorer` to `odoo20/extra-addons/odoograph_explorer`.
2. Deploy on the lab database:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\User\Desktop\odoo-enterprise-docker\odoosh\deploy.ps1" -Version 20 -Database inv00_lab -Modules odoograph_explorer -InstallNew
```

3. Sign into `http://localhost:8070` with a user in `odoograph_causal_lab.group_reader`; open Odoograph → Explorer.
4. With capture disabled, expect an empty activity state. Enrollment is configured by a lab operator through the existing `odoograph.causal.policy` setting; there is no UI write path.
5. To inspect an enrolled execution, open Overview/Live and select a row. Evidence resolution is checked against current ACLs.

## Validation

After deploy, check `/web/health` is 200 and `docker logs --tail 60 odoo20_app` contains no ERROR/CRITICAL/Traceback. In Odoo verify the menu loads for an authorized lab reader and is absent/denied for an ordinary user. Verify no capture policy change after using Explorer.
