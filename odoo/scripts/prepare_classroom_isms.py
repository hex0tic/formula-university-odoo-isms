"""Prepare the fictional Formula University classroom exercise in Odoo 18.

Run from odoo/ against the isolated laptop classroom database:

    odoo shell -c /path/to/classroom-odoo.conf -d isms_restore_verify_classroom_1205 --no-http \
        < scripts/prepare_classroom_isms.py

Prefix the command with CLASSROOM_ISMS_APPLY=1 to save the staged records.
The default is a read-only preview. Use a synthetic classroom database with
outbound email and integrations disabled, including for the UI exercise.
The repository's odoo-shell.sh targets the live database.
"""

import os

from odoo import Command


DATABASE = "isms_restore_verify_classroom_1205"
CASE = "CLASSROOM-ISMS-01"
LABEL = f"[{CASE} | ЗОХИОМОЛ ДАСГАЛ]"
LECTURER = "campus.lecturer@orgil.example"
REVIEWER = "campus.reviewer@orgil.example"
BASE_SCORE = 78
PROPOSED_SCORE = 84
EVIDENCE = {
    "isms.asset": ("AST-002", "AST-003"),
    "isms.risk": ("RSK-01", "RSK-03"),
    "isms.control": ("5.3", "5.15", "5.24", "5.26", "5.28", "8.5", "8.15"),
}
POLICIES = ("POL-02", "POL-01", "POL-03", "POL-04")
MODELS = {
    "incident": "isms.incident",
    "program": "campus.program",
    "course": "campus.course",
    "offering": "campus.offering",
    "student": "campus.student",
    "enrollment": "campus.enrollment",
    "grade": "campus.grade.change",
}
MAIL_CONTEXT = {
    "tracking_disable": True,
    "mail_create_nosubscribe": True,
    "mail_notify_force_send": False,
}

INCIDENT_GUIDE = f"""{LABEL}
Багш жишээ дүнгийн хуудсан дээр 78 оноо байхад сургалтын системд 84
болгож өөрчлөх санал гарсныг анзаарчээ. Зөвшөөрөлгүй засвар орох гэж
байна уу, эсвэл үнэлгээнд орхигдсон 6 оноог нөхөх үндэслэлтэй юу?
Энэ дасгалд бодит оюутны мэдээлэл, бодит халдлага, бодит мэдэгдэл байхгүй.

1. Incident — илэрсэн зөрүү, эх сурвалж, бүрэн бүтэн байдалд учрах
   эрсдэлийг унш. Дасгалын хараат бус хянагчийг тодорхойл.
2. Report — ISMS бүртгэлд «Report» дарж бүртгэсэн цаг гарсныг шалга.
3. Investigate — МАБ шинжээч «Investigate» дарна. Дүнгийн ноорог,
   түүний эзэн, одоогийн дүн ба хувилбар, аудитын мөрийг тулга.
   Жишээ баримт: 48 (шалгалт) + 30 (даалгавар) + 6 (орхигдсон
   лаборатори) = 84. Эдгээр тоо нь дасгалын өгөгдөл. Хүсэлт гарахаас
   өмнө шууд өөрчлөлт орсон эсэхийг аудитын мөрөөр шалга.
4. Resolve — хяналт дуусах хүртэл хүсэлтийг хүлээлгэсэн гэж дасгалын
   containment-д тэмдэглэ. Жишээ дүнгийн хуудсанд лабораторийн оноо
   орхигдсоныг root cause, хараат бус хяналтаар зассаныг resolution-д
   тэмдэглээд «Resolve» дар. Дасгалын мэдэгдлийн шийдвэрийг тэмдэглэж,
   бодитоор илгээсэн гэж бүртгэхгүй.
5. Close — CISO баталсан хүн, дүн ба хувилбарын аудитын мөрийг шалгана.
   «Эх баримтын нийлбэрийг батлахаас өмнө хоёр дахь хүн тулгана» гэсэн
   сургамжийг бичээд «Close» дар. Helpdesk суусан бол үе шатыг тулга.
"""


def require_actor(env, login, group):
    user = env["res.users"].search([("login", "=", login)], limit=1)
    if not user or not user.has_group(group):
        raise RuntimeError(f"Existing classroom account {login} needs {group}.")
    return user


def read_evidence(env):
    records = {}
    for model, codes in EVIDENCE.items():
        found = env[model].search([("code", "in", codes)])
        records[model] = found
        registered_codes = found.mapped("code")
        missing = [code for code in codes if code not in registered_codes]
        print(f"{model}: {', '.join(registered_codes) or 'none'}")
        if missing:
            print(f"  Missing from register: {', '.join(missing)}")
    for control in records["isms.control"]:
        print(f"  A.{control.code}: SoA={control.implementation or 'unset'}, "
              f"applicable={'yes' if control.applicable else 'no'}, "
              f"selected={'yes' if control.selected else 'no'}, "
              f"evidence reference={'recorded' if control.evidence else 'missing'}")
    print("SoA values come from the existing register. Open each control to read "
          "its evidence and remaining work. Discuss MFA enrolment, independent log "
          "retention, and evidence custody as separate questions.")
    return records


