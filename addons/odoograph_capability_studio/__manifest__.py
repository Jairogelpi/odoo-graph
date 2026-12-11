{
    "name": "Odoograph Capability Studio",
    "summary": "Laboratory prototype for versioned, reviewable Odoo capabilities",
    "version": "20.0.0.1.0",
    "author": "Odoograph",
    "license": "LGPL-3",
    "depends": [
        "account_followup",
        "ai",
        "mail",
        "odoograph_causal_lab",
        "odoograph_explorer",
        "web",
    ],
    "data": [
        "security/groups.xml",
        "security/access.xml",
        "views/capability_views.xml",
        "data/cron.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "odoograph_capability_studio/static/src/capability_studio.js",
            "odoograph_capability_studio/static/src/capability_studio.xml",
            "odoograph_capability_studio/static/src/capability_studio.scss",
        ],
    },
    "application": True,
    "installable": True,
}
