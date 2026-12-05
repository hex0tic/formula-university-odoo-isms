#!/usr/bin/env python3
"""Stage local demonstrator accounts and verify Odoo's TOTP login and policy."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import struct
import subprocess
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import requests

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "evidence/private/classroom-mfa-credentials.json"
DB = "isms_restore_verify_classroom_1205"
BASE = "http://127.0.0.1:8071"


def code(account):
    digest = hmac.new(base64.b32decode(account["secret"]), struct.pack(">Q", int(time.time()) // 30), hashlib.sha1).digest()
    i = digest[-1] & 15
    return "%06d" % ((int.from_bytes(digest[i:i+4], "big") & 0x7fffffff) % 1000000)


class Form(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.csrf = None
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input" and a.get("name") == "csrf_token":
            self.csrf = a.get("value")


def main():
    if sys.argv[1:] and sys.argv[1] == "code":
        print(code(json.loads(PRIVATE.read_text())[sys.argv[2] if len(sys.argv) > 2 else "reviewer"]))
        return
    if PRIVATE.exists():
        accounts = json.loads(PRIVATE.read_text())
    else:
        accounts = {role: {"login": login, "password": secrets.token_urlsafe(18),
                           "secret": base64.b32encode(secrets.token_bytes(20)).decode()}
                    for role, login in [("reviewer", "campus.reviewer@orgil.example"),
                                        ("ciso", "classroom.ciso@formula.example")]}
        fd = os.open(PRIVATE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(accounts, f)
    script = f"ACCOUNTS={accounts!r}\nDB={DB!r}\n" + '''
from odoo import Command, fields
from odoo.exceptions import AccessError
assert env.cr.dbname == DB
users = env["res.users"].sudo().with_context(no_reset_password=True)
for role,a in ACCOUNTS.items():
    user=users.search([("login","=",a["login"])],limit=1)
    group="campus_university.group_campus_registrar" if role=="reviewer" else "university_isms.group_isms_manager"
    if not user:
        assert role=="ciso"
        user=users.create({"name":"CISO · Үзүүлэн","login":a["login"],"email":a["login"],"lang":"mn_MN","tz":"Asia/Ulaanbaatar",
                           "groups_id":[Command.set(env.ref(group).ids)]})
    assert user.with_user(user).has_group(group)
    user.write({"password":a["password"],"totp_secret":a["secret"], **({"email":a["login"], "lang":"mn_MN"} if role=="ciso" else {})})
    assert user.totp_enabled
params=env["ir.config_parameter"].sudo()
params.set_param("university_mfa_policy.enforce_date", fields.Date.to_string(fields.Date.context_today(env.user.with_context(tz="Asia/Ulaanbaatar"))))
params.set_param("web.base.url","http://127.0.0.1:8071")
params.set_param("web.base.url.freeze","True")
blocked=users.search([("login","=","campus.registrar@orgil.example")],limit=1)
assert blocked and not blocked.totp_enabled
try:
    env["res.users"].with_user(blocked)._mfa_step_up_check("Classroom check")
except AccessError:
    pass
else:
    raise RuntimeError("Step-up failed to require TOTP")
for a in ACCOUNTS.values():
    user=users.search([("login","=",a["login"])],limit=1)
    env["res.users"].with_user(user)._mfa_step_up_check("Classroom check")
env.cr.commit()
print("STEPUP_OK")
'''
    p = subprocess.run(["docker","exec","-i","isms-class-odoo","odoo","shell",
                        "-c","/etc/odoo/odoo.conf","-d",DB,"--db-filter",f"^{DB}$",
                        "--no-http","--logfile=/tmp/classroom-mfa.log"],
                       cwd=ROOT, input=script, text=True, capture_output=True, timeout=65)
    if p.returncode or "STEPUP_OK" not in p.stdout:
        print(p.stderr.splitlines()[-1] if p.stderr else "MFA transaction did not commit", file=sys.stderr)
        raise SystemExit(1)
    for role, account in accounts.items():
        with requests.Session() as s:
            s.trust_env = False
            page = s.get(BASE+"/web/login", params={"db": DB}, timeout=30)
            login = s.post(BASE+"/web/login", data={"login":account["login"], "password":account["password"],
                                                   "csrf_token":Form(page.text).csrf, "db":DB, "redirect":"/odoo"},
                           timeout=20, allow_redirects=False)
            assert urlsplit(login.headers.get("Location","")).path == "/web/login/totp", (role,login.status_code)
            otp = s.get(BASE+"/web/login/totp", timeout=20)
            result = s.post(BASE+"/web/login/totp", data={"csrf_token":Form(otp.text).csrf,"totp_token":code(account)},
                            timeout=20, allow_redirects=False)
            info = s.post(BASE+"/web/session/get_session_info", json={"jsonrpc":"2.0","method":"call","params":{},"id":1},
                          timeout=20).json()
            assert info.get("result",{}).get("uid"), (role,result.status_code)
            s.get(BASE+"/web/session/logout", allow_redirects=False,timeout=10)
    print("Classroom copy: reviewer and CISO TOTP sign-in passed and an unenrolled user was blocked from protected actions.")


if __name__ == "__main__":
    main()
