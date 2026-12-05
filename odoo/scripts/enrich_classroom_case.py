"""Fill in the demonstration schedule and a reviewed evidence file."""
import base64
from datetime import timedelta
from odoo import Command, fields

DB = "isms_restore_verify_classroom_1205"
if env.cr.dbname != DB:
    raise SystemExit("Only the isolated classroom database is supported.")
env = env(context={**env.context, "mail_notify_force_send": False})
offering = env.ref(DB + ".offering")
student = env.ref(DB + ".student")
enrollment = env.ref(DB + ".enrollment")
term = env["campus.academic.term"].search([("state","=","open")],order="date_start desc",limit=1)
assert term
if not offering.term_id:
    offering.write({"term_id":term.id, "semester":term.code})
if not env["campus.session"].search_count([("offering_id","=",offering.id)]):
    start = fields.Datetime.now() + timedelta(days=1)
    env["campus.session"].create({"offering_id":offering.id, "start":start,
                                  "end":start+timedelta(minutes=90),"room":"FU-ҮЗ-01","kind":"lab"})
marker="[CLASSROOM-ISMS-01] Үнэлгээний нотолгоо"
Evidence=env["isms.evidence"]
row=Evidence.search([("name","=",marker)],limit=1)
ciso=env["res.users"].search([("login","=","classroom.ciso@formula.example")],limit=1)
assert ciso and ciso.totp_enabled
if not ciso.email:
    ciso.email=ciso.login
if not row:
    doc = ("ЗОХИОМОЛ ДАСГАЛ — CLASSROOM-ISMS-01\\n"
           "Шалгалт 48 + даалгавар 30 + лаборатори 6 = 84.\\n"
           "Анхны 78 оноонд лабораторийн оноо ороогүй байв.\\n").encode()
    row=Evidence.create({
       "name":marker,"file_name":"CLASSROOM-ISMS-01-evidence.txt",
       "attachment":base64.b64encode(doc),"asset_id":env.ref(DB+".incident").asset_ids.filtered(lambda a:a.code=="AST-002").id,
       "risk_id":env.ref(DB+".incident").risk_ids.filtered(lambda a:a.code=="RSK-01").id,
       "control_ids":[Command.set(env["isms.control"].search([("code","in",["5.3","5.28"]) ]).ids)],
       "reviewer_id":ciso.id,"valid_until":fields.Date.add(fields.Date.context_today(env.user),days=90),
    })
if row.state=="draft":
    row.action_submit()
if row.state=="submitted":
    row.with_user(ciso).action_approve()
assert row.state=="approved" and row.version==1 and row._digest_check()=="match"
env.cr.commit()
print(f"Classroom class {offering.id}; evidence {row.id}: separate review and attachment hash verified.")
