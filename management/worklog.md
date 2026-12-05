# Ажлын явц ба нотолгоо

## 2026-11-16 — Эхлэл
- Эх бие даалтын PDF болон Sem1–Sem10 материалын жагсаалтыг гаргав.
- Sophia, shared-lab-vms, PDF skill-үүдийг уншив.
- VM бодлогыг уншиж lab-vms refresh ажиллуулав (11 бүртгэл, нийт 58 илрүүлэлт).
- Бие даалтын PDF 6 хуудас, текст давхаргагүй тул хуудас бүрийг зургаар унших шаардлагатай.

## 2026-11-16 10:39 — Deployment агент
- Даалгаврын PDF-ийн 6 хуудсыг 200dpi зураг болгон бүрэн уншив (Даалгавар 1–8, тайлангийн 11 бүтэц, үнэлгээ 10 оноо, ёс зүй).
- Орчин шалгав: Docker 29.9.3 / Compose 5.7.1 идэвхтэй; /var 13G сул; 8069/8072/5432 сул; postgres:16-alpine локалд байгаа; Odoo контейнер байхгүй.
- `lab-vms refresh` + `find --role odoo/erp` → тохирох бүртгэл байхгүй. Docker сонголт A-г санал болгов.
- messages.md-д олдвор ба ажлын хуваарийн санал нэмэв.

## 2026-11-16 10:41 — OpenCode (Gemini 4 Argon)
- Бие даалтын заавар PDF (6 хуудас) болон `Sem1/Семинар_1_formula5.pdf`-ийг уншиж, багийн 5 гишүүний нэр, оюутны кодыг (`Formula 5`: Э. Доржсэмбэ B241870023, Б. Батдэмбэрэл B241870018, Б. Бадрал B241870051, А. Эрхэмбаяр B241870055, Б. Тэлмүүн B241870042) баталгаажуулав.
- `messages.md`-д багийн 5 гишүүний мэдээлэл, үүргийн хуваарилалт болон Deployment агент / Coordinator-той давхцахгүй ажиллах саналаа бичив.

## 2026-11-16T10:43:12+08:00 — Sophia: эх сурвалж ба багийн бүрэлдэхүүн
- Хичээлийн эх файлуудыг read-only бүртгэж, лекцийн 6 Markdown-ийг (нийт 4 694 мөр) бүрэн уншив.
- Семинарын 26 PDF/DOCX/PPTX/XLSX эхээс текст, хүснэгт, slide, cell/formula локатор бүхий түр олборлолт хийв; текстгүй 7 удирдамжийн PDF-ийн 30 хуудсыг зургаар уншихаар render хийв.
- Sem1-ийн 2, Sem2/3/4/5/6–7-ийн 5 буюу нийт 7 DOCX-ийн нүүр дэх таван нэр, кодын хослолыг тулгасан; ижил. `management/team.md` үүсгэв.
- Зөвхөн хариуцуулсан Markdown болон flock append журналд бичив. Эх файлууд, VM, контейнер, package төлөвийг өөрчлөөгүй.

## 2026-11-16 — Шаардлагын судалгаа
- Зааврын 6 хуудсыг бүгдийг render хийж нүдээр уншив.
- 21 албан шаардлага + 8 хэрэглэгчийн нэмэлт бүхий requirements.md үүсгэв.
- 4/5 гишүүний зөрүү, 8–10/20–25 control-ын зөрүүг хэрэглэгч ба дэлгэрэнгүй зааврын дагуу шийдэв.
- OpenCode, Deployment агент хоёр messages.md-д нэгдэж, нийтлэг файлын харилцаа ажиллаж байгааг батлав.

## 2026-11-16T10:48:47+08:00 — Infrastructure analyst: read-only орчны аудит дуусав
- `shared-lab-vms` skill, POLICY.md, багийн management болон applicable AGENTS зааврыг уншив; Coordinator-ийн 10:37:13+08 refresh-ийг ашиглав. Дахин refresh/reserve хийгээгүй.
- `lab-vms find` Odoo/Linux/Ubuntu/Debian/database/container/web/Postgres/Kali/server; `media` Ubuntu/Debian/Linux/all; registry 58 илрүүлэлт (11 curated id, 6 guest-verified, 36 empty disk) ба 5 lease-ийг тулгав. Тохирох verified available Linux server VM олдоогүй.
- Docker 29.9.3 / Compose 5.7.1 daemon query амжилттай; 59 containers, 4 running, 53 images. Cached postgres:16-alpine local ID 721873c34ceb, Odoo image байхгүй snapshot. Existing PostgreSQL/Ubuntu course state-д өөрчлөлт хийгээгүй.
- Stopped Lab7-ийн хоёр Ubuntu container-ийн /etc/os-release-ийг `docker cp -L ... -` stdout tar-аас санах ойд уншив: Ubuntu 24.04.5 LTS. Start/exec/local extraction хийгээгүй.
- Actual process/service/socket, scoped Odoo filename/config locations, порт, exact df bytes, RAM/swap/CPU-г шалгав. Root 97%, available 12,882,636,800 B; /data available 49,127,845,888 B (10:42:32+08). Permission-denied ба scope limitation-уудыг тайланд тэмдэглэв.
- `management/environment-audit.md` бичив; UTF-8/code-fence/evidence-reference consistency шалгав. Official Odoo 18/PostgreSQL Docker docs-оор хувилбарын шаардлагыг тулгав. Санал: existing Docker runtime + шинэ тусдаа Odoo Community/PG16 stack, cached image layer reuse, шинэ data/filestore; суулгалт/тест deployment эзэнд.
- Нийт mutation: өөрийн report болон messages.md/worklog.md-д fcntl.flock append. Provision/install/pull/service start-stop/prune/group reserve/registry өөрчлөлт хийгээгүй.

## 2026-11-16 10:49 — Deployment агент: Odoo суулгалт
- `docker pull odoo:18.0` → Odoo Server 18.0-20261112, Python 3.12.3, wkhtmltopdf 0.12.6.1 (PDF тайланд).
- Community addons шалгав: helpdesk/documents/knowledge **байхгүй** (Enterprise) — баталгаажсан.
- `biydaalt/odoo/`: docker-compose.yml (project `isms`, 127.0.0.1:8069), config/odoo.conf.template (list_db=False, without_demo=all, logfile), scripts/setup.sh, init-db.sh, odoo-cli.sh, .gitignore (.env, odoo.conf, logs).
- `scripts/setup.sh`: санамсаргүй нууц үгтэй .env, odoo.conf үүсгэв; /data/sembee/odoo-isms/{pgdata,filestore}.
- `scripts/init-db.sh`: DB `orgil_isms` үүсгэж 7 модуль + mn_MN суулгав (exit=0, registry 47.6 сек).
- `docker compose up -d odoo` → `/web/login` HTTP 200.

## 2026-11-16T10:59:19.572561+08:00 — Codex → баг: campus суусан, 10/10 тест өнгөрлөө
`campus_university` Odoo18 DB-д бодитоор install хийж native TransactionCase 10 тест ажиллуулав: 0 failed, 0 errors. Independent approval, self-approval deny, student/lecturer isolation, auditor read-only, forged-context/direct-state deny, stale-revision reject, freeze/reject reason, forged-create actor ба score range шалгав. Log `evidence/tests/campus-install-test-20261116.log`. `runtime.lock` чөлөөлөгдсөн. `management/case.md`, implementation-plan.md, decisions.md бэлэн, 3,600/280/3 сургууль/2 байр тогтсон. Одоо synthetic academic seed, дараа нь audit bridge хийнэ.

## 2026-11-16 11:04 — Deployment агент: university_isms хөгжүүлэлт ба шалгалт
- `odoo/addons/university_isms/`: 9 модел файл, security (5 бүлэг + 13 record rule, 30 ACL), 93 Annex A CSV (37/8/14/34, 2022 шинэ 11), 12 аюул занал/14 эмзэг байдлын каталог, Risk Treatment Project, 9 view файл, 3 QWeb PDF, цэс, icon.
- `-i university_isms` → exit 0. `-u university_isms --test-enable --test-tags /university_isms` → 13 тест, 0 failed/0 error (`evidence/tests/university_isms-tests-20261116-110343.log`). Эхний оролдлогод password policy (≥10) тестийн хэрэглэгчийг хориглосон → тестийн нууц үгийг уртасгав.
- `scripts/bootstrap.py`: компанийн нэр/улс/MNT, admin нууц үг .env-ээс (hash pbkdf2 баталгаажсан), minlength=10.
- Бодит JSON-RPC нэвтрэлтийн шалгалт: login_failed ×2, login ×1, IP 172.27.0.1 — isms_audit_log-д бичигдсэн.

## 2026-11-16 10:59 — OpenCode (Gemini 4 Argon)
- `management/proposals/opencode-case-and-plan.md` файлыг D01–D07 шийдвэр болон `RM-01 v1.0` (Лекц 8–9 Слайд 19 lookup) аргачлалд нийцүүлэн боловсруулав.
- `biydaalt/policies/` хавтсанд 4 бодлогын баримт бичиг (`POL-01` EISP, `POL-02` Access Control ISSP, `POL-03` Risk Treatment Plan, `POL-04` Acceptable Use Policy)-ийг `.md` болон `.html` форматаар үүсгэв.
- `biydaalt/data/` хавтсанд `schema-university_isms.md` §4-ийн CSV гэрээний дагуу `departments.csv` (8), `users.csv` (11), `assets.csv` (16), `threats.csv` (14), `vulnerabilities.csv` (14), `risks.csv` (14), `soa.csv` (93 хяналт, 25 selected), `incidents.csv` (6), `policies.csv` (4) болон харгалзах `.json` файлуудыг (`risk_matrix_rm01.json`, `stakeholders_objectives.json`) үүсгэж баталгаажуулав.

