"""Bind Formula Atlas ZIP screens to the existing Campus portal."""
from collections import defaultdict
from copy import deepcopy
from datetime import date
from urllib.parse import urlencode

from lxml import etree
from odoo.http import request

from odoo import http
from odoo.addons.campus_isms_bridge.controllers.incident import (
    CATEGORIES,
    STATUS,
    CampusIncidentPortal,
)
from odoo.addons.campus_portal.controllers.student import SERVICE, CampusPortalStudent
from odoo.addons.campus_portal.models.campus_portal_common import (
    local_date,
    open_term,
    selection_label,
)
from odoo.addons.formula_campus_finance.controllers.portal import CampusFinancePortal

from .exact import bind_reference_filter, class_xpath, q, reference_term_label, render, text

CAMPUS = "/my/campus"
GRADES = f"{CAMPUS}/grades"
SCHEDULE = f"{CAMPUS}/schedule"
REGISTER = f"{CAMPUS}/register"
INCIDENTS = f"{CAMPUS}/incidents"
SETTINGS = f"{CAMPUS}/settings"
TRANSCRIPT = f"{CAMPUS}/transcript"
MORE = f"{CAMPUS}/more"
LEARNING = f"{CAMPUS}/learning"
FINANCE = "/my/campus-finance"
PDF = f"{CAMPUS}/transcript.pdf"
NAV = {
    "S01.html": CAMPUS, "S02.html": SCHEDULE, "S03.html": GRADES,
    "S04.html": f"{CAMPUS}/attendance", "S05.html": REGISTER,
    "S06.html": f"{CAMPUS}/requests", "S07.html": f"{CAMPUS}/notifications",
    "S09.html": INCIDENTS, "S10.html": SETTINGS, "S13M.html": MORE,
}
WEEKDAYS = ("Даваа", "Мягмар", "Лхагва", "Пүрэв", "Баасан", "Бямба", "Ням")
TABS = """
.tabs a{color:var(--muted);border-radius:8px;padding:9px 13px;font-size:12px;font-weight:650}
.tabs a.selected{background:var(--soft);color:var(--accent)}
"""
CONTROLS = """
.campus-week-nav{display:flex;align-items:center;gap:5px;flex-wrap:wrap}
.campus-week-nav a{min-width:32px;justify-content:center}
.campus-mobile-rest,.campus-mobile-week{display:none}
@media(max-width:760px){
.campus-week-nav{position:relative}
body[data-atlas-week-summary] .campus-week-nav .campus-week-arrow{position:absolute;top:calc(100% + 2px);z-index:2;
clip-path:inset(50%);opacity:0;pointer-events:none}
body[data-atlas-week-summary] .campus-week-nav .campus-week-arrow:nth-child(3){inset-inline-start:40px}
body[data-atlas-week-summary] .campus-week-nav .campus-week-arrow:focus-visible{clip-path:none;opacity:1;pointer-events:auto}
.campus-mobile-rest{display:block;font-size:12px;color:var(--muted)}
.campus-mobile-rest summary{cursor:pointer;padding-block:.45rem}
.campus-mobile-week{display:flex;flex-wrap:wrap;gap:.75rem;padding-block:.3rem}
.campus-mobile-week a{color:var(--accent)}
}
.filters .search button{display:grid;place-items:center;margin:0;padding:0;background:none;color:inherit}
.filters .search input{background:none;border:0;color:var(--ink);width:100%;min-width:0;font:inherit}
.filters .search input::placeholder{color:var(--muted);opacity:1}
.filters select{max-width:100%;font:inherit}
.formfield select{background:var(--paper);color:var(--ink);border:1px solid var(--line);
border-radius:10px;padding:12px;min-height:44px;width:100%;font:inherit}
.campus-line-link{color:inherit}
.campus-catalog-pager{display:flex;align-items:center;gap:.75rem;font-size:12px;color:var(--muted)}
.campus-catalog-pager a{color:var(--accent);text-decoration:underline;text-underline-offset:2px}
.campus-subtle{font-size:12px;color:var(--muted)}
.themechoice{cursor:pointer}
.themechoice.chosen:not(:has(input:checked)){border:1px solid var(--line)}
.themechoice:has(input:checked){border:2px solid var(--accent)}
.themechoice input{position:absolute;opacity:0}
.themechoice:focus-within{outline:2px solid var(--focus);outline-offset:2px}
"""
SYSTEM_DARK = """
@media(prefers-color-scheme:dark){
body[data-campus-theme=system]{--bg:#141e2a;--paper:#1d2b39;--ink:#eaf3f2;--muted:#a7b8c0;
--line:#344656;--sidebar:#111c29;--accent:#8de1ca;--accent2:#b1a9ff;--soft:#263f46;
--hero:#23364e;--onhero:#f5faff;--shadow:none;color-scheme:dark}
body[data-campus-theme=system] .primary{color:#13262b}
body[data-campus-theme=system] .good{background:#233e38;color:#a3e1b1}
body[data-campus-theme=system] .warn{background:#453b2b;color:#f3cd89}
body[data-campus-theme=system] .bad{background:#4e3038;color:#ffb2b5}
}
"""


def _by_class(node, name, tag="*"):
    return node.xpath(f".//{tag}[{class_xpath(name)}]")


def _first(node, name, tag="*"):
    return next(iter(_by_class(node, name, tag)), None)


def _set(node, xpath, value):
    item = q(node, xpath)
    if item is not None:
        text(item, str(value) if value is not None and value is not False else "")
    return item


def _element(parent, tag, content=None, **attrs):
    node = etree.SubElement(parent, tag, attrib=attrs)
    if content is not None:
        node.text = str(content)
    return node


def _url(path, **params):
    query = urlencode({key: value for key, value in params.items() if value})
    return f"{path}?{query}" if query else path


def _params():
    return request.httprequest.args


def _number_param(key):
    value = _params().get(key, "")
    return int(value) if 0 < len(value) <= 10 and value.isascii() and value.isdecimal() else None


def _link(node, href, label=None):
    node.tag = "a"
    for attr in ("disabled", "type", "form", "aria-disabled"):
        node.attrib.pop(attr, None)
    node.set("href", href)
    if label is not None:
        node.text = label
    return node


def _disabled(node, reason, label=None):
    if label is not None:
        node.text = label
    node.attrib.pop("href", None)
    node.set("aria-disabled", "true")
    node.set("title", reason)
    if node.tag in ("button", "input"):
        node.set("disabled", "disabled")


def _post_form(parent, action, form_id=None):
    form = _element(parent, "form", method="post", action=action)
    if form_id:
        form.set("id", form_id)
    _element(form, "input", type="hidden", name="csrf_token", value=request.csrf_token())
    return form


def _status(node, value, tone):
    node.set("class", f"tag {tone}")
    text(node, value)


def _metric(node, value, caption):
    _set(node, "./strong", value)
    _set(node, "./small", caption)


