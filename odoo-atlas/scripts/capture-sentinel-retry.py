"""Render the actual Atlas incident failure path with a fault injected only in this Odoo shell."""
from types import SimpleNamespace
from unittest.mock import patch

from odoo.exceptions import AccessError, UserError
from odoo.http import _request_stack, Response
from odoo.addons.formula_atlas_exact.controllers.sentinel import AtlasSentinel
from werkzeug.exceptions import Forbidden

if env.cr.dbname != "isms_restore_verify_atlas_1205":
    raise SystemExit("Restricted to the local Atlas database.")

user = env["res.users"].search([("login", "=", "classroom.ciso@formula.example")], limit=1)
assert user and user.has_group("university_isms.group_isms_analyst")
caller = env(user=user.id, su=False)
service = type(caller["formula.incident.console"])

class LocalRequest:
    env = caller
    session = SimpleNamespace(uid=user.id, debug=False)
    def make_response(self, markup, headers, status):
        return Response(markup, headers=headers, status=status)

controller = AtlasSentinel()
_request_stack.push(LocalRequest())
try:
    with patch.object(service, "get_incident_rows", side_effect=UserError("Temporary incident service outage")):
        rendered = controller.sentinel("I02", scope="overdue", query="")
        assert rendered.status_code == 503
        markup = rendered.get_data(as_text=True)
        assert 'data-atlas-screen="I19"' in markup and 'scope=overdue' in markup
    with patch.object(service, "get_incident_rows", side_effect=AccessError("Not authorized")):
        try:
            controller.sentinel("I02")
        except Forbidden:
            pass
        else:
            raise AssertionError("Authorization failure was rendered as availability failure.")
    print("--atlas-i19-begin--")
    print(markup)
    print("--atlas-i19-end--")
finally:
    _request_stack.pop()
    env.cr.rollback()
