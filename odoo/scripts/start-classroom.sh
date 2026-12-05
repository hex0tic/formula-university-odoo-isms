#!/usr/bin/env bash
# Optional local services. Start Odoo with scripts/start-lan.sh first.
set -euo pipefail
cd "$(dirname "$0")/.."
if ! docker container inspect isms-class-mail >/dev/null 2>&1; then
    docker volume create isms-class-mail-data >/dev/null
    docker run -d --name isms-class-mail --restart unless-stopped \
        --network isms-net -p 127.0.0.1:8025:8025 -v isms-class-mail-data:/data \
        -e MP_DATABASE=/data/mailpit.db -e MP_MAX_MESSAGES=300 \
        'axllent/mailpit:v1.27.4@sha256:df6c2541907e1be6fac21f509927cf6ed771617a1f4b361ef66d97bd05593d2d' >/dev/null
else
    docker start isms-class-mail >/dev/null
fi
for _ in {1..20}; do
    if curl --noproxy '*' -fsS --max-time 2 http://127.0.0.1:8025/api/v1/messages >/dev/null 2>&1; then
        printf '%s\n' 'Classroom mailbox: http://127.0.0.1:8025 (laptop only)'
        exit 0
    fi
    sleep 1
done
printf >&2 '%s\n' 'Mailpit did not become available.'
exit 1