def read_existing_case(env):
    records = {}
    for key, model in MODELS.items():
        record = env.ref(f"{DATABASE}.{key}", raise_if_not_found=False)
        if record:
            if record._name != model:
                raise RuntimeError(f"Classroom identifier has the wrong model: {key}.")
            records[key] = record
    if records and records.keys() != MODELS.keys():
        raise RuntimeError("Classroom records are incomplete. Inspect their external IDs "
                           "in the classroom copy before rerunning.")
    return records


def create_case(env, evidence, lecturer):
    def create(key, values, actor=None):
        model = env[MODELS[key]]
        record = (model.with_user(actor) if actor else model).create(values)
        env["ir.model.data"].create({
            "module": DATABASE, "name": key, "model": model._name,
            "res_id": record.id, "noupdate": True,
        })
        return record.with_env(env)

    assets = evidence["isms.asset"]
    incident = create("incident", {
        "code": CASE,
        "name": f"{LABEL} Дүнгийн зөрүү ба хараат бус хяналт",
        "description": INCIDENT_GUIDE,
        "category": "integrity",
        "severity": "medium",
        "reporter_type": "system",
        "impact_i": True,
        "asset_ids": [Command.set(assets.ids)],
        "risk_ids": [Command.set(evidence["isms.risk"].ids)],
        "control_ids": [Command.set(evidence["isms.control"].ids)],
    })
    program = create("program", {
        "code": CASE, "name": f"{LABEL} Сургалтын жишээ", "department": LABEL,
    })
    course = create("course", {
        "code": CASE, "name": f"{LABEL} Дүнгийн аудит", "program_id": program.id,
    })
    offering = create("offering", {
        "name": f"{LABEL} Дүнгийн аудит", "semester": "CLASSROOM",
        "course_id": course.id, "lecturer_id": lecturer.id, "state": "open",
    })
    student = create("student", {
        "student_code": CASE, "name": f"{LABEL} Жишээ суралцагч", "program_id": program.id,
    })
    enrollment = create("enrollment", {
        "student_id": student.id, "offering_id": offering.id, "score": BASE_SCORE,
    })
    grade = create("grade", {
        "enrollment_id": enrollment.id,
        "proposed_score": PROPOSED_SCORE,
        "reason": f"{LABEL} Лабораторийн орхигдсон 6 оноог тулган шалгуулна. "
                  "Жишээ үнэлгээ: шалгалт 48 + даалгавар 30 + лаборатори 6 = 84.",
        "evidence_ref": CASE,
    }, actor=lecturer)
    links = {}
    if "isms_incident_id" in grade._fields:
        links["isms_incident_id"] = incident.id
    if "isms_asset_id" in grade._fields:
        ledger = assets.filtered(lambda asset: asset.code == "AST-002")
        if ledger:
            links["isms_asset_id"] = ledger.id
    if links:
        grade.write(links)
    return dict(incident=incident, program=program, course=course, offering=offering,
                student=student, enrollment=enrollment, grade=grade)


def show_case(env, records, lecturer, reviewer):
    incident, enrollment, grade = (records[key] for key in ("incident", "enrollment", "grade"))
    if (incident.code != CASE or grade.enrollment_id != enrollment
            or grade.evidence_ref != CASE or grade.requester_id != lecturer
            or enrollment.student_id != records["student"]
            or (enrollment.student_id.user_id
                and enrollment.student_id.user_id.login != "classroom.case.student@formula.example")
            or enrollment.student_id.student_code != CASE
            or enrollment.offering_id != records["offering"]
            or enrollment.offering_id.lecturer_id != lecturer):
        raise RuntimeError("Stored records no longer match the fictional case. Check the "
                           "classroom records before using the walkthrough.")
    grade.with_user(lecturer).check_access("read")
    grade.with_user(reviewer).check_access("read")
    print(f"Incident {incident.code} (ID {incident.id}, stage {incident.state})")
    print(f"  Linked assets: {', '.join(incident.asset_ids.mapped('code')) or 'none'}")
    print(f"  Linked risks: {', '.join(incident.risk_ids.mapped('code')) or 'none'}")
    print(f"  Linked controls: {', '.join(incident.control_ids.mapped('code')) or 'none'}")
    if "helpdesk_ticket_ids" in incident._fields:
        tickets = incident.helpdesk_ticket_ids
        expected = env.ref(f"university_isms_helpdesk.stage_{incident.state}")
        if len(tickets) != 1 or tickets.stage_id != expected:
            raise RuntimeError("The classroom incident and Helpdesk stage do not match.")
        print(f"  Helpdesk: {tickets.number} ({tickets.stage_id.name})")
    else:
        print("  Helpdesk integration is unavailable. Use the ISMS incident form.")
    print(f"Grade request {grade.name} (ID {grade.id}, {grade.state}); "
          f"{grade.old_score:g} → {grade.proposed_score:g}; "
          f"current score {enrollment.score:g}, revision {enrollment.grade_revision}.")
    bridge = [
        f"{label}: {grade[field].code or 'unlinked'}"
        for field, label in (("isms_incident_id", "incident"), ("isms_asset_id", "asset"))
        if field in grade._fields
    ]
    if bridge:
        print(f"  Grade bridge: {', '.join(bridge)}.")
    else:
        print(f"  Use the shared case reference {CASE} to find both records.")
    if incident.state != "incident" or grade.state != "draft":
        print("This case has already progressed. Continue from the recorded state.")


