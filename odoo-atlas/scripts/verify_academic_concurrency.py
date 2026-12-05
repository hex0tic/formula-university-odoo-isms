"""Exercise two independent Odoo transactions on a disposable Atlas QA clone."""

from base64 import b32encode
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import json
from secrets import token_bytes
from threading import Barrier
from uuid import uuid4

from odoo import Command, api, fields
from odoo.exceptions import UserError
from odoo.service.model import retrying


def verify(env):
    if not env.cr.dbname.startswith("isms_restore_verify_atlas_master_upgrade_"):
        raise RuntimeError("Use a disposable Atlas upgrade QA database")
    suffix = uuid4().hex[:10]
    context = {"lang": "en_US", "tz": "Asia/Ulaanbaatar", "no_reset_password": True,
               "mail_notify_force_send": False, "tracking_disable": True}
    env = env(context=context)

    def user(label, group):
        login = f"atlas-race-{label}-{suffix}@formula.example"
        return env["res.users"].create({"name": label, "login": login, "email": login,
                                        "groups_id": [Command.set([env.ref("campus_university.group_campus_" + group).id])]})

    teacher = user("lecturer", "lecturer")
    reviewers = [user(f"reviewer-{k}", "registrar") for k in (1, 2)]
    for reviewer in reviewers:
        reviewer.totp_secret = b32encode(token_bytes(20)).decode("ascii")
    learners = [user(f"student-{k}", "student") for k in (1, 2)]
    program = env["campus.program"].create({"code": f"QA-{suffix}", "name": "QA programme", "department": "QA"})
    students = [
        env["campus.student"].create({"name": learner.name, "student_code": f"QA-{i}-{suffix}",
                                      "user_id": learner.id, "program_id": program.id})
        for i, learner in enumerate(learners)
    ]
    today = fields.Date.context_today(env.user)
    terms = env["campus.academic.term"]
    terms.search([("state", "=", "open")]).write({"state": "closed"})
    term = terms.create({"name": "QA term", "code": f"QA-T-{suffix}", "state": "open",
                         "date_start": today - timedelta(days=2), "date_end": today + timedelta(days=10),
                         "registration_start": today - timedelta(days=1), "registration_end": today + timedelta(days=3),
                         "add_drop_end": today + timedelta(days=5)})

    def offering(k, capacity):
        course = env["campus.course"].create({"code": f"QA-{k}-{suffix}", "name": "QA course",
                                              "program_id": program.id, "credits": 3})
        return env["campus.offering"].create({"name": f"QA class {k}", "course_id": course.id, "lecturer_id": teacher.id,
                                              "semester": term.code, "term_id": term.id, "state": "open", "capacity": capacity})

    one_seat, graded = offering(1, 1), offering(2, 3)
    enrollment = env["campus.enrollment"].create({"student_id": students[0].id, "offering_id": graded.id, "score": 72})
    requests = [
        env["campus.grade.change"].with_user(teacher).create({
            "enrollment_id": enrollment.id, "proposed_score": score,
            "reason": "Independent reviewer concurrency test on a disposable database.",
        }) for score in (83, 91)
    ]
    for request in requests:
        request.action_submit()
    enrollment_id, seat_id = enrollment.id, one_seat.id
    grade_attempts = [(who.id, row.id) for who, row in zip(reviewers, requests)]
    seat_attempts = [(who.id, row.id) for who, row in zip(learners, students)]
    env.cr.commit()
    registry = env.registry

    def pair(attempts, operation, denial):
        ready = Barrier(2, timeout=12)

        def worker(attempt):
            actor_id, record_id = attempt
            tries = 0
            with registry.cursor() as cr:
                session = api.Environment(cr, actor_id, context)

                def perform():
                    nonlocal tries
                    tries += 1
                    if tries == 1:
                        # Establish separate snapshots before either action can commit.
                        cr.execute("SELECT txid_current_snapshot()")
                        ready.wait()
                    operation(session, record_id)

                try:
                    retrying(perform, session)
                except UserError as exc:
                    if denial not in str(exc):
                        raise
                    return "denied"
                return "committed"

        with ThreadPoolExecutor(max_workers=2) as workers:
            outcomes = sorted(workers.map(worker, attempts))
        assert outcomes == ["committed", "denied"], outcomes
        return outcomes

    grades = pair(grade_attempts, lambda session, ident: session["campus.grade.change"].browse(ident).action_approve(),
                  "Дүн өөр хүсэлтээр өөрчлөгдсөн")
    seats = pair(seat_attempts, lambda session, ident: session["campus.offering"].browse(seat_id).register_student(ident),
                 "Суудал дүүрсэн")
    with registry.cursor() as cr:
        check = api.Environment(cr, env.uid, context)
        final = check["campus.enrollment"].browse(enrollment_id)
        approved = check["campus.grade.change"].search([("enrollment_id", "=", enrollment_id), ("state", "=", "approved")])
        assert len(approved) == 1 and final.score == approved.proposed_score and final.grade_revision == 1
        occupied = check["campus.enrollment"].search_count([("offering_id", "=", seat_id), ("reg_state", "=", "enrolled")])
        assert occupied == 1 and check["campus.offering"].browse(seat_id).seats_taken == 1
    return {"concurrent_grade_approval": grades, "grade_revision": 1,
            "concurrent_final_seat": seats, "occupied_seats": occupied}


print("ATLAS_ACADEMIC_RACE " + json.dumps(verify(env), ensure_ascii=False))
