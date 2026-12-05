#!/usr/bin/env python3
"""Copy only reviewed classroom visuals and credential-free readiness metrics."""
import json
from pathlib import Path
import re
from shutil import copy2

root = Path(__file__).resolve().parents[2]
private = root / "evidence/private/atlas"
after = private / "after"
browser = json.loads((after / "browser-public-student-teacher-internal-isolation.json").read_text())
internal = json.loads((after / "browser-internal.json").read_text())
restore = json.loads((private / "restore.json").read_text())
admissions = json.loads((private / "admissions-qa.json").read_text())
passed = re.search(r"0 failed, 0 error\(s\) of (\d+) tests", (private / "qa-final.log").read_text())
assert passed and not browser["failures"] and not internal["failures"]
assert all(case["ok"] for case in browser["results"] + internal["results"])
assert admissions["passed"] and restore["attachments_ok"] and restore["counts_match"]
shots = root / "evidence/screenshots/atlas"
shots.mkdir(parents=True, exist_ok=True)
for name in (
    "university-1440", "university-390", "login-1440", "mfa-1440",
):
    copy2(after / (name + ".png"), shots / (name + ".png"))

coverage = json.loads((root / "odoo-atlas/coverage/screen-coverage.json").read_text())["totals"]
summary = {
    "date_local": "2026-12-05",
    "instance": "laptop / 127.0.0.1:8072",
    "coverage": coverage,
    "verified_restore": {
        "tables_matched": restore["counts_detail"]["tables"],
        "attachments_matched": restore["attachment_detail"]["checked"],
        "restore_seconds": restore["restore_seconds"],
    },
    "fresh_database_local_odoo_tests": int(passed.group(1)),
    "browser": {
        "checks": browser["results"],
        "browser_errors": len(browser["failures"]),
        "tested_viewport_widths": [360, 390, 768, 1024, 1440],
        "captured_routes_and_viewports": len(browser["screenshots"]),
        "latest_internal": internal["results"],
    },
    "admissions": admissions["checks"],
    "isms_rehearsal": "Five Helpdesk stages, grade 78→84, separated approval, TOTP and audit; rolled back.",
}
(root / "evidence/tests/atlas-readiness-20261205.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
