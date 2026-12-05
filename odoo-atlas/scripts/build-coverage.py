#!/usr/bin/env python3
"""Keep the original handoff intact and cross-reference the actual Atlas overlay."""
import ast
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "design/Formula_Atlas_Redesign_Package"
CHANGES = ROOT / "odoo-atlas"
matrix = json.loads((PACKAGE / "coverage_matrix.json").read_text())
summary = {}

GROUPS = [
    ("reference", "C1-S C1-T C1-W C2-S C2-T C2-W C3-S C3-T C3-W", "Гурван чиглэлийн харьцуулалт. Atlas сонгогдсон тул бусад чиглэлийг системд тусад нь суулгаагүй."),
    ("atlas", "A01 A01M A02", "Odoo нэвтрэлт, нууц үг сэргээх болон TOTP урсгалыг хадгалсан. Нэвтрэх, код оруулах дэлгэцийг Atlas болгосон."),
    ("atlas", "S01 S01M S02 S02M S03 S04 S05 S05A S05B S05C S06 S07 S09 S09A S10 S10M S11 S12 S13M", "Оюутны одоо байгаа өгөгдөл, үйлдэл, эрх дээр Atlas Campus ажиллана. Тохиргоонд браузерын харагдац, бүртгэлийн хамгаалалт руу холбоос бий."),
    ("partial", "S08", "Одоо байгаа хувийн PDF таталт, дүнгийн тойм ажиллана. Портал дотор тусдаа PDF урьдчилан харах дэлгэцгүй."),
    ("atlas", "T01 T01M T02 T03 T03M T03A T03B T04 T04A T04B T05 T06 T07 T08 T09M", "Atlas Faculty: хариуцсан хичээл, ирц, дүнгийн хүсэлт, мэдэгдэл, зөрчил мэдээлэх, тохиргоо. Мобайл More нь тусдаа URL биш."),
    ("atlas", "W01 W01M W02 W02A W03 W04 W05 W05M W06 W07 W07A W08 W10", "Нийтлэгдсэн хөтөлбөр, элсэлтийн өргөдөл ба нэг удаагийн хүлээн авсан баримт, төлөв шалгалт ба лавлагаа."),
    ("deferred", "W09", "Мэдээ, арга хэмжээний нийтлэлийн шинэ урсгал хэрэгжээгүй."),
    ("atlas", "I01 I01D I01M I02 I02A I04 I18 I19 I20M O02 O02A", "Odoo Owl ажлын хэсэг, эх эрхээр шүүгдсэн цэс; гар утасны ажлын хэсгийн цэс. ISMS ба дүнгийн бодит үйлдлүүдийг хадгалсан."),
    ("restyled", "I03 I05 I06 I07 I08 I09 I10 I11 I12 I14 I15 I16 O03 O04 O05", "Odoo-ийн эрх, жагсаалт, маягт хэвээр; Atlas бүрхүүл ба нийтлэг хэв загвар орсон. Загвартай тусгайлан адилтгасан шинэ дэлгэц биш."),
    ("existing", "I13 O07", "Одоо байгаа туслахыг хадгалсан. Atlas-ийн тусдаа туслах дэлгэц хэрэгжээгүй."),
    ("partial", "I17 O01 O06", "Эрхтэй тайлан, сургалтын үйлдэл ба тохиргоог Atlas цэсээр нээнэ. Шинэ бүрэн тусдаа зориулалтын дэлгэц хийгдээгүй."),
    ("deferred", "P01", "Сурах материалын шинэ дэлгэц, бодит Moodle холболт хийгдээгүй."),
    ("existing", "P02", "Локал Finance модуль /my/campus-finance ажилладаг; төлбөрийн бодит суваг болон Atlas mockup-ийн тусгай дэлгэц нэмээгүй."),
]
status = {ident: (state, note) for state, ids, note in GROUPS for ident in ids.split()}
ids = {row["id"] for row in matrix}
assert ids == set(status), (ids - set(status), set(status) - ids)
for row in matrix:
    row["atlas_delivery"], row["atlas_delivery_note"] = status[row["id"]]
    summary[row["atlas_delivery"]] = summary.get(row["atlas_delivery"], 0) + 1

out = CHANGES / "coverage"
out.mkdir(exist_ok=True)
(out / "screen-coverage.json").write_text(json.dumps({"totals": summary, "screens": matrix}, ensure_ascii=False, indent=2) + "\n")
with (out / "screen-coverage.csv").open("w", newline="", encoding="utf-8-sig") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(matrix[0]))
    writer.writeheader()
    writer.writerows(matrix)
print("Coverage", json.dumps(summary, ensure_ascii=False))

modules = []
for name in sorted({d.name for loc in [ROOT / "odoo/addons", CHANGES / "addons"] for d in loc.iterdir() if (d / "__manifest__.py").is_file()}):
    base = ROOT / "odoo/addons" / name
    overlay = CHANGES / "addons" / name
    chosen = overlay if (overlay / "__manifest__.py").is_file() else base
    config = ast.literal_eval((chosen / "__manifest__.py").read_text())
    http_assets = []
    for file in sorted((chosen / "controllers").glob("*.py")):
        for node in ast.walk(ast.parse(file.read_text(), str(file))):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for item in node.decorator_list:
                if isinstance(item, ast.Call) and ast.unparse(item.func) == "http.route":
                    http_assets.append({"function": node.name, "source": file.relative_to(ROOT).as_posix(), "route_declaration": ast.unparse(item)})
    modules.append({
        "name": name, "version": config.get("version"), "manifest": (chosen / "__manifest__.py").relative_to(ROOT).as_posix(),
        "depends": config.get("depends", []), "static_assets": list(config.get("assets", {}).keys()),
        "security_files": sorted(f.relative_to(ROOT).as_posix() for f in (chosen / "security").glob("*") if f.is_file()),
        "routes": http_assets,
    })
(out / "module-route-security-inventory.json").write_text(json.dumps(modules, ensure_ascii=False, indent=2) + "\n")
print("Local manifests and controller declarations", len(modules), sum(len(m["routes"]) for m in modules))
