"""Dry-run the complete classroom exercise in Odoo shell; save no state."""
from odoo.exceptions import AccessError

DB = "isms_restore_verify_classroom_1205"
if env.cr.dbname != DB:
    raise SystemExit("This rehearsal is restricted to the classroom database")
base = env(context={**env.context, "mail_notify_force_send": False})
incident = base.ref(DB + ".incident")
grade = base.ref(DB + ".grade")
enrollment = base.ref(DB + ".enrollment")
users = base["res.users"]
actor = lambda name: users.search([("login", "=", name)], limit=1)
lecturer = actor("campus.lecturer@orgil.example")
no_totp = actor("campus.registrar@orgil.example")
reviewer = actor("campus.reviewer@orgil.example")
ciso = actor("classroom.ciso@formula.example")
assert lecturer and no_totp and reviewer and ciso
assert (incident.state, grade.state, enrollment.score) == ("incident", "draft", 78)
def stage(expected):
    assert incident.state == expected
    tickets = incident.helpdesk_ticket_ids
    assert len(tickets) == 1 and tickets.stage_id == base.ref("university_isms_helpdesk.stage_"+expected)
try:
    stage("incident")
    incident.with_user(ciso).action_report()
    stage("report")
    incident.with_user(ciso).action_investigate()
    stage("investigate")
    grade.with_user(lecturer).action_submit()
    for blocked in (lecturer, no_totp):
        try:
            grade.with_user(blocked).action_approve()
        except AccessError:
            pass
        else:
            raise AssertionError("Unauthorised approval")
    assert enrollment.score == 78 and grade.state == "submitted"
    grade.with_user(reviewer).action_approve()
    assert (enrollment.score, enrollment.grade_revision, grade.state) == (84, 1, "approved")
    assert grade.approver_id == reviewer and grade.requester_id == lecturer
    incident.with_user(ciso).write({
        "containment":"Тусдаа хяналт дуустал өөрчлөлтийг хүлээлгэсэн.",
        "root_cause":"Жишээ дүнгийн хуудсанд лабораторийн оноо орхигдсон.",
        "resolution":"Батлагч эх баримтыг тулгаж 78→84 засварыг баталсан.",
        "lessons_learned":"Хоёр дахь ажилтан нийлбэр болон эх баримтыг тулгана.",
    })
    incident.with_user(ciso).action_resolve()
    stage("resolve")
    incident.with_user(ciso).action_close()
    stage("close")
    audit = base["isms.audit.log"].search([
        ("res_id","in",[enrollment.id, grade.id]), ("model","in",["campus.enrollment","campus.grade.change"]),
        ("user_id","=",reviewer.id),
    ])
    assert audit
    print("Helpdesk stages 5/5, grade 78→84 (revision 1), separated roles, TOTP guard and audit PASS; rehearsal rolled back.")
finally:
    base.cr.rollback()