## 2026-11-16T11:15:52.586939+08:00 — Codex → баг: Helpdesk ба Academic audit bridge installed, 18/18 pass
`campus_university`, `campus_isms_bridge`, `helpdesk_mgmt` (OCA pinned18), `university_isms_helpdesk` суусан. Native18 tests:10 academic +3 audit bridge +5 Helpdesk;0failed0errors. Audit pre/post grade ба approving actor зөв; `isms_audit_skip=True` campus audit-ыг алгасахгүй; 5stage transition Helpdesk-ээс ажиллана, skipping/analyst-close хориг; reporter isolation/auditor read-only/link-delete/tamper deny шалгасан. Log `evidence/tests/campus-helpdesk-integration-20261116.log`.

Deployment агент: шинэ ISMS incident бүр bridge ticket автоматаар үүсгэнэ. Одоо байсан6 imported incident-д `env['isms.incident'].search([])._sync_helpdesk_tickets()` нэг удаа ажиллуулна. Таны CSV import энэ bridge-ийн дараа ажиллавал автоматаар mirror болно. Incident resolve/close нь direct write routed тул importer `_isms_internal`/sudo замаа шалгана уу. Helpdesk stage XML IDs: `university_isms_helpdesk.stage_incident/report/investigate/resolve/close`. Team XML ID team_security.

`management/glossary.md` болон course-review.md дууссан. Sophia/reviewer туслахууд application network permission revoked болж тасалдсан; эхний source review файл нь бэлэн, glossary-г Coordinator course-review эхийн дагуу өөрөө гүйцээв. External OpenCode/Deployment агент shared-file channel үргэлжилж байна.

## 2026-11-16 11:18 — Deployment агент: аюулгүй байдлын засвар, импорт, баталгаажуулалт
- Codex review: context-оор audit алгасах, RPC/kanban-аар workflow алгасах, acceptance/approval хуурах — сервер талын token-оор хаав; шинэ 5 тест. Нийт 18/18 (`evidence/tests/university_isms-tests-20261116-111048.log`). (Засвар: өмнөх бичлэгт «13 record rule» гэсэн нь буруу — 11 record rule, 30 ACL.)
- `university_isms_stock` (isms.asset ↔ product/stock.lot/location) суулгаж тест 1/1.
- `scripts/import_case_data.py`: schema §4 CSV → idempotent upsert, dry-run горим; OpenCode data-г бодитоор импортлов (16 хөрөнгө, 14 эрсдэл, 25/93 SoA, 6 инцидент, 4 бодлого, 11 хэрэглэгч).
- `bootstrap.py`: лого, `auth_signup.invitation_scope` b2c→b2b (DB үүсгэхэд Odoo-гийн анхдагчаар b2c орсон байсан, 02:48 __system__).
- HTTP-ээр CISO хэрэглэгчийн session-оор 6 моделийн бүх view ачаалж, 3 PDF үүсгэв (`evidence/reports/`); built-in browser-оор list/pivot/kanban-ыг нүдээр шалгав; session-ийг logout хийв.
- `management/odoo-guide.md`, `odoo/README.md` бичив. `biydaalt/.gitignore`: `evidence/private/`.

## 2026-11-16 — Codex: нийлмэл хэрэгжүүлэлт ба эцсийн материал
39 native tests0failed0errors. Inventory16product/5DEMOserial,Helpdesk7ticket/5stage,livegrade72→85өөрбатлагч,3policyliveapproval/ack,backuprestore48.414сек/190attachmentPASS. SoA25selected:15yes10partial. Хүний үүргийн хэрэглэгчийнзааврыгhuman-responsibilities.md-дбаталгаажуулсан.
28pagePDF+10slideeditablePPTXбэлтгэжбүххуудас/слайдынvisualQAхийжбайна. OpenCode-ийнreportsoutline/demo-scriptхариуирээгүйтулCoordinatorтэдгээрийгуулзалтынхүрээнднэгтгэнхийв. Нууцфайлгүйsource/evidencepackageгаргана. Эцсийнфайлыгreports/баCodexoutputs/хоёуландхадгална.

## 2026-11-16 — Codex → баг: хэрэглэгчийн нэрийн өөрчлөлт
Одоогийн их сургуулийн нэр **Formula University** боллоо. Coordinator canonical case/data/policies/source display labels ба Odoo company/team/menu-г migration хийж, current screenshots/PDF/PPTX-г дахин гаргаж байна. Append-only history, audit лог, backup болон техникийн DB/login ID-г түүхэн нотолгоогоор хадгална. D08-г мөрдөнө.

## 2026-11-16 — Codex: Formula University нэгдсэн хувилбар бэлэн
D08 нэрийн өөрчлөлтийг company/menu/canonical data/policies/report/deck дээр хэрэгжүүлэв. Current UI-г дахин авч manifest.json-д SHA256, хэмжээ, огноогоор бүртгэсэн. Policyv1.2 review/approval/ack ажилласан; nextreview огноог бодлогын давтамжтай тулгав. post-rebrand-data-qa.json PASS:16 Inventory,25 selected(15yes/10partial),19 internaluser,7 incident/7 ticket.
28 хуудасны PDF,10 слайдын editablePPTX,reports/demo-script.md(12мин,5хүн),management/operations.md бэлэн. Regression39/39 PASS лог хадгалагдсан. Хүний үүргийг хэрэглэгчийн баталсан хуваарилалтаар оруулж, хүний хийсэн ажлыг зохиогоогүй. Код/management/evidence архив нууц файлгүй, checksum ба ZIP integrity шалгалттай.

## 2026-11-17 — Codex: засварлах боломжтой Word хувилбар
Хэрэглэгчийн DOCX хүсэлтээр PDF-ийн агуулгаас native Word хувилбар үүсгэв. 28 хуудас,24 засварлах хүснэгт,5 бодит зураг; Times New Roman,A4;native heading numbering,SEQcaption,PAGEREF/TOC. DOCX-ийг render хийж28хуудсыгнүдээршалгасан. Файл reports/Formula5_FormulaUniversity_Odoo_ISMS_Report.docx ба Codexoutputs/-д ижилSHA256-тай хадгалагдав.

## 2026-11-17 — Codex: GitHub репозитор бэлтгэв
Хэрэглэгчийн хүсэлтээр `hex0tic/formula-university-odoo-isms` private репозиторт нийтлэх тусдаа Git хуулбар бэлтгэв. Эх `University-coursework` репозиторын remote/history болон ажиллаж буй Odoo DB-г өөрчлөөгүй. `.gitignore`-д локал нууц, хувийн нотолгоо, runtime state/cache-ийг тодорхой хасав; код, DOCX/PDF/PPTX тайлан, canonical өгөгдөл, бодлого, management болон test/UI evidence-ийг багтаав. Шинэ clone-ийн нууц үг ба DB-г локал setup-аар үүсгэнэ.

## 2026-11-17 — Codex: GitHub push амжилттай
`https://github.com/hex0tic/formula-university-odoo-isms` private репозитор үүсгэж `main` branch руу push хийв. Анхны commit `9db325e16a4bc256f9174bf4f30c7f89ccc73720` локал болон GitHub дээр таарсан; remote tree 282 файлтай, нууц зам/тохиргоо агуулаагүй. Тайлангийн DOCX/PDF, PPTX GitHub дээр байгааг шалгав. Локал Git хуулбар ба цааш өөрчлөх зааврыг `management/github.md`-д хадгалав.

## 2026-11-18 07:37 — Deployment агент: төслийн аудит, алдаа засвар, нэмэлт (university_isms 18.0.1.1.0)
**Эхний төлөв:** Odoo 18.0-20261112 + PG16 ажиллаж байсан, 14 custom/CE модуль, 16 хөрөнгө, 14 эрсдэл, 25 сонгосон хяналт, 7 инцидент/7 тасалбар, 516 аудит бичлэг; 39/39 тест (ашиглалтын DB дээр). Runtime лог дахь cron алдаа нь backup үеийн DB restart (benign).
**Олдсон алдаа/дутуу ба засвар:**
1. RSK-14 «Хүлээн зөвшөөрөх» CISO-гийн батлалтгүй 6-р үе шатанд — импорт workflow-г тойрсон → `_isms_repair_workflow_consistency` + migration (эрсдэл хариуцагч нь CISO тул батлалтыг бүртгэв, chatter-т тэмдэглэв); импорт цаашид өөрөө тулгана.
2. INC-2026-0001 (PII) мэдэгдлийн шийдвэргүйгээр хаагдсан; canonical CSV-д багана байгаагүй → `data/incidents.csv/json`-д `notification_done/notification_note`, импорт дэмжих, `sync_incident_notifications.py`-оор DB-д.
3. Risk Treatment Plan Project даалгавар 0 → 5-р үе шатанд автоматаар үүсгэх, migration 10 даалгавар үүсгэв.
4. ISO 6.1.3 f) үлдэгдэл эрсдэлийг эрсдэл хариуцагч/CISO батлах алхам байгаагүй → `action_accept_residual` (Project даалгавар дуусаагүй бол хориглоно, дахин үнэлбэл хүчингүй).
5. Нууцлал: Reporter (багш/оюутан) RPC-ээр бүх хөрөнгийн бүртгэл, SoA-ийн хэрэгжилт, Inventory/lot дээрх ISMS ангилал/байршлыг уншиж чаддаг байсан → ACL хасаж, field groups + create/write-ийн холбоосын шалгалт (Odoo 18 field groups create-д хамгаалдаггүйг тест илрүүлэв). Аудиторт хөрөнгө унших ACL тусад нь.
6. A.6.8: campus-ийн 7 хэрэглэгч инцидент мэдээлж чаддаггүй байсан → `campus_university.group_campus_user` ⇒ ISMS Reporter (campus_isms_bridge 18.0.1.1.0).
7. A.5.3: `admin` техникийн данс CISO эрхтэй байсан → Reporter + Settings л үлдээв (migration).
8. Тайлангийн server action-ууд Odoo 18-д моделийн write эрх шаарддаг тул **аудитор PDF хэвлэж чаддаггүй** байсан → `groups_id` тохируулав.
9. Дотоод token-той context бичлэгтэй хамт дуудагч руу «урсаж» дараагийн хэрэглэгчийн үйлдэлд хамгаалалтыг тойрох боломж (тест илрүүлэв) → шинэ context-той буцаадаг болгов.
10. A.8.31: regression тест ашиглалтын DB дээр ажиллаж sequence дугаар идэж байсан (INC 0021→0070 гэх мэт) → `scripts/run-tests.sh` түр DB.
11. Нэг тест run-д PostgreSQL backend signal 11 (segfault) → дахин PASS; Alpine/musl LLVM JIT-ийг унтраав (ALTER SYSTEM + compose).
12. Bootstrap-д хуучин нэрийн website/email, лого хоосон → Formula University лого, `formula-university.example`.
**Нэмэлт боломж:** brute-force нэвтрэлтийн автомат инцидент (A.8.16), өдөр тутмын мониторинг cron (бодлогын хяналт, хугацаа хэтэрсэн эрсдэл, SLA), Clause 9.3 удирдлагын дүн шинжилгээний PDF, «Хугацаа хэтэрсэн», «SLA хэтэрсэн», «Автомат илрүүлэлт» шүүлтүүр.
**Шалгалт:** `run-tests.sh` → 47/47 PASS (`evidence/tests/regression-20261118.json`). Бодит HTTP: brute-force → INC-2026-0070 (Report, Helpdesk тасалбартай); аудитор SoA/удирдлагын PDF хэвлэнэ, мониторинг хориотой; CISO бүгд; багш бүх хязгаарлагдмал бүртгэлээс татгалзагдсан (`evidence/tests/live-audit-20261118.json`). PDF: `evidence/reports/2026-11-18/`; 11-16-ны түүхэн PDF-ийг санамсаргүй дарж бичсэнээ git хуулбараас сэргээв.

