# FORMULA ATLAS — Repository-grounded product redesign

**Repository:** https://github.com/hex0tic/formula-university-odoo-isms  
**Branch:** main  
**Pinned commit:** `161742195f6a7a21b0ea92745033b5cb56eafc57`  
**Огноо:** 2026-12-05  
**Төлөв:** Source-informed design proposal / static prototype, not production implementation.

## 1. Executive summary

Formula University нь ISO/IEC 27001:2022-д суурилсан зохиомол их сургуулийн академик ERP, мэдээллийн аюулгүй байдлын удирдлагын тогтолцоо, портал, веб, эрхийн удирдлага, нотолгоо болон аудитын нэгдсэн төсөл. Odoo 18 болон PostgreSQL 16-ийг backend framework хэвээр ашиглаж, хэрэглэгчийн харилцах давхаргыг Formula-ийн өөрийн application shell болон role-specific workflows болгон хөгжүүлэхийг санал болгож байна. Нийтийн веб нь аль хэдийн өөрийн custom visual identity-тай; үүнийг устгах бус академик мэдээллийн бүтэц, accessibility, editorial design болон элсэлтийн урсгалыг сайжруулна.

Atlas нэр нь шинэ design direction-ийн санал, Campus, Faculty, University, Sentinel, Operations нь санал болгосон ажлын орчны нэршил. Одоо байгаа module нэр, route, model болон эрхийн бүтэц заавал солигдохгүй. UI хэл Монгол хэвээр. Зураг дахь хүн, оноо, бүртгэлийн дугаар, KPI нь зохиомол жишээ; бодит production data биш.

## 2. Evidence and scope

- **Verified in source:** GitHub recursive tree (968 entries: 746 blobs, 222 directories; not truncated), 27 add-on manifests identified; `README.md`, `THIRD_PARTY.md`, Compose configuration; 13 modules' selected source files directly read (not all their files). 
- **Observed in repository screenshot evidence:** `docs/roadmap/screenshots/formula-campus-student.png`, `formula-campus-teacher.png`, `formula-campus-website.png`, `formula-isms-command-desktop.png`. These are historical screenshots, not fresh execution of current HEAD.
- **Documented, not independently rerun:** `docs/roadmap/STATUS.md`, `CAPABILITY_MATRIX.md`, `FORMULA_CAMPUS_WEB.md`, `GAP_ANALYSIS.md`, `RELEASE_2026-11-27.md`. Release documentation reports 75 selected tests without failures on restored DB, 28 admissions/transcript/design tests without failures, daily encrypted backups, MFA reminder mode and pending real integrations/offsite restoration. These are historical claims, not new test results.
- **Inferred:** design needs where module tree and roadmap identify functionality but actual view and model body were not fully read. Module-level generic tables in design images are illustrative, not a promise of exact existing columns or actions.
- **Proposed:** 10 rendered entries classified as new; 6 refinement / proposed interaction entries. Proposed routes and proposed feature behavior require implementation, API/ACL and acceptance criteria.
- **Excluded/pending:** live deployment and DB, full file-by-file source review, production environment, all screenshots not sampled, full binary reports and assignment PDF/PPTX/DOCX, OCA third-party internals, all manifest dependencies, all test executions and UI routes, full permission matrix, all modal/detail/CRUD states across all roles. No repo mutation or deployment.

Source links below use this pinned root: https://github.com/hex0tic/formula-university-odoo-isms/tree/161742195f6a7a21b0ea92745033b5cb56eafc57 . Each coverage matrix record includes a pinned file URL. `coverage_matrix.csv` and `.json` contain screen ID, portal, user role, route/source, feature (kind), state, classification, main action, related screens, planned/generated filename, device, theme and completion.

## 3. Architecture and module inventory

