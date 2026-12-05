"""Odoo shell acceptance check. Writes only to a disposable Master QA clone."""

from base64 import b32encode
from datetime import timedelta
import json
from secrets import token_bytes
from time import sleep
from uuid import uuid4

from odoo import Command, fields
from odoo.exceptions import AccessError
from odoo.addons.university_isms_monitoring_plus.models.check_registry import PARAM_MAX_ADMINS


def verify(env):
    if not env.cr.dbname.startswith("isms_restore_verify_atlas_master_upgrade_"):
        raise RuntimeError("Use a disposable Atlas upgrade QA database")
    env = env(context={**env.context, "no_reset_password": True, "mail_notify_force_send": False})
    now = fields.Datetime.now()
    unique = uuid4().hex[:10]

    def user(label, *groups):
        login = f"atlas-qa-{label}-{unique}@formula.example"
        return env["res.users"].create({
            "name": f"Atlas QA {label}", "login": login, "email": login,
            "groups_id": [Command.set([env.ref(xmlid).id for xmlid in ("base.group_user", *groups)])],
        })

    prefix = "university_isms.group_isms_"
    requester = user("requester", prefix + "reporter")
    recipient = user("recipient", prefix + "reporter")
    approver = user("approver", "base.group_erp_manager")
    if env["res.users"]._mfa_enforced():
        approver.totp_secret = b32encode(token_bytes(20)).decode("ascii")
        assert approver.totp_enabled
    analyst = user("analyst", prefix + "analyst")
    auditor = user("auditor", prefix + "auditor")
    ciso = user("ciso", prefix + "manager")
    analyst_group = env.ref(prefix + "analyst")
    reporter_group = env.ref(prefix + "reporter")

    def grant():
        request = env["access.request"].with_user(requester).create({
            "requester_id": requester.id, "target_user_id": recipient.id,
            "group_ids": [Command.set([analyst_group.id, reporter_group.id])],
            "justification": "Overlap and expiration acceptance check on the classroom clone.",
            "start_date": now - timedelta(minutes=1), "end_date": now + timedelta(hours=1),
        })
        request.action_submit()
        request.with_user(approver).action_approve()
        request.with_user(approver).action_activate()
        return request.sudo()

    first, second = grant(), grant()
    assert first.state == second.state == "active"
    assert analyst_group in recipient.groups_id
    assert first.added_group_ids == analyst_group and not second.added_group_ids

    def expire(request):
        request.write({"start_date": now - timedelta(hours=3), "end_date": now - timedelta(hours=1)})

    expire(first)
    monitor = env.ref("university_isms_monitoring_plus.ir_cron_control_tests")
    grants = env.ref("university_access_governance.ir_cron_access_request_grants")
    jobs = monitor | grants
    # Never dispatch any other cron (mail, sync, or unrelated jobs) from this clone.
    env["ir.cron"].search([("id", "not in", jobs.ids), ("active", "=", True)]).write({"active": False})
    plans = env["isms.control.test.plan"]
    plans.search([("method", "=", "automated")]).write({"next_run_at": now + timedelta(days=1)})
    plan = plans.create({
        "name": f"Atlas QA control {unique}", "control_id": env.ref("university_isms.control_8_2").id,
        "method": "automated", "check_key": "privileged_group_size",
        "frequency": "daily", "next_run_at": now - timedelta(minutes=1), "owner_id": ciso.id,
    })
    # Deliberately exceed a test threshold without touching any working profile.
    env["ir.config_parameter"].set_param(PARAM_MAX_ADMINS, 0)

    def run_due_jobs():
        previous = {job.id: job.lastcall for job in jobs}
        jobs.write({"active": True, "nextcall": fields.Datetime.now() - timedelta(minutes=1)})
        env.cr.commit()
        # Same entry point used by the scheduler worker. It opens its own cursor.
        type(jobs)._process_jobs(env.cr.dbname)
        env.cr.rollback()
        env.invalidate_all(flush=False)
        assert all(job.lastcall and job.lastcall != previous[job.id] for job in jobs), "Jobs did not execute"

    run_due_jobs()
    assert first.state == "expired" and second.state == "active"
    assert analyst_group in recipient.groups_id and reporter_group in recipient.groups_id
    run = plan.run_ids
    assert len(run) == 1 and run.result == "fail" and run.trigger == "cron"
    finding = run.finding_id
    assert finding and finding.state == "open" and finding.control_id == plan.control_id
    assert finding.occurrence_count == 1

    # Let the next scheduler tick have a different timestamp; force the plan due
    # again without crossing its frequency window to verify idempotence.
    sleep(1.1)
    expire(second)
    plan.next_run_at = now - timedelta(minutes=1)
    run_due_jobs()
    assert second.state == "expired"
    assert analyst_group not in recipient.groups_id and reporter_group in recipient.groups_id
    assert plan.run_ids == run and finding.occurrence_count == 1
    jobs.write({"active": False})

    # Correct the configured threshold and record a successful recheck before closure.
    env["ir.config_parameter"].set_param(PARAM_MAX_ADMINS, 999)
    plan.with_user(ciso).action_run_now()
    assert plan.last_result == "pass" and finding.state == "open"
    capa = env["isms.capa"].with_user(analyst).create({
        "name": "Atlas QA threshold corrective action", "finding_id": finding.id, "owner_id": ciso.id,
        "deadline": fields.Date.today() + timedelta(days=1),
        "root_cause": "An intentionally invalid classroom threshold was used.",
        "corrective_action": "Restore an allowed test threshold and run the real control again.",
        "implementation_notes": "Control recheck passed on the QA clone.",
    })
    capa.action_start()
    capa.action_mark_implemented()
    try:
        capa.with_user(ciso).action_verify()
    except AccessError:
        pass
    else:
        raise AssertionError("CAPA owner could verify own CAPA despite reviewer separation")
    reviewed = capa.with_user(auditor)
    reviewed.verification_notes = "Checked that the control passed and the finding was preserved."
    reviewed.action_verify()
    assert capa.verifier_id == auditor and finding.state == "verified"
    capa.with_user(ciso).action_close()
    finding.with_user(ciso).action_close()
    assert capa.state == finding.state == "closed"
    env.cr.commit()
    return {
        "scheduled_control": finding.code,
        "control_runs": ["scheduled_fail", "manual_pass"],
        "same_window_deduplicated": True,
        "independent_capa_closed": capa.code,
        "owner_self_verification_blocked": True,
        "overlapping_grants": [first.state, second.state],
        "preexisting_role_retained": True,
    }


print("ATLAS_CRON_QA " + json.dumps(verify(env), ensure_ascii=False))