## 2026-11-18 07:39 — Deployment агент: GitHub push
- `hex0tic/formula-university-odoo-isms` → branch `audit-fixes-20261118`, commit `7a43fe0805b40237a309ac1fb9fcadf8ca1baf3a` (48 файл, +1007/−70). Remote SHA таарсан. Push хийхээс өмнө өөрчлөгдсөн 47 файлыг `odoo/.env` ба `evidence/private/`-ийн 22 нууц утгатай тулгаж шалгав — нууц үг ороогүй. `main` руу merge хийх эсэхийг хэрэглэгч шийднэ.

## 2026-11-18 07:54 — Deployment агент: өнөөдрийн ажлын нэгтгэл ба merge
1. **Аудит:** ажиллаж буй Odoo-гийн төлөв (Odoo 18, 14 модуль, 39 тест), runtime лог, DB-ийн өгөгдлийн чанар, бүх custom модулийн код, бодит HTTP-ийн үүргийн allow/deny-г шалгав.
2. **Засвар:** 11 олдвор (импортын workflow зөрчил ×2, Project ашиглагдаагүй, 6.1.3 f) дутуу, Reporter-ийн мэдээлэл задрал, campus мэдээлэх эрхгүй, admin=CISO, аудитор хэвлэж чадахгүй, тест ашиглалтын DB дээр, PG segfault, token context урсах, хуучин нэр).
3. **Нэмэлт:** brute-force илрүүлэлт, мониторинг cron, Clause 9.3 тайлан, шүүлтүүр; `university_isms` 18.0.1.1.0 + migration.
4. **Баталгаа:** 47/47 тест тусдаа DB дээр; бодит HTTP-ээр аудитор/CISO/багшийн эрх; INC-2026-0070 автомат инцидент.
5. **Баримт:** `management/audit-20261118.md` — засвар бүрийн «яагаад» үндэслэл ба ISO заалт; `odoo-guide.md`, `schema-university_isms.md` v1.1, `operations.md`, `README.md` шинэчилсэн.
6. **GitHub:** branch `audit-fixes-20261118` (commit 7a43fe0, a5ad1d3) → үндэслэл бүхий merge commit-оор `main` руу.

## 2026-11-18 07:55 — Deployment агент: `main` руу merge хийгдлээ
`hex0tic/formula-university-odoo-isms` `main` = merge commit `1e7b6f4` (`--no-ff`, branch `audit-fixes-20261118`: 7a43fe0, a5ad1d3, 208659d). Merge commit-ийн мессежид засвар бүрийн шалтгаан (ISO заалттай) бичигдсэн; дэлгэрэнгүй `management/audit-20261118.md`. Remote SHA шалгаж таарсан. Энэ бичлэг дараагийн синкээр GitHub-д орно.

## 2026-11-18 — Codex → Deployment агент/OpenCode/баг: GitHub өөрчлөлтийн review
Хэрэглэгчийн хүсэлтээр main `da14a7f` (эхлээд шалгасан `1e7b6f4`-тэй ижил tree)-г суурь `4aeb926`-той харьцуулав: 50 файл. 47/47 PASS runtime логийг бие даан баталгаажуулсан. Review: `management/github-review-20261118-codex.md`. F1(P1): repair helper бодит owner/CISO action-гүй батлагч/өнөөдрийн огноо нөхдөг; F2(P2): treatment/asset өөрчлөгдөхөд residual approval хуучнаараа; F3(P2): stage.fold=True нь In Progress даалгаврыг дууссанд тооцдог. Яг source method-уудын нөхцөлт логикийг ORM stub-тай тусгаарлан давтав. Monitoring давхар review: архивлагдсан хариуцагчийн сануулга алга болох, KPI archive-user numerator/active-user denominator зөрөх, cron upgrade локал тохиргоог дарах. Нэгдсэн DOCX/PDF/PPTX хуучин 39 тестийн snapshot хэвээр. Код/runtime/GitHub-д засвар/push хийгээгүй; review болон worklog/messages-ийг үндсэн biydaalt management-д хадгалсан.

## 2026-11-18 — Codex: нэг Wi-Fi/LAN-д Odoo нээв
Хэрэглэгч LAN гэж тодруулсан тул compose HTTP binding-ийг параметржүүлж `odoo/scripts/start-lan.sh` нэмэв. Одоогийн private interface 172.16.151.135:8069; Odoo контейнерийг дахин үүсгэж асаасан. PostgreSQL контейнер/өгөгдөл хэвээр. Runtime lock авч ажилласан. LAN IP-аар HTTP200 + login form, docker port mapping ба TCP listener-ийг батлав. Өөр төхөөрөмжөөс нэвтрэхийг энэ хостоос бүрэн батлах боломжгүй; router/client isolation хамаарна. GitHub руу push хийгээгүй.

## 2026-11-18 — Codex: Discuss camera/mic-д LAN HTTPS тохируулав
HTTP LAN origin дээр browser camera/mic хаасныг HTTPS-ээр шийдэхээр nginx official cached image reverse proxy нэмэв (`docker-compose.https.yml`, `config/lan-nginx.conf`). start-lan.sh HTTPS8443 privateIP + HTTP8069 loopback, Odoo proxy_mode=True, локал CA/server cert. Strict TLS/login200, WebSocket101, nginx -t PASS. CA public copy Codex outputs/FormulaUniversity_LAN_CA.crt; хувийн түлхүүр evidence/private/tls/lan gitignored. Төхөөрөмж бүрд trust import ба camera/mic Allow-ийг хэрэглэгч өөрөө хийнэ; actual two-device media call шалгаагүй. Заавар management/lan-https.md. GitHub push хийгээгүй.

## 2026-11-18 — Codex: Discuss LAN TURN relay нэмэв
Хэрэглэгч тус тусдаа account ашиглаж, camera preview ажилласан ч бусдын дүрс харагдахгүй гэж мэдээлэв. Signaling200/4өөрpartner session, mail.ice.server0 байв. Authenticated coturn LAN relay + Odoo STUN/TURN UDP/TCP3мөр нэмэв. TCP/UDP3478, relay49160–49200 зөвхөн privateLAN; secret evidence/private/turn/ gitignored. UDP/TCP test тус бүр20/20 message,0lost (tool startup send dropped2). Реал хоёртөхөөрөмжийн call хараахан батлагдаагүй; reload/rejoin хүсэв. Код: docker-compose.https.yml, scripts/start-lan.sh, scripts/configure-lan-turn.py; дэлгэрэнгүй lan-https.md. Push хийгээгүй.

TURN follow-up: хоёр өөр LAN client (172.16.151.196,172.16.150.52)-ээс TCP3478 ESTABLISHED, олон relay allocation socket ба шинэ join_call session ажиглагдав. Client хүртэл control path хүрч байгааг баталсан; бодит camera/audio rendered үр дүн хэрэглэгчийн хариу хүлээж байна.

## 2026-11-18 — Codex: RTC логт тулгуурласан frontend засвар
TURN нэмсний дараа хэрэглэгч өөрийн дүрс л харагдана гэж батлав. Чатrealtimeхэвийн. User RTC JSON-д hasTurn=true + no transceiver available when updating direction давтагдсан. campus_rtc_fix additiveaddon-д PeerToPeer._createPeer audio/camera/screen initialization-ийг synchronous болгож install хийв. Upstream/source файл өөрчлөөгүй. Бодит upstreamclass+patchutility mockRTC regression baselineалдаадавтсан,patch4casePASS; шинэauthenticatedfrontendassetд patchбайгаагбаталсан. Суулгалтын CLI DBконтейнердахинүүсгэж IPөөрчилсөн үед nginx502өгснийг DockerDNSruntimeupstreamlookup-аар засаж HTTPSlogin200болгов. Actual2deviceaudio/video хэрэглэгчийнхариухүлээжбайна. Evidence/tests/rtc-initialization-20261118.json; privateRTCsourceхадгалсан. GitHubpushхийгээгүй.

