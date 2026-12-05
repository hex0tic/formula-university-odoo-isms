#!/usr/bin/env python3
"""Submit a fictional application on the Atlas clone and complete its Mailpit invitation."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import secrets
import subprocess
import time
from urllib.parse import parse_qs, urlsplit

import requests

ROOT = Path(__file__).resolve().parents[2]
ATLAS = "http://127.0.0.1:8072"
MAILPIT = "http://127.0.0.1:8025"
OUTPUT = ROOT / "evidence/private/atlas/admissions-qa.json"
EMAIL = "atlas-admissions-" + secrets.token_hex(5) + "@formula.example"
PERSON = "Атлас өргөдөл · Зохиомол дасгал"


class Form(HTMLParser):
    def __init__(self, html):
        self.fields = {}
        self.action = None
        super().__init__()
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input" and a.get("name") in ("csrf_token", "login", "name", "token", "redirect"):
            self.fields[a["name"]] = a.get("value", "")
        if tag == "form" and urlsplit(a.get("action", "")).path in ("/web/signup", "/web/reset_password"):
            self.action = urlsplit(a["action"]).path


def readonly_link(body):
    for href in re.findall(r'https?://[^\s<>"\x27]+', body):
        href = href.replace("&amp;", "&")
        relative = urlsplit(href)
        if (
            (relative.scheme, relative.netloc) == ("http", "127.0.0.1:8072")
            and relative.path in ("/web/signup", "/web/reset_password")
            and parse_qs(relative.query).get("token")
        ):
            return href
    return None


def open_session():
    s = requests.Session()
    s.trust_env = False
    return s


def main():
    password = secrets.token_urlsafe(24)
    with open_session() as guest:
        url = ATLAS + "/university/admissions/apply"
        form = guest.get(url, timeout=12)
        assert form.ok and 'data-formula-atlas="1"' in form.text
        send = guest.post(url, timeout=12, allow_redirects=False, data={
            "csrf_token": Form(form.text).fields["csrf_token"], "email": EMAIL, "name": PERSON,
            "program": "cybersecurity", "motivation": "Локал Atlas системийн элсэлт ба урилгын сургалтын шалгалт.",
        })
        assert send.status_code == 303
        receipt_url = ATLAS + "/university/admissions/receipt"
        receipt = guest.get(receipt_url, timeout=12)
        assert receipt.ok and "no-store" in receipt.headers["cache-control"]
        reference = re.search(r'id="admission-reference">(ADM-\d{4}-\d+)', receipt.text).group(1)
        code = re.search(r'id="admission-token"><code>([\w-]{32})', receipt.text).group(1)
        second = guest.get(receipt_url, timeout=12, allow_redirects=False)
        assert second.status_code in (302, 303) and "admissions/status" in second.headers["location"]
        status = ATLAS + "/university/admissions/status"
        params = {"csrf_token": Form(guest.get(status, timeout=10).text).fields["csrf_token"], "reference": reference}
        result = guest.post(status, data={**params, "code": code}, timeout=12)
        assert result.ok and reference in result.text and EMAIL not in result.text
        invalid = guest.post(status, data={**params, "code": "x" * 32}, timeout=12)
        assert invalid.ok and reference not in invalid.text and "таарахгүй" in invalid.text

    script = f"email = {EMAIL!r}\n" + '''
if env.cr.dbname != "isms_restore_verify_atlas_1205":
    raise SystemExit("Not Atlas database")
registrar = env["res.users"].search([("login", "=", "campus.registrar@orgil.example")], limit=1)
assert registrar
mail_servers = env["ir.mail_server"].search([])
assert len(mail_servers) == 1 and mail_servers.smtp_host == "isms-class-mail"
record = env["formula.campus.admission"].with_user(registrar).search([("email", "=", email)])
assert len(record) == 1 and record.state == "submitted"
record.action_start_review()
record.action_decide_accept()
record.action_invite_portal()
assert record.state == "accepted" and record.invited_at
env.cr.commit()
'''
    p = subprocess.run(["bash", str(ROOT / "odoo-atlas/scripts/atlas-local.sh"), "shell"], input=script,
                       text=True, capture_output=True, timeout=35)
    assert not p.returncode, p.stderr.splitlines()[-1:]

    with open_session() as inbox:
        link = None
        for _ in range(10):
            search = inbox.get(MAILPIT + "/api/v1/search", params={"query": "to:" + EMAIL}, timeout=5)
            for row in search.json().get("messages", []):
                message = inbox.get(MAILPIT + "/api/v1/message/" + row["ID"], timeout=5).json()
                link = readonly_link(message.get("HTML") or message.get("Text", ""))
                if link:
                    break
            if link:
                break
            time.sleep(0.5)
        assert link, "No Atlas invitation found in Mailpit"

    with open_session() as student:
        p = student.get(link, timeout=12)
        assert p.ok
        f = Form(p.text)
        assert f.fields.get("token") and f.fields.get("csrf_token"), "The invitation did not render a password setup form"
        form_path = f.action or urlsplit(link).path
        student.post(ATLAS + form_path, timeout=12, data={
            **f.fields, "login": EMAIL, "name": PERSON, "password": password, "confirm_password": password,
        })
        portal = student.get(ATLAS + "/my/campus", timeout=12)
        assert portal.ok and urlsplit(portal.url).path == "/my/campus" and PERSON in portal.text
    OUTPUT.write_text(json.dumps({"passed": True, "checks": [
        "application", "one-time receipt", "status with code", "generic invalid code response",
        "registrar approval", "local Mailpit delivery", "student first login",
    ]}, ensure_ascii=False, indent=2) + "\n")
    print("PASS public application, receipt, status, registrar, Mailpit and student first login")


if __name__ == "__main__":
    main()
