#!/usr/bin/env python3
"""Give the grade scenario dedicated local login credentials without changing the team database."""
import json
import os
import secrets
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SECRET=ROOT/"evidence/private/classroom-case-credentials.json"
DB="isms_restore_verify_classroom_1205"
if SECRET.exists():
    accounts=json.loads(SECRET.read_text())
else:
    accounts={k:{"login":v,"password":secrets.token_urlsafe(18)}
              for k,v in {"student":"classroom.case.student@formula.example",
                          "teacher":"campus.lecturer@orgil.example",
                          "registrar_without_totp":"campus.registrar@orgil.example"}.items()}
    fd=os.open(SECRET,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,"w") as f:
        json.dump(accounts,f)
script=f"ACCOUNTS={accounts!r}\nDB={DB!r}\n"+'''
from odoo import Command
assert env.cr.dbname==DB
users=env["res.users"].with_context(no_reset_password=True,mail_notify_force_send=False)
for key,a in ACCOUNTS.items():
    user=users.search([("login","=",a["login"])],limit=1)
    if not user:
        assert key=="student"
        user=users.create({"name":"М. Номин · Зохиомол кейс","login":a["login"],
                           "lang":"mn_MN","tz":"Asia/Ulaanbaatar",
                           "groups_id":[Command.set(env.ref("campus_university.group_campus_student").ids)]})
    if key=="student":
        student=env.ref(DB+".student")
        assert not student.user_id or student.user_id==user
        student.write({"user_id":user.id,"name":user.name})
        assert env["campus.portal.student"].with_user(user)._own_student()==student
    assert not user.totp_enabled
    user.write({"password":a["password"]})
env.cr.commit()
print("Separate teacher, unenrolled reviewer and case student logins available on the classroom copy.")
'''
cmd=["docker","exec","-i","isms-class-odoo","odoo","shell","-c","/etc/odoo/odoo.conf","-d",DB,
     "--db-filter",f"^{DB}$","--no-http","--logfile=/tmp/classroom-case-accounts.log"]
p=subprocess.run(cmd,input=script,text=True,cwd=ROOT,capture_output=True,timeout=70)
if p.returncode:
    raise SystemExit(p.stderr.splitlines()[-1] if p.stderr else "Unable to stage case accounts")
print(p.stdout.strip())