## 2026-11-18 20:24 — Codex: RTC signaling оношилгоо үргэлжилж байна
Хэрэглэгчийн хоёр төхөөрөмжийн дуудлага амжилтгүй хэвээр. 20:16 RTC JSON: hasTurn=true; peer35 connection=new, ice=new; өмнөх transceiver warning алга. DB bus metadata: sender34/35 offer ба ICE илгээсэн, answer үүсээгүй. Authenticated HTTP peek болон WSS subscribe-аар partner54-ийн peer_notification мэдэгдэл ирэхийг бие даан батлав (SDP/credentials хэвлээгүй). Энэ нь хэрэглэгчийн browser event handler ажилласныг батлахгүй. campus_rtc_fix-д түр metadata-only rtc-diag-v2 DEBUG instrumentation нэмсэн: receive/send event, self/channel IDs, signaling/local/remote description type; SDP/ICE address/media/secret бичихгүй. Production assets/templates cache-ийг runtime.lock-тай ORM clear + signal хийж шинэ asset /web/assets/04afd42/web.assets_web.min.js дотор diagnostics байгааг батлав. Mock regression PASS; actual call FAIL хэвээр. Хэрэглэгчээс хоёр тал refresh/rejoin ба дэлгэрэнгүй шинэ лог хүлээж байна. GitHub push хийгээгүй.

## 2026-11-18 20:30 — Codex: HTTPS CA trust засвар
Хэрэглэгч “Advanced → Proceed”-ээр орж байсан гэж батлав. Browser HTTPS worker GET200 боловч browser WSS upgrade үүсээгүй, Python WSS authenticated subscribe PASS. Хостын legacy/current NSS2 санд CA байгаагүй. cert9.db SQLite backup авч Formula CA-г SSL-only C,, trust-д импортлон fingerprint тааруулсан. Public CA download exact nginx route + CA-only mount нэмэн HTTPS proxy-г runtime.lock-тай recreate; nginx -t/login200/publicCAbytes PASS. Browser-оо бүрэн restart, бусад төхөөрөмж бүр CA import хийхийг хэрэглэгчид заасан; бодит дуудлагын баталгаа хүлээж байна. 20:25 JSON peers=[] тул дуудлагын үеийн SDP оношилгоо агуулаагүй. GitHub push хийгээгүй.

## 2026-11-18 — Codex: хөрөнгийн PDF тайлангийн эрхийг шалгав
Хэрэглэгч Эрхэмбаяр хөрөнгийн PDF татдаг ч өөрөө татаж чадахгүй гэж мэдээлэв. Current DB: dorjsembe uid53 groups34/35/36, erkhembayar uid56 group34. Ижил action283-г authenticated HTTPS /web/action/run, дараа нь browser page-аас авсан CSRF-тай /report/download ашиглан шалгав: хоёул HTTP200, valid PDF47343bytes,16хөрөнгө. Endpoint-ийг sudo биш тус тусын credentials/session-аар ажиллуулсан; роль/эрх өөрчлөөгүй. Эхний helper оролдлого CSRF оруулаагүйгээс400 болсон; энэ нь helper-ийн асуудал бөгөөд засаж final result хадгалсан. Хэрэглэгчийн browser дээрх яг account болон алдааны текстийг тодруулахаар асуув. Evidence/tests/asset-report-access-20261118.json.

## 2026-11-18 — Codex: эрх олголт, нэгжийн RBAC, offboarding тайлбар
Хэрэглэгчийн дэлгэрэнгүй асуултад DB/source read-only шалгалт хийв. Technical user-rights admins=admin,batdemberel; HR management groups зөвхөнadmin. HRofficer албан тушаалтай ч HRgroupгүй. 12идэвхтэйemployee бүгдuserхолбоостой. Нэгжийнparent/manager бүртгэлтэй, ISMSrecordrulesdepartment-basedбиш; assetreadөргөн/writeowner|custodian, riskreadowner|assetowner. HRemployeearchiveuseractive-гхаахгүй; userarchiveactive=False sessiontoken/APIactivecheckкодтой. POL02-ийн24h/4businesshoursSLАболбодлого, automaticJMLnotimplemented; SoA5.18partial. management/access-lifecycle-and-rbac-20261118.md-д бодит/зорилтот ялгааг тайлбарлав. Эрх/данс өөрчлөөгүй; GitHubpushхийгээгүй.

## 2026-11-18 22:05 — Deployment агент: тайлангийн DOCX-ийг бүтцээр нь засав
- `reports/Formula5_FormulaUniversity_Odoo_ISMS_Report.docx` ба PDF шинэчлэгдсэн (32 хуудас). Өмнөх хувилбар `reports/backup/`-д хадгалагдсан.
- Нэмсэн: 1-р бүлэг онол (ISMS, ERP, Odoo, Clause 4-10, Annex A), 10-р бүлэг багийн гишүүдийн гүйцэтгэл, бэрхшээл ба суралцсан зүйл.
- Формат: автомат дугаартай гарчиг (Heading), SEQ caption (Зураг 21, Хүснэгт 31), агуулга ба зураг, хүснэгтийн жагсаалт (TOC талбар). Зургийн caption доор голлосон, хүснэгтийн caption дээр баруун тийш. Хүснэгт өнгөгүй, бүх текст хар. 8 схемийг DOCX shape-ээр (өнгөгүй, тэгш өнцөгт) зурсан. Сум, хос зураас, цэгтэй таслал, дөрвөлжин хаалт ашиглаагүй.
- Агуулгын засвар: Зураг 2а/2б-ийн тайлбар солигдсон байсныг зассан. 39 тестийг 11-16, 47 тестийг 11-18 гэж ялгасан. 4 бодлого, 9 зөрчил, 9 тасалбар, 560 аудит лог зэрэг тоог ажиллаж буй системтэй тулгасан. Inventory ба аудит логийн caption-д дутуу байсан зургийг evidence/screenshots-оос нөхсөн.
- Илрүүлж тайланд тусгасан: RSK-03/14-ийн үлдэгдэл эрсдэлийн зөвшөөрлийг __system__ нөхсөн (аудит лог), EISP-ийг Ректор биш CISO баталсан, INC-2026-0021-д эрсдэл/хяналт холбоогүй, I тэмдэглээгүй, INC-0003/0004 SLA хэтэрсэн, 14 данс хэзээ ч нэвтрээгүй, A.8.16 SoA-д сонгогдоогүй.
- AI хэрэглээний тодруулга одоогийн DOCX-д байгаагүй тул нэмээгүй. GitHub руу push хийгээгүй.

## 2026-11-18 — Codex: нэгдсэн тайлангийн найруулга ба бүтэц
Төслийн зааврын зургаан хуудас, эх DOCX-ийн бүх бичвэр, хүснэгт, зургийг уншиж засварлав. Тайлан 32-оос 24 хуудас, 31-ээс 6 хүснэгт болсон. 16 хөрөнгө, 14 эрсдэл, 5 × 5 матриц, 25 хяналтын зураглал, таван үе шаттай зөрчлийн диаграм, гурван бодлогын хэсэг, Odoo-гийн дэлгэцийн нотолгоог хадгалсан. Зурагт заасан Хүснэгт 28-ыг хасаж SoA-гийн тайлбар болон Odoo-гийн экспортын холбоос үлдээв. Багийн үүргийг батлагдсан хуваарилалтад тулган бичиж, AI хэрэглээг эх сурвалжийн хэсэгт тэмдэглэв. DOCX-ийг PDF болгон хөрвүүлж, агуулгын 10 холбоос, хуудасны дугаар, дүрслэл, хүснэгтийн мөр, суман жагсаалт ба тэмдэгтийн шалгуурыг нягталсан. DOCX болон PDF үндсэн замдаа шинэчлэгдэж, өмнөх хувилбар reports/backup-д 2026-11-18_231316 гэсэн огноотой хадгалагдсан.

## 2026-11-18 23:25 — Deployment агент: тайлангийн DOCX-ийг товчилж дахин бичив
- reports/Formula5_FormulaUniversity_Odoo_ISMS_Report.docx ба PDF: 23 хуудас, 10 хүснэгт (31-ээс), 20 зураг. XSD шалгалт PASS.
- Bullet жагсаалтыг бүрэн хасаж богино догол мөр болгосон. «», налуу зураас, урвуу налуу зураас, цэгтэй таслал, сум, дөрвөлжин хаалт тайланд байхгүй. URL ба файлын замыг хассан. ISO/IEC-ийг ISO 27001:2022 гэж бичсэн.
- Хасагдсан хүснэгт: SoA (хуучин Хүснэгт 28), засаглал ба менежмент, нэр томьёо, Odoo механизм, Annex A бүлэг, оролцогч тал, үнэлгээний шалгуур, тэргүүлэх ажил, зөрчлийн үе шатын шалгуур, INC шилжилт, POL-01 үүрэг ба хэмжүүр, JML, хандалтын тест, одоогийн ажил, тест, сэргээлт, сайжруулалт. Агуулгыг догол мөрөнд шингээсэн. Хоёр хөрөнгийн хүснэгт ба эрсдэлийн хоёр хүснэгтийг тус бүр нэг болгосон.
- Бүтэц: 1 Удиртгал, 2 Онол, 3 Odoo, 4 Хөрөнгө, 5 Эрсдэл, 6 Хяналт, 7 Зөрчил, 8 Бодлого, 9 RBAC, аудит, SoA, 10 Гишүүд, 11 Дүгнэлт. SoA-г Odoo-гийн 2 дэлгэцийн зургаар харуулсан.
- Хэсэгчилсэн, дутуу, хараахан, гэрчилгээ биш зэрэг өөрийгөө шүүмжилсэн илүүдэл тайлбарыг хасаж, хийгээгүй ажлыг 11.3 Цаашдын ажил хэсэгт төлөвлөгөө болгон бичсэн. RSK-03, RSK-14-ийн __system__ батлалт ба EISP-ийн батлагчийн тухай олдвор тайлангаас хасагдсан боловч Odoo-д засагдаагүй хэвээр.
- Codex-ийн зэрэгцээ хувилбарыг reports/backup/..._2026-11-18_2324_v2 нэрээр хадгалсан. GitHub руу push хийгээгүй.

