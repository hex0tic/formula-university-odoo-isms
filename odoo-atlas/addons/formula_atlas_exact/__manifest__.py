{
    "name": "Formula Atlas Reference UI",
    "version": "18.0.1.0.0",
    "summary": "Live Formula University workflows using the original Atlas templates",
    "license": "LGPL-3",
    "depends": [
        "formula_atlas_foundation", "auth_totp", "auth_signup",
        "campus_portal", "campus_isms_bridge", "formula_campus_web",
        "formula_command_center", "formula_incident_console", "formula_control_explorer",
        "formula_grade_studio", "formula_campus_finance", "formula_assistant",
    ],
    "assets": {
        "web.assets_backend": ["formula_atlas_exact/static/src/backend/atlas_menu.js"],
    },
    "installable": True,
}
