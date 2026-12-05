#!/usr/bin/env python3
"""Seed and verify the scholarship, invoice and offline-payment demo on the laptop copy."""
import json
import os
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "evidence/private/classroom-finance-credentials.json"
DB = "isms_restore_verify_classroom_1205"

if PRIVATE.exists():
    accounts = json.loads(PRIVATE.read_text())
else:
    accounts = {r: {"login": "classroom.finance."+r+"@formula.example",
                    "password": secrets.token_urlsafe(18)}
                for r in ("billing", "reviewer", "auditor")}
    fd = os.open(PRIVATE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(accounts, f)
script = f"ACCOUNTS={accounts!r}\nDB={DB!r}\n" + '''
from odoo import Command
assert env.cr.dbname == DB
context = {**env.context, "no_reset_password": True, "mail_notify_force_send": False, "tracking_disable": True}
env = env(context=context)
user_model = env["res.users"]
groups = {"billing":"group_billing_officer","reviewer":"group_scholarship_reviewer","auditor":"group_finance_auditor"}
names = {"billing":"Санхүүгийн ажилтан · Үзүүлэн","reviewer":"Тэтгэлгийн батлагч · Үзүүлэн","auditor":"Санхүүгийн аудитор · Үзүүлэн"}
users = {}
for role, details in ACCOUNTS.items():
    login=details["login"]
    user=user_model.search([("login","=",login)],limit=1)
    group="formula_campus_finance."+groups[role]
    if not user:
        user=user_model.create({
            "name":names[role],"login":login,"password":details["password"],
            "lang":"mn_MN","tz":"Asia/Ulaanbaatar",
            "groups_id":[Command.set(env.ref(group).ids)],
        })
    assert user.name==names[role] and user.with_user(user).has_group(group)
    users[role]=user
company=env.company
if not env["account.journal"].search_count([("company_id","=",company.id),("type","=","sale")]):
    env["account.chart.template"].try_loading("mn",company)
assert env["account.journal"].search_count([("company_id","=",company.id),("type","=","sale")])
income=env["account.account"].search([("company_ids","in",[company.id]),("account_type","=","income"),("deprecated","=",False)],limit=1)
assert income
cash=env["account.journal"].search([("company_id","=",company.id),("code","=","CLCSH")],limit=1)
if not cash:
    cash=env["account.journal"].create({"company_id":company.id,"code":"CLCSH","name":"Үзүүлэнгийн касс","type":"cash"})
manual=cash.inbound_payment_method_line_ids.filtered(lambda line: line.code=="manual")[:1]
assert manual and cash.default_account_id
manual.payment_account_id=cash.default_account_id
term=env["campus.academic.term"].search([("code","=","CLASSROOM-FIN")],limit=1)
if not term:
    term=env["campus.academic.term"].create({
        "name":"Сургалтын төлбөрийн үзүүлэн", "code":"CLASSROOM-FIN",
        "date_start":"2026-12-01","date_end":"2027-01-31","registration_start":"2026-11-20",
        "registration_end":"2026-12-04","add_drop_end":"2026-12-14",
    })
product=env["product.product"].search([("default_code","=","CLASSROOM-TUITION")],limit=1)
if not product:
    product=env["product.product"].create({
        "name":"Сургалтын төлбөр · Үзүүлэн","default_code":"CLASSROOM-TUITION","type":"service",
        "taxes_id":[Command.clear()],"property_account_income_id":income.id,
    })
bill=users["billing"]
tariffs=env["formula.campus.tariff"].with_user(bill)
tariff=tariffs.search([("term_id","=",term.id),("company_id","=",company.id)],limit=1)
if not tariff:
    tariff=tariffs.create({"term_id":term.id,"product_id":product.id,"amount":1000000,"award_amount":250000})
tuition_model=env["formula.campus.tuition"].with_user(bill)
def prepare(login):
    student=env["campus.student"].search([("user_id.login","=",login)],limit=1)
    assert student and student.active
    row=tuition_model.search([("tariff_id","=",tariff.id),("student_id","=",student.id)],limit=1)
    if not row:
        row=tuition_model.create({"tariff_id":tariff.id,"student_id":student.id})
    return row,student
paid,student=prepare("campus.student@orgil.example")
ready,other=prepare("campus.other_student@orgil.example")
if paid.sudo().scholarship_state=="none":
    paid.with_user(student.user_id)._submit_scholarship("Үзүүлэн: сургалтын амжилтын тэтгэлэг хүсэв.")
if paid.sudo().scholarship_state=="submitted":
    paid.with_user(users["reviewer"]).action_approve_scholarship()
if not paid.invoice_id:
    paid.action_issue_invoice()
invoice=paid.invoice_id
assert (invoice.amount_total, paid.sudo().scholarship_state)==(750000,"approved")
if invoice.amount_residual:
    wizard=env["account.payment.register"].with_user(bill).with_context(
        active_model="account.move",active_ids=invoice.ids,
    ).create({"journal_id":cash.id,"payment_method_line_id":manual.id})
    wizard.action_create_payments()
assert invoice.amount_residual==0 and invoice.payment_state=="paid"
assert ready and not ready.invoice_id
env.cr.commit()
print(f"Finance demo ready: {invoice.name}, {invoice.currency_id.name}, 1000000 - 250000 = 750000, paid, balance 0.")
'''
p = subprocess.run(["docker","exec","-i","isms-class-odoo","odoo","shell","-c","/etc/odoo/odoo.conf","-d",DB,
                    "--db-filter",f"^{DB}$","--no-http","--logfile=/tmp/classroom-finance-seed.log"],
                   cwd=ROOT,input=script,text=True,capture_output=True,timeout=160)
if p.returncode:
    print("\n".join(p.stderr.splitlines()[-20:]),file=sys.stderr)
    raise SystemExit(p.returncode)
print(p.stdout.strip())
