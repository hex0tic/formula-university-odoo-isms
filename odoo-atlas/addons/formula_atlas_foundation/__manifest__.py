{
    "name": "Formula Atlas Foundation",
    "summary": "Formula University semantic tokens and role-aware workspace navigation",
    "version": "18.0.1.0.0",
    "category": "Themes/Backend",
    "license": "LGPL-3",
    "depends": ["formula_design_system", "website", "auth_totp"],
    "data": ["views/login.xml"],
    "assets": {
        "web.assets_frontend": [
            "formula_atlas_foundation/static/src/scss/atlas.scss",
            "formula_atlas_foundation/static/src/scss/login.scss",
            "formula_atlas_foundation/static/src/js/appearance.js",
        ],
        "web.assets_backend": [
            "formula_atlas_foundation/static/src/scss/atlas.scss",
            "formula_atlas_foundation/static/src/scss/workspace.scss",
            "formula_atlas_foundation/static/src/js/appearance.js",
            "formula_atlas_foundation/static/src/js/workspace.js",
            "formula_atlas_foundation/static/src/xml/workspace.xml",
        ],
    },
    "installable": True,
}