def _bar(node, value):
    q(node, "./span").set("style", f"width:{max(0, min(100, value)):g}%")


def _empty(parent, value):
    _element(parent, "p", value, **{"class": "muted"})


def _rebuild(prototypes, rows, binder, empty=None):
    """Replace the mock data with copies of the reference's item structure."""
    prototype = deepcopy(prototypes[0])
    parent = prototypes[0].getparent()
    index = parent.index(prototypes[0])
    for item in prototypes:
        parent.remove(item)
    for row in rows:
        item = deepcopy(prototype)
        binder(item, row)
        parent.insert(index, item)
        index += 1
    if not rows and empty:
        if parent.tag == "tbody":
            row = _element(parent, "tr")
            _element(row, "td", empty, colspan=str(len(prototype)))
        else:
            item = etree.Element("p", attrib={"class": "muted"})
            item.text = empty
            parent.insert(index, item)


def _appearance():
    cookies = request.httprequest.cookies
    mode = cookies.get("atlas_appearance", cookies.get("color_scheme", "system"))
    return mode if mode in ("light", "dark", "system") else "system"


def _campus_page(screen, student, binder, *, term=None, status=200):
    def bind(doc):
        body = q(doc, "//body")
        name = (student.name if student else request.env.user.name) or ""
        for avatar in _by_class(body, "avatar"):
            text(avatar, name.strip()[:1].upper())
        profile = _first(body, "profile")
        _set(profile, "./div/b", name)
        subtitle = f"Оюутан · {student.student_code}" if student and student.student_code else "Миний бүртгэл"
        _set(profile, "./div/small", subtitle).set("data-atlas-live", "1")
        workspace = _set(_first(body, "workspace"), "./div/small", reference_term_label(term.name) if term else "")
        workspace.set("data-atlas-live", "1")
        if term:
            workspace.set("title", term.name)
        for anchor in body.xpath(".//a[@href]"):
            href = NAV.get(anchor.get("href"))
            if href:
                anchor.set("href", href)
                if "active" in anchor.get("class", "").split():
                    anchor.set("aria-current", "page")
        notice = _first(body, "iconbtn")
        _link(notice, NAV["S07.html"]).set("aria-label", "Мэдэгдэл")
        unread_dot = q(notice, "./i")
        if unread_dot is not None:
            notice.remove(unread_dot)
        mode = _appearance()
        if mode == "dark":
            body.set("class", f'{body.get("class")} dark')
        if mode == "system":
            body.set("data-campus-theme", "system")
        _element(q(doc, "//head"), "style", TABS + CONTROLS + SYSTEM_DARK)
        binder(q(doc, "//main"), body)

    return render(screen, bind, status=status)


def _heading(main):
    return _first(main, "heading")


def _short_date(iso):
    day = date.fromisoformat(iso)
    return f"{day.month} сарын {day.day}"


def _range_label(start, end):
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    first_label = _short_date(start)
    last_label = str(last.day) if first.month == last.month and first.year == last.year else _short_date(end)
    if first.year != last.year:
        first_label = f"{first.year} · {first_label}"
    return f"{first_label} – {last_label}, {last.year}"


def _attendance_rate(rows):
    total = sum(row["total"] for row in rows)
    attended = sum(row["present"] + row["late"] for row in rows)
    return f"{100 * attended / total:.1f}%" if total else "—"


def _session_label(row):
    hours = "–".join(filter(None, (row["start"], row["end"])))
    return " · ".join(filter(None, (hours, row["room"], row["kind"])))


def _line(node, title, subtitle, badge=None):
    copy = _first(node, "linecopy")
    _set(copy, "./b", title)
    _set(copy, "./small", subtitle)
    end = _first(node, "lineend")
    if badge:
        _status(_first(end, "tag"), *badge)
    elif end is not None:
        node.remove(end)


def _no_student(main, body, heading=None):
    if heading:
        _set(main, ".//h1", heading)
        bread = _first(body, "bread")
        q(bread, "./span").tail = f" {heading}"
    _link(q(main, ".//button"), f"/web/session/logout?redirect={CAMPUS}")


def _overview(main, body, overview, term, student, attendance, catalog):
    agenda = overview["agenda"]
    today = date.fromisoformat(agenda["today"])
    active_date = f"{_short_date(agenda['today'])}, {WEEKDAYS[today.weekday()]} гараг"
    heading = _heading(main)
    _set(heading, ".//h1", f"Сайн байна уу, {overview['student']['name']}.")
    term_name = term.name if term else ""
    # The reference heading uses a compact season name. The workspace and
    # term detail still expose the full academic period.
    season = term_name.rsplit("оны хичээлийн жилийн ", 1)[-1].capitalize()
    _set(heading, ".//p", " · ".join(filter(None, (active_date, season))))
    _link(q(heading, "./button"), SCHEDULE)

    lead = _first(main, "dashboardlead")
    hero = _first(lead, "hero")
    current_class, next_class = agenda["current_session"], agenda["next_session"]
    visible = current_class or next_class
    if visible:
        status = "ЯВАГДАЖ БУЙ ХИЧЭЭЛ" if current_class else "ДАРААГИЙН ХИЧЭЭЛ"
        text(_first(hero, "eyebrow"), f"{status} · {visible['start']}")
        _set(hero, ".//h2", visible["title"]).set("title", visible["title"])
        class_day = _short_date(visible["date"]) if visible["date"] != agenda["today"] else ""
        _set(hero, ".//p", " · ".join(filter(None, (class_day, _session_label(visible)))))
        agenda_link = _url(SCHEDULE, week=visible["date"], day=visible["date"])
    else:
        text(_first(hero, "eyebrow"), "ДАРААГИЙН ХИЧЭЭЛ")
        _set(hero, ".//h2", "Товлосон хичээл алга")
        _set(hero, ".//p", "Хуваарь болон хичээлийн бүртгэлээ шалгана уу.")
        agenda_link = SCHEDULE
    _link(q(hero, ".//button"), agenda_link)
    text(_first(hero, "hero-foot"), f"FORMULA / {today.year}")

    progress = q(lead, "./section[2]")
    earned, required = overview["credits_earned"], student.program_id.required_credits
    _set(progress, ".//p", term.name if term else overview["student"]["program"])
    _set(progress, ".//strong", f"{overview['gpa']:.2f}")
    _set(progress, ".//div[@class='minirow']/b", f"{earned} / {required}" if required else earned)
    percent = max(0, min(100, 25 * overview["gpa"]))
    _first(progress, "ring").set(
        "style", f"background:conic-gradient(var(--accent) 0 {percent:g}%,var(--line) {percent:g}% 100%)",
    )
    _bar(_first(progress, "bar"), 100 * earned / required if required else 0)

    metrics = _by_class(main, "metric")
    _metric(metrics[0], overview["enrolled_count"], "Идэвхтэй")
    _metric(metrics[1], _attendance_rate(attendance), "Бүртгэгдсэн ирц")
    _metric(metrics[2], overview["pending_count"], "Хянагдаж байна")
    today_card, reminders = _by_class(_first(main, "two"), "card", "section")
    hours = f" · {agenda['today_minutes'] / 60:g} цаг" if agenda["today_minutes"] else ""
    _set(today_card, ".//p", f"{agenda['today_count']} хичээл{hours}")

    def session_line(item, session):
        badge = ("Явагдаж буй", "good") if session == current_class else (
            ("Дараагийн", "good") if session == next_class else ("Өнөөдөр", "neutral")
        )
        _line(item, session["title"], _session_label(session), badge)

    _rebuild(_by_class(today_card, "lineitem"), agenda["today_sessions"], session_line, "Өнөөдөр хичээлгүй.")

    pending, registration, transcript = _by_class(reminders, "lineitem")
    notices = (
        (pending, overview["pending_count"], "Дүнгийн хүсэлт хянагдаж байна",
         f"{overview['pending_count']} хүсэлт", NAV["S06.html"]),
        (registration, catalog["window_open"], "Хичээл сонголт нээлттэй",
         (catalog["term"] or {}).get("registration_end", ""), REGISTER),
        (transcript, overview["transcript_ready"], "Транскрипт",
         "Татаж авах боломжтой", TRANSCRIPT),
    )
    for item, show, title, subtitle, href in notices:
        if show:
            _set(item, ".//b", title)
            _set(item, ".//small", subtitle)
            _link(item, href).set("class", "lineitem campus-line-link")
        else:
            reminders.remove(item)
    if not any(row[1] for row in notices):
        _empty(reminders, "Одоогоор анхаарах зүйл алга.")


