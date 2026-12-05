"""Initialize local Atlas mail and report URLs. Run in the Atlas Odoo shell only."""
DB = "isms_restore_verify_atlas_1205"
if env.cr.dbname != DB:
    raise SystemExit("Refusing to configure a non-Atlas database")

params = env["ir.config_parameter"].sudo()
params.set_param("web.base.url", "http://127.0.0.1:8072")
params.set_param("web.base.url.freeze", "True")
params.set_param("report.url", "http://127.0.0.1:8069")  # inside the Atlas container

servers = env["ir.mail_server"].sudo().with_context(active_test=False)
name = "Atlas · Local Mailpit"
local = servers.search([("name", "=", name)], limit=1)
settings = {
    "name": name,
    "smtp_host": "isms-class-mail",
    "smtp_port": 1025,
    "smtp_encryption": "none",
    "smtp_authentication": "login",
    "smtp_user": False,
    "smtp_pass": False,
    "from_filter": False,
    "active": True,
    "sequence": 1,
}
if local:
    local.write(settings)
else:
    local = servers.create(settings)
# Any inherited external SMTP is disabled in this local profile.
(servers.search([("active", "=", True)]) - local).write({"active": False})
env.cr.commit()