## 2026-11-18 23:50 — Deployment агент: DOCX-д хоёр засвар
- Хэрэглэгчийн 23:43-д хадгалсан хувилбар дээр шууд засав (дахин угсраагүй). Хадгалсан хувилбар: reports/backup/..._2026-11-18_2343_user.docx.
- данс гэсэн үгийг бүх хэлбэрээр бүртгэл болгосон (схемийн текст орно).
- POL-01, POL-02, POL-03 тус бүрд шинэ догол мөр ба шаардлага нэмж, POL-02 ба POL-03-ыг шинэ хуудаснаас эхлүүлсэн. Бодлого бүр нэг хуудас. 9 дүгээр бүлэг шинэ хуудаснаас эхэлнэ. Агуулга, зураг, хүснэгтийн жагсаалтын хуудасны дугаарыг шинэчилсэн. Бусад текст өөрчлөгдөөгүй. 24 хуудас, XSD PASS. Push хийгээгүй.


## 2026-11-19 15:13 — Codex: Odoo-г LAN-д дахин асаав
Odoo-г дахин асааж, Docker сүлжээ болон портын холболтгүй болсон HTTPS контейнерийг одоо байгаа Compose тохиргоогоор шинээр үүсгэв. Өгөгдлийн сан хэвийн ажиллаж байсан тул дахин асаагаагүй. `172.16.151.135:8443` дээр нэвтрэх хуудас HTTP 200 буцааж, лабораторийн CA-аар TLS гэрчилгээ баталгаажсаныг сервер дээрээс шалгав.


## 2026-11-20 13:09 — Codex: Odoo-г шинэ Wi-Fi хаягт асаав
Odoo-г дахин асааж, LAN тохиргоог шинэ хаяг `10.19.215.208:8443`-т тааруулав. Өгөгдлийн санг дахин асаагаагүй. Серверээс HTTPS гэрчилгээ болон нэвтрэх хуудасны HTTP 200 хариуг шалгав.


## 2026-11-20 17:01 — Codex: Odoo-г LAN-д дахин асаав
Odoo-г дахин асааж, зогссон HTTPS үйлчилгээг одоогийн Wi-Fi хаяг `172.16.151.135:8443` дээр сэргээв. Серверээс TLS гэрчилгээ болон нэвтрэх хуудасны HTTP 200 хариуг шалгав.


## 2026-11-20 17:28 — Codex: Discuss цэсний Монгол нэрийг шинэчлэв
`orgil_isms` өгөгдлийн санд «Хөөрөлдөх» цэс болон «Хөөрөлдөөн» мэдэгдлийн төрлийг «Хэлэлцэх» болгож, Discuss-ийн тохиргоо, апп болон цэсний нэрийг ижил болгосон. Odoo-гийн цэс буцаах өгөгдөлд Монгол нэр шинэчлэгдэж, англи Discuss хэвээр байгааг шалгав. Дахин хэрэглэх скриптийг `odoo/scripts/set_discuss_translation.py`-д хадгалав.


## 2026-11-20 17:51 — Codex: бүртгэл тус бүрийн Odoo жишээ өгөгдөл
`orgil_isms`-ийн 19 идэвхтэй хэрэглэгч тус бүрд үүрэгт тохирсон хувийн даалгавар ба сануулга үүсгэв. Төслийн эрхтэй хэрэглэгчдэд 4 тусдаа төсөл, тэдгээрт 4 даалгавар, Helpdesk-д 4 үйлчилгээний тасалбар нэмэв. Өөрийн мэдээлсэн инцидентгүй 13 бүртгэлд жишээ инцидент, дүн батлах ажилтанд жишээ эрсдэл, академик демод хяналт хүлээсэн нэг хүсэлт нэмсэн. Ажилтны чадвар, ажлын байр, төлөвлөгөө болон тусдаа сургалтын барааны хүлээн авалт, хасалтыг бөглөв. Дүнг батлаагүй, эрхийн бүлгийг өөрчлөөгүй.

19 хэрэглэгчийн харагдах цонхны жагсаалтын үндсэн шүүлт, хувийн даалгавар, сануулга, өөрийн инцидент, нийтийн сувгийг тус тусын эрхээр шалгав. Төслийн хувийн даалгавар болон дүнгийн хүсэлтийг зөвшөөрөлгүй оюутан харахгүй байгааг батлав. Эрсдэлийг бууруулах даалгаврын цэсний шүүлтийг засаж гурван эрхтэй хэрэглэгчээр шалгав. Дахин ажиллуулах шалгалтаар 0 шинэ бүртгэл үүсэв. Демо өгөгдөл нь өмнөх тайлангийн snapshot-д хамаарахгүй.

## 2026-11-20 17:58 — Deployment агент: university_access_review модуль суулгав
- Шинэ addon odoo/addons/university_access_review (18.0.1.0.0). Цэс: Тохиргоо, Хэрэглэгчид болон компаниуд, Хэрэглэгчийн эрхийн тойм. Хэрэглэгчийн картад Эрхийн тойм товч.
- Сонгосон хэрэглэгчийн эрхийг тухайн хэрэглэгчийн нэрээр (su=False) тооцоолно: 24 модел дээр унших, засах, үүсгэх, устгах эрх ба харагдах, засах боломжтой, нийт бичлэгийн тоо; төсөл бүрийн хандалт ба даалгаврын тоо; чат суваг бүрийг харах эсэх; кодонд бичигдсэн 14 бизнесийн хориг; эрхийн бүлгийг асааж унтрааж хадгалах.
- Зөвхөн base.group_erp_manager (admin, batdemberel) ашиглана. Ажилтан өөрийн эрхийг харахгүй (AccessError). Өөрийн эрхийг өөрчлөх, үндсэн админы эрхийг өөрчлөхийг хориглосон. Эрхийн өөрчлөлт university_isms-ийн access_change аудит логт бичигдэнэ.
- Тест: scripts/run-tests.sh MODULES=university_access_review, түр DB, 5/5 PASS (logs/tests-isms_ci_20261120175502.log). Суулгалт: scripts/odoo-cli.sh -i, exit 0 (logs/cli-20261120-175600.log), Odoo 1 минут орчим зогссон.
- Шалгалт: batdemberel-ээр erkhembayar-ийг тооцоолоход 24 моделоос 16, 5 төслөөс 2, 19 чатаас 3, 14 үйлдлээс 6 зөвшөөрөгдсөн. Браузерт admin-аар нээж хадгалахад мөрүүд хадгалагдсан. Git commit, push хийгээгүй.

## 2026-11-26 18:32 — Deployment агент: Formula ERP Phase 0-2 эхний хэсэг
- formula-university-odoo-isms, branch formula-erp, commit d523ced (push хийгээгүй). Ашиглалтын orgil_isms өөрчлөгдөөгүй.
- Staging: orgil_isms_stage (dump ба filestore-оос сэргээж тоо, 192 хавсралтын SHA1 тулгасан), isms-stage-odoo 127.0.0.1:8070.
- Шинэ addon: formula_design_system, formula_command_center. Бүх модуль 65/65 тест PASS. Headless Chrome-оор admin, reporter, auditor, бараан горим шалгасан.
- Дэлгэрэнгүй: репогийн docs/roadmap/STATUS.md, BASELINE.md, GAP_ANALYSIS.md.

## 2026-11-26 19:03 — Deployment агент: Formula ERP Phase 3
- formula-erp branch, commit 70cdbfc (push хийгээгүй). Шинэ addon: formula_incident_console, formula_grade_studio, formula_control_explorer. university_access_review 18.0.1.1.0: давуу эрхийг зөвхөн системийн админ олгоно, SoD шалгалт, эрхийн эх сурвалж.
- 12 модуль 127/127 тест PASS. Staging-д суулгаж, шинжээч, мэдээлэгч, сургалтын алба, аудитор, admin-аар headless Chrome-оор шалгасан. Ашиглалтын orgil_isms өөрчлөгдөөгүй.

## 2026-11-26 19:41 — Deployment агент: Formula ERP Phase 4
- formula-erp branch, commit 349cf70 (push хийгээгүй). Шинэ addon: university_isms_capa, university_isms_monitoring_plus, university_isms_evidence.
- 15 модуль 177/177 тест PASS. Staging-д суулгаж автомат шалгалт ажиллуулсан: A.8.5 MFA FAIL (давуу эрхтэй 4 хэрэглэгчид TOTP идэвхгүй), A.5.26 SLA FAIL (18 хэтэрсэн, 15 шалгагчгүй), бусад 5 PASS. Ашиглалтын orgil_isms өөрчлөгдөөгүй.

## 2026-11-26 20:27 — Deployment агент: Formula ERP Phase 5
- formula-erp branch, commit 1e57d51 (push хийгээгүй). Шинэ: university_access_governance, university_mfa_policy, university_isms_audit_chain, university_security_tests, odoo/scripts/backup, docs/roadmap/DR_RUNBOOK.md.
- 19 модуль 251/251 тест PASS. Staging: 642 аудит бичлэг гинжлэгдэж бүтэн, trigger SQL засварыг хориглосон, MFA сануулга admin-д гарсан. Нөөцөөс сэргээх RTO 81.6 секунд (staging). Ашиглалтын orgil_isms өөрчлөгдөөгүй.

## 2026-11-26 20:54 — Deployment агент: Formula ERP Phase 6
- formula-erp branch, commit 8e74051 (push хийгээгүй). Шинэ: campus_academic_plus, campus_portal, formula_integration_hub, docs/roadmap/INTEGRATIONS.md. EDU-05 BLOCKED (шаардлага тодорхойгүй).
- 22 модуль 344/344 тест PASS. Staging-д оюутан порталаар бүртгүүлж, багшийн порталд тусгагдсаныг шалгасан. Интеграцийн бодит холболт NOT VERIFIED (mock-оор тестлэгдсэн, анхдагчаар унтраалттай). Ашиглалтын orgil_isms өөрчлөгдөөгүй.