def _schedule(main, body, data):
    start, end = data["week_start"], data["week_end"]
    heading = _heading(main)
    _set(heading, ".//p", _range_label(start, end))
    today_link = q(heading, "./button")
    nav = etree.Element("div", attrib={"class": "campus-week-nav", "aria-label": "Долоо хоног сонгох"})
    heading.replace(today_link, nav)
    for label, title, key in (("‹", "Өмнөх долоо хоног", "prev_week"),
                              ("›", "Дараагийн долоо хоног", "next_week")):
        _element(nav, "a", label, href=_url(SCHEDULE, week=data[key]),
                 **{"class": "btn secondary campus-week-arrow", "aria-label": title})
        if key == "prev_week":
            nav.append(_link(today_link, SCHEDULE))
    if not data["has_sessions"]:
        _set(main, ".//h3", _range_label(start, end))
        _link(q(main, ".//section//button"), REGISTER)
        return

    days = data["days"]
    by_date = {day["date"]: day for day in days}
    selected = by_date.get(_params().get("day"))
    default = next((day for day in days if day["is_today"]), None)
    default = default or next(day for day in days if day["sessions"])
    _set(main, ".//section/div[1]//p", "Улаанбаатарын цагийн бүс" if data["timezone"] in (
        "Asia/Ulaanbaatar", "Asia/Ulan_Bator"
    ) else data["timezone"])
    week_tab, day_tab = _by_class(main, "tabs")[0].xpath("./button")
    _link(week_tab, _url(SCHEDULE, week=start)).set("class", "" if selected else "selected")
    _link(day_tab, _url(SCHEDULE, week=start, day=default["date"])).set("class", "selected" if selected else "")

    calendar = _first(main, "calendar")
    empty_cell = deepcopy(calendar[0])
    day_view = deepcopy(_first(calendar, "day"))
    time_view = deepcopy(_first(calendar, "cal-time"))
    cell_view = deepcopy(_first(calendar, "cal-cell"))
    event_view = deepcopy(_first(calendar, "event"))
    for child in list(calendar):
        calendar.remove(child)

    if selected:
        selector = _element(_first(main, "tabs"), "span", **{"class": "campus-week-nav"})
        for day in days:
            href = _url(SCHEDULE, week=start, day=day["date"])
            attrs = {"href": href, "aria-label": _short_date(day["date"])}
            if day is selected:
                attrs.update({"class": "selected", "aria-current": "date"})
            _element(selector, "a", day["label"], **attrs)
    else:
        visible = days if any(day["sessions"] for day in days[5:]) else days[:5]
        if len(visible) > 5:
            calendar.set("style", f"grid-template-columns:66px repeat({len(visible)},minmax(0,1fr))")
        calendar.append(empty_cell)
        for day in visible:
            header = deepcopy(day_view)
            when = date.fromisoformat(day["date"])
            _set(header, "./small", WEEKDAYS[when.weekday()])
            _set(header, "./b", when.day)
            if day["is_today"]:
                header.set("aria-current", "date")
            calendar.append(header)

        slots = defaultdict(list)
        for day in visible:
            for entry in day["sessions"]:
                slots[(entry["start"], day["date"])].append(entry)
        palette = {}
        for start_time in sorted({slot[0] for slot in slots}):
            label = deepcopy(time_view)
            text(label, start_time)
            calendar.append(label)
            for day in visible:
                cell = deepcopy(cell_view)
                for child in list(cell):
                    cell.remove(child)
                for entry in slots[(start_time, day["date"])]:
                    event = deepcopy(event_view)
                    color = palette.setdefault(entry["course_code"], len(palette) % 3)
                    event.set("class", f"event event{color}")
                    _set(event, "./small", entry["course_code"])
                    _set(event, "./b", entry["title"])
                    _set(event, "./span", entry["room"])
                    cell.append(event)
                calendar.append(cell)

    agenda = _first(main, "mobileagenda")
    if selected:
        calendar.set("hidden", "hidden")
        agenda.set("style", "display:block")
    agenda_day = selected or default
    entries = [(agenda_day, entry) for entry in agenda_day["sessions"]]

    def session_line(item, pair):
        day, entry = pair
        details = " · ".join(filter(None, ("–".join(filter(None, (entry["start"], entry["end"]))), entry["room"])))
        if day["is_today"]:
            _line(item, entry["title"], details, ("Өнөөдөр", "good"))
        else:
            _line(item, entry["title"], details, (_short_date(day["date"]), "good"))

    original = _by_class(agenda, "lineitem")
    _rebuild(original, entries, session_line, "Энэ өдөр хичээлгүй.")
    if not selected:
        body.set("data-atlas-week-summary", "")
        rest = [day for day in days if day is not agenda_day and day["sessions"]]
        more = _element(agenda, "details", **{"class": "campus-mobile-rest"})
        _element(more, "summary", "Долоо хоногийн бусад өдөр")
        for day in rest:
            date_link = _url(SCHEDULE, week=start, day=day["date"])
            _element(more, "a", f"{_short_date(day['date'])} · {len(day['sessions'])} хичээл",
                     href=date_link, **{"class": "lineitem campus-line-link"})
        mobile_weeks = _element(more, "div", **{"class": "campus-mobile-week"})
        for key, label in (("prev_week", "Өмнөх долоо хоног"), ("next_week", "Дараагийн долоо хоног")):
            _element(mobile_weeks, "a", label, href=_url(SCHEDULE, week=data[key]))