`odoo/docker-compose.yml` — Odoo 18.0 and PostgreSQL 16 Alpine containers. `odoo/config/lan-nginx.conf`, `odoo/docker-compose.https.yml` — LAN HTTPS/proxy. Python ORM and Odoo sessions/ACL/record rules are authoritative. Website/portals use HTTP routes, QWeb and CSS/SCSS; teacher also has Owl assets. Custom internal modules use Owl client actions and RPC/ORM; no independent React/Next frontend was verified. Do not assume this repo bundles all Odoo source.

| Add-on | Product function | Review depth |
|---|---|---|
| campus_university | Academic program/course/offering/student/enrollment/grade change; staff chat separation | selected models + RBAC source |
| campus_academic_plus | Term, catalog, scheduling, registration, transcript, academic policy | selected enrollment source + tree |
| campus_portal | Student service/controller/templates; teacher website/Owl | selected full controller, service symbols, templates, manifest, theme |
| campus_isms_bridge | Student/teacher incident report; academic audit | controller excerpts + tree |
| campus_rtc_fix | RTC initialization fix | tree; technical |
| formula_assistant | Formula work/class briefing, preferences and chat | controller and model symbols |
| formula_campus_web | Public catalog, inquiry, admissions, editorial management | controller, admission model and templates |
| formula_command_center | Permission-aware ISMS dashboard/KPIs, heatmap, trends | model symbols + roadmap + screenshot |
| formula_control_explorer | 93-control catalog, SoA and evidence | tree + roadmap |
| formula_design_system | Backend tokens, dark theme, login and toggle | light tokens, tree, roadmap |
| formula_grade_studio | Grade review, history, rejection | selected model symbols + roadmap |
| formula_incident_console | Incident queue, detail, SLA, investigation | selected model symbols + roadmap |
| formula_integration_hub | SSO/Moodle/SIEM/notification, API endpoints | controller + API service symbols + roadmap |
| formula_isms_copilot | Permission-aware assistance and logging | tree + roadmap |
| helpdesk_mgmt | OCA Helpdesk | inventory + THIRD_PARTY; preserve AGPL-3 |
| university_access_governance | Requests, approval, temporary grant lifecycle, recertification | selected access_request model symbols |
| university_access_review | Effective permissions and review | tree + roadmap |
| university_isms | Risks, assets, controls, policy, incident, audit | incident model + security XML + tree |
| university_isms_audit_chain | Audit chain/head/forwarding | tree + roadmap |
| university_isms_capa | Findings, CAPA, waivers, risk re-evaluation | tree + roadmap |
| university_isms_evidence | Evidence, attestation, export | tree + roadmap |
| university_isms_helpdesk | Incident/Helpdesk bridge | tree + roadmap |
| university_isms_inventory_catalog | Inventory catalog | tree + roadmap |
| university_isms_monitoring_plus | Control test plans and runs | tree + roadmap |
| university_isms_stock | ISMS asset-stock link | tree + roadmap |
| university_mfa_policy | MFA policy and reminder/enforcement | tree + release docs |
| university_security_tests | Cross-module regression suite | tree; no standalone UI |

### Roles and access

`campus_university/security/campus_security.xml`: `group_campus_student`, `group_campus_lecturer`, `group_campus_registrar`, `group_campus_auditor`, `group_campus_staff_chat`. `rule_student_own`, `rule_enrollment_student`, `rule_change_student` limit student reads to own user; lecturer rules scope assigned students/offerings/enrollments; registrar and academic auditor have registry-read rules (actual ACL for writes must still be checked). Staff chat is explicitly separated. `university_isms/security/isms_security.xml`: reporter, asset owner, security analyst, internal auditor (read-only), CISO. Asset owner rules scope own assets/risks; reporter reads own incident. UI navigation is **not** authorization. For any cross-role search or dashboard, use server-side allowed queries; no unauthorized KPI counts, no hidden data leaked in tooltips, links, status or preview.

### Data map