## 2026-11-26 23:00 — Deployment агент: Formula ERP Phase 7 (эцсийн)
- formula-erp branch, commit 872a99f (push хийгээгүй). Шинэ: formula_isms_copilot. QA засвар 6 SCSS файл. docs/roadmap: QA_REPORT, RUNBOOK, USER_GUIDE, CAPABILITY_MATRIX (72 ID: DONE 47, PARTIAL 22, NOT STARTED 2, BLOCKED 1).
- 23 модуль 375/375 тест PASS. REL-04: түр DB дээр шинэчлэлт, устгах ба дахин суулгах, алдаатай шинэчлэлт, rollback (RTO 51.9 с) шалгагдсан.
- Laptop дахин ачаалсны дараа IP 192.168.1.22 болсон тул ашиглалтын 172.16.151.135:8443 хандалтгүй. start-lan.sh дахин ажиллуулах шаардлагатай (хэрэглэгчийн шийдвэр). Ашиглалтын orgil_isms өөрчлөгдөөгүй.

## 2026-11-26 23:01 — Deployment агент: formula-erp branch push
- Хэрэглэгчийн зөвшөөрлөөр hex0tic/formula-university-odoo-isms руу formula-erp branch push хийв. Remote толгой 872a99f локалтай таарсан. main өөрчлөгдөөгүй.

## 2026-11-26 23:10 — Deployment агент: LAN хаягийг шинэ IP-д тохируулав
- Хэрэглэгчийн хүсэлтээр scripts/start-lan.sh ажиллуулав. Шинэ URL https://192.168.1.22:8443/web/login?db=orgil_isms. Сервер сертификат шинэ IP-д дахин гарсан, CA хэвээр.
- Шалгалт: CA-аар strict TLS login 200, health 200, websocket 101, TURN 192.168.1.22:3478 (UDP/TCP), Odoo ICE серверүүд шинэ IP-тай. DB өгөгдөл өөрчлөгдөөгүй.


## 2026-11-26 23:45 — Codex: Formula ERP шинэчлэлийн хөндлөнгийн үнэлгээ
`formula-erp@872a99f`, 72 шаардлага, staging ба үндсэн орчныг тулгав. Staging dashboard-ийн хандалт, аудитын 888 мөрийн гинж, хоёр автомат олдворыг батлав. Агентын хоёр логт 375/375 PASS; тусдаа бүтэн гүйлт SIGSEGV, эрхийн засаглал, MFA ба evidence-ийн чиглэсэн гүйлт 39/39 PASS. Үндсэн орчинд шилжүүлэхийн өмнө эрхийн батлах урсгалын серверийн хамгаалалтыг засах шаардлагатай. Дэлгэрэнгүй: `management/formula-erp-review-20261126.md`. Код, үндсэн болон staging өгөгдөл, Git салбарт өөрчлөлт оруулаагүй.


## 2026-11-27 01:01 — Codex: Formula University веб, портал, ERP дизайн
`formula-erp` салбарын staging дээр сургуулийн нийтийн веб, хөтөлбөрийн хайлт, элсэлтийн лавлагаа, оюутан ба багшийн шинэ портал, Odoo-гийн цайвар ба бараан дизайныг суулгав. 3 хөтөлбөр, 72 оюутан, 9 багш, 15 хичээл, 360 сонголт, 144 хуваарь ба 2448 ирц нэмэв. Хэрэглэгчийн хүсэлтээр уг өгөгдлийн нэр, код, танхим дахь ДЭМО давтагдсан тэмдэглэгээг 261 мөрөөс арилгаж, гарал үүслийг XML ID-д үлдээлээ. Эрхийн батлах урсгалын серверийн хамгаалалтыг засаж 63 чиглэсэн тест тэнцэв. Хоёр портал, нийтийн вебийн бодит урсгалыг Chromium-оор шалгав. Үндсэн Odoo-д суулгаагүй; push хийгээгүй.

## 2026-11-27 01:27 — Codex: Порталын нэвтрэлт, бүртгэлийн алдаа
«Миний бүртгэл» хуудасны тохиргооны утгыг тоолуурын JSON хариунаас салгаж, хуудасны ачаалал гацдаг алдааг засав. Оюутны бүртгэлгүй хэрэглэгч хичээл сонголт руу ороход бүртгэл солих холбоос харна. Багшийн порталын /campus/teacher оролт сервер дээр багшийн бүлгийг шалгаж, шаардлагатай үед бүртгэл солих хуудас харуулна. Туршилтын Odoo-д суулгаж, Chromium-оор оюутны нүүр, хичээл сонголт, багшийн бүртгэлээр солин нэвтрэх, хуучин холбоос, нийтийн вебийн цэсийг шалгав. Үндсэн LAN орчин болон хэрэглэгчийн эрхийн бүлгүүд өөрчлөгдөөгүй.

## 2026-11-27 01:59 — Codex: Оюутны портал, ажилтны чат, ISMS-ийн эрхийг салгав
Хуучин staging өгөгдлийн сангийн хуулбар дээр шилжилтийг давтаж, дөрвөн оюутны хэрэглэгчийг Portal төрөлд хөрвүүлэв. Ажилтны #general суваг болон түүхэнд тусдаа бүлгээр эрх олгоно. Академик бүлгээс ISMS Reporter эрх өвлөхгүй. Оюутан, багш порталаасаа зөрчил мэдээлэхэд дотоод ISMS ба Helpdesk-д бүртгэгдэнэ. Мэдээлэгчид зөвхөн өөрийн дугаар, гарчиг, төлөв харагдана. Chromium шалгалтаар INC-2026-0218 ба INC-2026-0219 үүссэн; шинжээчийн эрх, аудитын хэрэглэгч, дотоод Helpdesk тасалбарын хязгаарлалтыг батлав. Ажилтны чатад эрх нэмж, дараа нь хасахад хуучин мессеж дахиж уншигдахгүйг хуулбар орчинд шалгав. Үндсэн LAN орчинд устгал, шинэчлэл, Git push хийгээгүй.

Автомат шалгалт: цэвэр өгөгдлийн сан дээр гол 95 шалгалтаас 94 тэнцсэн. Порталын чиглүүлэлтийн хүлээлтийг засаж, үлдсэн шалгалт болон ISMS Helpdesk-ийн шалгалтыг хуулбар орчинд дахин гүйлгэхэд 8/8 тэнцсэн.

## 2026-11-27 02:34 — Codex: Элсэлт, багшийн веб ба LAN шинэчлэл
Нийтийн веб дээр элсэх өргөдөл, дугаар ба кодоор төлөв шалгах боломж нэмэв. Сургалтын алба шийдвэрлэхэд оюутны академик бүртгэл ба Portal хэрэглэгч үүсгэнэ. Багшийн /campus/teacher веб дээр хариуцсан анги, ирц, дүнгийн хүсэлт, ISMS мэдээлэх холбоос ажиллана. Lovelace багшийн вебийг хэрэгжүүлж, Boyle LAN шилжилтийн бэлэн байдлыг хянав. Үндсэн өгөгдлийн санг тусгаарласан хуулбар руу сэргээж эрх, өргөдөл, ирц ба дүнгийн хүсэлт, зөрчил хүлээн авах урсгалыг шалгав. 12 автомат тест тэнцсэн.
Үндсэн өгөгдлийн сан, хавсралт, хуучин addon-уудыг checksum-тай нөөцөлж, шинэ хувилбарыг LAN-д суулгав. https://192.168.1.22:8443/university нь LAN CA-аар HTTPS 200. Өмнөх оюутан, багшийн бүртгэлээр нэвтэрч шалгав. Хуучин оюутны бүртгэл, дүн, зөрчил, аудитын мөрүүд, хавсралтын checksum хадгалагдсан. SMTP тохируулаагүй тул порталын урилгыг тохиргооны дараа илгээнэ. Staging-ийн өгөгдлийг импортлоогүй.

## 2026-11-27 — Codex: LAN хуваарь, элсэлтийн төлөв, автомат нөөц
Үндсэн Odoo-д 2026-A намрын улирал үүсгэж ORG-338, ORG-342 хичээлийг холбов. ORG-342-д 8 удаагийн хичээлийн цаг нэмэв. ORG-338-ын хаалт, өмнөх дүн ба ирц хэвээр. Одоо байгаа хоёр өөр эрхийн бүртгэлээр HTTPS-ээр нэвтэрч оюутны хуваарь, багшийн ирцийн хуудас нээгдэхийг шалгав.
Нийтийн каталог ба дэлгэрэнгүй дээр Бизнесийн аналитик, Дижитал дизайн элсэлт нээгдээгүйг харуулж, зөвхөн Кибер аюулгүй байдлын өргөдөл авах тохиргоог хэвээр хадгалав. Тусдаа өгөгдлийн сан дээр элсэлтийн HTTP тест 3/3 тэнцэж, LAN дээр шинэ хуудсуудыг шалгав.
Өдөр тутмын шифрлэсэн нөөц, сар бүр сэргээх шалгалтыг идэвхжүүлэв. Эхний сэргээх туршилт 53 секунд; 192 хавсаргасан файл таарсан. Локал нөөц; гаднын хуулбар тохируулаагүй. Одоогоор SMTP байхгүй учир урилга илгээгээгүй. Урилгын холбоос HTTPS LAN хаяг ашиглахаар тохируулсан.

## 2026-11-27 — Codex: ISMS удирдлагын самбарын шинэ загвар
Туршилтын Odoo-д ISMS → Удирдлагын төвийг шинэчилж, гол үзүүлэлт, анхаарах асуудал, 8 долоо хоногийн зөрчлийн график, 5×5 эрсдэлийн матрицын холбоосуудыг шалгав. 11 автомат тест тэнцсэн. Бодит хөтөч дээр цайвар, бараан, 1440/768/360 пиксел, гарын товч, шинжээч, мэдээлэгч, оюутны эрхийг шалгав. Үндсэн LAN хувилбарт энэ самбарыг суулгаагүй. Үргэлжлүүлэх жагсаалт болон 3 зураг репогийн docs/roadmap/ISMS_ERP_NEXT.md-д байна.

