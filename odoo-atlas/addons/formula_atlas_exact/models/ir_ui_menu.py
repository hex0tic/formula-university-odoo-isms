"""Advertise Atlas routes only on menus Odoo already exposes to the current user."""
from odoo import models


MENU_ROUTES = {
    "university_isms.menu_isms_root": "/atlas/sentinel/I02",
    "university_isms.menu_isms_incident_all": "/atlas/sentinel/I02",
    "university_isms.menu_isms_incident_mine": "/atlas/sentinel/I02?scope=mine",
    "university_isms.menu_isms_assets": "/atlas/sentinel/I05",
    "university_isms.menu_isms_risk": "/atlas/sentinel/I03",
    "university_isms.menu_isms_risk_matrix": "/atlas/sentinel/I03",
    "university_isms.menu_isms_soa": "/atlas/sentinel/I04?scope=selected",
    "university_isms.menu_isms_control_all": "/atlas/sentinel/I04",
    "university_isms.menu_isms_policy": "/atlas/sentinel/I09",
    "university_isms.menu_isms_audit_log": "/atlas/sentinel/I10",
    "formula_command_center.menu_formula_command_center": "/atlas/sentinel/I01",
    "formula_incident_console.menu_formula_incident_console": "/atlas/sentinel/I02",
    "formula_control_explorer.menu_formula_control_explorer": "/atlas/sentinel/I04",
    "university_isms_evidence.menu_isms_evidence_vault": "/atlas/sentinel/I06",
    "university_isms_inventory_catalog.menu_inventory_asset_catalog": "/atlas/sentinel/I16",
    "university_isms_inventory_catalog.menu_catalog_standalone": "/atlas/sentinel/I16",
    "university_isms_helpdesk.menu_isms_helpdesk": "/atlas/sentinel/I15",
    "campus_university.menu_campus_root": "/atlas/operations/O01",
    "campus_university.menu_grade_change": "/atlas/operations/O02",
    "campus_university.menu_course": "/atlas/operations/O04",
    "campus_university.menu_program": "/atlas/operations/O04?kind=program",
    "formula_grade_studio.menu_formula_grade_studio": "/atlas/operations/O02",
    "formula_campus_web.menu_admissions": "/atlas/operations/O03",
    "formula_campus_web.menu_public": "/atlas/operations/O05",
    "formula_campus_web.menu_program": "/atlas/operations/O05",
}
INTERNAL_ONLY = "base.group_user"
REPORTER = "university_isms.group_isms_reporter"
REGISTRAR = "campus_university.group_campus_registrar"
ADMIN = "base.group_system"


class IrUiMenu(models.Model):
    _inherit = "ir.ui.menu"

    def load_web_menus(self, debug):
        menus = super().load_web_menus(debug)
        user = self.env.user
        if not user.has_group(INTERNAL_ONLY):
            return menus
        sentinel = user.has_group(REPORTER)
        registrar = user.has_group(REGISTRAR)
        administrator = user.has_group(ADMIN)

        def atlas_target(menu):
            if not menu.get("actionID"):
                return None
            target = MENU_ROUTES.get(menu.get("xmlid"))
            if target and target.startswith("/atlas/sentinel/") and not sentinel:
                return None
            if target == "/atlas/operations/O01" and not (registrar or administrator):
                return None
            if target == "/atlas/operations/O03" and not registrar:
                return None
            return target

        return {
            key: dict(menu, atlasRoute=target) if (target := atlas_target(menu)) else menu
            for key, menu in menus.items()
        }

    def _atlas_action_entry(self, slug):
        """Resolve a standalone URL only through the caller's visible menu tree."""
        action = self.env.ref(slug, raise_if_not_found=False) if "." in slug else None
        for menu in self.load_web_menus(False).values():
            if not menu.get("atlasRoute") or not menu.get("actionID"):
                continue
            if (slug in (str(menu["actionID"]), menu.get("actionPath"))
                or (action and (action._name, action.id) == (menu["actionModel"], menu["actionID"]))):
                return menu["atlasRoute"]
        return None
