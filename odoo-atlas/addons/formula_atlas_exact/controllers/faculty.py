"""Bind the ZIP's Faculty screens to the existing lecturer portal workflows."""
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import date

from lxml import etree, html

from odoo import _, fields, http
from odoo.addons.campus_isms_bridge.controllers.incident import CATEGORIES, STATUS
from odoo.addons.campus_portal.controllers.teacher import (
    FLASH_KEY,
    ROOT,
    SERVICE,
    CampusPortalTeacher,
)
from odoo.addons.campus_portal.models.campus_portal_common import open_term, user_error_text
from odoo.addons.campus_portal.models.portal_teacher import LECTURER_GROUP
from odoo.exceptions import AccessError, UserError
from odoo.http import request

from .exact import bind_reference_filter, class_xpath, q, reference_source, reference_term_label, render, text


ATTENDANCE_ORDER = ("present", "late", "excused", "absent")
SETTINGS_ROUTE = ROOT + "/settings"
SETTINGS_FLASH = "atlas_faculty_settings_flash"
PREFERENCES_COOKIE = "atlas_faculty_preferences"
THEMES = ("light", "dark", "system")
DENSITIES = ("comfortable", "compact")
ACCENTS = {
    "green": ("#285c50", "#8de1ca", "Ногоон"),
    "indigo": ("#49558b", "#b1a9ff", "Хөх ягаан"),
    "ochre": ("#72552e", "#f3cd89", "Хүрэн"),
    "teal": ("#175b61", "#9ce8ed", "Хөх ногоон"),
}
FACULTY_STYLE = """
.atlas-faculty-choice { position:absolute; width:1px; height:1px; margin:0;
  opacity:0; clip-path:inset(50%); }
.segments label, .themechoice, .swatches label, .toggleline label { cursor:pointer; }
.segments label { display:flex; }
.segments input:checked + span { background:var(--soft); color:var(--accent); font-weight:750; }
label:has(> .atlas-faculty-choice:focus-visible) { outline:2px solid var(--accent); outline-offset:2px; }
.themechoice:has(input:checked) { border:2px solid var(--accent); }
.swatches label { display:flex; border-radius:50%; }
.toggleline label { display:flex; flex:none; }
.swatches input:checked + i { outline:1px solid var(--ink); outline-offset:2px; }
input:checked + .switch { background:var(--accent); }
input:checked + .switch:before { left:21px; }
.atlas-faculty-field { font:inherit; color:inherit; background:transparent; border:0; min-width:0; }
.search input { width:100%; padding:0; }
.search button { display:grid; place-items:center; padding:0; }
td[data-bind="student.score"] + td small { display:block; }
.formfield select { background:var(--paper); color:var(--ink); border:1px solid var(--line);
  border-radius:10px; padding:12px; min-height:44px; width:100%; }
.stickyaction { gap:8px; flex-wrap:wrap; }
.atlas-faculty-note { margin:4px 0 0; overflow-wrap:anywhere; }
.btn[hidden] { display:none; }
body[data-faculty-density="compact"] :is(.lineitem, .markrow, th, td) { padding-block:6px; }
body[data-faculty-motion="reduced"] * { transition:none!important; animation:none!important; }
"""


def _nodes(node, token, tag="*"):
    return node.xpath(f".//{tag}[{class_xpath(token)}]")


def _node(node, token, tag="*"):
    return q(node, f".//{tag}[{class_xpath(token)}]")


def _set(node, xpath, binding, value):
    target = q(node, xpath)
    target.set("data-bind", binding)
    text(target, value)


def _element(parent, tag, label=None, **attributes):
    child = etree.SubElement(parent, tag, attrib=attributes)
    if label is not None:
        child.text = str(label)
    return child


def _link(button, href, label=None):
    if href:
        button.tag = "a"
        button.set("href", href)
    else:
        button.set("type", "button")
        button.set("disabled", "disabled")
    if label is not None:
        button.text = str(label)
    return button


def _form(container, action, method="get"):
    container.tag = "form"
    container.set("action", action)
    container.set("method", method)
    if method == "post":
        _element(container, "input", type="hidden", name="csrf_token", value=request.csrf_token())
    return container


def _blueprint(nodes):
    prototype = deepcopy(nodes[0])
    for node in nodes:
        node.drop_tree()
    return prototype


def _empty(container, label):
    _element(container, "p", label, **{"class": "muted", "data-bind": "empty"})


def _joined(*items):
    return " · ".join(str(item) for item in items if item)


def _initial(name):
    return next((letter.upper() for letter in (name or "") if letter.isalpha()), "F")


def _offering_path(offering_id):
    return f"{ROOT}/offerings/{offering_id}"


def _session_path(session):
    return f"{ROOT}/sessions/{session['id']}" if session else None


def _session_time(session):
    start, end = session["start"], session["end"]
    if start[:10] == end[:10]:
        end = end[11:]
    return f"{start}–{end}"


