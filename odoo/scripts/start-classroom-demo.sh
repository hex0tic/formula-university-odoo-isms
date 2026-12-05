#!/usr/bin/env bash
# Start the existing restored demonstration database and the offline mailbox.
set -euo pipefail
cd "$(dirname "$0")/.."
db=isms_restore_verify_classroom_1205
docker inspect -f '{{.State.Running}}' isms-odoo | grep -qx true
docker exec isms-db pg_isready -U odoo -d "$db" >/dev/null
./scripts/start-classroom.sh
if docker container inspect isms-class-odoo >/dev/null 2>&1; then
    docker start isms-class-odoo >/dev/null
else
    docker run -d --name isms-class-odoo --restart unless-stopped --network isms-net \
        -p 127.0.0.1:8071:8069 --volumes-from isms-odoo \
        --env-file <(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' isms-odoo |
            awk '/^(HOST|USER|PASSWORD)=/') \
        odoo:18.0 odoo -c /etc/odoo/odoo.conf -d "$db" --db-filter="^$db$" --no-database-list \
        --max-cron-threads=0 --workers=0 --logfile=/var/log/odoo/classroom-local.log >/dev/null
fi
for _ in {1..30}; do
    if curl --noproxy '*' -fsS --max-time 3 -o /dev/null http://127.0.0.1:8071/web/login; then
        printf '%s\n' 'Classroom copy: http://127.0.0.1:8071/web/login'
        exit 0
    fi
    sleep 1
done
printf >&2 '%s\n' 'The classroom copy did not become available.'
exit 1