Program (`campus.program`) → course (`campus.course`) → offering (`campus.offering`, assigned lecturer) → student enrollment (`campus.enrollment`) → attendance and grade. `campus.grade.change` is separate approval workflow. `campus_academic_plus` adds enrollment/grade/attendance calculations and add-drop policy. `formula.public.program` maps to academic programs; `formula.campus.admission` supports public submission and registrar approval/portal invitation. `isms.incident` can be linked to assets and Helpdesk; risks, controls, SoA, policies, evidence, audit, CAPA and stock are related ISMS domains. The diagram is conceptual; exact cardinality/foreign keys require complete ORM schema verification.

## 4. Verified user journeys and design changes

Paths are relative to repository root. `S`/`T`/`W`/`I`/`O` identifiers correspond to image index. Do not implement hypothetical API endpoints merely because a design has one.

| Role & action | Actual route / service / symbols | Backend & feedback | Redesigned result |
|---|---|---|---|
| Student dashboard | `/my/campus`; `campus.portal.student.get_overview()`; `CampusPortalStudent.campus_overview` | current user owns student; QWeb render; no-student state | S01/S01M/S11, next class first, progress/agenda |
| Schedule | `/my/campus/schedule`; `get_schedule(week)` | own schedule; week parameter; read-only | S02/S02M/S12; desktop weekly grid, mobile agenda |
| Grades and transcript | `/my/campus/grades`; `get_enrollments()`; `/my/campus/transcript.pdf`; `_render_qweb_pdf` | student derived server-side; PDF no-store; not found if no student | S03/S08; grade summary, optional preview, download |
| Attendance | `/my/campus/attendance`; `get_attendance()` | own enrollment IDs; read-only | S04; progress and history |
| Registration/drop | `/my/campus/register`; POST `/my/campus/register/<int:offering_id>`; `register_offering`; POST `/my/campus/drop/<int:enrollment_id>`; `drop_own_enrollment`, `action_drop` | CSRF, ownership/eligibility/window enforced; flash success or danger and redirect; foreign record 404 | S05/S05A–C; confirmation and explicit error, then schedule |
| Student requests/notifications | `/my/campus/requests`, `/my/campus/notifications`; `get_requests`, `get_notifications` | owned grade changes / permitted messages | S06/S07; timeline and feed |
| Teacher dashboard and roster | `/campus/teacher`, `/campus/teacher/offerings/<int:offering_id>`; `get_dashboard`, `get_roster`, `_session_list` | lecturer group required; ownership checked, unauthorized offering 404; no-store | T01/T02/T06, actionable work queue |
| Teacher attendance | `/campus/teacher/sessions/<int:session_id>` GET/POST; `_attendance_sheet`, `save_attendance` | CSRF; all expected rows exactly once; validate statuses; savepoint rollback; HTTP 400 with submitted valid selections preserved or 303 redirect and flash | T03/T03M/T03A/B; explicit status segments, no hidden student rows |
| Grade request | `/campus/teacher/grades/<int:enrollment_id>` GET/POST; `_grade_request_details`, `request_grade_change` | own enrollment; 0–100 validation; reason and evidence ref; savepoint; `action_submit`; 303 redirect; error form retained | T04/T04A/B; before/after, submitting and feedback |
| Independent grade decision | `formula.grade.studio.get_queue/get_request`, `reject_with_note`; `campus.grade.change.action_submit/action_approve/action_reject` | server is authoritative; role, separation and version freshness required; rejection note and action atomic | O02/O02A; review drawer/decision dialog; never grant self-approval |
| Public browse | `/university`, `/university/programs`, `/university/programs/<slug>`; `_programs` | public published programs only, search/filter; missing program unavailable | W01–03/W10; editorial homepage and program cards |
| Admissions inquiry | `/university/admissions`, POST `/university/admissions/inquiry`, `/university/admissions/received` | CSRF; public controlled create; receipt | W04/W08; contact and confirmation |
| Admissions application | GET/POST `/university/admissions/apply`, `/university/admissions/receipt`, GET/POST `/university/admissions/status` | public submission via `_submit_public`; reference/token; token digest; registrar review/accept/decline/invite methods; LAN rate limits documented | W05–07A/O03; receipt, code safety and non-enumerating retry |
| Incident report | `/my/campus/incidents` GET/POST, `CampusIncidentPortal.submit_incident`, `isms.incident.action_report` | authenticated role and controlled sudo create/search_read; reporter sees own reference/title/state, not internal details | S09/S09A/T07; report and receipt; analyst queue I02 |
| ISMS command center | Owl action, `formula.command.center.get_dashboard_data` | ORM permission-aware KPI sections and drill-down; unavailable section not zero | I01/I01M/I01D/I18; priority queue, heatmap, trend |
| Incident console | `formula.incident.console.get_incident_rows/get_incident_detail/save_investigation`; `isms.incident.action_report/action_investigate/action_resolve/action_close/action_reopen` | role-aware fields, transitions, SLA; model-level checks | I02/I02A/I19; queue, drawer, retry |
| Access governance | `access.request.action_submit/action_approve/action_reject/action_activate/action_revoke`, `_cron_process_grants` | approver checks; self/target restriction; expiry/revocation; server groups | I11/I12; request list, effective access, review |
| Integrations | `formula_integration_hub/controllers/api.py`, `formula.integration.api.authenticate/check_rate_limit/incidents_summary/offerings` | auth and rate limiting; real SSO/Moodle/SIEM/SMTP not verified as connected | I14; distinguish test / configured / connected |
| Formula assistant | `/formula/form/brief`, `/formula/form/settings`, `/formula/form/chat` | `_preferences`, `_briefing`, `_answer`; authenticated JSON | O07; permission-aware briefing, explicit sources; not proof of autonomous AI |