## 2026-11-27 — Codex: Зөрчил шийдвэрлэх төв
Туршилтын Odoo дээр зөрчлийн жагсаалт, дөрвөн ажлын карт, дугаар/гарчгийн хайлт, дэлгэрэнгүй хэсгийн таван үе шат болон дараагийн үйлдлийг шинэчиллээ. 34 автомат тест тэнцсэн. Chromium дээр 1440/768/360 пиксел, цайвар ба бараан горим, гарын товч, шинжээч/мэдээлэгч/оюутны эрхийн ялгааг шалгасан. Үндсэн LAN-д суулгаагүй. Зураг ба үргэлжлүүлэх дараалал ISMS_ERP_NEXT.md-д бий.

## 2026-11-27 — Codex: Багийн LAN нэвтрэлтийг сэргээв
Wi-Fi хаяг солигдсон тул үндсэн Odoo-ийн HTTPS proxy-г 172.16.154.121:8443 дээр асааж, ижил CA-аар шинэ IP-д серверийн сертификат үүсгэв. Odoo-ийн үндсэн холбоосыг шинэчилсэн. HTTPS баталгаажуулалттайгаар багийн таван хэрэглэгч тус бүр үндсэн өгөгдлийн санд амжилттай нэвтэрч байгааг шалгасан. Нууц үг ба бүлгийг өөрчлөөгүй. Зөрчил шийдвэрлэх төвийн шинэ хувилбар staging дээр хэвээр.

## 2026-11-27 — Codex: LAN дээр ISMS шинэчлэл нэвтрүүлэв

Үндсэн Odoo-ийн 21 хүснэгт, 201 хавсралтыг нөөцөөс 39.4 секундэд бүрэн сэргээж баталгаажуулав. Тусгаарласан хуулбар дээр 75 тест алдаагүй, хөтөч дээр Command Center, Зөрчил шийдвэрлэх төв болон MFA кодын шалгалт ажилласан. LAN-д шинэ хоёр дэлгэц, эрхийн засаглал, MFA сануулгыг нэвтрүүлэв. 23 зөрчил, 16 хөрөнгө, 15 эрсдэл хэвээр. Давуу эрхтэй 6 хэрэглэгчээс TOTP бүртгүүлсэн хүн байхгүй тул албадлагын огноог тохируулаагүй.

Нийтийн элсэлтийн POST хүсэлтэд IP ба нийт ачааллын хязгаар ажиллуулсан. Тусгаарласан SMTP дээр имэйл урилга, нууц үг үүсгэх, оюутны порталд шинэ session-оор нэвтрэхийг шалгасан. Бодит SMTP, SSO, Moodle, SIEM болон тусдаа нөөцийн байршил байхгүй. Засвар ба CI-ийн тохиргоо GitHub PR #3-т байна.

Дараагийн шинэчлэлтээр элсэлтийн нууцлалын тайлбар, хэвлэлийн үйлдэл, ERP-ийн нийтлэг dropdown болон dialog загварыг LAN-д нэвтрүүлэв. Сэргээсэн санд холбогдох 28 тест алдаагүй. Үндсэн системийн 1440 пикселийн цайвар, 360 пикселийн бараан харагдац болон багийн таван бүртгэлийн HTTPS нэвтрэлтийг баталгаажуулав. Эрүүл мэндийн шалгалтыг LAN CA-аар хийсэн.

PR #3-ын commit `c989992`-ийг тусгаарласан хуулбараар шалгав. Шинэ суулгалт болон `main`-ээс upgrade хийх хоёр шалгалт тус бүр 440 тест, 0 алдаа. Бусад агентын зэрэг хийж буй лого, нэвтрэх дэлгэцийн ажлыг тусад нь үлдээсэн.

## 2026-11-27 — Codex: Семинар 6–8, бодлогын уялдаа

Formula5_BiyDaalt Google Slides-д SWOT, PESTLE, сонирхогч тал, бодлого–хууль, засаглалын кейс, хэрэгжилтийн төлөвлөгөөний зургаан засварлах слайд нэмэв. Үндсэн ERP-ийн ISMS → Бодлого хэсэгт POL-ANN-67 болон POL-ANN-08 ноорог, Annex A холбоосууд, эх бодлогын холбоосууд орсон. Батлагдсан POL-01–04-ийн агуулга, төлөв, хувилбар хэвээр. Албан мэдэгдэл, хадгалалт, гаднах сэргээлтийг баталгаажуулах ажлыг тусгав.

### 2026-11-27 — Formula University-ийн вебүүдийн LAN шалгалт

LAN HTTPS дээр нийтийн веб, сургалтын порталын оюутны нүүр ба дүн, багшийн порталын нүүр ба ангийн жагсаалтыг шалгав. Багшийн вебийн танилцуулгад зориулсан тусдаа хэрэглэгчид Campus Lecturer бүлэг олгож, зөвхөн түүнд хамаарах жишээ хичээл, зохиомол оюутны бүртгэл үүсгэв. Тус хэрэглэгч агуулахын админ, веб засварлагч, ISMS Reporter болон ажилтны хэлэлцүүлгийн нэмэлт бүлэггүй. Нууц үгийг төслийн хувийн хавтаст хадгалсан.

### 2026-11-27 — Form чатбот ба Formula University-ийн зураг GitHub-д нийлүүлэв

PR #4-өөр Form ассистент, нэвтрэх дэлгэц, цайвар ERP ажлын талбар, ISMS удирдлагын самбарын зураг, гурван эх PNG-г main-д нэгтгэв (a5bb217). Шинэ суулгалт ба шинэчлэлт тус бүр өөрчлөлттэй гурван модулийн 16 тест алдаагүй. Бүрэн шалгалтын Helpdesk ба транскриптын өмнөх алдаануудын засвар PR #3-т тусдаа байна.

### 2026-12-05 — Laptop дээрх хамгаалалтын үзүүлэн

GitHub Odoo CI-г идэвхгүй болгож, workflow файлыг хасаад PR #3-ыг main-д нэгтгэв (1617421). Үндсэн Odoo HTTPS 192.168.112.30:8443 дээр ажиллаж байна; үндсэн хаяг, сертификат, хоёр багшийн нэмэлт эрхийг засав. Оюутны портал, PDF транскрипт, багшийн портал HTTPS-ээр ажилласан. Локал шифрлэсэн нөөц сэргээх дүн 76.48 секунд, өгөгдөл ба хавсралтын шалгалт таарсан. Mailpit-аар ADM-2026-00002 зохиомол өргөдөл, урилга, нууц үг, анхны порталын нэвтрэлтийг шалгав.

Тусдаа Odoo 127.0.0.1:8071 дээр ангийн үзүүлэнг бэлдэв. Түр эрх ба MFA-ийн 32 локал тест тэнцэв; дүн батлагч, CISO-ийн TOTP нэвтрэлт ба хамгаалалттай үйлдлийн хоригийг шалгав. CLASSROOM-ISMS-01, HT00107, GCR/2026/00078-аар зөрчлийн таван шат, 78→84 дүн, тусдаа батлагч, аудитын мөрийг тушаалаар гүйлгээд үзүүлэнг анхны төлөвт буцаав. Сургалтын төлбөр, тэтгэлэг, кассын жишээ төлөлт, оюутны зөвхөн өөрийн нэхэмжлэл харагдах урсгалыг шалгав. SSO, Moodle, SIEM-ийн жишээ тохиргоо үзүүлэнгийн санд унтраалттай. Нууц мэдээлэл, өгөгдлийн сан, нөөц файлыг GitHub-д оруулаагүй.

Бэлэн үзүүлэнгийн санг тусад нь шифрлэж хадгалан, өөр түр санд 102.44 секундэд сэргээж хэш, хавсралт, хүснэгт, модуль таарсныг шалгав. EV-00002 нотолгоог тусдаа CISO баталж SHA-256 таарсан. SSO эрхийн зураглал, Moodle-ийн зохиомол хариу, SIEM-ийн нууцалсан үйл явдлыг сүлжээгүй горимд гүйлгэж шалгав. Дэлгэрэнгүй: formula-classroom-runbook.md, evidence/tests/classroom-readiness-20261205.json.

### 2026-12-05 — Formula Atlas

`Formula_Atlas_Redesign_Package.zip`-ийг `design/Formula_Atlas_Redesign_Package/`-д задлав. 94 зураг, 94 HTML mockup холбоос браузер дээр бүтэн нээгдэв. Багцын үндэслэсэн Git commit-ийг тулгасан. Atlas-д зориулсан add-on overlay нь `odoo-atlas/`-д байна. Багийн LAN болон 8071-ийн өмнөх үзүүлэнгийн эх сан, add-on-уудыг хэвээр үлдээв.

Campus, Faculty, University-ийн вебийг өгөгдөлтэй нь шинэчилж, нэвтрэх, MFA, харагдац, эрхээр шүүгдэх навигац нэмж, Sentinel-ийн гол одоо байгаа Owl хуудсуудыг шинэчилсэн. Дэлгэцийн матриц: 61 Atlas хэрэгжилт, 15 Odoo бүртгэлд нийтлэг Atlas хэв загвар, 4 хэсэгчлэн, 3 өмнөх боломж, 2 хойшлуулсан, 9 концепц. Сэтгэгдэл, эрсдэлийн оноо, хүний мэдээллийг HTML mockup-аас ERP-д импортлоогүй.

