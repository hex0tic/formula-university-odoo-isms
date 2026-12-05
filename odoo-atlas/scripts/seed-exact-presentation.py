#!/usr/bin/env python3
"""Install clearly fictional, interactive QA records on the laptop Atlas database only."""
import base64
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
private = root / "evidence/private/atlas/exact-presentation-accounts.json"
accounts = {
    "reference_student": {"login": "atlas.ankhbayar@formula.example", "password": secrets.token_urlsafe(20)},
    "reference_teacher": {"login": "atlas.saruul@formula.example", "password": secrets.token_urlsafe(20)},
    "reference_integration": {"login": "atlas.integration@formula.example", "password": secrets.token_urlsafe(20),
        "secret": base64.b32encode(secrets.token_bytes(20)).decode()},
}
if private.exists():
    saved = json.loads(private.read_text())
    accounts.update(saved)
    private.chmod(0o600)
with os.fdopen(os.open(private, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
    json.dump(accounts, f)

script = f"accounts={accounts!r}\nroll_schedule={'--roll-schedule' in sys.argv[1:]!r}\n" + '''
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from odoo import Command, fields
if env.cr.dbname != "isms_restore_verify_atlas_1205":
    raise SystemExit("Reference fixtures require the isolated Atlas DB")
env = env(context={**env.context, "mail_notify_force_send": False, "no_reset_password": True})
company = env.company
term = env["campus.academic.term"].search([("state", "=", "open")], order="date_start desc", limit=1)
assert term
today = fields.Date.context_today(env.user.with_context(tz="Asia/Ulaanbaatar"))
if term.add_drop_end < today:
    # This clone is the offline demo; let the original registration rules accept
    # and present exercise submissions during its current lecture window.
    term.write({"registration_end": today + timedelta(days=5), "add_drop_end": today + timedelta(days=6)})
users = env["res.users"]
people = {}
for key, title, group in (("reference_student", "Анхбаяр", "student"), ("reference_teacher", "Саруул багш", "lecturer")):
    account = accounts[key]
    user = users.search([("login", "=", account["login"])], limit=1)
    if not user:
        user = users.create({"name": title, "login": account["login"], "email": account["login"],
            "groups_id": [Command.set(env.ref("campus_university.group_campus_" + group).ids)],
            "password": account["password"], "lang": "mn_MN", "tz": "Asia/Ulaanbaatar"})
    if user.name != title:
        user.name = title
    people[group] = user
technical = accounts["reference_integration"]
administrator = users.search([("login", "=", technical["login"])], limit=1)
if not administrator:
    administrator = users.create({
        "name": "Integration · Үзүүлэн", "login": technical["login"], "email": technical["login"],
        "groups_id": [Command.set([
            env.ref("base.group_system").id, env.ref("university_isms.group_isms_reporter").id,
        ])],
        "password": technical["password"], "lang": "mn_MN", "tz": "Asia/Ulaanbaatar",
    })
    administrator.totp_secret = technical["secret"]
assert administrator.totp_enabled
program = env["campus.program"].search([("code", "=", "ATLAS-CY")], limit=1)
if not program:
    program = env["campus.program"].create({"code": "ATLAS-CY", "name": "Кибер аюулгүй байдал",
        "department": "Технологийн сургууль", "required_credits": 120, "owner_id": people["lecturer"].id})
student = env["campus.student"].search([("student_code", "=", "ATLAS-CY-2026")], limit=1)
if not student:
    student = env["campus.student"].create({"student_code": "ATLAS-CY-2026", "name": people["student"].name,
        "user_id": people["student"].id, "institutional_email": people["student"].login, "program_id": program.id})
if student.name != people["student"].name:
    student.name = people["student"].name
courses = (
    ("CY-201", "Компьютерын сүлжээ", "B-204", "lab"),
    ("CY-202", "Кибер аюулгүй байдлын удирдлага", "A-302", "lecture"),
    ("CY-203", "Системийн хамгаалалт", "LAB-03", "lab"),
    ("CY-204", "Өгөгдлийн сан", "A-301", "seminar"),
    ("CY-205", "Сүлжээний шинжилгээ", "B-301", "lecture"),
)
records = []
moves = []
for index, (code, title, room, kind) in enumerate(courses):
    source = env["campus.course"].search([("code", "=", "ATLAS-" + code)], limit=1)
    if not source:
        source = env["campus.course"].create({"code": "ATLAS-" + code, "name": title, "program_id": program.id, "credits": 3})
    offer = env["campus.offering"].search([("course_id", "=", source.id), ("term_id", "=", term.id)], limit=1)
    if not offer:
        offer = env["campus.offering"].create({"course_id": source.id, "name": title, "lecturer_id": people["lecturer"].id,
            "term_id": term.id, "semester": term.code, "state": "open"})
    enroll = env["campus.enrollment"].search([("student_id", "=", student.id), ("offering_id", "=", offer.id)], limit=1)
    if not enroll:
        enroll = env["campus.enrollment"].create({"student_id": student.id, "offering_id": offer.id, "score": 89.0})
    records.append((offer, enroll))
    if index >= 3:
        continue
    now = datetime.now(ZoneInfo("Asia/Ulaanbaatar")).replace(second=0, microsecond=0)
    next_start = now + timedelta(minutes=7 + index * 100)
    start = next_start.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)
    sessions = env["campus.session"]
    entries = sessions.search([("offering_id", "=", offer.id)], order="id", limit=2)
    if not entries:
        sessions.create({"offering_id": offer.id, "start": start, "end": start + timedelta(minutes=90),
            "room": room, "kind": kind})
        past = sessions.create({"offering_id": offer.id, "start": start - timedelta(days=1),
            "end": start - timedelta(days=1) + timedelta(minutes=90), "room": room, "kind": kind})
        env["campus.attendance"].record(past, enroll, "present")
    elif roll_schedule and offer.lecturer_id == people["lecturer"]:
        moves.append((entries.sorted("start")[-1], start))
# Moving a session individually can temporarily overlap the next old session.
# Park only the three fixture records, then write their non-overlapping dates.
for index, (session, start) in enumerate(moves):
    temporary = start + timedelta(days=10 + index)
    session.write({"start": temporary, "end": temporary + timedelta(minutes=90)})
for session, start in moves:
    session.write({"start": start, "end": start + timedelta(minutes=90)})
# The design's Faculty attendance page represents a class of 24. These
# fictional roster entries have no login and exist only on the sample class.
offering = records[0][0]
sample_session = env["campus.session"].search([("offering_id", "=", offering.id)], order="id", limit=1)
roster = (
    "Б. Номин", "Д. Тэмүүлэн", "Г. Мөнхжин", "С. Энхжин", "Ө. Билгүүн",
    "Л. Ану", "М. Саруул", "Н. Хулан", "П. Дөлгөөн", "Р. Цэлмэг",
    "Т. Ариун", "У. Гэрэл", "Х. Төгөлдөр", "Ч. Эгшиг", "Ш. Энхжин",
    "Э. Идэр", "Ю. Мөнхзаяа", "Б. Тэнүүн", "Г. Солонго", "Д. Эрдэнэ",
    "Л. Ундрах", "М. Мишээл", "Н. Олз",
)
pattern = ("present", "late", "excused", "absent", "present")
for slot, name in enumerate(roster, 18):
    code = f"ATLAS-CY-26-{slot:03d}"
    learner = env["campus.student"].search([("student_code", "=", code)], limit=1)
    if not learner:
        learner = env["campus.student"].create({"student_code": code, "name": name, "program_id": program.id})
    register = env["campus.enrollment"].search(
        [("student_id", "=", learner.id), ("offering_id", "=", offering.id)], limit=1)
    if not register:
        register = env["campus.enrollment"].create({"student_id": learner.id, "offering_id": offering.id})
    if not env["campus.attendance"].search_count([("session_id", "=", sample_session.id), ("enrollment_id", "=", register.id)]):
        env["campus.attendance"].record(sample_session, register, pattern[(slot - 18) % len(pattern)])
anchor = records[0][1]
if not env["campus.attendance"].search_count([("session_id", "=", sample_session.id), ("enrollment_id", "=", anchor.id)]):
    env["campus.attendance"].record(sample_session, anchor, "present")
# Populate the timetable shown in the ZIP with real, separate session records.
# The regular landing page keeps its live current-week behavior.
software = env["campus.course"].search([("code", "=", "ATLAS-SE-201")], limit=1)
if not software:
    software = env["campus.course"].create({"code": "ATLAS-SE-201", "name": "Программ хангамжийн инженерчлэл",
        "program_id": program.id, "credits": 3})
software_offering = env["campus.offering"].search(
    [("course_id", "=", software.id), ("term_id", "=", term.id)], limit=1)
if not software_offering:
    software_offering = env["campus.offering"].create({"course_id": software.id, "name": software.name,
        "lecturer_id": people["lecturer"].id, "term_id": term.id, "semester": term.code, "state": "open"})
if not env["campus.enrollment"].search_count([("student_id", "=", student.id), ("offering_id", "=", software_offering.id)]):
    env["campus.enrollment"].create({"student_id": student.id, "offering_id": software_offering.id})
week = datetime(2026, 12, 7, tzinfo=ZoneInfo("Asia/Ulaanbaatar"))
table = (
    ((0, 2, 3), (0, 2, 3), 9, 0),
    ((1, 2, 4), (2, 3, 1), 10, 40),
    ((0, 1, 3, 4), (2, 3, 1, 2), 13, 20),
    ((0, 2, 3), (3, 1, 2), 15, 0),
)
choices = [(offer, courses[i][2], courses[i][3]) for i, (offer, _enrollment) in enumerate(records[:3])]
choices.append((software_offering, "B-102", "lecture"))
for days, columns, hour, minute in table:
    for day, column in zip(days, columns):
        item, room, session_kind = choices[column]
        start = (week.replace(hour=hour, minute=minute) + timedelta(days=day)).astimezone(ZoneInfo("UTC")).replace(tzinfo=None)
        finish = start + timedelta(minutes=90)
        sessions = env["campus.session"]
        if sessions.search_count([("offering_id", "=", item.id), ("start", "=", start)]):
            continue
        conflicts = [("start", "<", finish), ("end", ">", start)]
        if sessions.search_count(conflicts + [("lecturer_id", "=", people["lecturer"].id)]):
            continue
        if sessions.search_count(conflicts + [("room", "=", room)]):
            room = f"{room}A"
        sessions.create({"offering_id": item.id, "room": room, "kind": session_kind, "start": start, "end": finish})
optional = env["campus.course"].search([("code", "=", "ATLAS-CY-206")], limit=1)
if not optional:
    optional = env["campus.course"].create({"code": "ATLAS-CY-206", "name": "Мэдээллийн аудит",
        "program_id": program.id, "credits": 2})
if not env["campus.offering"].search_count([("course_id", "=", optional.id), ("term_id", "=", term.id)]):
    env["campus.offering"].create({"course_id": optional.id, "name": optional.name, "lecturer_id": people["lecturer"].id,
        "term_id": term.id, "semester": term.code, "state": "open"})
record = records[1][1]
changes = env["campus.grade.change"]
if not changes.search_count([("enrollment_id", "=", record.id)]):
    pending = changes.with_user(people["lecturer"]).create({"enrollment_id": record.id,
        "proposed_score": 92, "reason": "Atlas-ийн зохиомол жишээнд шалгалтын дүнг эх баримтаар тулгав.",
        "evidence_ref": "ATLAS-FIXTURE-2026-01"})
    pending.action_submit()
# Use one real workflow record with the same overdue/investigating state as the
# design reference. The historical timestamps describe a fictional exercise.
incident = env["isms.incident"].search([("code", "=", "INC-ATLAS-001")], limit=1)
if not incident:
    isms_manager = env.ref("university_isms.group_isms_manager")
    manager = users.search([("groups_id", "in", isms_manager.ids), ("id", "!=", env.uid)], limit=1) or env.user
    incident_asset = env["isms.asset"].search([("code", "=", "AST-ATLAS-01")], limit=1)
    if not incident_asset:
        incident_asset = env["isms.asset"].create({"code": "AST-ATLAS-01", "name": "Сургалтын мэдээллийн сан",
            "classification": "restricted", "asset_type": "system", "owner_id": manager.id})
    reported = fields.Datetime.now() - timedelta(hours=26, minutes=14)
    incident = env["isms.incident"].create({
        "code": "INC-ATLAS-001", "name": "Сэжигтэй нэвтрэлт",
        "description": "Сургалтын зориулалттай зохиомол бүртгэл. Сургалтын мэдээллийн сангийн хандалтын тэмдэглэлийг тулган шалгаж байна.",
        "category": "unauthorized_access", "severity": "high", "impact_c": True,
        "detected_at": reported - timedelta(minutes=6), "reporter_id": people["student"].id,
        "reporter_type": "student", "assignee_id": manager.id,
        "asset_ids": [Command.link(incident_asset.id)],
    })
    incident.action_report()
    incident.action_investigate()
    incident._isms_internal().write({
        "reported_at": reported, "investigation_at": reported + timedelta(minutes=16),
        "containment": "Хандалтын бүртгэл шалгаж байна.",
    })
# Real CMS fixtures for the public overview, with no real people or events.
website = env["website"].search([], limit=1)
from markupsafe import escape
for slug, title in (
    ("cyber-lab-day", "Кибер лабораторийн өдөр"),
    ("research-briefing", "Судалгааны төслийн танилцуулга"),
    ("student-open-day", "Оюутны нээлттэй өдөр"),
):
    url = "/university/news/" + slug
    if env["website.page"].search_count([("url", "=", url), ("website_id", "=", website.id)]):
        continue
    key = "formula_atlas_exact.news_" + slug.replace("-", "_")
    arch = f'<t t-name="{key}"><t t-call="website.layout"><main id="wrap"><section class="container py-5"><h1>{escape(title)}</h1><p>Formula University-ийн танилцуулгын зориулалттай зохиомол мэдээ.</p><a href="/university/news">Мэдээ рүү буцах</a></section></main></t></t>'
    env["website.page"].create({
        "name": title, "type": "qweb", "key": key, "url": url, "arch_db": arch,
        "website_id": website.id, "is_published": True,
    })
env.cr.commit()
print("Atlas reference presentation users and records ready.")
print("Reference offering:", records[0][0].id)
print("Reference incident:", incident.id)
'''
result = subprocess.run(["bash", str(root / "odoo-atlas/scripts/atlas-local.sh"), "shell"],
                        input=script, text=True, capture_output=True, timeout=45)
if result.returncode or "users and records ready" not in result.stdout:
    print(result.stderr[-4400:], file=sys.stderr)
    raise SystemExit(result.returncode or 1)
records = {}
for line in result.stdout.splitlines():
    if line.startswith(("Atlas reference", "Reference offering:", "Reference incident:")):
        print(line)
    if line.startswith("Reference incident:"):
        records["incident_detail"] = int(line.rsplit(":", 1)[1])
if records:
    with os.fdopen(os.open(private.with_name("exact-presentation-records.json"), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(records, f)
