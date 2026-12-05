#!/usr/bin/env python3
"""Summarize the distinction between source identity, screen renders, and live states."""
from datetime import datetime
import csv
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

root = Path(__file__).resolve().parents[2]
archive = root / "design/Formula_Atlas_Redesign_Package"
private = root / "evidence/private/atlas"
captures = private / "exact-comparison"
output = root / "odoo-atlas/coverage"
refs = json.loads((captures / "archive-94.json").read_text())
matrix = json.loads((archive / "coverage_matrix.json").read_text())
assert len(refs) == len(matrix) == 94 and all(x["byteMatch"] for x in refs)
workflows = json.loads((private / "exact-workflow-states.json").read_text())
states = {name.split()[0] for name in workflows}
results = {}
latest_attempts = {}
verified_registration_geometry = set()
for source in sorted(captures.glob("results-*.json"), key=lambda p: p.stat().st_mtime):
    for row in json.loads(source.read_text()):
        latest_attempts[row["id"]] = row
        if not row["ok"]:
            continue
        if row.get("registrationGeometry", {}).get("checked"):
            verified_registration_geometry.add(row["id"])
        old = results.get(row["id"])
        # Keep direct PNG measurements when present; use the latest successful capture otherwise.
        if old and old.get("againstPng") is not None and row.get("againstPng") is None:
            continue
        results[row["id"]] = row

assert len({x["id"] for x in refs}) == len(refs)
grid = []
for entry in matrix:
    ident = entry["id"]
    row = results.get(ident)
    if ident.startswith("C"):
        state = "Архивын концепц"
    elif ident in latest_attempts and not latest_attempts[ident]["ok"]:
        state = "Сүүлийн дахин шалгалтад алдаа гарсан"
    elif ident == "I19" and row:
        state = "Тусгаарласан процессийн 503 хариуг браузераар харьцуулсан"
    elif ident == "T04A" and row:
        state = "Илгээлтийн түр төлөвийг браузераар харьцуулсан"
    elif row:
        state = "Браузераар харьцуулсан"
    elif ident in states:
        state = "Ажиллах төлөвийг HTTP урсгалаар шалгасан"
    else:
        state = "Бодит үйлчилгээний алдааны төлөв; тусдаа эвдрэлгүйгээр нээхгүй"
    grid.append({
        "id": ident, "portal": entry["portal"], "title": entry["title"], "reference_state": entry["state"],
        "evidence": state, "live_route": row["route"] if row else "",
        "source_css_match": row["cssMatch"] if row else "",
        "layout_anchors_verified": " ".join(row.get("anchored", [])) if row else "",
        "filter_geometry_verified": bool(row.get("checkedFilters")) if row else "",
        "table_geometry_verified": bool(row.get("checkedTables")) if row else "",
        "registration_state_geometry_verified": ident in verified_registration_geometry if row else "",
        "risk_matrix_palette_verified": bool(row.get("checkedRiskPalette")) if row else "",
        "grade_layout_verified": bool(row.get("checkedGradeLayout")) if row else "",
        "admissions_layout_verified": bool(row.get("checkedAdmissionsLayout")) if row else "",
        "sentinel_chart_layout_verified": bool(row.get("checkedSentinelChart")) if row else "",
        "diff_from_local_render_percent": row.get("pixelsDiffer", "") if row else "",
        "diff_from_zip_png_percent": row.get("againstPng", "") if row else "",
    })
with (output / "atlas-reference-verification.csv").open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(grid[0]))
    writer.writeheader()
    writer.writerows(grid)
test = re.search(r"0 failed, 0 error\(s\) of (\d+) tests", (private / "exact-last-regression.log").read_text())
current = {key: row for key, row in results.items() if latest_attempts[key]["ok"]}
direct = [row["againstPng"] for row in current.values() if row.get("againstPng") is not None]
login_evidence = private / "exact-entry-browser.log"
role_entries = re.findall(r"^PASS Atlas entry and authorized navigation: (\w+)$",
                          login_evidence.read_text() if login_evidence.is_file() else "", re.MULTILINE)
summary = {
    "verified_on": datetime.now(ZoneInfo("Asia/Ulaanbaatar")).isoformat(timespec="seconds"),
    "reference_templates_byte_identical": len(refs),
    "reference_png_equal_dimensions_in_local_browser": sum(row["dimMatch"] for row in refs),
    "comparison_concepts_in_archive_only": sum(row["id"].startswith("C") for row in grid),
    "live_screens_compared_in_browser": len(current),
    "live_screens_with_direct_zip_png_comparison": sum(row.get("againstPng") is not None for row in current.values()),
    "live_screens_with_fixed_component_checks": sum(bool(row.get("anchored")) for row in current.values()),
    "live_screens_with_exact_filter_geometry_checks": sum(bool(row.get("checkedFilters")) for row in current.values()),
    "live_screens_with_exact_table_geometry_checks": sum(bool(row.get("checkedTables")) for row in current.values()),
    "registration_states_with_geometry_checks": sorted(verified_registration_geometry.intersection(current)),
    "risk_matrix_palette_checked": [key for key, row in sorted(current.items()) if row.get("checkedRiskPalette")],
    "grade_layout_checked": [key for key, row in sorted(current.items()) if row.get("checkedGradeLayout")],
    "admissions_layout_checked": [key for key, row in sorted(current.items()) if row.get("checkedAdmissionsLayout")],
    "sentinel_chart_layout_checked": [key for key, row in sorted(current.items()) if row.get("checkedSentinelChart")],
    "highest_measured_difference_percent": max(direct, default=None),
    "role_entry_routes_browser_verified": role_entries,
    "latest_comparison_failures": {key: row.get("reason") for key, row in latest_attempts.items() if not row["ok"]},
    "additional_workflow_states": [name for name in workflows if name.split()[0] not in results],
    "not_visually_confirmed_as_live": [row["id"] for row in grid if not row["id"].startswith("C") and row["id"] not in current],
    "local_odoo_tests": int(test.group(1)) if test else None,
    "pixel_change_percent_vs_zip_examples": {
        ident: results[ident].get("againstPng") for ident in (
            "A01", "A01M", "A02", "W01", "W01M", "W04", "S01M", "S02", "S02M",
            "S05", "S05A", "S05B", "T01M", "T03M", "T04A", "T08", "W09", "I01", "I01D", "I01M",
            "I02", "I02A", "I04", "I05", "I19", "O02", "O02A",
        )
    },
}
(root / "evidence/tests/atlas-reference-fidelity.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(summary, ensure_ascii=False, indent=2))