## 5. UI audit and priority

| Evidence/location | Issue and impact | Improvement | Priority |
|---|---|---|---|
| Student screenshot, `portal_templates.xml:35+` | outer `portal.portal_layout`, horizontal nav, generic portal header; product identity fragmented; huge greeting crowds actionable schedule | custom scoped shell, compact next-class hero and task list | P1 |
| Teacher screenshot, `teacher_templates.xml:30+` | large hero and sparse course area; teachers need action-oriented daily work | class, roster, pending changes, next attendance in one view | P1 |
| `teacher_templates.xml` attendance form | select controls each student; repeated touches with large class | segmented statuses, clear label, review/count, accessible keyboard support; server still validates exact roster | P1 |
| ISMS screenshot, `formula_command_center` | Odoo header/menu remains; 14 KPI/cards and hero can dominate; not all roles need all modules | grouped role sidebar, priority queue, KPI drill-down, visual hierarchy | P1 |
| `formula_design_system/static/src/scss/fds_tokens.scss`, `campus_portal/static/src/scss/portal_theme.scss` | parallel `--fds-*`, `--fp-*` design vocabulary; risk of inconsistency | semantic alias layer and shared component contracts; avoid global overrides | P1 |
| `STATUS.md` phase 1 | dark coverage, skeleton and responsive UI tests incomplete historically | dark tokens + component QA matrix; verify current release state | P1 |
| `FORMULA_CAMPUS_WEB.md`, existing web screenshot | custom illustrated website already strong; retain public brand and exact programs/campus content | more accessible program browse, consistent editorial tokens, admissions process | P1 |
| Source route feedback | server flash/error feedback exists, but presentation can be inconsistent | notification/feedback kit for field error, form summary, toast, inline confirmation; preserve input | P1 |
| Small viewport | horizontal controls/table layouts not uniformly verified | agenda cards and mobile nav with More; mobile row presentation; dense desktop table | P1 |
| Legacy reports/docs | exports exist; user needs context and permitted downloads | report library with safe export; avoid treating PDF preview as existing | P2 |
| Theme prefs | backend toggle documented; portal theme and unified prefs incomplete | per-user appearance and accessibility prefs, system mode | P2 |

