ISMS_SEMINAR_APPLY = False

# Safe additive ORM load of seminar material into existing ISMS policy records.
# Apply via odoo/scripts/odoo-shell.sh. The default is a rollback-only dry run.
from odoo import Command
from odoo.exceptions import UserError

RECORDS = [{'code': 'POL-ANN-67',
  'name': 'Бодлого боловсруулах үндэслэл: SWOT, PESTLE, сонирхогч талууд',
  'summary': 'Семинар 6–7. ISO/IEC 27001:2022 §4.1–4.3, §5.1–5.3. Шинжилгээний үр дүнг POL-01–04 болон '
             'дүнгийн засварын урсгалтай холбосон хавсралт.',
  'content': '<h3>SWOT: дүнгийн эрсдэлээс бодлого руу</h3><table class="table table-bordered '
             'table-striped"><thead><tr><th scope="col">Хүчин зүйл</th><th scope="col">Formula '
             'University-ийн кейс</th><th scope="col">Бодлогын шийдвэр</th></tr></thead><tbody><tr><td>Давуу '
             'тал</td><td>Удирдлага CISO томилсон. Дотоод Odoo хөгжүүлэлтийн чадамжтай.</td><td>POL-01: CISO '
             'өдөр тутам удирдаж, удирдлагад тайлагнана.</td></tr><tr><td>Сул тал</td><td>Хуучин урсгалд '
             'дүнг шууд засдаг, батлагчийн мөр үлддэггүй.</td><td>POL-02: хүсэлт гаргагч өөрөө батлахгүй. '
             'Шийдвэрийг логт хадгална.</td></tr><tr><td>Боломж</td><td>Сургалтын бүртгэл ба ISMS-ийг нэг '
             'Odoo-д холбох боломжтой.</td><td>POL-03: хөрөнгө, эрсдэл, хяналт, хариу арга хэмжээг '
             'холбосон.</td></tr><tr><td>Аюул занал</td><td>Дүн хаах үеийн фишинг, нууц мэдээлэл задрах, '
             'өгөгдөл түгжигдэх.</td><td>POL-02: хамгийн бага эрх, MFA. POL-01: нөөцлөлт ба сэргээх '
             'зорилт.</td></tr></tbody></table><p>Семинар 6–7, ISO/IEC 27001:2022 §4.1. Сул тал ба аюул '
             'занал нь кейсийн нөхцөл.</p><h3>PESTLE: гадаад орчны нөлөө</h3><table class="table '
             'table-bordered table-striped"><thead><tr><th scope="col">Хүчин зүйл</th><th scope="col">Бидэнд '
             'ямар нөлөөтэй вэ?</th><th scope="col">Бодлогод яаж туссан '
             'бэ?</th></tr></thead><tbody><tr><td>P · Бодлого</td><td>Дээд боловсролын цахим '
             'шилжилт.</td><td>POL-01: дүн, дипломын үнэн зөв байдал.</td></tr><tr><td>E · Эдийн '
             'засаг</td><td>МАБ-ын төсөв, багийн нөөц хязгаартай.</td><td>POL-01: хамгийн чухал системд '
             'нөөцөө эрэмбэлнэ.</td></tr><tr><td>S · Нийгэм</td><td>Хувийн төхөөрөмж, фишингийн '
             'эрсдэл.</td><td>POL-02: хувийн бүртгэл, MFA. POL-04: зохистой хэрэглээ.</td></tr><tr><td>T · '
             'Технологи</td><td>Odoo, Moodle, лабораторийн холимог орчин.</td><td>POL-02: үүргээр хандана. '
             'POL-03: систем тус бүрийн эрсдэл.</td></tr><tr><td>L · Хууль</td><td>Хувийн мэдээлэл, кибер '
             'аюулгүй байдлын шаардлага.</td><td>POL-01: нууцлал ба зөрчил мэдээлэх '
             'шаардлага.</td></tr><tr><td>E · Байгаль орчин</td><td>Цахилгаан, серверийн хөргөлтийн '
             'доголдол.</td><td>POL-01: нөөц сэргээлт. RTO ≤ 4 цаг, RPO ≤ 24 '
             'цаг.</td></tr></tbody></table><p>Семинар 6–7, ISO/IEC 27001:2022 §4.1. Moodle нь кейсийн '
             'хүрээнд, бодит интеграц батлагдаагүй.</p><h3>Сонирхогч талын шаардлага</h3><table class="table '
             'table-bordered table-striped"><thead><tr><th scope="col">Сонирхогч тал</th><th '
             'scope="col">Шаардлага</th><th scope="col">Бодлого ба ERP дэх '
             'хариу</th></tr></thead><tbody><tr><td>Оюутан, элсэгч</td><td>Өөрийн мэдээлэл нууц, дүн үнэн '
             'зөв.</td><td>POL-01/02: өөрийн дүн; засварыг өөр ажилтан батална.</td></tr><tr><td>Багш, '
             'ажилтан</td><td>Тодорхой эрх, ойлгомжтой хүсэлт, мэдээлэх суваг.</td><td>POL-02/04: үүргээр '
             'эрх олгож, портал ба ISMS-д мэдээлнэ.</td></tr><tr><td>Ректор, зөвлөл</td><td>Эрсдэлийн '
             'шийдвэр, нотолгоо, хариуцсан эзэн.</td><td>POL-01/03: CISO тайлагнана; аудит лог, эрсдэлийн '
             'бүртгэл.</td></tr><tr><td>Хяналтын байгууллага</td><td>Зөрчлийн мөр, мэдээлэхэд хэрэглэх '
             'баримт.</td><td>POL-01: инцидент, аудит лог; мэдэгдлийн журмыг '
             'батална.</td></tr><tr><td>Нийлүүлэгч</td><td>Зөвшөөрөлтэй, хугацаатай алсын '
             'хандалт.</td><td>POL-02: CISO зөвшөөрнө, 8 цагаас хэтрэхгүй; хэрэгжилт '
             'шалгана.</td></tr></tbody></table><p>§4.2–4.3: шаардлагаас хамрах хүрээг тогтоов. §5.1–5.3: '
             'зорилго, үүрэг, батлах ба хянах журмыг POL-01-д тусгав.</p><h3>Хамрах хүрээ ба бодлогын '
             'бүтэц</h3><p><strong>§4.3:</strong> Төв кампусын Сургалтын нэгдсэн албаны бүртгэл, хичээл '
             'сонголт, дүн, диплом, хамтарсан лаборатори болон тэдгээрийг дэмжих Odoo, сүлжээ, сервер, '
             'нөөцлөлт. Moodle нь кейсийн хүрээнд; бодит интеграцыг '
             'баталгаажуулаагүй.</p><p><strong>§5.1–5.3:</strong> POL-01-д зорилго, хүрээ, CIA зарчим, '
             'хэмжигдэх зорилт, эзэн ба үүрэг, хууль, хэрэгжилт ба хяналтыг тогтоов. POL-02-т хамгийн бага '
             'эрх, хүсэлт ба батлалт, эрх олгох, хураах дүрмийг дэлгэрүүлэв. POL-03-т эрсдэл бүрийн хариу '
             'арга хэмжээ, эзэн, хугацааг тусгав. POL-04-т хэрэглэгчийн дагаж мөрдөх дүрмийг '
             'тусгав.</p><p><strong>ERP дэх жишээ:</strong> өмнө чат, имэйлээр ирсэн дүнгийн засварын '
             'хүсэлтийг мөрдөхөд хүндрэлтэй байсан. POL-02-ын үүрэг салгалтаар багш хүсэлт гаргаж, өөр эрх '
             'бүхий ажилтан батална. Odoo шийдвэр, хэрэглэгч, огноог хадгална.</p><p><strong>Төлөв:</strong> '
             'Энэхүү хавсралтыг хянуулахаар бэлтгэв. Батлагдсан бодлогын хувилбар, батлагчийг өөрчлөөгүй. '
             'Үүрэг салгалт ба аудитын лог хэрэгжсэн; MFA-ийн ажлын бүх шаардлага хэрэгжсэн гэж үзээгүй.</p>',
  'controls': ['5.1', '5.2', '5.3', '5.15', '5.31', '5.34', '8.13', '8.15'],
  'policy_type': 'procedure'},
 {'code': 'POL-ANN-08',
  'name': 'Бодлого ба КАБ-ын хуулийн уялдаа, хэрэгжилтийн төлөвлөгөө',
  'summary': 'Семинар 8. Дөрвөн мөрийн нийцлийн зураглал, 3 түвшний засаглалын кейс, гурван үе шаттай '
             'хэрэгжилтийн төлөвлөгөө.',
  'content': '<h3>Бодлого ба хуулийн уялдаа</h3><table class="table table-bordered '
             'table-striped"><thead><tr><th scope="col">Policy заалт</th><th scope="col">ISO 27001 (Clause '
             '5)</th><th scope="col">КАБ хууль</th><th '
             'scope="col">Тайлбар</th></tr></thead><tbody><tr><td>POL-01 §4–5<br/>Удирдлага, '
             'үүрэг</td><td>5.1, 5.2, 5.3</td><td>КАБТХ 17.3.1<br/>Нийтлэг журам 2.1.7</td><td>Дотоод баримт '
             'бичгийг боловсруулж, ажилтанд танилцуулна. Одоо CISO-гийн хяналтын урсгал '
             'бий.</td></tr><tr><td>POL-02 §3–4<br/>Хандалт ба аудит</td><td>5.2, 5.3</td><td>Нийтлэг '
             'журам<br/>4.19.2, 5.1.1</td><td>Odoo-д эрхийн өөрчлөлтийн мөр бий. Хамаарах системийн 3 сарын '
             'логийг шалгана.</td></tr><tr><td>POL-01 §3<br/>Нөөц ба сэргээлт</td><td>5.1, '
             '5.2</td><td>Нийтлэг журам<br/>7.1–7.2</td><td>Сэргээх төлөвлөгөө, туршилт. Локал нөөц '
             'шалгасан; гаднах нөөц хүлээгдэж байна.</td></tr><tr><td>POL-01 §5<br/>Зөрчил ба '
             'мэдэгдэл</td><td>5.2, 5.3</td><td>КАБТХ 17.3.2<br/>Нийтлэг журам 5.1.4</td><td>Зөрчил '
             'бүртгэнэ. Холбогдох төвд мэдэгдэх, хүлээн авсан мөрийг дасгалаар '
             'шалгана.</td></tr></tbody></table><p>Семинар 8 · Даалгавар 1. 17.3-ын кейсийн хувилбар. Бодит '
             'ангиллыг тогтоож байж нийцлийг батална.</p><p>Албан эх сурвалж: <a '
             'href="https://legalinfo.mn/mn/detail?lawId=16390365491061">Кибер аюулгүй байдлын тухай '
             'хууль</a>, <a href="https://legalinfo.mn/mn/detail?lawId=16759862495731">Кибер аюулгүй байдлыг '
             'хангах нийтлэг журам</a>.</p><h3>Мэдээлэл задрахад хэн юу хийх вэ?</h3><table class="table '
             'table-bordered table-striped"><thead><tr><th scope="col">Үүрэг</th><th scope="col">Хэн</th><th '
             'scope="col">Ямар хариуцлага</th></tr></thead><tbody><tr><td>Governance</td><td>Ректор, Удирдах '
             'зөвлөл</td><td>Нөөц, эрсдэлийн хүлцэл, хариуцлагыг батална. Үр дүнг '
             'хянана.</td></tr><tr><td>Management</td><td>CISO, CIO</td><td>Зөрчлийн хамрах хүрээг тогтоож, '
             'хууль ёсны мэдэгдлийг зохион байгуулна. Сэргээлтийг '
             'удирдана.</td></tr><tr><td>Technical</td><td>SOC/МТ баг</td><td>Нийтийн холбоосыг хааж, логийг '
             'хамгаална. Нөлөөлсөн бүртгэлийг тогтоож, авсан арга хэмжээг '
             'баримтжуулна.</td></tr></tbody></table><p>Дүнтэй файл задрав. Нууцлал алдагдсан; дүн '
             'өөрчлөгдсөн эсэх, үйлчилгээний хүртээмжийг тусад нь шалгана.</p><p>Авах арга хэмжээ (due '
             'care): холбоос хаах. Нотолгоо (due diligence): цаг, аудит лог, мэдэгдэл, хүлээн авсан '
             'баримт.</p><h3>Нийцлийн хэрэгжилтийн 3 үе шат</h3><table class="table table-bordered '
             'table-striped"><thead><tr><th scope="col">Үе шат</th><th scope="col">Хийх ажил</th><th '
             'scope="col">Хариуцагч</th></tr></thead><tbody><tr><td>Богино · 0–30 хоног</td><td>Мэдэгдэх '
             'суваг, эрх хаах журам, зөрчлийн мөрийн загварыг батлуулах.</td><td>CISO, Сургалтын '
             'алба</td></tr><tr><td>Дунд · 31–90 хоног</td><td>MFA, хугацаатай эрх, лог хадгалалт болон '
             'мэдээлэл задрах үед авах арга хэмжээг шалгах.</td><td>CIO, SOC шинжээч</td></tr><tr><td>Урт · '
             '91–180 хоног</td><td>Тусдаа байршлын нөөцөөс сэргээж, аудит ба удирдлагын дүн шинжилгээ '
             'хийх.</td><td>CIO, дотоод аудитор, Ректор</td></tr></tbody></table><p>People: сургалт, '
             'хариуцагч. Process: мэдэгдэл, эрхийн хяналт. Technology: MFA, аудит лог, нөөц '
             'сэргээлт.</p><h3>Нийцлийн зөрүү ба нотолгоо</h3><p><strong>Хамрах ангилал:</strong> Семинарт '
             'КАБТХ 17.3-ын хувилбараар жишээлэв. Байгууллагын бодит эрх зүйн ангилал, мэдээлэх суваг, '
             'хадгалалтын хамрах хүрээг тусад нь тогтооно.</p><p><strong>Хараахан баталгаажаагүй:</strong> '
             'Бүх хамрагдах системийн логийн хадгалалт, хэрэгжүүлэх MFA, гаднах байршлаас нөөц сэргээх, '
             'албан мэдэгдэл хүлээн авсны нотолгоо. Бодлогын зорилт RTO ≤ 4 цаг, RPO ≤ 24 цаг; локал сэргээх '
             'туршилт нь гаднах сэргээлтийн баталгаа биш.</p><p><strong>Нотолгоог хаах шалгуур:</strong> '
             'Тусгаарласан дасгалын дугаар, авсан арга хэмжээний цаг, хариуцагч, аудит лог, мэдэгдлийн '
             'бүртгэл, сэргээлтийн туршилтын тайланг хадгалж, дотоод аудитор тулгана.</p><p>Хугацааг '
             'төлөвлөгөө батлагдсан өдрөөс тооцно. Дүнгийн файл задарсан нөхцөл нь сургалтын жишээ бөгөөд '
             'бодит зөрчил гарсан гэж бүртгээгүй.</p>',
  'controls': ['5.1', '5.2', '5.3', '5.24', '5.26', '5.28', '5.31', '5.34', '8.13', '8.15'],
  'policy_type': 'plan'}]