def _attendance_time(session):
    start, end = session["start"], session["end"]
    start_day = date.fromisoformat(start[:10])
    end_day = date.fromisoformat(end[:10])
    formatted = f"{start_day.month} сарын {start_day.day} · {start[11:]}"
    if start_day == end_day:
        return f"{formatted}–{end[11:]}"
    return f"{formatted}–{end_day.month} сарын {end_day.day} · {end[11:]}"


def _metric(metric, key, value, caption):
    _set(metric, "./strong", key, value)
    _set(metric, "./small", key + ".detail", caption)


def _tabs(doc, action, field, options, current):
    tabs = _form(_node(doc, "tabs"), action)
    for button, value in zip(tabs.xpath("./button"), options):
        button.set("type", "submit")
        button.set("name", field)
        button.set("value", value)
        button.set("class", "selected" if value == current else "")
        if value == current:
            button.set("aria-current", "page")


def _notice(container, message, title=None, bad=False):
    panel = _node(container, "notice")
    if panel is None or title is not None:
        panel = etree.Element("div", {"class": "notice bad" if bad else "notice good"})
        _element(_element(panel, "div"), "b", title)
        _element(q(panel, "./div"), "p")
        container.insert(1, panel)
    panel.set("role", "alert" if bad else "status")
    _set(panel, "./div/p", "feedback", message)
    return panel


def _preferences():
    cookies = request.httprequest.cookies
    density, accent, motion, badge = (cookies.get(PREFERENCES_COOKIE, "").split(".") + [""] * 4)[:4]
    theme = cookies.get("atlas_faculty_theme") or cookies.get("color_scheme")
    return {
        "theme": theme if theme in THEMES else "light",
        "density": density if density in DENSITIES else "comfortable",
        "accent": accent if accent in ACCENTS else "green",
        "motion": motion == "1",
        "badge": badge != "0",
    }


def bind_faculty_shell(doc, *, term=None, denied=False, unread=0):
    """Bind Faculty chrome. The incident bridge can use this on its lecturer view."""
    prefs = _preferences()
    body = q(doc, "//body")
    body.set("data-faculty-density", prefs["density"])
    if prefs["motion"]:
        body.set("data-faculty-motion", "reduced")
    if prefs["theme"] == "dark":
        body.set("class", body.get("class") + " dark")
    head = q(doc, "//head")
    style = FACULTY_STYLE
    if prefs["theme"] == "system":
        # Use the ZIP's dark variables and component rules for the OS theme.
        dark_rules = []
        for rule in q(head, "./style").text.split("}"):
            selector, separator, declarations = rule.partition("{")
            if separator and selector.strip().startswith(".dark"):
                dark_selector = ", ".join(part.strip().removeprefix(".dark").strip()
                                          for part in selector.split(",")
                                          if part.strip().startswith(".dark"))
                # A bare .dark selects the body that owns the color variables.
                dark_rules.append(f"{dark_selector or 'body.Faculty'} {{{declarations}}}")
        style += "@media(prefers-color-scheme:dark){" + "".join(dark_rules) + "}"
    if prefs["accent"] != "green":
        light, dark, _label = ACCENTS[prefs["accent"]]
        style += f"body.Faculty{{--accent:{light}}}body.Faculty.dark{{--accent:{dark}}}"
        if prefs["theme"] == "system":
            style += f"@media(prefers-color-scheme:dark){{body.Faculty{{--accent:{dark}}}}}"
    _element(head, "style", style, **{"data-atlas-faculty": ""})

    workspace = q(doc, f"//*[{class_xpath('workspace')}]/div/small")
    workspace.set("data-atlas-live", "")
    text(workspace, reference_term_label(term) or _("Багшийн портал"))
    if term:
        workspace.set("title", term)
    search = _node(doc, "topsearch")
    bell = _node(doc, "iconbtn")
    if denied:
        for anchor in doc.xpath("//a"):
            anchor.attrib.pop("href", None)
            anchor.set("aria-disabled", "true")
        for control in (search, bell):
            control.drop_tree()
        _node(doc, "profile").drop_tree()
        for avatar in _nodes(doc, "mini"):
            if "avatar" in avatar.get("class", "").split():
                avatar.drop_tree()
        return

    if not request.env.ref("campus_isms_bridge.portal_incident", raise_if_not_found=False):
        for anchor in doc.xpath("//a[@href='T07.html']"):
            anchor.drop_tree()
    _link(bell, ROOT + "/notifications")
    bell.set("aria-label", _("Мэдэгдэл"))
    if not (unread and prefs["badge"]):
        q(bell, "./i").drop_tree()


