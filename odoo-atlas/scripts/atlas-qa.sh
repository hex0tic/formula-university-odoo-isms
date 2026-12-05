#!/usr/bin/env bash
# Release checks on disposable Atlas databases. No web ports are published.
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/../.." && pwd)
usage() {
    printf >&2 '%s\n' 'Usage: atlas-qa.sh {fresh|recheck|upgrade|scheduler|concurrency} YYYYMMDD [DB_SUFFIX]'
    exit 2
}
[[ $# -ge 2 && $# -le 3 && "$2" =~ ^[0-9]{8}$ && "${3:-$2}" =~ ^[0-9]{4,8}$ ]] || usage
mode="$1"
suffix="${3:-$2}"
case "$mode" in
    fresh|recheck) database="isms_restore_verify_atlas_master_fresh_$suffix" ;;
    upgrade|scheduler|concurrency) database="isms_restore_verify_atlas_master_upgrade_$suffix" ;;
    *) usage ;;
esac
qa="$root/evidence/private/atlas/qa-$2"
mkdir -p "$qa/runtime"
chmod 755 "$qa/runtime"  # The Odoo container user needs access to the bind mount itself.
modules=$(python3 - "$root" "$qa/runtime" <<'PY'
from pathlib import Path
import sys

root, runtime = map(Path, sys.argv[1:])
modules = {}
for parent, mount in (("odoo/addons", "extra-addons"), ("odoo-atlas/addons", "atlas-addons")):
    for addon in (root / parent).iterdir():
        if (addon / "__manifest__.py").is_file():
            modules[addon.name] = (addon, Path("/mnt") / mount / addon.name)
for link in runtime.iterdir():
    if not link.is_symlink():
        raise SystemExit(f"Unexpected entry in QA mount: {link.name}")
    if link.name not in modules or link.readlink() != modules[link.name][1]:
        link.unlink()
for name, (_, target) in modules.items():
    if not (runtime / name).is_symlink():
        (runtime / name).symlink_to(target, target_is_directory=True)
print(",".join("/" + name for name, (addon, _) in sorted(modules.items())
               if name != "helpdesk_mgmt" and (addon / "tests/__init__.py").is_file()))
PY
)
db() { docker exec isms-db psql -XAtq -v ON_ERROR_STOP=1 -U odoo -d "$1" -c "$2"; }
exists=$(db postgres "SELECT 1 FROM pg_database WHERE datname='$database'")
if [[ "$mode" == fresh ]]; then
    [[ -z "$exists" ]] || { echo "QA database $database already exists; use recheck." >&2; exit 2; }
    docker exec isms-db createdb -U odoo -T template0 "$database"
else
    [[ "$exists" == 1 ]] || { echo "Prepare disposable database $database first." >&2; exit 2; }
fi
image=$(docker inspect -f '{{.Image}}' isms-class-odoo)
database_env() { docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' isms-class-odoo | awk '/^(HOST|USER|PASSWORD)=/'; }
container=(docker run --rm -i --name "isms-atlas-qa-$mode-$2" --network isms-net --volumes-from isms-class-odoo
           -v "$root/odoo/addons:/mnt/extra-addons:ro" -v "$root/odoo-atlas/addons:/mnt/atlas-addons:ro"
           -v "$qa/runtime:/mnt/atlas-runtime:ro")
settings=(-c /etc/odoo/odoo.conf -d "$database" --db-filter="^$database$" --no-database-list
          --addons-path=/mnt/atlas-runtime,/usr/lib/python3/dist-packages/odoo/addons
          --max-cron-threads=0 --workers=0 --smtp=isms-class-mail --smtp-port=1025 --logfile=/dev/stdout)
upgrade=formula_design_system,campus_portal,campus_isms_bridge,formula_campus_web,formula_command_center,formula_incident_console,formula_grade_studio,formula_control_explorer,formula_campus_finance,university_isms_monitoring_plus,university_access_governance
install=formula_atlas_exact,university_isms_monitoring_plus,university_access_governance,university_isms_evidence,university_isms_audit_chain,university_mfa_policy,formula_integration_hub,formula_isms_copilot,university_security_tests,university_isms_inventory_catalog,campus_rtc_fix
counts="select 'assets',count(*) from isms_asset union all select 'risks',count(*) from isms_risk union all select 'students',count(*) from campus_student union all select 'enrollments',count(*) from campus_enrollment union all select 'incidents',count(*) from isms_incident union all select 'attachments',count(*) from ir_attachment where store_fname is not null order by 1"
case "$mode" in
    fresh) args=(-i "$install" --test-tags "$modules" --http-interface=127.0.0.1 --http-port=8091) ;;
    recheck)
        selected=$(db "$database" "select string_agg(name,',' order by name) from ir_module_module where state='installed' and name ~ '^(formula_|university_|campus_)'")
        [[ -n "$selected" ]] || { echo "The nominated database has no installed Formula modules." >&2; exit 2; }
        args=(-u "$selected" --test-tags "$modules" --http-interface=127.0.0.1 --http-port=8091) ;;
    upgrade)
        [[ $(db "$database" "select state from ir_module_module where name='formula_atlas_exact'") != installed ]] ||
            { echo "Restore an unmodified pre-Atlas classroom copy for the upgrade check." >&2; exit 2; }
        db "$database" "$counts" > "$qa/upgrade-before.txt"
        args=(-u "$upgrade" -i formula_atlas_exact --no-http) ;;
    scheduler|concurrency)
        script=verify_scheduled_controls.py
        if [[ "$mode" == concurrency ]]; then script=verify_academic_concurrency.py; fi
        "${container[@]}" --env-file <(database_env) "$image" odoo shell "${settings[@]}" --no-http \
            < "$root/odoo-atlas/scripts/$script" > "$qa/$mode-runner.log" 2>&1
        grep -E '^ATLAS_(CRON_QA|ACADEMIC_RACE) ' "$qa/$mode-runner.log"
        exit ;;
esac
"${container[@]}" --env-file <(database_env) "$image" odoo "${settings[@]}" "${args[@]}" \
    --without-demo=all --stop-after-init > "$qa/$mode.log" 2>&1
if [[ "$mode" == upgrade ]]; then
    db "$database" "$counts" > "$qa/upgrade-after.txt"
    diff -u "$qa/upgrade-before.txt" "$qa/upgrade-after.txt"
else
    grep -E '0 failed, 0 error\(s\) of [1-9][0-9]* tests' "$qa/$mode.log"
fi
printf 'QA log: %s/%s.log\n' "$qa" "$mode"
