#!/usr/bin/env bash
# Atlas is an offline classroom profile, isolated from the team's LAN instance.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
db=isms_restore_verify_atlas_1205
service=isms-atlas-odoo
image=$(docker inspect -f '{{.Image}}' isms-class-odoo)
config=/etc/odoo/odoo.conf
addons=/mnt/atlas-runtime,/usr/lib/python3/dist-packages/odoo/addons
runtime="$root/evidence/private/atlas/runtime-addons"
url=http://127.0.0.1:8072
settings=(-c "$config" -d "$db" --db-filter="^$db$" --no-database-list --addons-path="$addons" --max-cron-threads=0 --workers=0 --smtp=isms-class-mail --smtp-port=1025)
mounts=(--network isms-net --volumes-from isms-class-odoo
    -v "$root/odoo-atlas/addons:/mnt/atlas-addons:ro" -v "$runtime:/mnt/atlas-runtime:ro")
refresh_addons() {
    # Odoo's static file lookup and module loader must see the same module.
    # Expose exactly one mount entry per module to both consumers.
    mkdir -p "$runtime"
    python3 - "$root" "$runtime" <<'PY_LINKS'
from pathlib import Path
import sys
root, runtime = map(Path, sys.argv[1:])
targets = {}
for location, prefix in (("odoo/addons", "extra-addons"), ("odoo-atlas/addons", "atlas-addons")):
    for folder in (root / location).iterdir():
        if (folder / "__manifest__.py").is_file():
            targets[folder.name] = Path("/mnt") / prefix / folder.name
for link in runtime.iterdir():
    if not link.is_symlink():
        raise SystemExit(f"Unexpected entry in add-on link directory: {link.name}")
    if link.name not in targets or link.readlink() != targets[link.name]:
        link.unlink()
for name, target in targets.items():
    dst = runtime / name
    if not dst.is_symlink():
        dst.symlink_to(target, target_is_directory=True)
PY_LINKS
}
database_env() {
    docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' isms-class-odoo | awk '/^(HOST|USER|PASSWORD)=/'
}
ready() {
    for ((i=0;i<45;i++)); do
        if curl --noproxy '*' -fsS --max-time 2 -o /dev/null "$url/web/login"; then
            printf 'Atlas: %s/university · %s/web/login\n' "$url" "$url"
            return
        fi
        sleep 1
    done
    docker logs --tail 30 "$service" >&2
    return 1
}
db_exists() {
    local name="${1:-$db}"
    docker exec isms-db psql -XAtq -U odoo -d postgres -c "select 1 from pg_database where datname='$name'" | grep -qx 1
}
start() {
    refresh_addons
    if docker container inspect "$service" >/dev/null 2>&1; then
        docker start "$service" >/dev/null
    else
        docker run -d --name "$service" --restart unless-stopped -p 127.0.0.1:8072:8069 "${mounts[@]}" \
            --env-file <(database_env) "$image" odoo "${settings[@]}" --logfile=/dev/stdout >/dev/null
    fi
    ready
}
restricted_shell() {
    docker run --rm -i "${mounts[@]}" --env-file <(database_env) "$image" \
        odoo shell "${settings[@]}" --no-http --logfile=/dev/stdout
}
configure_local() { restricted_shell < "$root/odoo-atlas/scripts/configure_local_odoo.py"; }
[[ -d "$root/odoo-atlas/addons/formula_atlas_foundation" ]] || exit 1
case "${1:-start}" in
    restore)
        if db_exists; then echo "Atlas database already exists." >&2; exit 1; fi
        mkdir -p "$root/evidence/private/atlas"
        export ISMS_BACKUP_KEY_FILE="$HOME/.config/formula-isms/backup.key"
        "$HOME/.local/libexec/formula-isms/restore_verify.sh" --latest-from "$HOME/.local/state/formula-isms-classroom" \
            --db isms_restore_verify_classroom_1205 --target-db "$db" --keep --report "$root/evidence/private/atlas/restore.json"
        ;;
    init|upgrade)
        refresh_addons
        if ! db_exists; then echo "Run atlas-local.sh restore first." >&2; exit 1; fi
        if docker container inspect "$service" >/dev/null 2>&1; then docker stop "$service" >/dev/null; fi
        modules=formula_design_system,campus_portal,campus_isms_bridge,formula_campus_web,formula_command_center,formula_incident_console,formula_grade_studio,formula_control_explorer
        install=()
        if [[ "$1" == init ]]; then
            install=(-i formula_atlas_exact)
        else
            modules+=,formula_atlas_foundation,formula_atlas_exact
        fi
        docker run --rm "${mounts[@]}" --env-file <(database_env) "$image" odoo "${settings[@]}" \
            --no-http --stop-after-init --without-demo=all --logfile=/dev/stdout -u "$modules" "${install[@]}"
        configure_local
        start
        ;;
    exact)
        refresh_addons
        if ! db_exists; then echo "Atlas DB not available." >&2; exit 1; fi
        if docker container inspect "$service" >/dev/null 2>&1; then docker stop "$service" >/dev/null; fi
        docker run --rm "${mounts[@]}" --env-file <(database_env) "$image" odoo "${settings[@]}" \
            --no-http --stop-after-init --without-demo=all --logfile=/dev/stdout -i formula_atlas_exact
        start
        ;;
    config) refresh_addons; configure_local ;;
    shell) refresh_addons; restricted_shell ;;
    start)
        if ! db_exists; then echo "Run atlas-local.sh restore then init first." >&2; exit 1; fi
        start
        ;;
    fresh|recheck)
        refresh_addons
        test_db=isms_restore_verify_atlas_fresh_1205
        qa_mode=-i
        if [[ "$1" == fresh ]]; then
            if db_exists "$test_db"; then echo "Fresh QA database already exists; run recheck." >&2; exit 1; fi
            docker exec isms-db createdb -U odoo -T template0 "$test_db"
        else
            if ! db_exists "$test_db"; then echo "Run fresh first." >&2; exit 1; fi
            qa_mode=-u
        fi
        modules=formula_atlas_foundation,campus_portal,campus_isms_bridge,formula_campus_web,formula_command_center,formula_incident_console,formula_grade_studio,formula_control_explorer,university_access_governance
        tags=/campus_portal,/campus_isms_bridge,/formula_campus_web,/formula_command_center,/formula_incident_console,/formula_grade_studio,/formula_control_explorer,/university_access_governance
        docker run --rm "${mounts[@]}" --env-file <(database_env) "$image" odoo \
            -c "$config" -d "$test_db" --db-filter="^$test_db$" --addons-path="$addons" \
            --http-interface=127.0.0.1 --http-port=8079 --max-cron-threads=0 --workers=0 \
            --without-demo=all --stop-after-init --logfile=/dev/stdout "$qa_mode" "$modules" --test-tags "$tags"
        ;;
    stop) docker stop "$service" ;;
    *) printf >&2 '%s\n' 'Usage: atlas-local.sh {restore|init|upgrade|exact|config|shell|start|fresh|recheck|stop}'; exit 2 ;;
esac
