#!/usr/bin/env python3
"""Confirm useful course presentation pages using isolated local demo sessions."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import requests

PRIVATE = Path(__file__).resolve().parents[2] / "evidence/private"
STAGING = "http://127.0.0.1:8071"
LAN = os.environ["FORMULA_CLASSROOM_ORIGIN"].rstrip("/")


class Form(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.csrf = None
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input" and a.get("name") == "csrf_token":
            self.csrf = a["value"]


def verify(label, origin, db, path, account, assertions):
    with requests.Session() as s:
        s.trust_env = False
        s.verify = str(PRIVATE / "tls/lan/ca.crt")
        url = origin + "/web/login"
        f = s.get(url, params={"db": db, "redirect": path}, timeout=30)
        assert f.ok and Form(f.text).csrf
        p = s.post(url, data={**account, "csrf_token": Form(f.text).csrf, "db": db, "redirect": path},
                   allow_redirects=False, timeout=30)
        assert p.status_code in (302, 303), (label, p.status_code)
        page = s.get(origin+path, timeout=25)
        assert page.ok and urlsplit(page.url).path == path, (label, page.status_code)
        for needle, present in assertions:
            assert (needle in page.text) == present, (label, needle)
        if label == "LAN student":
            pdf = s.get(origin+"/my/campus/transcript.pdf", timeout=35)
            assert pdf.content[:4] == b"%PDF", pdf.status_code
        s.get(origin+"/web/session/logout", params={"redirect":"/web/login"}, timeout=15)
        return label+" PASS"


def main():
    demo = json.loads((PRIVATE/"campus-demo-credentials.json").read_text())
    teacher = json.loads((PRIVATE/"teacher-portal-demo.json").read_text())
    classroom = json.loads((PRIVATE/"classroom-case-credentials.json").read_text())
    qa = "isms_restore_verify_classroom_1205"
    cases = [
        ("Finance: own paid invoice",STAGING,qa,"/my/campus-finance",demo["student"],[("INV/2026/00001", True),("750", True),("250", True)]),
        ("Finance: other student sees own tuition only",STAGING,qa,"/my/campus-finance",demo["other_student"],[("INV/2026/00001", False),("Сургалтын төлбөрийн үзүүлэн", True)]),
        ("Classroom case student",STAGING,qa,"/my/campus/grades",classroom["student"],[("Дүнгийн аудит", True)]),
        ("Classroom case teacher",STAGING,qa,"/campus/teacher",classroom["teacher"],[("Дүнгийн аудит", True)]),
        ("LAN student",LAN,"orgil_isms","/my/campus",demo["student"],[("Сайн байна уу", True)]),
        ("LAN teacher",LAN,"orgil_isms","/campus/teacher",teacher,[("Веб танилцуулга", True)]),
    ]
    with ThreadPoolExecutor(len(cases)) as pool:
        for result in pool.map(lambda case: verify(*case), cases):
            print(result)


if __name__ == "__main__":
    main()
