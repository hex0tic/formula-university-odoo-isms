# Formula Campus Finance for Odoo 18 Community

Campus staff prepare one tuition record per student and company term. A student can request a fixed scholarship before billing. A separate staff member decides it. The billing officer posts a native customer invoice and registers an offline receipt. The student portal reads the invoice total, outstanding balance and payment status from Accounting.

## Install on the laptop

Use an Odoo 18 source checkout with its Python requirements installed and a locally installed PostgreSQL with `initdb`, `pg_ctl` and `createdb` on PATH. Run these commands as your regular OS user from the Odoo source directory. The database cluster is new and uses a private Unix socket. HTTP listens only on localhost.

```bash
CAMPUS_ADDONS='/home/sembee/University-coursework/3A_semester/Мэдээллийн аюулгүй байдлын засаглал ба менежмент/biydaalt/odoo/addons'
FINANCE_LOCAL="$(mktemp -d /tmp/formula-finance.XXXXXX)"
mkdir -m 700 "$FINANCE_LOCAL/socket"
initdb -D "$FINANCE_LOCAL/pgdata" --auth-local=peer --auth-host=reject
pg_ctl -D "$FINANCE_LOCAL/pgdata" -l "$FINANCE_LOCAL/postgres.log" \
    -o "-k $FINANCE_LOCAL/socket -p 55482 -c listen_addresses=''" -w start
createdb -h "$FINANCE_LOCAL/socket" -p 55482 formula_finance_demo

export PYTHONDONTWRITEBYTECODE=1
odoo_local=(-c /dev/null --addons-path="addons,$CAMPUS_ADDONS"
    --data-dir="$FINANCE_LOCAL/odoo-data" --db_host="$FINANCE_LOCAL/socket"
    --db_port=55482 --db_user="$(id -un)" -d formula_finance_demo)
./odoo-bin "${odoo_local[@]}" --without-demo=all --stop-after-init -i formula_campus_finance
./odoo-bin shell "${odoo_local[@]}" --no-http
```

In the Odoo shell, set a local administrator password interactively and exit:

```python
from getpass import getpass
env.ref("base.user_admin").write({"password": getpass("Local admin password: ")})
env.cr.commit()
exit()
```

Start Odoo in the same terminal and open `http://127.0.0.1:8069/web/login`. Sign in as `admin` with the password you just set.

```bash
./odoo-bin "${odoo_local[@]}" --http-interface=127.0.0.1 --http-port=8069 \
    --db-filter='^formula_finance_demo$' --no-database-list --max-cron-threads=0
```

Use another free HTTP port in the command and browser URL if needed. To stop the demo, interrupt Odoo, then run `pg_ctl -D "$FINANCE_LOCAL/pgdata" -m fast -w stop`. Keep the directory if you want to reuse the demo. To run the add-on's regression checks, stop the demo server first, then run:

```bash
./odoo-bin "${odoo_local[@]}" --http-interface=127.0.0.1 --http-port=8069 \
    --test-tags /formula_campus_finance --stop-after-init -u formula_campus_finance
```

## Accounts and one-time setup

| Account | Assign in Odoo | Can do |
| --- | --- | --- |
| Setup admin | Settings, Invoicing Administrator, Campus Registrar | Configure company, cash journal and tuition service product. Create academic records and assign users. |
| Billing officer | Internal User, Campus Billing Officer | Create tariffs and tuition records, then post invoices and record manual payments. This group implies Odoo Invoicing and read access to the academic student registry. |
| Scholarship reviewer | Internal User, Campus Scholarship Reviewer | Read cases for allowed companies and approve or reject pending requests. A reviewer cannot decide a case they prepared or requested, even when they also hold the billing role. |
| Finance auditor | Internal User, Campus Finance Auditor | Read tariffs, tuition and scholarship decision history in allowed companies. |
| Student A and Student B | Two separate Portal users with separate contacts, each linked to the matching Campus Student record | Read their own tuition and payment summary. Apply for an available scholarship before issuance. |

