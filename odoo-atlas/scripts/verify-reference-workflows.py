#!/usr/bin/env python3
"""Exercise Atlas forms against the user's local installation using only fictional fixture records."""
from html.parser import HTMLParser
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import time

import requests

ROOT = Path(__file__).resolve().parents[2]
BASE = "http://127.0.0.1:8072"
PRIVATE = ROOT / "evidence/private/atlas"
ROLES = json.loads((PRIVATE / "exact-presentation-accounts.json").read_text())
ROLES["reviewer"] = json.loads((PRIVATE.parent / "classroom-mfa-credentials.json").read_text())["reviewer"]


def local_query(sql):
    return subprocess.check_output(
        ["docker", "exec", "isms-db", "psql", "-XAtq", "-U", "odoo", "-d",
         "isms_restore_verify_atlas_1205", "-c", sql], text=True
    ).strip().splitlines()


class Inputs(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.fields = {}
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        name = a.get("name")
        if tag == "input" and name and a.get("value") is not None:
            if a.get("type") != "radio" or "checked" in a:
                self.fields[name] = a["value"]


def login(role, redirect):
    session = requests.Session()
    session.trust_env = False
    login_url = BASE + "/web/login"
    page = session.get(login_url, params={"redirect": redirect}, timeout=15)
    form = Inputs(page.text)
    account = ROLES[role]
    response = session.post(login_url, data={
        "login": account["login"], "password": account["password"],
        "csrf_token": form.fields["csrf_token"], "redirect": redirect, "type": "password",
    }, timeout=15)
    if account.get("secret"):
        assert "/web/login/totp" in response.url
        secret = account["secret"].replace(" ", "").upper()
        raw = base64.b32decode(secret + "=" * (-len(secret) % 8))
        digest = hmac.new(raw, (int(time.time()) // 30).to_bytes(8, "big"), hashlib.sha1).digest()
        offset = digest[-1] & 15
        code = (int.from_bytes(digest[offset:offset + 4], "big") & 0x7fffffff) % 1000000
        response = session.post(BASE + "/web/login/totp", data={
            "csrf_token": Inputs(response.text).fields["csrf_token"], "redirect": redirect,
            "totp_token": f"{code:06d}",
        }, timeout=15)
    assert response.ok and "/web/login" not in response.url
    return session


SAVE = {"T03A", "T03B", "T04B", "S05A", "S05B", "S05C", "S09A", "S12", "S11", "W06", "W07A", "W08"}
def screen(response, code, expected=200):
    assert response.status_code == expected, (code, response.status_code)
    assert f'data-atlas-screen="{code}"' in response.text, code
    if code in SAVE:
        path = PRIVATE / "workflow-snapshots"
        path.mkdir(mode=0o700, exist_ok=True)
        body = re.sub(r'(<input[^>]*name="csrf_token"[^>]*value=")[^"]+',
                      r'\g<1>local-visual-verification', response.text)
        body = re.sub(r'(<dd id="admission-token"><code>)[\w-]{32}(</code>)',
                      r'\g<1>00000000000000000000000000000000\g<2>', body)
        file = path / f"{code}.html"
        with os.fdopen(os.open(file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(body)


def main():
    covered = []
    offering, session_id, enroll_id, original_score = local_query("""
        select o.id, s.id, e.id, e.score from campus_session s join campus_offering o on o.id=s.offering_id
        join campus_course c on c.id=o.course_id join campus_enrollment e on e.offering_id=o.id
        join campus_student st on st.id=e.student_id
        where c.code='ATLAS-CY-201' and st.student_code='ATLAS-CY-2026'
        order by s.id limit 1
    """)[0].split("|")
    attendance = f"/campus/teacher/sessions/{session_id}"
    grade = f"/campus/teacher/grades/{enroll_id}"
    review_marker = "Atlas шалгалт " + secrets.token_hex(5)
    with login("reference_teacher", attendance) as teacher:
        page = teacher.get(BASE + attendance, timeout=15)
        screen(page, "T03")
        fields = Inputs(page.text).fields
        data = {k: v for k, v in fields.items() if k.startswith("attendance_") or k == "csrf_token"}
        assert data.get("attendance_" + enroll_id)
        review = teacher.post(BASE + attendance, data={**data, "intent": "review"}, timeout=15)
        screen(review, "T03")
        assert "Ирцийг нягтлах" in review.text
        edited = teacher.post(BASE + attendance, data={**data, "intent": "edit"}, timeout=15)
        screen(edited, "T03")
        saved = teacher.post(BASE + attendance, data={**data, "intent": "save"}, timeout=15)
        screen(saved, "T03A")
        invalid = teacher.post(BASE + attendance, data={"csrf_token": data["csrf_token"], "intent": "save"}, timeout=15)
        screen(invalid, "T03B", 400)
        assert teacher.post(BASE + attendance, data={}, timeout=15).status_code == 400
        details = teacher.get(BASE + grade, timeout=15)
        screen(details, "T04")
        assert "/campus/teacher/grades/" in details.text
        assert "data-faculty-grade-pending" in details.text
        csrf = Inputs(details.text).fields
        submitted = teacher.post(BASE + grade, data={
            "csrf_token": csrf["csrf_token"], "grade_revision": csrf["grade_revision"], "score": "92",
            "reason": review_marker + ". Лабораторийн ажлыг дахин үнэлэв.",
            "evidence": "ATLAS-FIXTURE",
        }, timeout=15)
        screen(submitted, "T04B")
        covered += ["T03A", "T03B", "T04A (submit-loading markup)", "T04B"]
        screen(teacher.get(BASE + "/my/campus/incidents", timeout=15), "T07")
        assert teacher.get(BASE + "/campus/teacher/offerings/36", timeout=15).status_code == 404
    grade_request = local_query(f"""
        select id from campus_grade_change where enrollment_id={int(enroll_id)}
        and evidence_ref='ATLAS-FIXTURE' and state='submitted' and reason like '{review_marker}%'
    """)[0]
    route = "/atlas/operations/O02"
    with login("reviewer", route) as reviewer:
        confirm = reviewer.get(BASE + route, params={"grade_id": grade_request, "page": 2,
                                                     "confirmation": "reject"}, timeout=15)
        screen(confirm, "O02A")
        fields = Inputs(confirm.text).fields
        data = {**fields, "note": "Лабораторийн ажлын анхны шалгуурыг хавсарган дахин илгээнэ үү."}
        assert data["grade_id"] == grade_request and data["decision"] == "reject"
        failed = reviewer.post(BASE + route, data={**data, "note": ""}, timeout=15)
        screen(failed, "O02A", 400)
        saved = reviewer.post(BASE + route, data=data, timeout=15, allow_redirects=False)
        assert saved.status_code == 303 and "page=2" in saved.headers["Location"]
        assert local_query(f"select state from campus_grade_change where id={int(grade_request)}") == ["rejected"]
        assert local_query(f"select score from campus_enrollment where id={int(enroll_id)}") == [original_score]
        covered += ["O02A (MFA, validation, reject and page continuity)"]
    with login("reference_student", "/my/campus") as student:
        screen(student.get(BASE + "/my/campus", timeout=15), "S01")
        screen(student.get(BASE + "/my/campus/transcript", timeout=15), "S08")
        screen(student.get(BASE + "/my/campus/learning", timeout=15), "P01")
        assert student.get(BASE + "/my/campus/transcript.pdf", timeout=20).content.startswith(b"%PDF")
        assert student.get(BASE + attendance, timeout=15).status_code in (403, 404)
        assert student.get(BASE + "/atlas/sentinel/I01", timeout=15).status_code in (403, 404)
        assert student.get(BASE + "/atlas/operations/O02", timeout=15).status_code in (403, 404)
        page = student.get(BASE + "/my/campus/incidents", timeout=15)
        screen(page, "S09")
        post_form = re.search(r'<form[^>]*action="/my/campus/incidents"[^>]*>(.*?)</form>', page.text, re.S)
        assert post_form
        incident = student.post(BASE + "/my/campus/incidents", data={
            "csrf_token": Inputs(post_form[1]).fields["csrf_token"],
            "name": "Atlas · Зохиомол сургалтын мэдэгдэл",
            "description": "Энэ нь зөвхөн лаптоп дээрх жишээний зохиомол бүртгэл.",
        }, timeout=15)
        screen(incident, "S09A")
        latest = local_query("""
            select i.category, i.state from isms_incident i join res_users u on u.id=i.reporter_id
            where u.login='atlas.ankhbayar@formula.example' order by i.id desc limit 1
        """)
        assert latest == ["other|report"], latest
        screen(student.get(BASE + "/my/campus/schedule?week=2024-01-01", timeout=15), "S12")
        optional_id = local_query("""
            select o.id from campus_offering o join campus_course c on c.id=o.course_id
            where c.code='ATLAS-CY-206' order by o.id desc limit 1
        """)[0]
        catalogue = student.get(BASE + "/my/campus/register", timeout=15)
        screen(catalogue, "S05")
        assert "Дараах →" in catalogue.text
        page2 = student.get(BASE + "/my/campus/register", params={"page": 2}, timeout=15)
        assert page2.ok and "← Өмнөх" in page2.text and catalogue.text != page2.text
        assert len(re.findall(r'<(?:div|article) class="course[ "]', catalogue.text)) == 4
        already = local_query("""
            select e.id from campus_enrollment e
            join campus_student s on s.id=e.student_id join campus_offering o on o.id=e.offering_id
            join campus_course c on c.id=o.course_id
            where s.student_code='ATLAS-CY-2026' and c.code='ATLAS-CY-206' and e.reg_state='enrolled'
        """)
        token = Inputs(student.get(BASE + "/my/campus/settings", timeout=15).text).fields["csrf_token"]
        if already:
            dropped = student.post(BASE + "/my/campus/drop/" + already[0], data={"csrf_token": token}, timeout=15)
            assert dropped.ok and "/my/campus/grades" in dropped.url
        page2_confirmation = student.get(BASE + "/my/campus/register",
                                         params={"page": 2, "confirm": optional_id}, timeout=15)
        screen(page2_confirmation, "S05A")
        assert 'href="/my/campus/register?page=2"' in page2_confirmation.text
        error = student.post(BASE + "/my/campus/register/2147483647", data={"csrf_token": token}, timeout=15)
        screen(error, "S05C")
        assert "Хичээл олдсонгүй" in error.text
        screen(student.get(BASE + "/my/campus/register", params={"confirm": optional_id}, timeout=15), "S05A")
        attempt = student.post(BASE + "/my/campus/register/" + optional_id, params={"page": 2},
                               data={"csrf_token": token}, timeout=15, allow_redirects=False)
        assert attempt.status_code == 303 and attempt.headers["Location"].endswith("?page=2")
        success = student.get(BASE + attempt.headers["Location"], timeout=15)
        assert success.url.endswith("?page=2")
        assert "ATLAS-CY-206 хичээл таны хуваарьт нэмэгдлээ." in success.text
        screen(success, "S05B")
        covered += ["S05A", "S05B", "S05C", "S09A", "S12"]
    with login("reference_teacher", "/my/campus") as no_student:
        screen(no_student.get(BASE + "/my/campus", timeout=15), "S11")
        covered += ["S11"]
    with requests.Session() as public:
        public.trust_env = False
        apply = public.get(BASE + "/university/admissions/apply", timeout=15)
        mail = "atlas-screenshot-" + secrets.token_hex(4) + "@formula.example"
        intake = public.post(BASE + "/university/admissions/apply", data={
            "csrf_token": Inputs(apply.text).fields["csrf_token"], "program": "cybersecurity",
            "name": "Зохиомол элсэгч", "email": mail, "motivation": "Элсэлтийн төлөвийн дэлгэцийн сургалтын шалгалт.",
        }, timeout=15)
        screen(intake, "W06")
        status = public.get(BASE + "/university/admissions/status", timeout=15)
        token = Inputs(status.text).fields["csrf_token"]
        bad = public.post(BASE + "/university/admissions/status", data={
            "csrf_token": token, "reference": "ADM-2026-10001", "code": "x" * 32,
        }, timeout=15)
        screen(bad, "W07A")
        covered += ["W06", "W07A"]
    inquiry_path = BASE + "/university/admissions"
    for program in ("not-published-atlas-qa", "cybersecurity", ""):
        with requests.Session() as public:
            public.trust_env = False
            entry = public.get(inquiry_path, params={"program": program} if program else {}, timeout=15)
            inputs = Inputs(entry.text).fields
            assert inputs.get("program") == ("cybersecurity" if program == "cybersecurity" else None)
            address = "atlas-inquiry-" + secrets.token_hex(6) + "@formula.example"
            payload = {
                "csrf_token": inputs["csrf_token"], "name": "Зохиомол элсэгч",
                "email": address, "message": "Энэ нь танилцуулгын үеийн туршилтын лавлагаа юм.",
            }
            if program:
                payload["program"] = program
            asked = public.post(inquiry_path + "/inquiry", data=payload, timeout=15)
            matches = local_query(f"""
                select coalesce(p.slug, '') || ':' || i.id::text from formula_campus_inquiry i
                left join formula_public_program p on p.id=i.program_id where i.email='{address}'
            """)
            if program == "not-published-atlas-qa":
                screen(asked, "W04")
                assert not matches and "Нийтэлсэн хөтөлбөрөөс сонгоно уу." in asked.text
            else:
                screen(asked, "W08")
                assert len(matches) == 1 and matches[0].split(":")[0] == program
    covered += ["W08", "W04 (general and program inquiries, unpublished input denied)"]
    (PRIVATE / "exact-workflow-states.json").write_text(json.dumps(covered, ensure_ascii=False, indent=2) + "\n")
    print("PASS Atlas attendance review/save/error, assigned records, transcript, student/teacher incident, role separation")


if __name__ == "__main__":
    main()