def _bind_dashboard(doc, dashboard, work, seat_count, unread):
    main = q(doc, "//main")
    heading = _node(main, "heading")
    term = dashboard["term"]["name"] if dashboard["term"] else ""
    _set(heading, "./div/h1", "lecturer", _("Өдрийн ажил, %s.", dashboard["lecturer"]))
    season = term.rsplit("оны хичээлийн жилийн ", 1)[-1].capitalize()
    day = date.fromisoformat(work["today"])
    weekday = ("Даваа", "Мягмар", "Лхагва", "Пүрэв", "Баасан", "Бямба", "Ням")[day.weekday()]
    _set(heading, "./div/p", "today", _joined(f"{day.month} сарын {day.day}, {weekday} гараг", season))
    _link(q(heading, "./button"), "#teacher-classes")
    hero = _node(main, "hero-copy")
    upcoming = work["upcoming"]
    if upcoming:
        label = _("Одоо явагдаж буй хичээл") if upcoming["in_progress"] else _("Дараагийн хичээл")
        _set(hero, "./div", "next.label", f'{upcoming["start"][11:]} / {label.upper()}')
        _set(hero, "./h2", "next.offering", upcoming["offering"])
        enrolled = _("%s оюутан", upcoming["enrolled_count"])
        venue = " ".join(filter(None, (upcoming["room"], upcoming["kind"].lower())))
        _set(hero, "./p", "next.details", _joined(upcoming["course_code"], enrolled, venue))
    else:
        _set(hero, "./div", "next.label", _("ДАРААГИЙН ХИЧЭЭЛ"))
        _set(hero, "./h2", "next.offering", _("Товлосон хичээл алга"))
        _set(hero, "./p", "next.details", term)
    _link(q(hero, "./button"), _session_path(upcoming))
    _node(main, "hero-foot").text = "FORMULA / " + work["today"][:4]

    attendance, grade, news = _nodes(main, "lineitem")
    attendance.set("id", "teacher-attendance-work")
    recent = work["attendance"]
    outstanding = recent and recent["recorded"] < recent["total"]
    session = recent if outstanding else upcoming or recent
    description = (_joined(session["start"][11:], session["course_code"]) if session else _("Шалгах ирц алга."))
    if outstanding:
        description = _joined(description, _("%(done)s / %(total)s бүртгэсэн",
                                             done=session["recorded"], total=session["total"]))
    _set(_node(attendance, "linecopy"), "./small", "work.attendance", description)
    tag = _node(attendance, "tag")
    if session:
        label = _("Бүртгэх") if outstanding else _("Одоо") if session.get("in_progress") else _("Дараагийн")
        if session is recent and not outstanding:
            label = _("Бүртгэсэн")
            tag.set("class", "tag good")
        text(tag, label)
        _link(attendance, _session_path(session))
    else:
        tag.drop_tree()

    grade.set("id", "teacher-grade-work")
    pending = dashboard["pending_count"]
    latest = work["requests"]
    grade_details = _("%s хүсэлт хүлээгдэж байна", pending) if pending else _("Хянагдаж буй хүсэлт алга.")
    _set(_node(grade, "linecopy"), "./small", "work.grade", grade_details)
    if latest:
        _link(grade, _offering_path(latest[0]["offering_id"]) + "#roster")
    else:
        _node(grade, "tag").drop_tree()
        if pending:
            _link(grade, ROOT + "/notifications")

    _set(_node(news, "linecopy"), "./small", "work.notifications",
         _("%s шинэ мэдэгдэл", unread) if unread else _("Мэдэгдэл харах"))
    _link(news, ROOT + "/notifications")
    metrics = _nodes(main, "metric")
    offerings = dashboard["offerings"]
    _metric(metrics[0], "offerings", len(offerings), season)
    _metric(metrics[1], "seats", seat_count, _("%s хичээл", len(offerings)))
    _metric(metrics[2], "pending", pending, _("Сургалтын алба"))

    grid = _node(main, "coursegrid")
    grid.getparent().set("id", "teacher-classes")
    original = _nodes(grid, "course")
    per_page = len(original)
    last = max(1, (len(offerings) + per_page - 1) // per_page)
    requested = request.httprequest.args.get("page", "")
    page = min(last, max(1, int(requested))) if requested.isascii() and requested.isdecimal() and len(requested) <= 9 else 1
    order = sorted(offerings, key=lambda item: item["course_code"])
    start = (page - 1) * per_page
    card_template = _blueprint(original)
    for item in order[start:start + per_page]:
        card = deepcopy(card_template)
        text(_node(card, "coursecode"), item["course_code"])
        _set(card, "./h3", "offering.name", item["name"])
        _set(card, "./p", "offering.seats", _joined(
            _("%(taken)s / %(capacity)s суудал", taken=item["seats_taken"], capacity=item["capacity"]),
            item["state_label"]))
        fill = min(100, 100 * item["seats_taken"] / item["capacity"]) if item["capacity"] else 0
        q(_node(card, "bar"), "./span").set("style", f"width:{fill:.1f}%")
        _link(q(card, "./button"), _offering_path(item["id"]))
        grid.append(card)
    if not offerings:
        _empty(grid, _("Танд оноогдсон хичээл алга."))
    if last > 1:
        pager = _element(grid.getparent(), "nav", **{
            "class": "atlas-list-pager", "aria-label": _("Хичээлийн хуудсууд"),
        })
        if page > 1:
            _element(pager, "a", _("Өмнөх"), href=f"{ROOT}?page={page - 1}#teacher-classes", rel="prev")
        _element(pager, "span", f"{page} / {last}", **{"aria-current": "page"})
        if page < last:
            _element(pager, "a", _("Дараах"), href=f"{ROOT}?page={page + 1}#teacher-classes", rel="next")


def _attendance_totals(offering_id):
    groups = request.env["campus.attendance"]._read_group(
        [("session_id.offering_id", "=", offering_id)],
        ["enrollment_id", "status"], ["__count"],
    )
    by_enrollment = defaultdict(Counter)
    combined = Counter()
    for enrollment, status, count in groups:
        by_enrollment[enrollment.id][status] += count
        combined[status] += count
    return by_enrollment, combined


def _attendance_rate(bucket):
    total = sum(bucket.values())
    return f'{100 * (bucket["present"] + bucket["late"]) / total:.0f}%' if total else "—"


def _next_session(sessions):
    current_user = request.env.user
    now = fields.Datetime.context_timestamp(current_user, fields.Datetime.now()).strftime("%Y-%m-%d %H:%M")
    return next((session for session in sessions if session["end"] >= now), sessions[-1] if sessions else None)


def _bind_offering(doc, roster, sessions, offering, flash):
    main = q(doc, "//main")
    heading = _node(main, "heading")
    action = _offering_path(offering.id)
    seats = offering.seats_taken
    term = offering.term_id.name or offering.semester
    season = term.rsplit("оны хичээлийн жилийн ", 1)[-1].capitalize()
    _set(heading, "./div/h1", "offering.name", offering.name)
    _set(heading, "./div/p", "offering.detail", _joined(
        roster["offering"]["course_code"], _("%s оюутан", seats), season))
    _link(q(heading, "./button"), _session_path(_next_session(sessions)))
    if flash:
        _notice(main, flash)

    rates, total = _attendance_totals(offering.id)
    pending = request.env["campus.grade.change"].search_count([
        ("offering_id", "=", offering.id), ("requester_id", "=", request.env.uid),
        ("state", "=", "submitted"),
    ])
    metrics = _nodes(main, "metric")
    _metric(metrics[0], "seats", seats, _("%s суудал", offering.capacity))
    _metric(metrics[1], "attendance", _attendance_rate(total), _("Энэ улирал"))
    _metric(metrics[2], "pending", pending, _("Хянагдаж байна"))

    card = _node(main, "card", "section")
    card.set("id", "roster")
    session_tab = request.httprequest.args.get("tab") == "sessions"
    _tabs(card, action + "#roster", "tab", ("students", "sessions"), "sessions" if session_tab else "students")
    filters = _node(card, "filters")
    table = q(card, ".//table")
    tbody = q(table, "./tbody")
    prototype = _blueprint(tbody.xpath("./tr"))
    if session_tab:
        filters.drop_tree()
        _set(card, "./div[1]//h3", "section.title", _("Хичээлийн цаг"))
        headings = q(table, "./thead/tr")
        labels = (_("Хичээлийн цаг"), _("Төрөл"), _("Танхим"), _("Үйлдэл"))
        for column, label in zip(headings.xpath("./th"), labels):
            text(column, label)
        q(headings, "./th[last()]").drop_tree()
        for session in sessions:
            line = deepcopy(prototype)
            _set(line, "./td[1]/b", "session.time", _session_time(session))
            _set(line, "./td[2]", "session.kind", session["kind"])
            _set(line, "./td[3]", "session.room", session["room"] or "—")
            q(line, "./td[4]").drop_tree()
            _link(q(line, ".//button"), _session_path(session), _("Ирц бүртгэх"))
            tbody.append(line)
        if not sessions:
            _element(_element(tbody, "tr"), "td", _("Хичээлийн хуваарь алга."), colspan="4")
        return

    filter_form = _form(filters, action + "#roster")
    search_value = request.httprequest.args.get("q", "")[:100].strip()
    registration = request.httprequest.args.get("registration", "")
    states = dict(offering.enrollment_ids._fields["reg_state"]._description_selection(request.env))
    if registration not in states:
        registration = ""
    search = _node(filter_form, "search")
    icon = q(search, "./svg")
    submit = _element(search, "button", type="submit", title=_("Хайх"),
                      **{"class": "atlas-faculty-field", "aria-label": _("Хайх")})
    submit.append(icon)
    q(search, "./span").drop_tree()
    _element(search, "input", type="search", name="q", value=search_value, maxlength="100",
             placeholder=_("Хайх..."), **{"class": "atlas-faculty-field", "aria-label": _("Оюутан хайх")})
    status = _node(filter_form, "filter")
    select = etree.Element("select", name="registration", attrib={"aria-label": str(_("Бүртгэлийн төлөв"))})
    _option(select, "", _("Бүх төлөв"), registration)
    for value, label in states.items():
        _option(select, value, label, registration)
    bind_reference_filter(status, select, states.get(registration) or _("Бүх төлөв"))

    for row in sorted(roster["rows"], key=lambda entry: (entry["student_code"] or "", entry["student_name"] or "")):
        identity = _joined(row["student_name"], row["student_code"])
        if search_value.casefold() not in identity.casefold() or (registration and row["reg_state"] != registration):
            continue
        line = deepcopy(prototype)
        _set(line, "./td[1]/b", "student.name", row["student_name"])
        _set(line, "./td[2]", "student.code", row["student_code"])
        _set(line, "./td[3]", "student.attendance", _attendance_rate(rates[row["enrollment_id"]]))
        _set(line, "./td[4]", "student.score", f"{row['score']:g}")
        button = _link(q(line, ".//button"), f"{ROOT}/grades/{row['enrollment_id']}")
        if row["request_name"]:
            request_state = _joined(row["request_name"], row["request_state_label"])
            button.set("title", request_state)
            button.set("aria-label", _joined(_("Дүнгийн хүсэлт: %s", row["student_name"]), request_state))
        else:
            button.set("aria-label", _("Дүнгийн хүсэлт: %s", row["student_name"]))
        tbody.append(line)
    if not len(tbody):
        _element(_element(tbody, "tr"), "td", _("Тохирох оюутан алга."), colspan="5")


def _bind_attendance(doc, sheet, flash, error, review_counts):
    main = q(doc, "//main")
    heading = _node(main, "heading")
    session = sheet["session"]
    offering = sheet["offering"]
    _set(heading, "./div/p", "session.detail",
         _joined(offering["course_code"] or offering["name"], _attendance_time(session)))
    _link(q(heading, "./button"), _offering_path(offering["id"]) + "?tab=sessions#roster")
    if error or flash:
        _notice(main, error or flash, bad=bool(error))

    card = _node(main, "card", "section")
    rows = sheet["rows"]
    statuses = {status["key"]: status["label"] for status in sheet["statuses"]}
    review = review_counts is not None
    summary = _node(card, "rowbetween")
    _set(summary, "./div/b", "attendance.count", _("%s оюутан", len(rows)))
    if review:
        _set(heading, "./div/h1", "attendance.title", _("Ирцийг нягтлах"))
        description = _joined(*(f"{statuses[key]} {review_counts[key]}" for key in ATTENDANCE_ORDER))
        label = _("Хадгалахаас өмнөх хяналт")
    elif not rows:
        description, label = _("Идэвхтэй бүртгэлтэй оюутан алга."), ""
    else:
        description = _("Оюутан бүрийн ирцийг нягтлаад тохирох төлөвийг сонгоно уу.")
        if any(not row["recorded"] for row in rows):
            description += " " + _("Бүртгээгүй мөрд «Ирсэн» төлөвийг урьдчилан сонгосон.")
        label = _("Дахин шалгана уу") if error else _("Хадгалахад бэлэн")
    _set(summary, "./div/p", "attendance.summary", description)
    badge = _node(summary, "tag")
    text(badge, label)
    if error:
        badge.set("class", "tag bad")

    prototype = _blueprint(_nodes(card, "markrow"))
    actions = _node(card, "stickyaction")
    if not rows:
        badge.drop_tree()
        actions.drop_tree()
        return

    _form(card, _session_path(session), "post")
    q(card, "./div[1]/div/h3").set("id", "atlas-attendance-title")
    card.set("aria-labelledby", "atlas-attendance-title")
    button = q(actions, "./button")
    button.set("type", "submit")
    button.set("name", "intent")
    button.set("value", "save" if review else "review")
    if review:
        edit = _element(actions, "button", _("Сонголтоо засах"), type="submit", name="intent", value="edit",
                        **{"class": "btn secondary"})
        button.addprevious(edit)
    else:
        button.text = str(_("Хадгалахаас өмнө нягтлах"))

    for row in sorted(rows, key=lambda entry: (entry["student_code"] or "", entry["student_name"] or "")):
        line = deepcopy(prototype)
        name = row["student_name"]
        person = _node(line, "person")
        text(_node(person, "avatar"), _initial(name))
        _set(person, "./div/b", "student.name", name)
        _set(person, "./div/small", "student.code", row["student_code"])
        segments = _node(line, "segments")
        field = f"attendance_{row['enrollment_id']}"
        if review:
            _element(line, "input", type="hidden", name=field, value=row["status"])
            segments.set("aria-label", _joined(name, statuses[row["status"]]))
        else:
            segments.set("role", "radiogroup")
            segments.set("aria-label", name)
        for segment, key in zip(segments.xpath("./span"), ATTENDANCE_ORDER):
            segment.attrib.pop("class", None)
            active = row["status"] == key
            if review:
                if active:
                    segment.set("class", "on")
                continue
            label = etree.Element("label")
            segment.addprevious(label)
            radio = _choice(label, "radio", field, key, segment.text, active)
            radio.set("required", "required")
            label.append(segment)
        actions.addprevious(line)


def _bind_grade(doc, enrollment, form, error):
    main = q(doc, "//main")
    heading = _node(main, "heading")
    _set(heading, "./div/p", "grade.student",
         _joined(enrollment["offering"], enrollment["student"], enrollment["student_code"]))
    _link(q(heading, "./button"), _offering_path(enrollment["offering_id"]) + "#roster")
    if error:
        _notice(main, error, _("Хүсэлтийг илгээж чадсангүй"), bad=True)

    card = _form(_nodes(main, "card", "section")[0], f"{ROOT}/grades/{enrollment['id']}", "post")
    card.set("id", "atlas-grade-request")
    _element(card, "input", type="hidden", name="grade_revision", value=str(enrollment["grade_revision"]))
    compare = _node(card, "compare")
    _set(compare, "./div[1]/strong", "grade.current", f"{enrollment['score']:g}")
    proposed = q(compare, "./div[2]/strong")
    proposed.set("data-bind", "grade.proposed")
    proposed.set("aria-live", "polite")
    text(proposed, form.get("score") or "—")
    score, evidence = card.xpath(".//input[not(@type)]")
    for field, key in ((score, "score"), (evidence, "evidence")):
        field.set("name", key)
        field.set("value", form.get(key, ""))
    for name, value in {"type": "number", "min": "0", "max": "100", "step": "0.01",
                        "required": "required"}.items():
        score.set(name, value)
    reason = q(card, ".//textarea")
    reason.set("name", "reason")
    reason.set("required", "required")
    reason.set("minlength", "10")
    text(reason, form.get("reason", ""))
    submit = q(card, "./button")
    submit.set("type", "submit")
    pending_doc = html.document_fromstring(reference_source("T04A").decode("utf-8"))
    pending = q(pending_doc, f"//main//section/button[{class_xpath('primary')}]")
    pending.set("data-faculty-grade-pending", "")
    pending.set("type", "button")
    pending.set("disabled", "disabled")
    pending.set("hidden", "hidden")
    submit.addnext(pending)
    _element(q(doc, "//body"), "script", """
{
    const form = document.getElementById("atlas-grade-request");
    const score = form.elements.score;
    const preview = form.querySelector('[data-bind="grade.proposed"]');
    const submit = form.querySelector('button[type="submit"]');
    const pending = form.querySelector('[data-faculty-grade-pending]');
    score.addEventListener("input", () => { preview.textContent = score.value || "—"; });
    form.addEventListener("submit", (event) => {
        if (submit.disabled) {
            event.preventDefault();
            return;
        }
        submit.disabled = submit.hidden = true;
        pending.hidden = false;
        form.setAttribute("aria-busy", "true");
    });
    window.addEventListener("pageshow", () => {
        submit.disabled = submit.hidden = false;
        pending.hidden = true;
        form.removeAttribute("aria-busy");
        preview.textContent = score.value || "—";
    });
}
""")


def _unread_ids(notifications):
    if not notifications:
        return set()
    unread = request.env["mail.notification"].search([
        ("res_partner_id", "=", request.env.user.partner_id.id),
        ("is_read", "=", False),
        ("mail_message_id", "in", [note["id"] for note in notifications]),
    ])
    return set(unread.mail_message_id.ids)


def _bind_notifications(doc, notifications, unread):
    main = q(doc, "//main")
    new_only = request.httprequest.args.get("view") == "new"
    _tabs(main, ROOT + "/notifications", "view", ("all", "new"), "new" if new_only else "all")
    rows = _nodes(main, "lineitem")
    parent = rows[0].getparent()
    existing = deepcopy(rows[2])
    fresh = _blueprint(rows)
    shown = [note for note in notifications if not new_only or note["id"] in unread]
    for note in shown:
        is_new = note["id"] in unread
        row = deepcopy(fresh if is_new else existing)
        copy = _node(row, "linecopy")
        _set(copy, "./b", "notification.subject", note["subject"] or _("Сургалтын шинэчлэлт"))
        source = _("Дүнгийн хүсэлт") if note["source"] == "campus.grade.change" else _("Хичээл")
        _set(copy, "./small", "notification.details", _joined(source, note["date"]))
        if note["body"]:
            _element(copy, "p", note["body"], **{"class": "atlas-faculty-note", "data-bind": "notification.body"})
        if not is_new:
            _node(row, "lineend").drop_tree()
        parent.append(row)
    if not shown:
        _empty(parent, _("Шинэ мэдэгдэл алга.") if new_only else _("Мэдэгдэл алга."))


def _option(select, value, label, selected):
    node = _element(select, "option", label, value=value)
    if value == selected:
        node.set("selected", "selected")


def _choice(label, kind, name, value, description, checked):
    field = _element(label, "input", type=kind, name=name, value=value,
                     **{"class": "atlas-faculty-choice", "aria-label": str(description)})
    if checked:
        field.set("checked", "checked")
    label.insert(0, field)
    return field


def _bind_settings(doc, preferences, profile, languages, notice, error):
    main = q(doc, "//main")
    form_id = "atlas-faculty-settings"
    _form(_element(main, "form", id=form_id, hidden="hidden"), SETTINGS_ROUTE, "post")
    heading = _node(main, "heading")
    if notice or error:
        _notice(main, error or notice,
                _("Тохиргоог хадгалж чадсангүй") if error else _("Тохиргоог хадгаллаа"), bad=bool(error))

    appearance, account = _nodes(main, "card", "section")
    for choice, value in zip(_nodes(appearance, "themechoice"), THEMES):
        choice.tag = "label"
        choice.set("class", "themechoice")
        _choice(choice, "radio", "theme", value, q(choice, "./b").text, value == preferences["theme"])
    density_label = _node(appearance, "formfield")
    q(density_label, "./input").drop_tree()
    density = _element(density_label, "select", name="density")
    for value, label in zip(DENSITIES, (_("Тав тухтай"), _("Нягт"))):
        _option(density, value, label, preferences["density"])

    palette = _node(appearance, "swatches")
    for swatch, (value, (light, _dark, label)) in zip(palette.xpath("./i"), ACCENTS.items()):
        option = etree.Element("label")
        swatch.addprevious(option)
        _choice(option, "radio", "accent", value, _(label), value == preferences["accent"])
        swatch.set("style", f"background-color:{light}")
        option.append(swatch)

    academic, email, motion, language = _nodes(account, "toggleline")
    _set(academic, "./div/small", "settings.badge", _("Шинэ мэдэгдлийн тэмдэг"))
    _set(email, "./div/small", "settings.email", _("Odoo мэдэгдэл хүлээн авах суваг"))
    for row, field, checked in (
        (academic, "badge", preferences["badge"]),
        (email, "email", profile["email"]),
        (motion, "motion", preferences["motion"]),
    ):
        switch = _node(row, "switch")
        switch.set("class", "switch")
        label = etree.Element("label")
        switch.addprevious(label)
        control = _choice(label, "checkbox", field, "1", q(row, "./div/b").text, checked)
        label.append(switch)
        if field == "email" and profile["share"]:
            control.set("disabled", "disabled")
            _set(row, "./div/small", "settings.email", _("Порталын мэдэгдлийг имэйлээр хүлээн авна."))

    _node(language, "switch").drop_tree()
    language_label = dict(languages).get(profile["lang"], profile["lang"])
    _set(language, "./div/small", "settings.language", language_label)
    language_select = _element(language, "select", name="lang",
                               **{"class": "filter", "aria-label": _("Хэл")})
    for code, label in languages:
        _option(language_select, code, label, profile["lang"])

    name = q(account, ".//label/input[not(@type)]")
    name.set("name", "name")
    name.set("required", "required")
    name.set("maxlength", "128")
    name.set("value", profile["name"] or "")
    _element(account, "a", _("Бүртгэлийн аюулгүй байдал"), href="/my/security", **{"class": "textbtn"})
    save = q(heading, "./button")
    save.set("type", "submit")
    for control in [save, *main.xpath(".//select[@name] | .//input[@name and not(@type='hidden')]")]:
        control.set("form", form_id)


class AtlasFaculty(CampusPortalTeacher):
    def _account_required(self):
        if not request.env.user.has_group(LECTURER_GROUP):
            def bind(doc):
                bind_faculty_shell(doc, denied=True)
                _link(q(doc, "//main//button"), "/web/session/logout?redirect=/campus/teacher")

            return render("T06", bind, status=403)

    def _page(self, template, page, status=200, error=None, **values):
        service = request.env[SERVICE]
        term = open_term(request.env)
        notifications = values.get("notifications")
        if notifications is None:
            notifications = service.get_notifications()
        unread = _unread_ids(notifications)

        if page == "dashboard":
            screen = "T01"

            def page_bind(doc):
                _bind_dashboard(doc, values["dashboard"], values["work"], values["seat_count"], len(unread))

        elif page == "offering":
            flash = request.session.pop(FLASH_KEY, None)
            screen = "T04B" if flash else "T02"
            offering = service._own_offering(values["roster"]["offering"]["id"])

            def page_bind(doc):
                _bind_offering(doc, values["roster"], values["sessions"], offering, flash)

        elif page == "attendance":
            flash = request.session.pop(FLASH_KEY, None)
            screen = "T03B" if error else "T03A" if flash else "T03"

            def page_bind(doc):
                _bind_attendance(doc, values["sheet"], flash, error, values.get("review_counts"))

        elif page == "grade":
            screen = "T04"

            def page_bind(doc):
                _bind_grade(doc, values["enrollment"], values["form"], error)

        elif page == "notifications":
            screen = "T05"

            def page_bind(doc):
                _bind_notifications(doc, notifications, unread)

        elif page == "settings":
            screen = "T08"
            prefs = values.get("preferences") or _preferences()
            languages = request.env["res.lang"].get_installed()
            user = request.env.user
            profile = values.get("profile") or {
                "name": user.name, "lang": user.lang or request.env.lang,
                "email": user.notification_type == "email", "share": user.share,
            }
            notice = request.session.pop(SETTINGS_FLASH, None)

            def page_bind(doc):
                _bind_settings(doc, prefs, profile, languages, notice, error)

        elif page == "more":
            screen = "T09M"

            def page_bind(doc):
                text(q(doc, "//title"), _("Бусад · Formula Faculty"))
                bread = _node(doc, "bread")
                q(bread, "./span").tail = " " + str(_("Бусад"))
                for anchor in _nodes(_node(doc, "morelinks"), "active", "a"):
                    anchor.set("class", "navlink")
                    q(anchor, "./i").drop_tree()
                more = q(doc, "//a[@href='T09M.html']")
                more.set("class", "active")
                more.set("aria-current", "page")

        else:
            return super()._page(template, page, status=status, error=error, **values)

        def bind(doc):
            bind_faculty_shell(doc, term=term.name if term else None, unread=len(unread))
            page_bind(doc)

        return render(screen, bind, status=status)

    @http.route(ROOT + "/more", type="http", auth="user", website=True, methods=["GET"])
    def teacher_more(self, **kw):
        if (denied := self._account_required()) is not None:
            return denied
        return self._page("", "more")

    @http.route(SETTINGS_ROUTE, type="http", auth="user", website=True, methods=["POST"], csrf=True)
    def save_faculty_settings(self, **kw):
        if (denied := self._account_required()) is not None:
            return denied
        data = request.httprequest.form
        user = request.env["res.users"].browse(request.env.uid)
        prefs = _preferences()
        valid_choices = {"theme": THEMES, "density": DENSITIES, "accent": ACCENTS}
        selections = {key: data.get(key) for key in valid_choices}
        prefs.update({key: value for key, value in selections.items() if value in valid_choices[key]})
        prefs.update({key: data.get(key) == "1" for key in ("motion", "badge")})
        profile = {
            "name": data.get("name", "").strip()[:128], "lang": data.get("lang", ""),
            "email": user.share or data.get("email") == "1", "share": user.share,
        }
        languages = dict(request.env["res.lang"].get_installed())
        try:
            if any(value not in valid_choices[key] for key, value in selections.items()):
                raise UserError(_("Харагдацын тохиргоог шалгана уу."))
            if not profile["name"] or len(data.get("name", "").strip()) > 128:
                raise UserError(_("Нэрээ 1–128 тэмдэгтээр оруулна уу."))
            if profile["lang"] not in languages:
                raise UserError(_("Суулгасан хэлнүүдээс сонгоно уу."))
            updates = {
                "name": profile["name"], "lang": profile["lang"],
                "notification_type": "email" if profile["email"] else "inbox",
            }
            updates = {key: value for key, value in updates.items() if user[key] != value}
            if updates:
                with request.env.cr.savepoint():
                    user.write(updates)
        except (AccessError, UserError) as exc:
            return self._page("", "settings", status=400, error=user_error_text(exc),
                              preferences=prefs, profile=profile)
        request.session[SETTINGS_FLASH] = _("Таны өөрчлөлтийг хадгаллаа.")
        response = request.redirect(SETTINGS_ROUTE, code=303)
        cookie_options = {"max_age": 31536000, "httponly": True, "samesite": "Lax",
                          "secure": request.httprequest.is_secure}
        response.set_cookie("atlas_faculty_theme", prefs["theme"], **cookie_options)
        response.set_cookie(PREFERENCES_COOKIE, ".".join((
            prefs["density"], prefs["accent"], str(int(prefs["motion"])), str(int(prefs["badge"])),
        )), **cookie_options)
        return response


def _bind_incident(doc, values, reports, receipt, error):
    """Render the lecturer branch of the shared Campus incident controller."""
    main = q(doc, "//main")
    if error:
        _notice(main, error, _("Мэдээллийг илгээж чадсангүй"), bad=True)
    elif receipt:
        _notice(main, receipt, _("Зөрчлийн мэдээллийг хүлээн авлаа"))

    report_card, history = _nodes(main, "card", "section")
    form = _form(report_card, "/my/campus/incidents", "post")
    name = q(form, ".//input[not(@type)]")
    description = q(form, ".//textarea")
    name.set("name", "name")
    name.set("value", values.get("name", ""))
    name.set("required", "required")
    name.set("minlength", "4")
    name.set("maxlength", "120")
    description.set("name", "description")
    description.set("required", "required")
    description.set("minlength", "12")
    description.set("maxlength", "4000")
    text(description, values.get("description", ""))
    if values.get("category", "other") not in dict(CATEGORIES):
        category = etree.Element("label", {"class": "formfield"})
        description.getparent().addprevious(category)
        _element(category, "span", _("Ангилал"))
        select = _element(category, "select", name="category", required="required")
        _option(select, "", _("Ангилал сонгоно уу"), "")
        for value, label in CATEGORIES:
            _option(select, value, _(label), "")
    q(form, "./button").set("type", "submit")

    row = _node(history, "lineitem")
    end = q(history, "./p")
    def report_line(report):
        line = deepcopy(row)
        _set(line, ".//b", "incident.code", report["code"])
        _set(line, ".//small", "incident.title", report["name"])
        _set(line, f".//*[{class_xpath('tag')}]", "incident.status", STATUS.get(report["state"], "—"))
        return line

    for report in reports[:1]:
        end.addprevious(report_line(report))
    if len(reports) > 1:
        more = _element(history, "details", **{"class": "atlas-incident-history"})
        _element(more, "summary", _("Өмнөх мэдээллүүд"))
        for report in reports[1:]:
            more.append(report_line(report))
    if not reports:
        end.addprevious(etree.Element("p", {"class": "muted"}))
        text(end.getprevious(), _("Мэдээлсэн зөрчил алга."))
    row.drop_tree()