def show_policy_demo(env, lecturer):
    print("\nPolicy acknowledgment — ISMS → Бодлого")
    print("Policy approvals and acknowledgment records are preserved by this script.")
    fallback = None
    readers = lecturer | env["res.users"].search([("login", "=", "student_demo")], limit=1)
    for reader in readers:
        if not reader.has_group("university_isms.group_isms_reporter"):
            continue
        policies = env["isms.policy"].with_user(reader).search([
            ("code", "in", POLICIES), ("state", "=", "approved"),
        ])
        for code in POLICIES:
            policy = policies.filtered(lambda rec: rec.code == code)
            if not policy:
                continue
            label = f"{policy.code} v{policy.version} as {reader.login}"
            if policy.user_has_ack:
                fallback = fallback or label
                continue
            if env["isms.policy.ack"].with_user(reader).has_access("create"):
                print(f"Open {label} in the classroom UI. After reading, the demo "
                      "user can click «Танилцсан» and check the confirmation banner. "
                      "An analyst can show the matching user, version, and timestamp.")
                return
    if fallback:
        print(f"Show the existing acknowledgment for {fallback} and its version.")
    else:
        print("No eligible approved policy and demo account pair was found. Show "
              "the approval prerequisite in the policy register and skip the click.")


def prepare(env):
    if env.cr.dbname != DATABASE:
        raise SystemExit(f"Classroom database required: {DATABASE}. Refusing this database.")
    apply = os.environ.get("CLASSROOM_ISMS_APPLY", "0")
    if apply not in {"0", "1"}:
        raise SystemExit("CLASSROOM_ISMS_APPLY must be 0 (preview) or 1 (save).")
    env = env(su=True, context={**env.context, **MAIL_CONTEXT})
    try:
        if apply == "1":
            # Fail fast if another classroom preparation is in progress.
            env.cr.execute("SELECT pg_try_advisory_xact_lock(hashtext(%s), 0)", [CASE])
            if not env.cr.fetchone()[0]:
                raise RuntimeError("Another classroom preparation is running. Retry after it finishes.")
        required = set(MODELS.values()) | set(EVIDENCE) | {"isms.policy", "isms.policy.ack"}
        missing = sorted(model for model in required if model not in env)
        if missing:
            raise RuntimeError("Install the classroom schema first. Missing models: " + ", ".join(missing))
        lecturer = require_actor(env, LECTURER, "campus_university.group_campus_lecturer")
        reviewer = require_actor(env, REVIEWER, "campus_university.group_campus_registrar")
        if lecturer == reviewer:
            raise RuntimeError("Use different classroom accounts for the lecturer and reviewer.")
        print(f"\n{LABEL} — {'save' if apply == '1' else 'read-only preview'}")
        evidence = read_evidence(env)
        records = read_existing_case(env)
        already_staged = bool(records)
        if not records and apply == "1":
            records = create_case(env, evidence, lecturer)
        if records:
            show_case(env, records, lecturer, reviewer)
        else:
            print(f"Would stage one incident at Incident and a draft grade request "
                  f"for {BASE_SCORE} → {PROPOSED_SCORE} at revision 0.")
        print("\nIncident walkthrough — ISMS → Инцидент → Бүх инцидент")
        print(INCIDENT_GUIDE)
        print("For step 3, open Formula Campus → Дүн өөрчлөх хүсэлт and search for "
              f"the request number printed above. Confirm evidence ref {CASE}. "
              "If it is a draft, show the proposed score and submit as "
              f"{lecturer.login}. If submitted, compare the rubric in a separate "
              f"session as {reviewer.login} before approving the fictional request. "
              "If the classroom enforces MFA, use the reviewer's existing enrolled session. "
              "For an approved request, verify the score and revision, "
              "then use the ISMS audit view to compare actor, timestamp, and "
              "before/after values if the academic audit bridge is installed.")
        show_policy_demo(env, lecturer)
        if apply == "1":
            env.cr.commit()
            print("\nExisting classroom case kept." if already_staged else
                  "\nClassroom case saved. Reruns preserve its progress.")
        else:
            env.cr.rollback()
            print("\nPreview complete. No records saved.")
    except BaseException:
        env.cr.rollback()
        raise


if "env" in globals():
    prepare(env)
else:
    raise SystemExit("Run this program inside Odoo shell. See the file header.")