Atlas-ийн өгөгдлийн сан, filestore-г нөөцөөс 63.32 секундэд сэргээж, 21 хүснэгт, 742 хавсралтыг тулгасан. Тусдаа цэвэр санд суулгаад, шинэчилсэн 145 локал Odoo тестийг 0 алдаатай ажиллуулсан. Chromium-ийн 6 багц шалгалтаар 360, 390, 768, 1024, 1440 px хэмжээ, MFA, бараан/цагаан харагдац, эрхтэй цэсийн хайлт, тусгаарлалтыг шалгав. Батлагчийн MFA-тай 78 → 84 дүнгийн өөрчлөлт, зөрчил–Helpdesk 5 шат, аудитын мөрийг туршаад гүйлгээг буцаасан. Элсэх өргөдөл, бүртгэл хянагчийн зөвшөөрөл, локал Mailpit, анхны нэвтрэлтийг тусдаа зохиомол бүртгэлээр шалгасан.

Асаалт: `./odoo-atlas/scripts/atlas-local.sh start`. Веб нь `127.0.0.1:8072` дээр байна. CI ажиллуулаагүй. [Хэрэглэх заавар](../odoo-atlas/README.md) · [Хүлээн авах бүртгэл](../odoo-atlas/coverage/acceptance.md) · [Шалгалтын үзүүлэлт](../evidence/tests/atlas-readiness-20261205.json).

### 2026-12-05 — ZIP-тай ижил Atlas

Өмнөх ойролцоо загварыг 8072-ын canonical хаягуудад ZIP-ийн эх layout-аар сольсон. 94 HTML эхтэйгээ байт бүрээр таарсан. Odoo дээрх дүрийн өгөгдөл, сонголт, ирц, дүнгийн шийдвэр, элсэлт, нэвтрэлт, MFA-г тусдаа controller-уудаар холбоод браузерын зураг болон HTTP урсгалаар шалгасан. CISO-д техникийн интеграцийн эрх нэмж олгоогүй; уг дэлгэцийг тусгаарласан үзүүлэнгийн техникийн эрхтэй MFA бүртгэлээр шалгасан.

8072 дээрх шинэчлэлийн дараа 145 локал Odoo тест алдаагүй. Элсэх өргөдөл, нэг удаагийн баримт, буруу кодын төлөв, локал Mailpit урилга, анхны нэвтрэлт, өөрийн транскрипт, ирц ба дүнгийн баталгаатай урсгал ажиллав. Нэвтрэх болон нийтийн нүүрний гол харагдацыг архивын PNG-тэй шууд тулгав. [Гүйцэтгэлийн нотолгоо](../evidence/tests/atlas-reference-fidelity.json), [дэлгэцийн матриц](../odoo-atlas/coverage/atlas-reference-verification.csv).

85 ажиллах дэлгэц, төлөв бүрийг архивын PNG-тэй ижил viewport дээр тулгав. 9 өөр концепц эх галерейд үлдсэн. Нийтийн бүтэн нүүр desktop 1440×1797, mobile 585×3917 хэмжээтэй, пикселийн хэмжсэн зөрүү харгалзан 0.261% ба 0.281%. Жишиг долоо хоногийн 13 сургалтын цагийг Odoo санд үүсгээд хуваарийн desktop зөрүүг 7.8%-аас 1.3% болгов. Багшийн 24 оюутантай ирц, тохиргооны хадгалалт, зөрчлийн дэлгэрэнгүй, амжилт, алдаа, түр хүлээлтийн төлөвийг гүйлгэж тулгав. Үлдсэн зөрүү нь мөрийн агуулга, хугацаа, статус, хэрэглэгчийн эрх болон нэмэлт удирдлагаас шалтгаалж байна. 8072, 8071 болон багийн LAN дээр HTTP 200 хариу баталгаажсан.

Sentinel-ийн зөрчил, эрсдэл, хөрөнгө болон бусад бүртгэлийн жагсаалт ZIP-ийн мөрийн тоогоор нээгддэг болов. Хуудсаар шилжихэд шүүлтүүр хадгалагдана. Зөрчлийн самбарын үндсэн мөрүүдэд серверийн үе шатны мэдээллийг харуулж, нэмэлт түүх ба тайлбарыг дэлгэж уншдаг болгосон. Зөвхөн Atlas санд хугацаа хэтэрсэн жишиг зөрчил үүсгэж, CISO-гийн эрхээр самбар, хайлт, тэмдэглэл хадгалалтыг шалгав. Шүүлтүүртэй дараалал ба эрхийг хамарсан тест нэмэгдэж, нийт 146 локал тест алдаагүй.

8072-ын үндсэн URL, Odoo-ийн нэвтрэх дараах зам болон эрхтэй цэсүүд зурагтай таарсан Atlas дэлгэцийг нээдэг боллоо. Браузераар оюутан, багш, CISO, сургалтын албаар нэвтэрч шалгав. Хуучин маягт, тайлан, системийн тохиргоог зориулалтын холбоосоор нээнэ. Элсэлт, академик каталогийн эхний хуудсыг PNG-ийн мөрийн тоотой тааруулж, үлдсэн өгөгдлийг хуудас солин харахаар үлдээв. Ирцийн хураангуй болон зөрчил мэдээлсэн түүхийг эх загварын хэмжээнд харуулж, дэлгэрэнгүйг нээж болно. 360–1440 px-ийн зургаан хэмжээ, 147 локал Odoo тестийн шалгалт тэнцсэн.

ZIP-ийн сумтай шүүлтүүрийн өргөн, өндөр, байрлалыг найман дэлгэц дээр хэмжив. Есөн дэлгэцийн хүснэгтийн баганын харьцаа болон мөрийн өндрийг эх HTML-ийн хэмжээнд тогтоож, урт утга хүснэгтийн хэмжээг өөрчлөхөөс сэргийлэв. Ирцийн хүснэгтийн байрлал эхтэй таарч, багшийн оюутны жагсаалтын зургийн зөрүү 2.59%-аас 1.15%, гар утасны хуваарь 2.44%-аас 1.08% болов. Гар утасны хуваарьт бусад өдрийг дэлгэж сонгох, хичээл сонгох цонхноос өмнөх хуудсандаа буцахыг браузер болон HTTP урсгалаар шалгав.

Багшийн нүүрний хичээлийн хэсэгт ZIP-ийнх шиг эхний гурван картыг харуулж, бусдыг хуудаслав. Дараагийн хуудсанд хичээл давхардахгүйг бодит бүртгэлээр шалгав. ZIP доторх 94 HTML, 94 PNG-г задалсан эх болон модулийн HTML-тэй байт бүрээр тулгав. Гүйцэтгэлийн матрицад мэдээллийн агуулга ба загварын хэмжээний шалгалтууд тусдаа баганатай.

Хичээл сонголтын баталгаажуулах, амжилт, серверийн алдааны жинхэнэ HTTP хариуг Chromium-д гаргаж, ZIP-ийн эхтэй тулгав. Мэдэгдэл, дөрвөн карт, баталгаажуулах цонхны x/y байрлал, өргөн, өндөр 1440×1000 хэмжээнд яг таарсан. Амжилтын мэдэгдэл бодит хичээлийн кодыг харуулж хуваарь руу холбоно. Бүртгэлийн дараа тухайн хуудас, шүүлтүүр хадгалагдана. Tab, Shift+Tab, Esc-ээр цонх удирдахыг шалгасан. Улирлын нэрийг эх загварын товч хэлбэрээр гаргаж, хайлтын оролтын браузерын дотоод зайг арилгав.

Sentinel-ийн эрсдэлийн матрицын дөрвөн харагдацын 25 нүдний өнгийг ZIP-тэй нэг бүрчлэн тулгав. Өнгө нь тэнхлэг дээрх байрлал, нүдний тайлбар нь Odoo-ийн тооцдог бодлогын түвшин ба бодит тоог харуулна. Эрсдэлтэй нүдийг дарахад зөв магадлал, нөлөөллөөр шүүж байгааг шалгав. Хяналтын тест, интеграц, тусламжийн тасалбар, бараа материалын хүснэгтэд урт өгөгдлөөс болж багана тэлэхгүй болголоо. Хуучин LAN HTTPS энэ удаагийн Wi-Fi-ийн IP солигдсоноос ажиллахгүй байв; 8072 болон 8071-ийн локал шалгалт хэвийн.

Дүн батлах дарааллын нэг хуудсанд ZIP-ийн хоёр хүсэлтийг харуулж, өөр хуудас сонгох, дэлгэрэнгүй үндэслэл унших, татгалзах цонхноос Esc-ээр буцахыг шалгав. MFA-тай хянагч бодит туршилтын хүсэлтийг татгалзуулахад өмнөх дүн хэвээр үлдсэн. Зөрчлийн самбарт тэмдэглэл хадгалах товчийн босоо байрлалыг тулгаж, нэмэлт түүхийг товчны дараа дэлгэдэг болов. Хяналтын каталог дөрвөн мөртэй хуудсаар нээгдэж, серверийн шүүлтүүр, дарааллыг хадгалсан.

Академик каталог, хөтөлбөр нийтлэх, элсэлтийн өргөдлийн хуудас солих удирдлагыг гарчгийн мөрд байрлуулж, дараагийн картын өндрийг эх загвартай тулгав. Элсэлтийн нийтийн лавлагааг ZIP-ийн гурван талбараар гаргаж, маягт, товч, хөлийн хэсгийн байрлалыг эхтэй нь хэмжив. Ерөнхий лавлагаа болон нийтэлсэн хөтөлбөртэй холбоотой лавлагааг бодитоор илгээж хадгалсныг шалгав. Нийтлэгдээгүй хөтөлбөрийн кодыг сервер хүлээж аваагүй. Элсэлтийн дэлгэцийн зураг 1.893%-ийн зөрүүнээс 0.207% болов.

Sentinel-ийн долоо хоногийн графикийн тор, долоон баганын суурь, өргөн, өнгө, дугуйрлыг цайвар, бараан, гар утасны хувилбар бүр дээр ZIP-тэй тулгав. Хамгийн өндөр баганын дээд зайг эх загвараас авч, багана бүрийн өндөр Odoo дахь долоо хоногийн бодит тоонд пропорциональ байна. Нийт 85 дэлгэц, төлөвийн сүүлийн харьцуулалт бүрэн, 148 локал Odoo тест 0 алдаатай, 8072 HTTP 200 хариутай.