P0 below is security/data integrity work, not an aesthetic priority. Redesign must not weaken authorization, state transitions or provenance.

## 6. Design exploration and decision

- **Fieldnotes**: editorial warm ivory (`#FAF7F0`) and rust (`#A1492F`), low radii, serif headers, horizontal navigation. Best on public web, less scalable for many internal modules. C1-S/T/W.
- **Observatory**: dark `#141E2A`, lavender `#B4B4FF`, mint `#61DED0`, compact icon rail, dark visual hero. Strong security/analytics mood; icon-only navigation less discoverable for daily academic use. C2-S/T/W.
- **Atlas**: task-first sidebar, soft paper and role-specific accent, modular composition, asymmetric sections, abstract Formula geometry. Balance usability, independence, extensibility. C3-S/T/W. Chosen without user vote because instructions requested independent selection. Keep editorial Fieldnotes traits on public web and Observatory dark aesthetic for security. Concept previews share comparable content; visual exploration is HTML/CSS, not three complete alternate production designs.

## 7. Atlas design system

**Principle:** role-specific meaning with unified interaction patterns. No Odoo navbar or list chrome on the redesigned critical journeys; do not modify Odoo vendor source. Use semantic tokens and scoped components. Formula wordmark/mark are concept proposals; preserve official trademark/licensing/attribution decisions and avoid misleading removal of mandatory notices.

| Token | Campus | Faculty | Sentinel | Operations | Public |
|---|---|---|---|---|---|
| Canvas | #F1F4F0 | #F1F2F7 | #F0F4F4 | #F7F4EE | #F8F6EE |
| Accent | #285C50 | #49558B | #175B61 | #72552E | #315A46 |
| Accent soft | #E8F2EA | #EDF0FA | #E1F1EE | #F6EDDC | #E7EFE4 |
| Hero | #204A43 | #343B69 | #173E48 | #59482E | #274B3F |
| Hero accent | #9CCEAD | #C5C8F1 | #83D5CB | #E9C88E | #D6DCB0 |

Neutral text `#182C30`, muted `#647577`, paper `#FFFFFF`, border `#DFE6E0`; success text `#286047` / soft `#E3F3E6`; warning `#855213` / `#FFF0D5`; error `#A83545` / `#F9E4E5`; focus `#2563EB`. Dark canvas `#141E2A`, surface `#1D2B39`, text `#EAF3F2`, muted `#A7B8C0`, border `#344656`, accent `#8DE1CA`. These are candidate tokens; check all actual text/background combinations against WCAG 2.2 AA (normal 4.5:1, large 3:1) before release; use stronger muted text when needed. Do not rely on color alone for status or heatmap.

**Typography:** Inter plus Noto Sans Cyrillic / system fallback, local assets. Desktop title 32–36 px, section 20–24 px, card title 16–18 px, body 14–16 px (mockup captions 11–12 px; increase if user research requires), line-height 1.45–1.6. Use tabular numbers for scores, SLA and financial values; test Mongolian line breaks and longer labels. Public editorial headings 44–76 px.

**Layout:** desktop 12-column content grid, 248px sidebar, 68px topbar; padding 24–34px, gaps 12–20px. 4/8 spacing scale. Card radius 16–18px, input/button 10–12px; no blanket shadows on every surface. Mobile 360–430 CSS px, 14–16px margin, bottom navigation (three primary + More), content order prioritizes next actions; tablet 768–1024 adaptive layout. Desktop tables may scroll within region only, sticky headers for long sets; mobile use cards for key columns, explicit drill-down. Prototype mobile pages use 390×844 at 1.5x device scale.

**Components:**