Create roles under **Settings → Users & Companies → Users**. For portal accounts, create the two users in the local Odoo shell below. This creates separate contacts and skips invitation email. The **Campus Student** access group is optional for this add-on and is useful if the academic portal is also installed.

Run `./odoo-bin shell "${odoo_local[@]}" --no-http` in a terminal with the same local settings and paste this block, then exit the shell:

```python
from getpass import getpass
from odoo import Command

portal_group = env.ref("base.group_portal")
for label in ("A", "B"):
    login = f"campus-student-{label.lower()}@example.invalid"
    env["res.users"].with_context(no_reset_password=True).create({
        "name": f"Campus Student {label}",
        "login": login,
        "email": login,
        "password": getpass(f"Local student {label} password: "),
        "groups_id": [Command.set(portal_group.ids)],
    })

env.cr.commit()
```

In **Formula Campus → Сургалтын бүтэц**, create a program under **Хөтөлбөрүүд** and one academic term under **Академик улирал**. Under **Оюутны бүртгэл**, create two active students and set each `user_id` to its corresponding Portal login.

For the accounting setup:

1. Confirm that the demo company has a chart of accounts and a sales journal. Under **Invoicing → Customers → Products**, create a saleable Service product named **Tuition Demo**. Use an income account from that chart and clear its customer taxes for the figures below.
2. Under **Invoicing → Configuration → Accounting → Journals**, create or open a **Cash** journal named **Demo Cash**. In **Incoming Payments**, use **Manual** and select the journal's own cash account under **Outstanding Receipts accounts**. That setting lets the demo invoice reach **Paid** immediately. A separate clearing account can leave a payment **In Payment** until it is reconciled.
3. Leave online providers and real bank connections disabled. Use the Campus Finance portal for this demo, and keep invoices inside the local Odoo instance.

## Mongolian UI

The add-on uses Odoo's Mongolian language (`mn_MN`) and ships its UI terms in `i18n/mn.po`. Use **Settings → Add Languages** to load **Mongolian / монгол** and select it in each user's preferences, including the portal users. If the add-on was installed before this file was added and Mongolian was already active, refresh the translation with an add-on upgrade (`-u formula_campus_finance`) on that demo database. Keep the original install options and omit `--test-tags` for a translation refresh. Payment states come from Odoo Accounting's Mongolian catalog. Names of records you enter and text already stored on a posted invoice keep their recorded wording.

## Demonstration

1. As billing officer, open **Campus Finance → Tuition Tariffs**. Create the term tariff with **Tuition Demo**, an amount of **1,000**, and a scholarship of **250**, in the company currency. Open **Campus Finance → Student Tuition** and create a record for each student.
2. As Student A, sign in on a separate browser session. Open **My account → Campus Finance** or go to `/my/campus-finance`. Submit a scholarship reason. The portal shows **Awaiting review**. Billing cannot issue the invoice while the request is pending.
3. As scholarship reviewer, open **Campus Finance → Scholarship Review** and approve Student A. The record shows the applicant, application time, decision, reviewer and decision time. A rejection keeps the full tuition due.
4. As billing officer, open Student A's tuition and click **Issue invoice**. The posted invoice has a **1,000** tuition line and a separate **−250** scholarship line. Click **Pay**, select **Demo Cash** and **Manual**, and click **Create Payment** for **750**.
5. Refresh Student A's portal. Its invoice shows **750** total, **0** outstanding and **Paid**. As Student B, confirm that the page shows only Student B's tuition. As finance auditor, open the case and verify the actors and timestamps. Clear the pending filter in **Scholarship Review** to see decided requests.

The tariff permits one fixed award smaller than tuition. Tariff price edits apply to future tuition records. Tuition captures the quoted amounts and the student account when prepared. Each case allows one application, one decision, and one invoice. Corrections to a posted invoice use native Accounting. The campus portal supplies the summary without invoice access links or payment buttons. The add-on keeps the native accounting ledger and uses Odoo's existing journals and payments.
