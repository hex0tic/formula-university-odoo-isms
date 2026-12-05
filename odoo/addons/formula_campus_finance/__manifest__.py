{
    "name": "Formula Campus Finance",
    "summary": "Term tuition, offline accounting and independently reviewed scholarships",
    "description": "Manage term tuition, independent scholarship review, and offline payments with Odoo Accounting.",
    "version": "18.0.1.0.0",
    "category": "Education",
    "license": "AGPL-3",
    "depends": ["account", "campus_academic_plus", "portal"],
    "data": [
        "security/finance_security.xml",
        "security/ir.model.access.csv",
        "views/finance_views.xml",
        "views/portal_templates.xml",
    ],
    "application": True,
    "installable": True,
}
