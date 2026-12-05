#!/usr/bin/env python3
"""Exercise Formula's first-login workflow using a reserved fictional address and laptop Mailpit."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import json
import os
import re
import secrets
import subprocess
import sys
import time

import requests

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = os.environ["FORMULA_CLASSROOM_ORIGIN"].rstrip("/")
MAILBOX = "http://127.0.0.1:8025"
VERIFY = str(ROOT / "evidence/private/tls/lan/ca.crt")
NAME = "Б. Нандин"
EMAIL = "classroom-admission-" + secrets.token_hex(4) + "@formula.example"
PASSWORD = secrets.token_urlsafe(19)


class Form(HTMLParser):
    def __init__(self, source):
        self.fields = {}
        self.action = None
        super().__init__()
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input" and a.get("name") in {"csrf_token", "login", "name", "token", "redirect"}:
            self.fields[a["name"]] = a.get("value", "")
        if tag == "form" and a.get("action", "").startswith(("/web/signup", "/web/reset_password")):
            self.action = a["action"]


def session():
    s = requests.Session()
    s.trust_env = False
    s.verify = VERIFY
    return s


def review():
    script = f"EMAIL={EMAIL!r}\n" + '''
admission = env['formula.campus.admission'].sudo().search([('email','=',EMAIL)])
assert len(admission)==1 and admission.state=='submitted'
registrar = env['res.users'].sudo().search([('login','=','campus.registrar@orgil.example')],limit=1)
assert registrar.active and registrar.with_user(registrar).has_group('campus_university.group_campus_registrar')
case = admission.with_user(registrar)
case.action_start_review()
case.action_decide_accept()
case.action_invite_portal()
assert case.state=='accepted' and case.invited_at
assert case.student_id.sudo().user_id.share
env.cr.commit()
print(admission.reference)
'''
    proc = subprocess.run(
        ["flock", "-w", "90", str(ROOT/"management/runtime.lock"),
         "docker", "exec", "-i", "isms-odoo", "odoo", "shell", "-c", "/etc/odoo/odoo.conf",
         "-d", "orgil_isms", "--no-http", "--logfile=/tmp/formula-class-admission.log"],
        cwd=ROOT, input=script, text=True, capture_output=True, timeout=110,
    )
    if proc.returncode:
        raise SystemExit("Odoo could not approve and invite the fictional applicant; see local Odoo logs.")
    return re.search(r"ADM-\d{4}-\d+", proc.stdout).group()


def activation_url():
    with session() as s:
        for _ in range(12):
            res = s.get(MAILBOX + "/api/v1/search", params={"query": "to:" + EMAIL}, timeout=5)
            res.raise_for_status()
            messages = res.json()["messages"]
            for m in messages:
                doc = s.get(MAILBOX + "/api/v1/message/" + m["ID"], timeout=5).json()
                body = doc.get("HTML") or doc.get("Text", "")
                links = re.findall(r'https?://[^\s<>"\']+', body)
                for link in links:
                    parts = urlsplit(link.replace("&amp;", "&"))
                    if (parts.path in {"/web/signup", "/web/reset_password"}
                            and "token" in parse_qs(parts.query) and parts.netloc == urlsplit(ORIGIN).netloc
                            and parts.scheme == "https"):
                        return link.replace("&amp;", "&")
            time.sleep(1)
    raise SystemExit("The Mailpit inbox did not contain this applicant's activation URL.")


def main():
    with session() as s:
        path = ORIGIN + "/university/admissions/apply"
        page = s.get(path, timeout=15)
        page.raise_for_status()
        f = Form(page.text)
        apply = s.post(path, data={
            "csrf_token": f.fields["csrf_token"], "name": NAME, "email": EMAIL,
            "program": "cybersecurity", "motivation": "Мэдээллийн аюулгүй байдал, эрсдэлийн удирдлага судлах зорилготой.",
        }, allow_redirects=False, timeout=15)
        assert apply.status_code == 303 and urlsplit(apply.headers["Location"]).path.endswith("/receipt")
    reference = review()
    activation = activation_url()
    with session() as s:
        page = s.get(activation, timeout=15)
        page.raise_for_status()
        f = Form(page.text)
        assert f.fields.get("token") and f.fields.get("csrf_token")
        s.post(ORIGIN + (f.action or urlsplit(activation).path),
               data={**f.fields, "login": EMAIL, "name": NAME, "password": PASSWORD, "confirm_password": PASSWORD},
               timeout=15)
        portal = s.get(ORIGIN + "/my/campus", timeout=15)
        assert portal.ok and urlsplit(portal.url).path == "/my/campus" and NAME in portal.text
        s.get(ORIGIN + "/web/session/logout", params={"redirect": "/university"}, timeout=10)
    private = ROOT / "evidence/private/classroom-accepted-student.json"
    fd = os.open(private, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump({"reference": reference, "login": EMAIL, "password": PASSWORD}, stream, ensure_ascii=False)
    print(f"{reference}: public application, registrar decision, local invitation, password setup, student portal PASS")


if __name__ == "__main__":
    main()