| Component | Contract |
|---|---|
| Button | Primary solid role accent; secondary bordered; tertiary text; icon with accessible label; destructive dark red. Target ≥44px for touch (some mockup controls are smaller; adjust during implementation). Hover slight tone; pressed 1px displacement; focus visible outline; disabled reason and no handler. Pending uses spinner and disabled duplicate submission. |
| Input/select/date | Persistent label, hint, errors linked with aria-describedby, clear focus; do not use placeholder alone. Date/time use local timezone; preserve server date conversion. |
| Table | Stable identifiers, column heading/sort/filter, compact/comfortable, responsive rows, pagination and permission-aware exports. Do not invent filter options or record counts. |
| Cards/metrics | Title/value/meaning/action; no zero substituted for inaccessible metric. Consistent hierarchy and meaningful empty state. |
| Calendar | Desktop week grid; mobile day/agenda, timezone, today/week switch, no overlaps silently hidden. |
| Attendance | Segmented statuses with text, selected indicator and keyboard semantics; validate all rows; retain edits on recoverable failure; show explicit success. |
| Grade | Before/after and version indicator; reason; independent approval; atomic rejection; invalid and stale states. |
| Badge/chip | Semantic text and icon or dot; neutral status labels, filters removable, not decorative noise. |
| Modal/drawer/bottom sheet | Label, focus trap, Escape/back, restore trigger focus, scroll, destructive confirmation; prevent double action. |
| Toast/inline | Success with next action; failure with retry; field errors and summary; screen-reader live region. Avoid displaying server stack traces. |
| Loading/empty/error | Skeleton with reduced motion, no synthetic zero; distinguish no records, inaccessible, not found, offline; retry only safe action. |
| Charts/heatmap | accessible summary, underlying data table, color+labels, clickable drilldown with accessible names. |
| Web sections | editorial hero, current catalog, campus life, admissions CTA, navigation, footer, clear content admin boundary. |

Motion: 120–200ms interactions, no animation dependency and `prefers-reduced-motion`. Respect keyboard users, focus and screen-reader semantics. Do not treat screenshot contrast or focus appearance as formal accessibility audit.

## 8. Information architecture and proposed feature backlog

Campus: Today / Schedule / Courses and grades / Attendance / Enrollment / Requests / Notifications / More (support, incident report, settings). Faculty: Today / Classes / Attendance / Grade requests / Notifications / More. Public: Home / Programs / Admissions / campus life and proposed news / portal entry. Sentinel: overview / incidents / risks / controls / assets / evidence / monitoring / CAPA / policies / audit / governance / integrations; hide modules by actual permissions. Operations: academic catalog/registrar, review, admissions, public content, settings. Operations and Sentinel remain role-gated; no blanket system-admin grants.

The following 20 enhancement proposals include existing-feature refinements as well as net-new scope. P0 security blockers first, P1 essential UX, P2 quality improvements, P3 future/conditional. Backend impact is estimated and must be verified against source.

