"""Offline smoke rehearsal: use fictional input and block all HTTP transport."""
import json
import os
from unittest.mock import patch
from odoo.addons.formula_integration_hub.models.siem import build_siem_payload
from odoo.addons.formula_integration_hub.models.transport import HttpTransport

DB = "isms_restore_verify_classroom_1205"
if env.cr.dbname != DB:
    raise SystemExit("Only the isolated classroom database is supported.")
base = env(context={**env.context, "mail_notify_force_send": False, "no_reset_password": True})
endpoint = base["formula.integration.endpoint"]
last = {kind: endpoint.search([("kind","=",kind),("name","=like","Үзүүлэн · %")],limit=1)
        for kind in ("sso","lms","siem")}
assert all(last.values()) and not any(x.enabled for x in last.values())
try:
    with patch("requests.sessions.Session.request", side_effect=AssertionError("External HTTP is disabled in the rehearsal")), \
            patch.dict(os.environ, {"FORMULA_CLASSROOM_LMS_TOKEN":"fixture-simulation", "FORMULA_CLASSROOM_SIEM_TOKEN":"fixture-simulation"}):
        sso=last["sso"]
        sso.enabled=True
        base["formula.sso.group.rule"].create({"endpoint_id":sso.id,"idp_group":"classroom-student","group_id":base.ref("campus_university.group_campus_student").id})
        adapter=base["formula.sso.adapter"]
        user=adapter.provision_user(sso,{"sub":"classroom-identity-01","email":"offline-identity@formula.example",
                                    "email_verified":True,"name":"Үзүүлэн · Оюутан","groups":["classroom-student"]})
        assert user.has_group("base.group_portal") and not user.has_group("base.group_user")
        lms=last["lms"]
        lms.enabled=True
        course=base.ref(DB + ".offering")
        event=base["formula.moodle.adapter"].enqueue_offering_sync(lms, course)
        with patch.object(HttpTransport,"post",return_value=(200,json.dumps([{"id":77}]))):
            assert event._dispatch_one(), event.last_error
        assert base["formula.integration.mapping"].remote_for(lms,"campus.offering",course.id)=="77"
        siem=last["siem"]
        siem.enabled=True
        ident="offline-identity@formula.example"
        host="192.0.2.15"
        payload=build_siem_payload(base,"login_failed",{"login":ident,"ip":host,"outcome":"failure"})
        assert ident not in json.dumps(payload) and host not in json.dumps(payload)
        event=base["formula.integration.event"].enqueue(siem,"siem.login_failed",payload,"classroom-offline-probe")
        with patch.object(HttpTransport,"post",return_value=(200,"{}")):
            assert event._dispatch_one(), event.last_error
    print("Offline SSO role mapping, Moodle outbox with mock response, and pseudonymized SIEM event validated.")
finally:
    base.cr.rollback()