def _labelled_select(parent, name, label, options, selected, css):
    select = _element(parent, "select", name=name, **{"class": css, "aria-label": label})
    for key, title in options:
        option = _element(select, "option", title, value=str(key))
        if str(key) == selected:
            option.set("selected", "selected")
    return select


def _filters(main, action, search, config, **hidden):
    original = _first(main, "filters")
    form = etree.Element("form", attrib={"class": "filters", "method": "get", "action": action})
    original.getparent().replace(original, form)
    search_box = _first(original, "search")
    old_label = q(search_box, "./span")
    search_box.remove(old_label)
    submit = _element(search_box, "button", type="submit", **{"aria-label": "Хайж, шүүлтүүр хэрэгжүүлэх"})
    icon = q(search_box, "./svg")
    if icon is not None:
        submit.append(icon)
    _element(search_box, "input", type="search", name="q", placeholder="Хайх...", value=search,
             maxlength="120", **{"aria-label": "Хайх"})
    form.append(search_box)
    for control, (name, label, options, selected) in zip(_by_class(original, "filter"), config):
        choices = [("", label), *options]
        select = _labelled_select(control, name, label, choices, selected, "")
        control.remove(select)
        form.append(bind_reference_filter(control, select, next((title for key, title in choices if str(key) == selected), label)))
    for key, value in hidden.items():
        if value:
            _element(form, "input", type="hidden", name=key, value=value)


def _grade_tone(state):
    return {
        "completed": "good", "enrolled": "neutral", "dropped": "bad",
        "submitted": "warn", "approved": "good", "rejected": "bad",
    }.get(state, "neutral")


def _grades(main, body, rows, student, term, term_ids, flash):
    heading = _heading(main)
    _set(heading, ".//p", term.name if term else "Бүх улирал")
    _link(q(heading, "./button"), TRANSCRIPT)
    if flash:
        _notice(main, flash["text"], "good" if flash["type"] == "success" else "bad")
    all_terms = _params().get("scope") == "all"
    current, all_tab = _first(main, "tabs").xpath("./button")
    _link(current, GRADES).set("class", "" if all_terms else "selected")
    _link(all_tab, _url(GRADES, scope="all")).set("class", "selected" if all_terms else "")

    enrolled = [row for row in rows if not term or row["id"] in term_ids]
    metrics = _by_class(main, "metric")
    required = student.program_id.required_credits
    _metric(metrics[0], f"{student.gpa:.2f}", "4.00-оос")
    _metric(metrics[1], student.credits_earned, f"{required} кредитээс" if required else "Цуглуулсан кредит")
    _metric(metrics[2], sum(row["reg_state"] == "enrolled" for row in enrolled),
            "Энэ улирал" if term else "Идэвхтэй бүртгэл")

    eligible = rows if all_terms else enrolled
    search = _params().get("q", "")[:120].strip()
    course, state = _params().get("course", ""), _params().get("state", "")
    courses = sorted({(row["course_code"], row["course"]) for row in eligible})
    states = sorted({(row["reg_state"], row["reg_state_label"]) for row in eligible})
    _filters(main, GRADES, search, [
        ("course", "Бүх хичээл", courses, course), ("state", "Бүх төлөв", states, state),
    ], scope="all" if all_terms else None)
    visible = [
        row for row in eligible
        if (not course or row["course_code"] == course)
        and (not state or row["reg_state"] == state)
        and search.casefold() in f"{row['course']} {row['course_code']} {row['term']}".casefold()
    ]

    def grade_row(item, row):
        label = row["course_code"]
        if all_terms and row["term"]:
            label = f"{label} · {row['term']}"
        _set(item, "./td[1]/b", row["course"])
        _set(item, "./td[1]/small", label)
        _set(item, "./td[2]", row["credits"])
        score = row["score"]
        _set(item, "./td[3]/b", f"{score:g}" if score is not False else "—")
        _set(item, "./td[4]", row["letter_grade"] or "—")
        _status(_first(item, "tag"), row["reg_state_label"], _grade_tone(row["reg_state"]))
        if row["can_drop"]:
            _element(q(item, "./td[5]"), "a", "Хасах", href=_url(REGISTER, drop=row["id"]),
                     **{"class": "campus-subtle", "style": "margin-inline-start:8px"})

    _rebuild(main.xpath(".//tbody/tr"), visible, grade_row, "Хичээлийн бүртгэл олдсонгүй.")


def _attendance(main, body, rows, history, course):
    total = sum(row["total"] for row in rows)
    metrics = _by_class(main, "metric")
    attendance_score = _attendance_rate(rows)
    if attendance_score.endswith(".0%"):
        attendance_score = attendance_score.replace(".0%", "%")
    _metric(metrics[0], attendance_score, "Энэ улирал")
    _metric(metrics[1], sum(row["present"] for row in rows), f"{total} удаагаас")
    _metric(metrics[2], sum(row["absent"] for row in rows), "Бүртгэгдсэн")
    progress = _by_class(main, "progressrow")
    progress_group = progress[0].getparent()

    def progress_row(item, row):
        head = q(item, "./div[1]")
        option = _set(head, "./b", row["offering"])
        _link(option, _url(NAV["S04.html"], course=row["course_code"])).set("class", "campus-line-link")
        _set(head, "./small", row["course_code"])
        rate = row["rate"]
        _bar(_first(item, "bar"), rate or 0)
        _set(item, "./strong", f"{rate:g}%" if row["total"] else "—")

    ordered = sorted(rows, key=lambda row: (not row["total"], row["course_code"]))
    _rebuild(progress, ordered[:len(progress)], progress_row, "Ирцийн бүртгэл алга.")
    if len(ordered) > len(progress):
        details = _element(progress_group, "details", **{"class": "atlas-attendance-additional"})
        _element(details, "summary", "Бусад хичээл")
        cardhead = _first(progress_group, "cardhead")
        if cardhead is not None:
            cardhead.append(details)
        extra = _element(details, "div", **{"class": "atlas-attendance-extra"})
        for row in ordered[len(progress):]:
            line = deepcopy(progress[0])
            progress_row(line, row)
            extra.append(line)
    if course:
        _element(_heading(main), "a", "Бүх хичээл", href=NAV["S04.html"], **{"class": "btn secondary"})

    def history_row(item, record):
        session = record.session_id
        day = local_date(record, session.start)
        _set(item, "./td[1]", day.strftime("%m.%d")).set("title", day.isoformat())
        _set(item, "./td[2]", session.offering_id.course_id.name)
        tone = {"present": "good", "late": "warn", "absent": "bad"}.get(record.status, "neutral")
        _status(_first(item, "tag"), selection_label(record, "status"), tone)

    history_slots = main.xpath(".//tbody/tr")
    _rebuild(history_slots, history[:len(history_slots)], history_row, "Сүүлийн ирцийн бүртгэл алга.")
    if len(history) > len(history_slots):
        history_table = q(main, ".//table")
        context = _params()
        params = {"course": course, "history": "1"}
        if context.get("history") == "1":
            for record in history[len(history_slots):]:
                row = deepcopy(history_slots[0])
                history_row(row, record)
                q(history_table, "./tbody").append(row)
            params.pop("history")
        link = etree.Element("a", href=_url(NAV["S04.html"], **params), attrib={"class": "campus-subtle"})
        text(link, "Сүүлийн бүртгэл" if context.get("history") == "1" else "Дэлгэрэнгүй түүх")
        history_table.getparent().addnext(link)