| # | Proposal | Benefit / user | Relation to repo | Backend impact | Priority |
|---|---|---|---|---|---|
| 1 | Formula App Shell & role navigation | faster discovery, all roles | refactor portal layouts and internal actions | low/medium; permission service | P1 |
| 2 | Semantic design token unification | consistency all products | `formula_design_system`, portal CSS | low | P1 |
| 3 | Task-first student dashboard | next class and grade requests | existing overview service | low | P1 |
| 4 | Faculty work queue | schedule and action prioritization | existing roster/dashboard | medium; aggregate pending tasks | P1 |
| 5 | Attendance segmented controls and reviewed save | fewer inputs, teachers | existing attendance service | low; preserve validation | P1 |
| 6 | Enrollment eligibility and confirmation | understand add/drop | existing registration rules | low/medium; explicit reason contract | P1 |
| 7 | Grade request version and decision feedback | reduce disputes, registrar | existing Studio/version and academic audit | low; verify concurrency | P1 |
| 8 | Admissions tracking experience | applicant confidence | existing reference/code workflow | low; retain privacy/rate limits | P1 |
| 9 | Notification center read state & preferences | students/teachers | notifications exist, preferences may need work | medium; scoped preference/read state | P2 |
| 10 | Role-scoped global search / command palette | rapid discovery | no full product search verified | high; ACL-filtered index or ORM | P2 |
| 11 | Saved views and pinning | frequent workflows | existing filters documented; saved views gap historically | medium; per-user model | P2 |
| 12 | Unified light/dark/system and density | personalization | existing theme toggle, new portal controls | medium; persist settings; valid contrast | P2 |
| 13 | Mobile More and responsive day agenda | mobile coverage | existing schedule/navigation | low | P1 |
| 14 | Report library, preview and safe exports | auditor/student/registrar | PDFs exist; preview/export extensions | medium; access and field whitelist | P2 |
| 15 | Evidence readiness / assurance view | CISO/auditor | evidence, controls, tests, CAPA | medium/high; define metrics and permission | P2 |
| 16 | Help/onboarding & first-time role connection | reduce support burden | missing-account feedback existing | medium; no new privileges | P2 |
| 17 | Public CMS news/events and editorial workflow | prospective students | program/inquiry CMS existing; news proposed | high; publication, moderation, accessibility | P2 |
| 18 | Moodle learning summary | assignments, resources | adapter and tests exist; real endpoint missing | high; source-of-truth/sync and privacy | P3 / blocked on integration |
| 19 | Tuition/finance portal | student invoice visibility | tariff, issuer, payment channel not approved | high; scope, accounting and payment design | P3 / blocked |
| 20 | Integration reliability and security status | admin and CISO | adapters and MFA documented; real connections pending | medium/high; diagnostics, no secrets in UI | P1 |

Do not introduce parent portal, assessment authoring, tuition payment, scholarship automation or full LMS as already-implemented features. Evaluate them after product requirements and backend scope are confirmed. Proposed learning/finance/news screens are illustrative.

## 9. Implementation handoff

Suggested architecture, not verified existing files: extend `formula_design_system` with semantic token layer, app-shell/role navigation and shared components. Use scoped QWeb templates for public and portal routes; retain existing `CampusPortalStudent`, `CampusPortalTeacher`, `FormulaCampusWebsite` and services as much as possible. Use Owl components/client actions for internal workspaces (existing Command Center, Grade Studio, Incident Console and Control Explorer), and migrate high-value stock list/form flows progressively. Only choose separate SPA/API architecture after a documented migration decision; don't duplicate Odoo session/auth/business logic or call arbitrary models from browsers. Introduce new add-ons only if dependency boundaries justify them (for example formula shell or preferences); names and folder paths are proposals. Implement semantic aliases from existing `--fds-*`, `--fp-*` rather than global CSS overrides. Avoid modifying vendored OCA and Odoo; preserve notices/licenses.

Proposed components: `AppShell`, `RoleNav`, `MobileTabBar`, `MoreMenu`, `PageHeader`, `ActionHero`, `MetricCard`, `Agenda`, `WeekCalendar`, `CourseCard`, `EnrollmentAction`, `StatusSegment`, `DataTable`, `FilterBar`, `GradeComparison`, `DecisionDialog`, `DetailDrawer`, `NotificationFeed`, `Timeline`, `ReportCard`, `EmptyState`, `LoadingSkeleton`, `InlineError`, `Toast`, `ThemePicker`, `WebHero`, `ProgramCard`, `AdmissionForm`, `Receipt`. Match exact existing model fields before binding. Mockup buttons generally have no backend; nav links in standalone HTML demonstrate only page-to-page design.

### Delivery sequence

