"""Prepare clearly labeled inactive integration examples on the laptop copy."""
DB = "isms_restore_verify_classroom_1205"
if env.cr.dbname != DB:
    raise SystemExit("Only the classroom demonstration database is supported.")
Endpoint = env["formula.integration.endpoint"].sudo()
cases = [
    ("SSO", "sso", "https://sso.formula.example", "Таниулах үйлчилгээний тохиргоо. Бодит OIDC нэвтрэлтийн callback, токены баталгаажуулалт хараахан холбоогүй.",
     {"issuer": "https://sso.formula.example", "client_id": "formula-erp-classroom", "allowed_domains": "formula.example"}),
    ("Moodle", "lms", "https://moodle.formula.example", "ERP хичээл, хэрэглэгч, элсэлтийг илгээх зураглалтай. Гаднаас ирсэн дүн нь батлах хүсэлтийн ноорог л болно.", {}),
    ("SIEM", "siem", "https://siem.formula.example", "Үйл явдлын дараалал, дахин оролдлого, хувийн мэдээллийн шүүлтийг турших бэлтгэл. Энэ жишээнд мессеж гадагш явахгүй.", {}),
]
for name, kind, url, note, extra in cases:
    name = "Үзүүлэн · " + name
    row = Endpoint.search([("name", "=", name)], limit=1)
    values = {"name": name, "kind": kind, "base_url": url, "enabled": False,
              "note": note, "auth_method": "bearer", "secret_source": "env",
              "secret_key": "FORMULA_CLASSROOM_" + kind.upper() + "_TOKEN", **extra}
    if not row:
        Endpoint.create(values)
    else:
        row.write(values)
assert not Endpoint.search_count([("name", "=like", "Үзүүлэн · %"), ("enabled", "=", True)])
env.cr.commit()
print("SSO, Moodle and SIEM classroom configuration examples saved, all disabled; no outbound traffic.")