def _notice(main, message, tone, title=None):
    notice = _first(main, "notice")
    if notice is None:
        notice = etree.Element("div", attrib={"class": f"notice {tone}"})
        details = _element(notice, "div")
        _element(details, "p", message)
        if title:
            details.insert(0, etree.Element("b"))
            details[0].text = title
        heading = _heading(main)
        heading.addnext(notice)
    else:
        _set(notice, "./div/p", message)
        if title:
            _set(notice, "./div/b", title)
    notice.set("role", "alert" if tone == "bad" else "status")
    return notice


def _registration(main, body, catalog, term, programs, flash, confirmation, unavailable):
    heading = _heading(main)
    if term:
        start, end = term.registration_start, term.registration_end
        if start.year == end.year and start.month == end.month:
            window = f"{start.month} сарын {start.day}–{end.day}"
        else:
            window = _range_label(start.isoformat(), end.isoformat())
        label = "Бүртгэлийн хугацаа" if catalog["window_open"] else "Бүртгэл хаалттай"
        _set(heading, ".//p", f"{label} · {window}")
    else:
        _set(heading, ".//p", "Нээлттэй улирал алга.")
    _link(q(heading, "./button"), GRADES)
    if flash:
        success = flash["type"] == "success"
        code = flash.get("course_code")
        message = f"{code} хичээл таны хуваарьт нэмэгдлээ." if success and code else flash["text"]
        notice = _notice(main, message, "good" if success else "bad")
        if success:
            detail = q(notice, "./div/p")
            text(detail, "")
            _element(detail, "a", message, href=SCHEDULE, **{"class": "campus-line-link", "title": "Хуваарь харах"})
    elif unavailable:
        _notice(main, unavailable, "bad")

    search = _params().get("q", "")[:120].strip()
    credits, program = _params().get("credits", ""), _params().get("program", "")
    available_credits = [(value, f"{value} кредит") for value in sorted({
        item["credits"] for item in catalog["offerings"]
    })]
    available_programs = sorted(set(programs.values()), key=lambda pair: pair[1])
    _filters(main, REGISTER, search, [
        ("program", "Хөтөлбөр", available_programs, program),
        ("credits", "Кредит", available_credits, credits),
    ])
    active_filters = {"q": search, "credits": credits, "program": program}
    course_rows = []
    for row in catalog["offerings"]:
        program_id = programs.get(row["id"], (None, ""))[0]
        if ((not credits or str(row["credits"]) == credits)
            and (not program or str(program_id) == program)
            and search.casefold() in f"{row['course_code']} {row['course']} {row['lecturer']}".casefold()
        ):
            course_rows.append(row)

    def course_card(item, row):
        _set(item, ".//span[@class='coursecode']", row["course_code"])
        _set(item, "./h3", row["course"]).set("title", row["course"])
        room = row.get("room")
        details = _set(item, "./p[1]", " · ".join(filter(None, (f"{row['credits']} кредит", room or row["lecturer"]))))
        if room and row["lecturer"]:
            details.set("title", f"{room} · {row['lecturer']}")
        cap = row["capacity"]
        taken = cap - row["seats_left"] if cap else 0
        _set(item, "./p[2]/b", f"{taken} / {cap}" if cap else "—")
        _bar(_first(item, "bar"), 100 * taken / cap if cap else 0)
        button = q(item, "./button")
        if row["can_register"]:
            label, tone = "Нээлттэй", "good"
            _link(button, _url(REGISTER, confirm=row["id"], page=page if page > 1 else None, **active_filters))
        else:
            if row["registered"]:
                label, tone = "Бүртгэгдсэн", "neutral"
            elif row["seats_left"] <= 0:
                label, tone = "Суудал дүүрсэн", "bad"
            else:
                label, tone = "Хаалттай", "neutral"
            _disabled(button, label, label)
        _status(_first(item, "tag"), label, tone)

    # The ZIP uses four catalog cards per view. Keep that layout while still
    # giving larger real catalogs an explicit, URL-addressable next page.
    cards = _by_class(main, "course")
    grid = cards[0].getparent()
    per_page = len(cards)
    last = max(1, (len(course_rows) + per_page - 1) // per_page)
    page = min(max(_number_param("page") or 1, 1), last)
    start = (page - 1) * per_page
    _rebuild(cards, course_rows[start:start + per_page], course_card, "Тохирох нээлттэй хичээл олдсонгүй.")
    if last > 1:
        pager = _element(_first(grid.getparent(), "cardhead"), "nav",
                         **{"class": "campus-catalog-pager", "aria-label": "Хичээл сонголтын хуудас"})
        if page > 1:
            _element(pager, "a", "← Өмнөх", href=_url(REGISTER, page=page - 1, **active_filters), rel="prev")
        _element(pager, "span", f"{page} / {last}", **{"aria-current": "page"})
        if page < last:
            _element(pager, "a", "Дараах →", href=_url(REGISTER, page=page + 1, **active_filters), rel="next")
    if confirmation:
        dropping, row = confirmation
        dialog = _first(main, "dialog")
        dialog.set("role", "dialog")
        dialog.set("aria-modal", "true")
        dialog.set("aria-labelledby", "campus-registration-confirm")
        title = _set(dialog, "./h2", "Хичээлээс хасах уу?" if dropping else "Хичээлд бүртгүүлэх үү?")
        title.set("id", "campus-registration-confirm")
        title.set("tabindex", "-1")
        _set(dialog, "./p", (
            f"{row['course_code']} · {row['course']} · {row['credits']} кредит. "
            "Сервер бүртгэлийн нөхцөлийг шалгана."
        ))
        scrim = dialog.getparent()
        for background in [*q(body, "./div").xpath("./aside"), *_by_class(body, "topbar"),
                           *_by_class(body, "bottomnav"), *(child for child in main if child is not scrim)]:
            background.set("inert", "inert")
        buttons = q(dialog, "./div[@class='rowbetween']")
        cancel, approve = buttons.xpath("./button")
        return_to = _url(REGISTER, page=page if page > 1 else None, **active_filters)
        _link(cancel, GRADES if dropping else return_to).set("data-atlas-dialog-cancel", "")
        buttons.remove(approve)
        action = f"{CAMPUS}/drop/{row['id']}" if dropping else f"{REGISTER}/{row['id']}"
        form = _post_form(buttons, action if dropping else _url(action, page=page if page > 1 else None, **active_filters))
        approve.set("type", "submit")
        form.append(approve)


def _requests(main, body, rows):
    selected = _number_param("request")
    current = next((row for row in rows if row["id"] == selected), None)
    current = current or next((row for row in rows if row["state"] == "submitted"), None)
    current = current or (rows[0] if rows else None)
    timeline = _first(main, "timeline")
    line = _first(main, "lineitem")
    if not current:
        card = line.getparent()
        card.remove(line)
        card.remove(timeline)
        _empty(card, "Дүнгийн өөрчлөлтийн хүсэлт алга.")
    else:
        _line(line, current["offering"], current["name"],
              (current["state_label"], _grade_tone(current["state"])))
        decision = current["state"] in ("approved", "rejected")
        submitted, review, result = timeline
        submitted.set("class", "done" if current["submitted_at"] else "")
        _set(submitted, "./small", current["submitted_at"] or "—")
        review.set("class", "done" if decision else "current" if current["state"] == "submitted" else "")
        _set(review, "./small", "Сургалтын алба" if current["submitted_at"] else "—")
        result.set("class", "done" if decision else "")
        _set(result, "./b", current["state_label"] if decision else "Шийдвэр")
        _set(result, "./small", current["decided_at"] if decision else "Хүлээгдэж байна")

    def request_row(item, row):
        cell = _set(item, "./td[1]", "")
        _element(cell, "a", row["name"], href=_url(NAV["S06.html"], request=row["id"]),
                 **{"class": "campus-line-link"})
        _set(item, "./td[2]", row["offering"])
        _status(_first(item, "tag"), row["state_label"], _grade_tone(row["state"]))

    _rebuild(main.xpath(".//tbody/tr"), [row for row in rows if row is not current], request_row,
             "Өөр хүсэлт алга.")


def _notifications(main, body, rows):
    all_tab, unread_tab = _first(main, "tabs").xpath("./button")
    _link(all_tab, NAV["S07.html"])
    _disabled(unread_tab, "Уншсан эсэхийг энэ портал бүртгэдэггүй.")
    selected = _number_param("message")
    prototypes = _by_class(main, "lineitem")
    arrow = deepcopy(_first(prototypes[-1], "lineend"))

    def message_item(item, row):
        title = row["subject"] or "Сургалтын мэдэгдэл"
        _line(item, title, row["date"], None)
        head = q(item, ".//div[@class='linecopy']/b")
        expanded = selected == row["id"]
        _link(head, NAV["S07.html"] if expanded else _url(NAV["S07.html"], message=row["id"]))
        head.set("class", "campus-line-link")
        head.set("aria-expanded", str(expanded).lower())
        if expanded and row["body"]:
            note = _element(head.getparent(), "p", row["body"], **{"class": "campus-subtle"})
            note.set("style", "white-space:pre-wrap")
        elif row["body"]:
            item.append(deepcopy(arrow))

    _rebuild(prototypes, rows, message_item, "Мэдэгдэл алга.")


def _transcript(main, body, student, enrollments):
    _link(q(_heading(main), "./button"), PDF).set("download", "download")
    paper = _first(main, "paper")
    _set(paper, "./p", " · ".join(filter(None, (student.name, student.student_code, student.program_id.name))))
    _set(paper, "./h3", f"Голч дүн: {student.gpa:.2f}")
    _set(paper, "./small", "Албан ёсны тайланг PDF хэлбэрээр татна уу.")

    def transcript_row(item, enrollment):
        _set(item, "./td[1]", enrollment.offering_id.course_id.name)
        _set(item, "./td[2]", enrollment.credits)
        _set(item, "./td[3]", enrollment.letter_grade or "—")

    _rebuild(paper.xpath(".//tbody/tr"), enrollments, transcript_row, "Транскриптийн бүртгэл алга.")


def _settings(main, body, student):
    form_id = "campus-appearance-form"
    heading = _heading(main)
    form = _post_form(heading, SETTINGS, form_id)
    form.set("style", "display:contents")
    mode = _appearance()
    for theme, tile in zip(("light", "dark", "system"), _by_class(main, "themechoice")):
        tile.tag = "label"
        tile.set("class", "themechoice chosen" if theme == mode else "themechoice")
        radio = _element(tile, "input", type="radio", name="appearance", value=theme, form=form_id)
        if theme == mode:
            radio.set("checked", "checked")
    save = q(heading, "./button")
    save.set("type", "submit")
    form.append(save)
    first, second = _by_class(main, "card", "section")
    density = q(first, ".//input[not(@type)]")
    _disabled(density, "Харагдацын нягтралыг өөрчлөх боломжгүй.")
    _first(first, "swatches").set("title", "Акцент өнгө одоогоор тохируулах боломжгүй.")
    lines = _by_class(main, "toggleline")
    for line in lines[:3]:
        switch = _first(line, "switch")
        switch.set("class", "switch")
        _disabled(switch, "Энэ тохиргоог порталаас өөрчлөх боломжгүй.")
        _set(line, ".//small", "Порталын тохиргоо байхгүй")
    language = request.env.user.lang
    _set(lines[-1], ".//small", "Монгол" if language and language.startswith("mn") else language)
    _disabled(_first(lines[-1], "switch"), "Хэлийг бүртгэлийн тохиргооноос өөрчилнө.")
    name = q(second, ".//input")
    name.set("value", student.name or request.env.user.name or "")
    name.set("readonly", "readonly")
    _element(second, "a", "Бүртгэлийн аюулгүй байдал →", href="/my/security",
             **{"class": "campus-line-link"})


def _more(main, body):
    for anchor in body.xpath(".//a[@aria-current='page']"):
        anchor.attrib.pop("aria-current", None)
        anchor.set("class", " ".join(token for token in anchor.get("class", "").split() if token != "active"))
        marker = q(anchor, "./i")
        if marker is not None:
            anchor.remove(marker)
    current = q(_first(body, "bottomnav"), "./a[last()]")
    current.set("class", "active")
    current.set("aria-current", "page")
    q(_first(body, "bread"), "./span").tail = " Бусад"
    _link(q(main, ".//a[@href='P01.html']"), LEARNING)
    finance = q(main, ".//a[@href='P02.html']")
    if "formula.campus.tuition" in request.env and request.env.user.has_group("base.group_portal"):
        _link(finance, FINANCE)
    else:
        _disabled(finance, "Санхүүгийн портал энэ бүртгэлд боломжгүй.")


def _learning(main, body):
    _set(_heading(main), ".//p", "Энэ порталд Moodle-ийн даалгавар, материалын эх сурвалж тохируулаагүй.")
    assignments, materials = _by_class(main, "card", "section")
    for card, message in (
        (assignments, "Холбогдсон даалгаврын эх сурвалж алга."),
        (materials, "Холбогдсон сургалтын материалын эх сурвалж алга."),
    ):
        for item in _by_class(card, "lineitem"):
            card.remove(item)
        _empty(card, message)


def _finance(main, body, rows, notice, student):
    _set(_heading(main), ".//p", "Миний сургалтын төлбөр, тэтгэлэг, нэхэмжлэх")
    if notice:
        _notice(main, notice, "warn")
    prototype = _first(main, "card", "section")
    if not rows:
        _set(prototype, ".//h2", "Төлбөрийн бүртгэл хараахан үүсээгүй")
        _set(prototype, ".//p", "Таны бүртгэлд сургалтын төлбөрийн мэдээлэл алга.")
        _link(q(prototype, ".//button"), MORE if student else "/my/home", "Миний портал")
        return

    main.remove(prototype)
    for row in rows:
        card = deepcopy(prototype)
        _set(card, ".//h3", row["term"] or "Сургалтын төлбөр")
        summary = _first(card, "blank")
        card.remove(summary)
        if row["company"]:
            _empty(card, row["company"])
        invoice = row.get("invoice")
        fields = [
            ("Төлбөрийн тариф", row["tuition"]),
            ("Тэтгэлгийн дүн", row["award"]),
            ("Тэтгэлгийн төлөв", row["scholarship"]),
        ]
        if invoice:
            fields.extend((
                ("Нэхэмжлэхийн дугаар", invoice["name"]),
                ("Нэхэмжлэхийн дүн", invoice["total"]),
                ("Төлөх үлдэгдэл", invoice["balance"]),
                ("Төлбөрийн төлөв", invoice["payment"]),
                ("Төлөх хугацаа", invoice["due"]),
            ))
        else:
            fields.append(("Нэхэмжлэх", "Одоогоор харах боломжгүй" if row["is_issued"] else "Үүсээгүй"))
        for label, value in fields:
            if value:
                item = _element(card, "div", **{"class": "minirow"})
                _element(item, "span", label)
                _element(item, "b", value)
        if row["can_apply"]:
            form = _post_form(card, f"{FINANCE}/{row['id']}/scholarship")
            form.set("style", "margin-top:12px")
            label = _element(form, "label", **{"class": "formfield"})
            _element(label, "span", "Тэтгэлэг хүсэх шалтгаан")
            _element(label, "textarea", name="note", rows="2", required="required", maxlength="1000")
            submit = deepcopy(q(summary, ".//button"))
            submit.text = "Тэтгэлэг хүсэх"
            submit.set("type", "submit")
            form.append(submit)
        main.append(card)


def _incident(main, body, values, error, receipt, reports):
    if receipt:
        _notice(main, f"{receipt} · Илгээсэн мэдээллийн дугаарыг хадгална уу.", "good")
    if error:
        _notice(main, error, "bad", "Мэдээллийг шалгана уу.")

    intake, history = _by_class(main, "card", "section")
    name, description = _by_class(intake, "formfield")
    submit = q(intake, "./button")
    form = _post_form(intake, INCIDENTS)
    form.append(name)
    title = q(name, "./input")
    for key, value in {
        "name": "name", "value": values.get("name", ""), "required": "required",
        "minlength": "4", "maxlength": "120",
    }.items():
        title.set(key, value)
    form.append(description)
    details = q(description, "./textarea")
    text(details, values.get("description", ""))
    for key, value in {
        "name": "description", "required": "required", "minlength": "12", "maxlength": "4000",
    }.items():
        details.set(key, value)
    form.append(submit)
    submit.set("type", "submit")
    if values.get("category", "other") not in dict(CATEGORIES):
        category = _element(form, "label", **{"class": "formfield"})
        submit.addprevious(category)
        _element(category, "span", "Ангилал")
        choice = _labelled_select(category, "category", "Ангилал", [("", "Ангилал сонгох"), *CATEGORIES],
                                 values.get("category", ""), "")
        choice.set("required", "required")

    def report_row(item, report):
        state = report["state"]
        tone = {"investigate": "warn", "resolve": "good", "close": "neutral"}.get(state, "good")
        _line(item, report["code"], report["name"], (STATUS.get(state, state), tone))

    recent = _by_class(history, "lineitem")
    _rebuild(recent, reports[:len(recent)], report_row, "Одоогоор мэдээлсэн зөрчил алга.")
    if len(reports) > len(recent):
        more = _element(history, "details", **{"class": "atlas-incident-history"})
        _element(more, "summary", "Өмнөх мэдээллүүд")
        for report in reports[len(recent):]:
            row = deepcopy(recent[0])
            report_row(row, report)
            more.append(row)


def _mobile_screen(screen):
    client = request.httprequest
    mobile = (client.args.get("layout") == "mobile" or client.headers.get("Sec-CH-UA-Mobile") == "?1"
              or "mobile" in client.headers.get("User-Agent", "").lower())
    return f"{screen}M" if mobile else screen


class AtlasCampusStudent(CampusPortalStudent):
    """Keep the original Campus routes and service methods, including enrolment writes."""

    @http.route()
    def campus_register_post(self, offering_id, **post):
        super().campus_register_post(offering_id, **post)
        args = _params()
        return request.redirect(_url(
            REGISTER, page=_number_param("page"), q=args.get("q", "")[:120],
            program=_number_param("program"), credits=_number_param("credits"),
        ), code=303)

    @http.route()
    def home(self, **kwargs):
        if kwargs.get("atlas_native") != "1":
            user = request.env.user
            if user.has_group("campus_university.group_campus_student"):
                return request.redirect(CAMPUS, code=303)
            if user.has_group("campus_university.group_campus_lecturer"):
                return request.redirect("/campus/teacher", code=303)
        return super().home(**kwargs)

    def _campus_render(self, template, page, **values):
        pages = {
            "overview": ("S01", "Миний өдөр"),
            "schedule": ("S02", "Хичээлийн хуваарь"),
            "grades": ("S03", "Хичээл ба дүн"),
            "attendance": ("S04", "Ирцийн мэдээлэл"),
            "register": ("S05", "Хичээл сонголт"),
            "requests": ("S06", "Миний хүсэлтүүд"),
            "notifications": ("S07", "Мэдэгдлийн төв"),
            "settings": ("S10", "Тохиргоо"),
        }
        if page not in pages:
            return super()._campus_render(template, page, **values)

        service = request.env[SERVICE]
        student = service._own_student()
        flash = request.session.pop("campus_flash", None)
        screen, heading = pages[page]
        if not student:
            return _campus_page("S11", student, lambda main, body: _no_student(main, body, heading))

        term = open_term(request.env)
        rows = values.get("rows", [])
        view = _params().get("view")
        if page == "overview":
            if view == "more":
                return self.campus_more()
            attendance = service.get_attendance()
            catalog = service.get_registration_catalog()
            screen = _mobile_screen(screen)

            def binder(main, body):
                _overview(main, body, values["overview"], term, student, attendance, catalog)
        elif page == "schedule":
            data = values["data"]
            screen = _mobile_screen(screen) if data["has_sessions"] else "S12"

            def binder(main, body):
                _schedule(main, body, data)
        elif page == "grades":
            if view == "transcript":
                return self.campus_transcript_page()
            enrollments = service._own_enrollments(student)
            term_ids = set(enrollments.filtered(lambda enrollment: enrollment.offering_id.term_id == term).ids)

            def binder(main, body):
                _grades(main, body, rows, student, term, term_ids, flash)
        elif page == "attendance":
            course = _params().get("course", "")
            domain = [("student_id", "=", student.id)]
            if course:
                rows = [row for row in rows if row["course_code"] == course]
                domain.append(("enrollment_id.offering_id.course_id.code", "=", course))
            history = request.env["campus.attendance"].search(domain, order="recorded_at desc, id desc", limit=20)

            def binder(main, body):
                _attendance(main, body, rows, history, course)
        elif page == "register":
            catalog = values["catalog"]
            catalog_term = request.env["campus.academic.term"].browse((catalog["term"] or {}).get("id"))
            offerings = catalog["offerings"]
            records = request.env["campus.offering"].search([("id", "in", [item["id"] for item in offerings])])
            programs = {record.id: (record.course_id.program_id.id, record.course_id.program_id.name)
                        for record in records}
            dropping = "drop" in _params()
            unavailable = None
            confirmation = None
            if dropping:
                record_id = _number_param("drop")
                droppable = next((row for row in service.get_enrollments() if row["id"] == record_id
                                  and row["can_drop"]), None)
                if droppable:
                    confirmation = (True, droppable)
                else:
                    unavailable = "Энэ хичээлийн бүртгэлийг хасах боломжгүй байна."
            elif "confirm" in _params():
                record_id = _number_param("confirm")
                offering = next((row for row in offerings if row["id"] == record_id and row["can_register"]), None)
                if offering:
                    confirmation = (False, offering)
                else:
                    unavailable = "Энэ хичээлд бүртгүүлэх боломжгүй байна."
            if flash:
                confirmation = None
                screen = "S05B" if flash["type"] == "success" else "S05C"
            elif confirmation:
                screen = "S05A"
            elif unavailable:
                screen = "S05C"

            def binder(main, body):
                _registration(main, body, catalog, catalog_term, programs, flash, confirmation, unavailable)
        elif page == "requests":
            def binder(main, body):
                _requests(main, body, rows)
        elif page == "notifications":
            def binder(main, body):
                _notifications(main, body, rows)
        else:
            screen = _mobile_screen(screen)

            def binder(main, body):
                _settings(main, body, student)

        return _campus_page(screen, student, binder, term=term)

    @http.route(TRANSCRIPT, type="http", auth="user", website=True, methods=["GET"])
    def campus_transcript_page(self, **kw):
        service = request.env[SERVICE]
        student = service._own_student()
        if not student:
            return request.not_found()
        enrollments = service._own_enrollments(student).filtered(lambda row: row.reg_state != "dropped")
        return _campus_page("S08", student, lambda main, body: _transcript(
            main, body, student, enrollments
        ), term=open_term(request.env))

    @http.route(MORE, type="http", auth="user", website=True, methods=["GET"])
    def campus_more(self, **kw):
        student = request.env[SERVICE]._own_student()
        if not student:
            return _campus_page("S11", student, _no_student)
        return _campus_page("S13M", student, _more, term=open_term(request.env))

    @http.route(LEARNING, type="http", auth="user", website=True, methods=["GET"])
    def campus_learning(self, **kw):
        student = request.env[SERVICE]._own_student()
        if not student:
            return request.not_found()
        return _campus_page("P01", student, _learning, term=open_term(request.env))

    @http.route(methods=["GET", "POST"], csrf=True)
    def campus_settings(self, **kw):
        if request.httprequest.method == "GET":
            return super().campus_settings(**kw)
        if not request.env[SERVICE]._own_student():
            return request.not_found()
        mode = request.httprequest.form.get("appearance")
        if mode not in ("light", "dark", "system"):
            return request.make_response("Харагдацын тохиргоог шалгана уу.", status=400)
        response = request.redirect(SETTINGS, code=303)
        secure = request.httprequest.scheme == "https"
        response.set_cookie("atlas_appearance", mode, max_age=31536000, samesite="Lax", secure=secure)
        if mode == "system":
            response.delete_cookie("color_scheme")
        else:
            response.set_cookie("color_scheme", mode, max_age=31536000, samesite="Lax", secure=secure)
        return response


class AtlasCampusIncidentPortal(CampusIncidentPortal):
    """Render the student and lecturer screens through the existing incident routes."""

    @http.route()
    def submit_incident(self, **post):
        # The student/lecturer reference form collects title and description.
        # Use the model's 'other' triage category when the reporter did not specify one.
        post.setdefault("category", "other")
        return super().submit_incident(**post)

    def _page(self, role, values=None, error=None, status=200):
        if role not in ("student", "faculty", "teacher"):
            return super()._page(role, values=values, error=error, status=status)

        reports = request.env["isms.incident"].sudo().search_read(
            [("reporter_id", "=", request.env.uid), ("reporter_type", "in", ("student", "faculty"))],
            ["code", "name", "state"], order="id desc", limit=20,
        )
        receipt = request.session.pop("campus_incident_receipt", None) if not error else None
        term = open_term(request.env)
        if role in ("faculty", "teacher"):
            # Keep the Faculty shell and form in sync with the lecturer portal.
            from . import faculty

            unread = faculty._unread_ids(request.env[faculty.SERVICE].get_notifications())

            def bind(doc):
                faculty.bind_faculty_shell(doc, term=term.name if term else None, unread=len(unread))
                faculty._bind_incident(doc, values or {}, reports, receipt, error)

            return render("T07", bind, status=status)

        student = request.env[SERVICE]._own_student()
        return _campus_page(
            "S09A" if receipt else "S09", student,
            lambda main, body: _incident(main, body, values or {}, error, receipt, reports),
            term=term, status=status,
        )



class AtlasCampusFinancePortal(CampusFinancePortal):
    @http.route()
    def campus_finance(self, **kw):
        response = super().campus_finance(**kw)
        if _params().get("view") == "classic" or not response.is_qweb:
            return response
        if not request.env.user.has_group("base.group_portal"):
            return response
        # Reuse the original route's user-scoped finance projection and scholarship notice.
        context = response.qcontext
        if "tuition_rows" not in context:
            return response
        student = request.env[SERVICE]._own_student()
        return _campus_page(
            "P02", student,
            lambda main, body: _finance(main, body, context["tuition_rows"], context["scholarship_notice"], student),
            term=open_term(request.env) if student else None,
        )