assert env.cr.dbname in {"orgil_isms", "orgil_isms_stage"}
assert type(ISMS_SEMINAR_APPLY) is bool
ciso = env["res.users"].search([("login", "=", "dorjsembe"), ("active", "=", True)])
assert ciso and ciso.has_group("university_isms.group_isms_manager")
Policy = env["isms.policy"].with_user(ciso)
parent_codes = ["POL-01", "POL-02", "POL-03", "POL-04"]
parents = Policy.search([("code", "in", parent_codes)])
assert len(parents) == len(parent_codes)
before = {p.code: (p.state, p.version, p.content, p.approval_date) for p in parents}
assert all(data[0] == "approved" for data in before.values())
for row in RECORDS:
    row = dict(row)
    controls = row.pop("controls")
    found = env["isms.control"].search([("code", "in", controls)])
    if set(found.mapped("code")) != set(controls):
        raise UserError("Missing mapped Annex A controls.")
    refs = '<p>Холбогдох Odoo бодлого: ' + " · ".join(
        f'<a href="/odoo/action-university_isms.action_isms_policy/{parent.id}">{parent.code}</a>'
        for parent in parents
    ) + ".</p>"
    row.update(content=refs+row["content"], owner_id=ciso.id, version="1.0",
               control_ids=[Command.set(found.ids)])
    annex = Policy.search([("code", "=", row["code"])])
    if annex and annex.state not in ("draft", "review"):
        raise UserError("Refusing to overwrite a formally approved annex.")
    if annex:
        row.pop("code")
        annex.write(row)
    else:
        annex = Policy.create(row)
    assert annex.state in ("draft", "review")
    clean = str(annex.content)
    assert "<table" in clean and "POL-01</a>" in clean
    assert clean.count("<table") == 3
    assert len(annex.control_ids) == len(controls)
    print(annex.code, annex.id, annex.state, len(annex.control_ids), clean.count("<table"))
assert {p.code: (p.state, p.version, p.content, p.approval_date) for p in parents} == before
if ISMS_SEMINAR_APPLY:
    env.cr.commit()
    print("COMMITTED; original policy versions and approvals preserved")
else:
    env.cr.rollback()
    print("DRY RUN; rolled back")
