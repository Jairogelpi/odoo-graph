{
    "name": "Odoograph Explorer",
    "summary": "Read-only local explorer for Odoo agent activity and evidence",
    "version": "20.0.1.0.0",
    "author": "Odoograph",
    "license": "LGPL-3",
    "depends": ["odoograph_causal_lab", "web"],
    "data": ["security/ir.access.csv", "views/explorer_menus.xml"],
    "assets": {"web.assets_backend": [
        "odoograph_explorer/static/src/explorer.js",
        "odoograph_explorer/static/src/explorer.xml",
        "odoograph_explorer/static/src/explorer.scss",
    ]},
    "installable": True,
    "application": True,
}