| Gate | Work | Acceptance criteria |
|---|---|---|
| 0 — Baseline | pin branch and build isolated staging, full manifest/route/ACL inventory, map actions and screenshot baseline; no live secrets | reproducible fresh DB and upgrade DB; source-vs-runtime matrix, test run captured |
| 1 — Design foundation | implement tokens, nav, theme, state components, login; preserve existing routes | Cyrillic, contrast, reduced-motion, keyboard and 360/390/768/1024/1440 tests; no Odoo vendor edits |
| 2 — Campus | S01–S13M, registration/drop, own transcript and incident report | student A cannot access student B; all add/drop/server eligibility checks; CSRF; read-only grades; mobile agenda |
| 3 — Faculty & registrar | T01–T09M, O02, attendance and grade review | lecturer can't act on others; missing/duplicate row rejection; stale and concurrent grade review; no self-approval; rollback and audit |
| 4 — Public web | W01–W10, public programs and admissions; preserve current content | unpublished programs not visible; invalid token non-enumeration; rate limits; no leaked PII; form and mobile QA |
| 5 — Sentinel and operations | I01–I20M, O01–O07; migrate lists/forms in batches | exact metric parity with ACL; audit integrity, no unauthorized counts/links; role coverage; valid transitions and export policy |
| 6 — Enhancements | preferences, search, notifications, CMS, report improvements; real integrations only after approval | feature flags, migration/rollback, integration and notification testing; no exposure of secrets |
| 7 — Release | visual regression, usability, accessibility, security, disaster recovery | before/after snapshots, complete acceptance matrix, staging approval, release/rollback runbook |

### Security and correctness acceptance

P0: preserve existing ACL + record rules and server `action_*` guards; no unauthorized sudo reads, no frontend-only access control, no state write bypass; recheck any public controlled sudo entry. Public form rate limiting, CSRF, token digest, privacy-safe receipt/status, HTTP 429 retry, no application status enumeration. Test concurrent grade/attendance/access changes, double submit, stale state, replay, expired grants, deny-by-default data exports, unauthorized search/index hits. Do not persist secrets in HTML or local storage. Audit chain and evidence integrity remain server-side; display verification status only from backend. Apply MFA rollout according to documented policy and verify genuine offsite backup when storage is available. Test error messages, keyboard, focus, screen readers and privacy across all roles.

## 10. Screen coverage and completion

`coverage_matrix.csv` and `coverage_matrix.json` are the exact machine-readable image index; `index.html` is the offline gallery. Concept comparison PNG contains the nine concept previews. 94 total planned and rendered PNG mockups; 9 concept, 85 final direction including 12 mobile renders. 78 existing/redesigned entries, 6 refinements/proposed interactions, 10 proposed entries (entries are not unique implemented features). 25 Campus, 18 Faculty, 17 University, 3 Shared, 23 Sentinel, 8 Operations, including concept rows. State coverage: default 74, success 6, confirmation 2, validation error 2, empty 2, failure/retry 2, first-time/no-student record 1, submitting 1, permission-limited 1, not found 1, drawer 1, loading 1. State examples are representative, not the Cartesian product of every screen × every state × every role × every viewport. Main portal workflows and representative internal module lists are rendered. Some detailed records, report dialogs, access review variants, recert campaigns, findings/waiver forms, policy acknowledgment, Helpdesk details, admin user creation, all role variants, profile editing, and device/responsive combinations remain for subsequent design iteration and source validation. Mobile previews show initial viewport (scroll through HTML for remainder); W01/W01M are full-page renders. No generative-image tool available; original HTML/CSS mockups rendered through Chromium; ready-to-run image-generation prompts included, not executed. Some synthetic labels, table column choices and sample data are design decisions, not exact DB values. Full design QA, implementation, live functionality tests and user validation remain pending.

**Review:** all 94 PNG files checked to be readable; representative visuals visually inspected. No full WCAG/interaction or end-to-end testing of static mockup; CSS, data and navigation are reference designs. No production, branch or source files changed. The current repo itself may contain more screens than this design inventory. Treat this package as a substantive design/handoff baseline, not a completed full repository audit or deployable product.
