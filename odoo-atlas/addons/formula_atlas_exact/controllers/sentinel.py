"""Bind the supplied Sentinel documents to Odoo under the current user's ACLs."""

from copy import deepcopy
from datetime import date, timedelta
from urllib.parse import parse_qsl, urlencode, urlsplit

from lxml.html import Element
from odoo.exceptions import AccessError, MissingError, UserError
from odoo.http import request
from werkzeug.exceptions import BadRequest, Forbidden, NotFound

from odoo import fields, http

from .exact import bind_reference_filter, class_xpath, q, render, text

BASE = "/atlas/sentinel"
REPORTER = "university_isms.group_isms_reporter"
ANALYST = "university_isms.group_isms_analyst"
AUDITOR = "university_isms.group_isms_auditor"
OWNER = "university_isms.group_isms_asset_owner"
MANAGER = "university_isms.group_isms_manager"
ROLES = (
    (MANAGER, "МАБ менежер (CISO)"),
    (ANALYST, "МАБ шинжээч"),
    (AUDITOR, "Дотоод аудитор"),
    (OWNER, "Хөрөнгө эзэмшигч"),
    (REPORTER, "Мэдээлэгч"),
)
INCIDENT_ACTION = "university_isms.action_isms_incident"
INCIDENT_NEW = "university_isms.action_isms_incident_new"
ASSET_ACTION = "university_isms.action_isms_asset"
NOTE_FIELD = "containment"
FLASH_KEY = "atlas_sentinel_saved"
NO_ACCESS = "Харах эрх байхгүй"
NO_RECORDS = "Бичлэг олдсонгүй."
SEVERITY_TONES = {"critical": "bad", "high": "warn", "medium": "neutral", "low": "good"}
OVERVIEW = ("I01", "I01D", "I01M")


def _url(screen, **params):
    query = urlencode({key: value for key, value in params.items() if value not in (None, "")})
    return f"{BASE}/{screen}" + (f"?{query}" if query else "")


def _model(name, mode="read"):
    if name not in request.env.registry:
        return None
    model = request.env[name]
    return model if model.has_access(mode) else None


def _role(*groups):
    return any(request.env.user.has_group(group) for group in groups)


def _action_url(xmlid, record_id=None):
    if not request.env.ref(xmlid, raise_if_not_found=False):
        return None
    url = f"/odoo/action-{xmlid}"
    return f"{url}/{record_id}" if record_id else url + "?atlas_native=1"


def _cls(name):
    return f".//*[{class_xpath(name)}]"


def _find(node, name):
    return q(node, _cls(name))


def _drop(node):
    if node is not None:
        node.drop_tree()


def _link(node, href, label=None):
    if node is None or not href:
        return
    node.tag = "a"
    node.set("href", href)
    if label is not None:
        node.set("aria-label", label)


def _wrap_link(node, href, label=None):
    if href:
        anchor = Element("a", href=href)
        if label:
            anchor.set("aria-label", label)
        node.addnext(anchor)
        anchor.append(node)


def _form(node, form_id, action, *, method="get", hidden=None):
    form = Element("form", id=form_id, action=action, method=method, hidden="hidden")
    node.addnext(form)
    for name, value in (hidden or {}).items():
        form.append(Element("input", type="hidden", name=name, value=str(value)))
    return form


def _in_form(node, form_id):
    node.set("form", form_id)
    node.set("data-atlas-action", "1")


def _resubmit(control, field_name, choices, current, form_id):
    select = Element("select", name=field_name)
    select.set("aria-label", choices[0][1])
    for value, label in choices:
        option = Element("option", value=value)
        if value == (current or ""):
            option.set("selected", "selected")
        text(option, label)
        select.append(option)
    _in_form(select, form_id)
    bind_reference_filter(control, select, next((title for value, title in choices if value == (current or "")), choices[0][1]))


def _filters(node, action, search, selectors=(), hidden=None):
    bar = _find(node, "filters")
    if bar is None:
        return
    form_id = "atlas-sentinel-filters"
    _form(bar, form_id, action, hidden=hidden)
    search_box = _find(bar, "search")
    placeholder = q(search_box, "./span")
    if placeholder is not None:
        placeholder.tag = "input"
        text(placeholder, "")
        placeholder.attrib.update({
            "type": "search", "name": "query", "id": "sentinel-search",
            "value": search, "placeholder": "Хайх...", "aria-label": "Хайх",
            "style": "min-width:0;width:100%;color:inherit;background:transparent;border:0;font:inherit",
        })
        _in_form(placeholder, form_id)
    controls = bar.xpath(_cls("filter"))
    for control, (name, choices, selected) in zip(controls, selectors):
        _resubmit(control, name, choices, selected, form_id)
    for unused in controls[len(selectors):]:
        _drop(unused)
    icon = q(search_box, "./svg")
    submit = Element("button", type="submit", attrib={"class": "atlas-sentinel-search-submit", "aria-label": "Хайх"})
    _in_form(submit, form_id)
    if icon is not None:
        icon.addprevious(submit)
        submit.append(icon)
    else:
        text(submit, "Хайх")
        search_box.insert(0, submit)


def _tabs(node, tabs, selected):
    tabbar = _find(node, "tabs")
    if tabbar is None:
        return
    buttons = list(tabbar)
    for index, (button, (key, href)) in enumerate(zip(buttons, tabs)):
        url = urlsplit(href)
        form_id = f"atlas-sentinel-tab-{index}"
        _form(tabbar, form_id, url.path, hidden=dict(parse_qsl(url.query)))
        button.set("type", "submit")
        _in_form(button, form_id)
        button.set("class", "selected" if key == selected else "")
        if key == selected:
            button.set("aria-current", "page")
    for unused in buttons[len(tabs):]:
        _drop(unused)


def _rows(table, rows, bind_row):
    body = q(table, ".//tbody")
    sample = deepcopy(q(body, "./tr"))
    width = len(sample)
    for old in list(body):
        body.remove(old)
    for row in rows:
        item = deepcopy(sample)
        bind_row(item, row)
        body.append(item)
    if not len(body):
        row = Element("tr")
        cell = Element("td", colspan=str(width))
        text(cell, NO_RECORDS)
        row.append(cell)
        body.append(row)


def _page_number(raw):
    return int(raw) if isinstance(raw, str) and raw.isascii() and raw.isdecimal() and 0 < len(raw) <= 9 else 1


def _pager(table, screen, page, pages, **params):
    if pages <= 1:
        return
    controls = Element("nav", attrib={"class": "atlas-sentinel-pager", "aria-label": "Бүртгэлийн хуудсууд"})
    table.getparent().addnext(controls)
    if page > 1:
        link = Element("a", href=_url(screen, page=page - 1, **params), rel="prev")
        text(link, "Өмнөх")
        controls.append(link)
    current = Element("span", attrib={"aria-current": "page"})
    text(current, f"{page} / {pages}")
    controls.append(current)
    if page < pages:
        link = Element("a", href=_url(screen, page=page + 1, **params), rel="next")
        text(link, "Дараах")
        controls.append(link)


def _tone(tag, value):
    tag.set("class", f"tag {value}")


def _metric(metric, value, note=None, target=None):
    text(q(metric, "./strong"), "—" if value is None else value)
    if note is not None:
        text(q(metric, "./small"), note)
    if target:
        _link(metric, target)


def _local_time(value):
    if not value:
        return ""
    timestamp = fields.Datetime.to_datetime(value)
    return fields.Datetime.context_timestamp(request.env.user, timestamp).strftime("%Y-%m-%d %H:%M")


def _render(screen, bind, status=200):
    def bind_document(doc):
        _chrome(doc)
        bind(doc)

    response = render(screen, bind_document, status=status)
    response.headers["Cache-Control"] = "private, no-store"
    return response


def _chrome(doc):
    user = request.env.user
    name = user.name or ""
    role = next((title for group, title in ROLES if user.has_group(group)), "")
    for avatar in doc.xpath(_cls("avatar")):
        text(avatar, name[:1].upper())
    for profile in doc.xpath(_cls("profile")):
        text(q(profile, ".//b"), name)
        text(q(profile, ".//small"), role).set("data-atlas-live", "1")
    for workspace in doc.xpath(_cls("workspace")):
        text(q(workspace, ".//b"), request.env.company.name)
        _link(workspace, _url("I20M"), "Бусад хэсгүүд")
    for foot in doc.xpath(_cls("hero-foot")):
        text(foot, f"FORMULA / {fields.Date.context_today(user).year}")
    for notice_icon in doc.xpath(_cls("iconbtn")):
        _drop(q(notice_icon, "./i"))
    if _allowed("I15"):
        _link(_find(doc, "sidehelp"), _url("I15"))
    for anchor in doc.xpath(".//a[@href]"):
        href = anchor.get("href")
        if href.endswith(".html") and href[:-5] in KNOWN_SCREENS:
            if not _allowed(href[:-5]):
                _drop(anchor)
            elif href == "I16.html":
                # The inventory catalog uses product ACLs, not warehouse quantity ACLs.
                anchor.set("href", _url("I16"))


def _heat(node, cells, mode):
    heat = _find(node, "heat")
    if heat is None:
        return
    heat.set("role", "group")
    heat.set("aria-label", "Магадлал × нөлөөлөл. Нүдний өнгө нь тэнхлэгийн байрлалыг, дэлгэрэнгүй нь бодлогын түвшинг заана.")
    heat.set("title", "Өнгө нь магадлал, нөлөөллийн байрлалыг заана. Бодлогын дагуух түвшинг тухайн нүднээс харна.")
    # ZIP tints locate the cells on the two axes. The school's model can rate
    # cells of a similar position differently; keep its classification explicit.
    by_axes = {(int(cell["likelihood"]), int(cell["impact"])): cell for cell in cells}
    levels = {"low": "Бага", "medium": "Дунд", "high": "Өндөр"}
    for index, slot in enumerate(heat):
        likelihood, impact = index // 5 + 1, index % 5 + 1
        cell = by_axes[likelihood, impact]
        level = levels[cell["level"]]
        label = f"Магадлал {likelihood} · Нөлөөлөл {impact} · {cell['count']} эрсдэл · Бодлогын түвшин: {level}"
        text(slot, cell["count"] or "–")
        slot.set("data-risk-level", cell["level"])
        slot.set("title", label)
        _link(slot, _url("I03", matrix=mode, likelihood=cell["likelihood"], impact=cell["impact"]), label)


def _chart(node, weeks):
    chart = _find(node, "chart")
    bars = chart.xpath(_cls("chartcol"))
    weeks = weeks[-len(bars):]
    peak = max((week["count"] for week in weeks), default=0) or 1
    # Keep the same headroom as the reference. Week-to-week proportions
    # still come from the incident counts visible under the user's rules.
    max_height = max(float(q(bar, "./span").get("style").split(":")[1].rstrip("%;")) for bar in bars)
    for bar, week in zip(bars, weeks):
        count = week["count"]
        q(bar, "./span").set("style", f"height:{count * max_height / peak:.2f}%")
        day = date.fromisoformat(week["start"])
        # The chart axis uses month.day in the source illustrations.
        text(q(bar, "./small"), day.strftime("%m.%d"))
        label = f"{day.month} сарын {day.day} · {count} зөрчил"
        bar.set("title", label)
        bar.set("role", "img")
        bar.set("aria-label", label)
    for bar in bars[len(weeks):]:
        _drop(bar)
    text(q(chart.getparent(), ".//p"), f"{len(weeks)} долоо хоног · Илэрсэн зөрчил")


def _bind_dashboard(doc, screen, data):
    sections = data["sections"]
    kpis = {item["key"]: item["value"] for item in data["kpis"]}
    incident = _model("isms.incident")
    open_incidents = incident.search_count(
        [("state", "in", ("incident", "report", "investigate"))]
    ) if incident is not None else None
    overdue = kpis["incidents_sla_overdue"]
    high_residual = next(
        (item["count"] for item in sections["risks"].get("residual_by_level", []) if item["key"] == "high"),
        None,
    )
    priority = _find(doc, "securitylead")
    copy = _find(priority, "hero-copy")
    total = sum(value for value in (overdue, high_residual) if value is not None)
    evidence = _model("isms.evidence") if _allowed("I06") else None
    pending = evidence.search_count([("state", "=", "submitted")]) if evidence is not None else None
    priorities = (
        (overdue, "SLA хугацаа хэтэрсэн", _url("I02", scope="overdue")),
        (high_residual, "өндөр үлдэгдэл эрсдэл", _url("I03", matrix="residual", level="high")),
        (pending, "хянах баримт", _url("I06", scope="review")),
    )
    text(q(copy, "./h2"), f"Анхаарах {total} асуудал" if overdue is not None or high_residual is not None else "Анхаарах асуудлууд")
    abbreviated = ("SLA хэтэрсэн", "өндөр үлдэгдэл эрсдэл")
    counts = " · ".join(f"{count} {label}" for (count, _, _), label in zip(priorities[:2], abbreviated) if count is not None)
    text(q(copy, "./p"), counts or NO_ACCESS)
    card = _find(priority, "card")
    card.set("id", "sentinel-priorities")
    _link(q(copy, "./button"), "#sentinel-priorities")
    for item, (count, label, target) in zip(card.xpath(_cls("lineitem")), priorities):
        text(q(item, ".//small"), NO_ACCESS if count is None else f"{count} {label}")
        tag = _find(item, "tag")
        if tag is not None and count is None:
            _drop(tag)
        if count is not None:
            _link(item, target)
    readings = (
        (open_incidents, f"{overdue} SLA хэтэрсэн", _url("I02", scope="open")),
        (kpis["risks_total"], f"{kpis['risks_high']} өндөр", _url("I03")),
        (kpis["controls_selected"], f"{kpis['controls_implemented']} хэрэгжсэн", _url("I04", scope="selected")),
        (kpis["assets_total"], "Бүртгэлтэй", _url("I05")),
    )
    for metric, (value, note, target) in zip(doc.xpath(_cls("metric")), readings):
        _metric(metric, value, note if value is not None else NO_ACCESS, target if value is not None else None)
    trend = sections["incident_trend"]
    if trend["available"]:
        _chart(doc, trend["weeks"])
    else:
        _drop(_find(doc, "chart").getparent())
    heatmap = sections["heatmap"]
    if heatmap["available"]:
        _heat(doc, heatmap["residual"]["cells"], "residual")
    else:
        _drop(_find(doc, "heat").getparent())
    _link(q(_find(doc, "heading"), "./button"), _url("I18", view=screen))


def _bind_loading(doc, screen):
    """Keep the ZIP skeleton visible while the browser requests the real overview."""
    q(doc, ".//main").set("aria-busy", "true")
    refresh = Element("meta", content=f"0;url={_url(screen)}")
    refresh.set("http-equiv", "refresh")
    q(doc, ".//head").append(refresh)


def _incident_sla(row):
    if not row["is_open"]:
        return "Дууссан"
    seconds = row["sla_remaining_seconds"]
    if seconds is None:
        return "—"
    hours, minutes = divmod(abs(seconds) // 60, 60)
    sign = "−" if seconds < 0 else ""
    return f"{sign}{hours:02d}:{minutes:02d}"


def _incident_rows(doc, data, scope, investigation, detail_id=None):
    clean = data["filters"]
    params = {key: clean[key] for key in ("query", "severity", "state")}
    _tabs(doc, [(key, _url("I02", scope=key, **params)) for key in ("", "mine", "overdue")], scope)
    _filters(doc, _url("I02"), clean["query"], (
        ("severity", [("", "Ноцтой байдал")] + [(r["key"], r["label"]) for r in data["options"]["severities"]], clean["severity"]),
        ("state", [("", "Төлөв")] + [(r["key"], r["label"]) for r in data["options"]["states"]], clean["state"]),
    ), {"scope": scope} if scope else None)
    summary = data["summary"]
    metrics = (
        (summary["open"], "Шийдвэрлэгдээгүй", _url("I02", scope="open")),
        (summary["overdue"], "SLA", _url("I02", scope="overdue")),
        (investigation, "Шалгалтын шатанд", _url("I02", state="investigate")),
    )
    for node, (value, note, href) in zip(doc.xpath(_cls("metric")), metrics):
        _metric(node, value, note, href)

    def bind_row(node, row):
        code, severity, state, sla, assignee = node
        text(q(code, "./b"), row["code"])
        text(q(code, "./small"), row["name"])
        anchor = Element("a", href=_url("I02", id=row["id"], scope=scope, page=data["page"] if data["page"] > 1 else None, **params))
        for child in list(code):
            anchor.append(child)
        code.append(anchor)
        if row["id"] == detail_id:
            anchor.set("aria-current", "true")
        text(q(severity, "./span"), row["severity_label"])
        _tone(q(severity, "./span"), SEVERITY_TONES.get(row["severity"], "neutral"))
        text(q(state, "./span"), row["state_label"])
        text(sla, _incident_sla(row))
        if row["sla_deadline"]:
            sla.set("title", _local_time(row["sla_deadline"]))
        text(assignee, (row["assignee"] or {}).get("name") or "Хуваарилаагүй")

    table = q(doc, ".//table")
    _rows(table, data["rows"], bind_row)
    _pager(table, "I02", data["page"], data["pages"], scope=scope, **params)
    heading = q(_find(doc, "heading"), "./button")
    if _model("isms.incident", "create") is not None:
        heading.text = "Зөрчил мэдээлэх"
        _link(heading, _action_url(INCIDENT_NEW))
    else:
        heading.text = "Odoo-д харах"
        xmlid = INCIDENT_ACTION if _role(ANALYST, AUDITOR) else "university_isms.action_isms_incident_mine"
        _link(heading, _action_url(xmlid))
    return _url("I02", scope=scope, page=data["page"] if data["page"] > 1 else None, **params)


def _drawer_list(drawer, heading, prototypes, items, empty):
    sample = deepcopy(prototypes[0])
    for prototype in prototypes:
        _drop(prototype)

    def make_row(title, subtitle, href):
        node = deepcopy(sample)
        text(q(node, ".//b"), title)
        text(q(node, ".//small"), subtitle)
        if href:
            _link(node, href)
        else:
            _drop(_find(node, "lineend"))
        return node

    cursor = heading
    visible = len(prototypes)
    for item in items[:visible] or [(empty, "", None)]:
        node = make_row(*item)
        cursor.addnext(node)
        cursor = node
    if len(items) > visible:
        more = Element("details", {"class": "atlas-incident-description"})
        label = Element("summary")
        text(label, f"Үлдсэн {len(items) - visible} бичлэг")
        more.append(label)
        for item in items[visible:]:
            more.append(make_row(*item))
        # Supplemental records belong after the primary workflow controls so
        # the reference's Save button stays next to the visible timeline.
        return more
    return None


def _incident_drawer(doc, detail, close_url, flash=None, draft=None):
    row = detail["row"]
    drawer = _find(doc, "drawer")
    drawer.set("role", "dialog")
    drawer.set("aria-label", "Зөрчлийн дэлгэрэнгүй")
    text(_find(drawer, "eyebrow"), row["code"])
    _wrap_link(q(_find(drawer, "rowbetween"), "./svg"), close_url, "Хаах")
    text(q(drawer, "./h2"), row["name"])
    tag = _find(drawer, "tag")
    text(tag, row["severity_label"])
    _tone(tag, SEVERITY_TONES.get(row["severity"], "neutral"))
    text(q(drawer, "./p"), f"{row['state_label']} · SLA {_incident_sla(row)}")
    notice = _find(drawer, "notice")
    if flash:
        tone, message = flash
        notice.set("class", f"notice {tone}")
        notice.set("role", "status" if tone == "good" else "alert")
        text(q(notice, ".//b"), message)
        _drop(q(notice, ".//p"))
    elif row["sla_overdue"]:
        text(q(notice, ".//p"), f"SLA дууссан: {_local_time(row['sla_deadline'])}")
    else:
        _drop(notice)

    asset_heading, timeline_heading = drawer.xpath("./h3")
    asset, *timeline = drawer.xpath(_cls("lineitem"))
    asset_model = _model("isms.asset")
    asset_ids = [item["id"] for item in detail["assets"]["items"]]
    accessible = asset_model.search([("id", "in", asset_ids)]) if asset_model is not None and asset_ids else ()
    assets = [
        (record.name, record.code, _action_url(ASSET_ACTION, record.id))
        for record in accessible
    ]
    more_assets = _drawer_list(drawer, asset_heading, [asset], assets,
                               "Холбогдсон хөрөнгө байхгүй" if detail["assets"]["available"] else NO_ACCESS)
    timestamps = detail["timestamps"]
    stages = [
        (moment, title, actor)
        for key, title, actor in (
            ("reported_at", "Зөрчил мэдээлсэн", row["reporter"]),
            ("investigation_at", "Шалгаж эхэлсэн", row["assignee"]),
            ("resolved_at", "Шийдвэрлэсэн", None),
            ("closed_at", "Хаасан", None),
        )
        if (moment := timestamps[key])
    ]
    if not stages and timestamps["detected_at"]:
        stages = [(timestamps["detected_at"], "Зөрчил илэрсэн", row["reporter"])]
    events = [(title, " · ".join(filter(None, (_local_time(moment)[-5:], actor and actor["name"]))), None)
              for moment, title, actor in stages]
    for event in detail["timeline"]:
        changes = " · ".join(f"{change['field']}: {change['new']}" for change in event["tracking"])
        event_title = event["text"] or changes or "Үйл явдал"
        events.append((event_title, " · ".join(filter(None, (_local_time(event["date"]), event["author"]))), None))
    more_events = _drawer_list(drawer, timeline_heading, timeline, events, "Үйл явдал бүртгэгдээгүй")

    label = _find(drawer, "formfield")
    button = q(drawer, "./button")
    native_url = _action_url(INCIDENT_ACTION, row["id"])
    supplements = []
    if detail["description"] or (native_url and detail["can_edit_investigation"]):
        description = Element("details", {"class": "atlas-incident-description"})
        summary = Element("summary")
        text(summary, "Дэлгэрэнгүй мэдээлэл")
        description.append(summary)
        if detail["description"]:
            paragraph = Element("p")
            text(paragraph, detail["description"])
            description.append(paragraph)
        if native_url and detail["can_edit_investigation"]:
            native = Element("a", href=native_url, attrib={"class": "textbtn"})
            text(native, "Odoo-д нээх")
            description.append(native)
        supplements.append(description)
    if detail["can_edit_investigation"]:
        form_id = "atlas-sentinel-investigation"
        form = _form(button, form_id, _url("I02"), method="post", hidden={
            "csrf_token": request.csrf_token(), "id": row["id"],
        })
        if "?" in close_url:
            form.set("action", close_url)
        textarea = q(label, "./textarea")
        textarea.set("name", NOTE_FIELD)
        text(textarea, draft if draft is not None else detail["investigation"][NOTE_FIELD])
        _in_form(textarea, form_id)
        _in_form(button, form_id)
        button.set("type", "submit")
    else:
        if detail["investigation_visible"] and detail["investigation"].get(NOTE_FIELD):
            note = Element("p")
            text(note, detail["investigation"][NOTE_FIELD])
            label.addnext(note)
        _drop(label)
        button.text = "Odoo-д нээх"
        button.set("class", "btn secondary")
        _link(button, native_url)
    for extra in [more_assets, more_events, *supplements]:
        if extra is not None:
            drawer.append(extra)


# These screens use the same table structure in the supplied ZIP. Their field,
# status and search mappings follow the native models rather than the sample rows.
TABLES = {
    "I05": ("isms.asset", ASSET_ACTION,
            ("code", "name", "owner_id", "asset_type", "lifecycle_stage"),
            ("code", "name"), "lifecycle_stage", "write_date"),
    "I06": ("isms.evidence", "university_isms_evidence.action_isms_evidence",
            ("id", "name", "version", "sha256", "state"),
            ("name", "sha256"), "state", "collected_at"),
    "I07": ("isms.control.test.plan", "university_isms_monitoring_plus.isms_control_test_plan_action",
            ("code", "control_id", "last_run_at", "last_result"),
            ("code", "name"), "", "next_run_at"),
    "I09": ("isms.policy", "university_isms.action_isms_policy",
            ("code", "name", "version", "next_review_date", "state"),
            ("code", "name"), "state", "next_review_date"),
    "I10": ("isms.audit.log", "university_isms.action_isms_audit_log",
            ("timestamp", "action", "res_name", ""),
            ("res_name", "model_name"), "action", "timestamp"),
    "I11": ("access.request", "university_access_governance.action_access_request_all",
            ("name", "target_user_id", "group_ids", "state"),
            ("name", "target_user_id.name"), "state", "create_date"),
    "I12": ("access.recert.line", "university_access_governance.action_access_recert_line_all",
            ("user_id", "group_ids", "campaign_id", "decision"),
            ("user_id.name", "campaign_id.name"), "decision", "due_date"),
    "I14": ("formula.integration.endpoint", "formula_integration_hub.action_formula_integration_endpoint",
            ("name", "kind", "auth_method", "enabled"),
            ("name",), "kind", ""),
    "I15": ("helpdesk.ticket", "helpdesk_mgmt.helpdesk_ticket_action",
            ("number", "name", "team_id", "stage_id"),
            ("number", "name"), "", "last_stage_update"),
    "I16": ("product.product", "university_isms_inventory_catalog.action_inventory_asset_catalog",
            ("default_code", "name", "isms_catalog_asset_id", "type"),
            ("default_code", "name"), "type", ""),
}
CAPA = (
    ("isms.finding", "university_isms_capa.isms_finding_action"),
    ("isms.capa", "university_isms_capa.isms_capa_action"),
)
RISK_ACTION = "university_isms.action_isms_risk"
CONTROL_ACTION = "university_isms.action_isms_control"
REPORT_MENUS = {
    "assets": ("isms.asset", "university_isms.menu_isms_report_assets"),
    "risks": ("isms.risk", "university_isms.menu_isms_report_risks"),
    "soa": ("isms.control", "university_isms.menu_isms_report_soa"),
    "review": ("isms.risk", "university_isms.menu_isms_report_management_review"),
}
KNOWN_SCREENS = {
    *OVERVIEW, *TABLES, "I02", "I02A", "I03", "I04", "I08", "I13", "I17", "I18", "I19", "I20M",
}
PAGE_SIZE = 50


def _allowed(screen):
    if screen == "I14" and not _role("base.group_user"):
        return False
    if screen in TABLES:
        model = _model(TABLES[screen][0])
        if model is None:
            return False
        if screen == "I16":
            return _role(ANALYST, AUDITOR) and "isms_catalog_asset_id" in model.fields_get(
                ["isms_catalog_asset_id"]
            )
        return True
    if screen in (*OVERVIEW, "I18", "I20M"):
        return "formula.command.center" in request.env.registry
    if screen in ("I02", "I02A", "I19"):
        return _model("isms.incident") is not None
    if screen == "I03":
        return _model("isms.risk") is not None
    if screen == "I04":
        return _model("isms.control") is not None and "formula.control.explorer" in request.env.registry
    if screen == "I08":
        return any(_model(model) is not None for model, _ in CAPA)
    if screen == "I13":
        return "formula.assistant" in request.env.registry
    if screen == "I17":
        return _role(ANALYST, AUDITOR)
    return False


def _authorized(screen):
    if not _role(REPORTER):
        raise Forbidden()
    if not allowed_screen(screen):
        raise NotFound()


def allowed_screen(screen):
    return screen in KNOWN_SCREENS and _role(REPORTER) and _allowed(screen)


def _report_link(button, name):
    model, xmlid = REPORT_MENUS[name]
    if not _role(ANALYST, AUDITOR) or _model(model) is None:
        return False
    menu = request.env.ref(xmlid, raise_if_not_found=False)
    if not menu:
        return False
    # Odoo opens the actual menu action, including its server-side report checks.
    _link(button, f"/odoo?menu_id={menu.id}")
    return True


def _selection(model, name):
    if not name:
        return {}
    return dict(model.fields_get([name], attributes=["selection"]).get(name, {}).get("selection", []))


def _query_domain(term, names):
    if not term:
        return []
    value = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return ["|"] * (len(names) - 1) + [(name, "ilike", value) for name in names]


def _field_value(record, name, selection):
    if not name:
        return "—"
    value = record[name]
    field_type = record._fields[name].type
    if field_type in ("many2one", "many2many"):
        readable = value.filtered(lambda item: item.has_access("read"))
        return ", ".join(readable.mapped("display_name")) or "—"
    if field_type == "selection":
        return selection.get(name, {}).get(value, value) or "—"
    if field_type == "datetime":
        return _local_time(value) or "—"
    if field_type == "boolean":
        return "Идэвхтэй" if value else "Идэвхгүй"
    return value if value is not False and value is not None else "—"


def _tag_for(value):
    if not isinstance(value, str):
        return "neutral"
    if value in ("approved", "keep", "pass", "yes", "verified", "closed", "resolved", "good"):
        return "good"
    if value in ("pending", "submitted", "open", "partial", "warn"):
        return "warn"
    if value in ("fail", "rejected", "error", "bad"):
        return "bad"
    return "neutral"


def _table_row(node, values, url, status_tone):
    for cell, value in zip(node, values):
        tag = q(cell, "./span")
        text(tag if tag is not None else cell, value)
        if tag is not None:
            _tone(tag, status_tone)
    if url:
        first = node[0]
        anchor = Element("a", href=url)
        text(anchor, first.text)
        first.text = None
        first.append(anchor)


def _search_controls(node, screen, params, selectors, total=0):
    _filters(node, _url(screen), params.get("query", ""), selectors, {
        key: value for key, value in params.items()
        if value and key not in {"query", *(name for name, _, _ in selectors)}
    })
    if total > PAGE_SIZE:
        note = Element("p")
        text(note, f"{total} бичлэгээс эхний {PAGE_SIZE} үр дүн. Хайлтаар нарийвчилна уу.")
        _find(node, "cardhead").append(note)


def _work_links(doc, main_url, extra=None):
    heading = q(_find(doc, "heading"), "./button")
    _link(heading, main_url)
    items = q(doc, ".//main").xpath(_cls("lineitem"))
    if not items:
        return
    _link(items[0], main_url)
    if extra and extra[1]:
        text(q(items[1], ".//b"), extra[0])
        hint = q(items[1], ".//small")
        if len(extra) > 2:
            text(hint, extra[2])
        else:
            _drop(hint)
        _link(items[1], extra[1])
    else:
        _drop(items[1])


def _review_domain(screen, today, now):
    return {
        "I05": [("risk_level", "=", "high")],
        "I06": [("state", "=", "submitted")],
        "I07": [("next_run_at", "<=", now)],
        "I09": [("state", "=", "approved"), ("next_review_date", "<=", today)],
        "I11": [("state", "=", "submitted")],
        "I12": [("decision", "=", "pending")],
        "I14": [("enabled", "=", False)],
        "I15": [("closed", "=", False)],
    }.get(screen)


def _bind_register(doc, screen, query):
    name, action, columns, search_fields, status_field, date_field = TABLES[screen]
    model = request.env[name]
    today, now = fields.Date.context_today(model), fields.Datetime.now()
    review = _review_domain(screen, today, now)
    scope = "review" if review is not None and query.get("scope") == "review" else ""
    search = query.get("query", "").strip()[:100]
    selection = {key: _selection(model, key) for key in set(columns) | {status_field} if key}
    options = selection.get(status_field, {})
    state = query.get("state") if query.get("state") in options else ""
    periods = (("7", "Сүүлийн 7 хоног"), ("30", "Сүүлийн 30 хоног"))
    if screen in ("I07", "I09", "I12"):
        periods = (("past", "Хугацаа болсон"), ("upcoming", "Дараагийн 30 хоног"))
    period = query.get("period") if date_field and query.get("period") in dict(periods) else ""
    domain = _query_domain(search, search_fields)
    selectors = []
    if status_field and options:
        selectors.append(("state", [("", "Төлөв"), *options.items()], state))
        if state:
            domain.append((status_field, "=", state))
    if date_field:
        selectors.append(("period", [("", "Огноо"), *periods], period))
        if period:
            date = now if model._fields[date_field].type == "datetime" else today
            if period == "past":
                domain.append((date_field, "<=", date))
            elif period == "upcoming":
                domain += [(date_field, ">", date), (date_field, "<=", date + timedelta(days=30))]
            else:
                domain += [(date_field, ">=", date - timedelta(days=int(period))), (date_field, "<=", date)]
    if scope:
        domain += review
    if screen == "I16":
        domain.append(("isms_catalog_asset_id", "!=", False))
    params = {"query": search, "state": state, "period": period}
    control = None
    if screen == "I06" and query.get("control"):
        control_model = _model("isms.control")
        if control_model is None:
            raise NotFound()
        control = control_model.search([("id", "=", _id(query["control"]))], limit=1)
        if not control:
            raise NotFound()
        domain.append(("control_ids", "in", control.ids))
        params["control"] = control.id
    tabs = [("", _url(screen, **params))]
    if review is not None:
        tabs.append(("review", _url(screen, scope="review", **params)))
    _tabs(doc, tabs, scope)
    table = q(doc, ".//main//table")
    section = table.getparent().getparent()
    _search_controls(section, screen, dict(params, scope=scope), selectors)
    size = len(table.xpath("./tbody/tr"))
    total = model.search_count(domain)
    pages = max(1, (total + size - 1) // size)
    page = max(1, min(_page_number(query.get("page")), pages))
    if control:
        cardhead = _find(section, "cardhead")
        note = Element("p")
        text(note, f"Хяналт: {control.display_name}")
        cardhead.append(note)
    records = model.search(domain, offset=(page - 1) * size, limit=size)
    header = q(table, "./thead/tr")
    extra = None
    main_action = action
    if screen == "I05" and _allowed("I03"):
        extra = ("Холбоотой эрсдэл", _url("I03"), "Эрсдэлийн бүртгэл рүү шилжих")
    elif screen == "I10":
        text(header[-1], "Гинжийн бүртгэл")
        if _model("isms.audit.chain.head") is not None:
            extra = ("Гинжийн бүрэн бүтэн байдлыг шалгах",
                     _action_url("university_isms_audit_chain.action_isms_audit_chain_head"))
    elif screen == "I11":
        if not _role("base.group_erp_manager", "base.group_system", AUDITOR, MANAGER):
            main_action = "university_access_governance.action_access_request_mine"
        if _allowed("I12"):
            extra = ("Эрхийн дахин баталгаажуулалт", _url("I12"))
    elif screen == "I12":
        text(header[2], "Кампанит ажил")
        if not _role("base.group_erp_manager", "base.group_system", AUDITOR, MANAGER):
            main_action = "university_access_governance.action_access_recert_line_mine"
        if _model("access.review", "create") is not None:
            extra = ("Хэрэглэгчийн effective access", _action_url("university_access_review.access_review_action"))
    elif screen == "I14":
        text(header[2], "Нэвтрэлтийн арга")
    elif screen == "I16":
        text(header[-1], "Төрөл")
    _work_links(doc, _action_url(main_action), extra)

    def bind(node, rec):
        values = [_field_value(rec, key, selection) for key in columns]
        tone = _tag_for(rec[columns[-1]]) if columns[-1] else "neutral"
        if screen == "I05":
            tone = {"classify": "good", "protect": "good", "restore": "warn", "archive": "neutral",
                    "dispose": "bad", "secure_dispose": "bad"}.get(rec.lifecycle_stage, "neutral")
        if screen == "I06":
            values[0] = f"EV-{rec.id:05d}"
            digest = rec.sha256
            values[3] = f"{digest[:8]}…{digest[-8:]}" if digest else "—"
            if digest:
                node[3].set("title", digest)
        elif screen == "I10":
            if "seq" in model._fields and rec.seq:
                values[-1] = f"#{rec.seq}"
        elif screen == "I14":
            tone = "good" if rec.enabled else "neutral"
        _table_row(node, values, _action_url(main_action, rec.id), tone)

    _rows(table, records, bind)
    _pager(table, screen, page, pages, scope=scope, **params)


def _bind_findings(doc, query):
    scope = "review" if query.get("scope") == "review" else ""
    search = query.get("query", "").strip()[:100]
    day = fields.Date.context_today(request.env.user)
    base = _query_domain(search, ("code", "name"))
    records = []
    total = 0
    actions = []
    for name, action in CAPA:
        model = _model(name)
        if model is None:
            continue
        actions.append(action)
        domain = list(base)
        if scope:
            domain += [("state", "=", "open")] if name == "isms.finding" else [("is_overdue", "=", True)]
        total += model.search_count(domain)
        states = {"state": _selection(model, "state")}
        for rec in model.search(domain, order="write_date desc, id desc", limit=PAGE_SIZE):
            values = [_field_value(rec, key, states) for key in ("code", "name", "owner_id", "state")]
            records.append((values, _action_url(action, rec.id), _tag_for(rec.state), rec.write_date or day))
    records.sort(key=lambda row: str(row[-1]), reverse=True)
    _tabs(doc, [("", _url("I08", query=search)), ("review", _url("I08", scope="review", query=search))], scope)
    table = q(doc, ".//main//table")
    _search_controls(table.getparent().getparent(), "I08", {"query": search, "scope": scope}, (), total)
    _rows(table, records[:PAGE_SIZE], lambda node, item: _table_row(node, *item[:3]))
    extra = ("Залруулах арга хэмжээ", _action_url(actions[1])) if len(actions) == 2 else None
    _work_links(doc, _action_url(actions[0]), extra)


def _bind_risks(doc, query):
    model = request.env["isms.risk"]
    matrix = "inherent" if query.get("matrix") == "inherent" else "residual"
    residual = matrix == "residual"
    prefix = "residual_" if residual else ""
    level_field = prefix + "level"
    levels = _selection(model, level_field)
    level = query.get("level") if query.get("level") in levels else ""
    search = query.get("query", "").strip()[:100]
    domain = _query_domain(search, ("code", "name"))
    owners = model._read_group([("owner_id", "!=", False)], ["owner_id"], ["__count"])
    owners = [(str(user.id), user.display_name) for user, count in owners if user.has_access("read")]
    owner = query.get("owner") if query.get("owner") in dict(owners) else ""
    if level:
        domain.append((level_field, "=", level))
    if owner:
        domain.append(("owner_id", "=", int(owner)))
    cell = {key: query[key] for key in ("likelihood", "impact") if query.get(key) in ("1", "2", "3", "4", "5")}
    domain.extend((prefix + name, "=", value) for name, value in cell.items())
    data = request.env["formula.command.center"].get_dashboard_data()["sections"]
    _heat(doc, data["heatmap"][matrix]["cells"], matrix)
    tabs = [(mode, _url("I03", matrix=mode, query=search, owner=owner)) for mode in ("residual", "inherent")]
    _tabs(doc, tabs, matrix)
    if not residual:
        text(q(_find(doc, "cardhead"), ".//h3"), "Анхдагч эрсдэлийн матриц")
    risk_counts = data["risks"]["residual_by_level" if residual else "by_level"]
    counts = {row["key"]: row["count"] for row in risk_counts}
    for metric, key in zip(doc.xpath(_cls("metric")), ("high", "medium")):
        _metric(metric, counts[key], "Үлдэгдэл үнэлгээ" if residual else "Анхдагч үнэлгээ",
                _url("I03", matrix=matrix, level=key))

    highlights = q(doc, ".//main").xpath(_cls("lineitem"))
    top = model.search([(level_field, "in", ("high", "medium", "low"))], order=f"{prefix}score desc, id", limit=2)
    for slot, rec in zip(highlights, top):
        key = rec[level_field]
        label = levels[key]
        title = text(q(slot, ".//b"), rec.name)
        title.set("title", rec.name)
        text(q(slot, ".//small"), _field_value(rec, "owner_id", {}))
        badge = _find(slot, "tag")
        text(badge, label)
        _tone(badge, "warn" if key == "high" else "neutral")
        _link(slot, _action_url(RISK_ACTION, rec.id))
    for slot in highlights[len(top):]:
        text(q(slot, ".//b"), "Үнэлсэн эрсдэл алга")
        text(q(slot, ".//small"), "Эрсдэлийн үнэлгээ хийсний дараа энд харагдана.")
        _drop(_find(slot, "tag"))

    table = q(doc, ".//main//table")
    size = len(table.xpath("./tbody/tr"))
    total = model.search_count(domain)
    pages = max(1, (total + size - 1) // size)
    page = max(1, min(_page_number(query.get("page")), pages))
    params = {"query": search, "matrix": matrix, **cell}
    _search_controls(table.getparent().getparent(), "I03", params, (
        ("level", [("", "Түвшин"), *levels.items()], level),
        ("owner", [("", "Эзэмшигч"), *owners], owner),
    ))
    labels = {"state": _selection(model, "state")}
    columns = ("code", "name", "score", "residual_score", "state")
    rows = model.search(domain, order=f"{prefix}score desc, id", offset=(page - 1) * size, limit=size)
    _rows(table, rows, lambda node, rec: _table_row(
        node, [_field_value(rec, key, labels) for key in columns],
        _action_url(RISK_ACTION, rec.id), "warn" if rec[level_field] == "high" else "neutral",
    ))
    _pager(table, "I03", page, pages, **params, level=level, owner=owner)
    button = q(_find(doc, "heading"), "./button")
    if not _report_link(button, "risks"):
        button.text = "Odoo-д бүртгэл нээх"
        _link(button, _action_url(RISK_ACTION))


def _bind_controls(doc, query):
    service = request.env["formula.control.explorer"]
    evidence = _model("isms.evidence")
    scope = "selected" if query.get("scope") == "selected" else ""
    section = q(doc, ".//main/section")
    table = q(section, ".//table")
    size = len(table.xpath("./tbody/tr"))
    data = service.get_catalog({
        "selected": "yes" if scope else "all", "theme": query.get("theme"),
        "implementation": query.get("implementation"), "search": query.get("query"),
        "limit": size, "page": _page_number(query.get("page")),
    })
    if not data["available"]:
        raise Forbidden()
    summary = service.get_catalog({"limit": 1})["summary"] if any(
        data["filters"][key] not in ("", "all") for key in ("selected", "theme", "implementation", "search")
    ) else data["summary"]
    selected_done = request.env["isms.control"].search_count([("selected", "=", True), ("implementation", "=", "yes")])
    for metric, value, note in zip(doc.xpath(_cls("metric")),
                                   (summary["catalog"], summary["selected"], selected_done),
                                   ("Annex A хяналт", "SoA", "Сонгосон хяналт")):
        _metric(metric, value, note)
    clean = data["filters"]
    params = {"query": clean["search"], "theme": clean["theme"],
              "implementation": "" if clean["implementation"] == "all" else clean["implementation"]}
    tabs = [("", _url("I04", **params)), ("selected", _url("I04", scope="selected", **params))]
    if _allowed("I07"):
        tabs.append(("tests", _url("I07")))
    _tabs(doc, tabs, scope)
    _search_controls(section, "I04", dict(params, scope=scope), (
        ("theme", [("", "Ангилал")] + [(item["key"], item["label"]) for item in data["options"]["themes"]], params["theme"]),
        ("implementation", [("", "Төлөв")] + [(item["key"], item["label"]) for item in summary["by_implementation"]], params["implementation"]),
    ))
    evidence_counts = {}
    if evidence is not None and data["items"]:
        control_ids = [item["id"] for item in data["items"]]
        # Only ORM-visible evidence contributes to counts, including record rules.
        evidence_counts = dict.fromkeys(control_ids, 0)
        for control_id in control_ids:
            evidence_counts[control_id] = evidence.search_count([("control_ids", "in", [control_id])])

    def bind(node, row):
        count = evidence_counts.get(row["id"])
        native = _action_url(CONTROL_ACTION, row["id"])
        _table_row(node, (row["code"], row["name_mn"] or row["name"], row["implementation_label"],
                          NO_ACCESS if count is None else f"{count} баримт"), native,
                   _tag_for(row["implementation"]))
        if count:
            cell = node[-1]
            anchor = Element("a", href=_url("I06", control=row["id"]))
            text(anchor, cell.text)
            cell.text = None
            cell.append(anchor)

    _rows(table, data["items"], bind)
    _pager(table, "I04", data["page"], data["pages"], scope=scope, **params)
    primary = q(_find(doc, "heading"), "./button")
    if not _report_link(primary, "soa"):
        primary.text = "Odoo-д каталог нээх"
        _link(primary, _action_url(CONTROL_ACTION))


def _bind_reports(doc):
    for node, key in zip(q(doc, ".//main").xpath(_cls("lineitem")), REPORT_MENUS):
        if not _report_link(q(node, ".//button"), key):
            _drop(node)
    section = q(doc, ".//main/section")
    if _find(section, "lineitem") is None:
        message = Element("p")
        text(message, NO_ACCESS)
        section.append(message)


def _bind_assistant(doc, question="", answer=None):
    form_id = "atlas-sentinel-assistant"
    main = q(doc, ".//main")
    button = q(main, ".//button")
    field = q(main, ".//input")
    field.set("name", "question")
    field.set("required", "required")
    field.set("maxlength", "500")
    _form(button, form_id, _url("I13"), method="post", hidden={"csrf_token": request.csrf_token()})
    _in_form(field, form_id)
    _in_form(button, form_id)
    button.set("type", "submit")
    # The optional ISMS Copilot and the installed Form service both supply
    # source URLs from ACL-filtered retrieval. Only relative URLs are linked.
    messages = main.xpath(_cls("chatmsg"))
    source = _find(main, "lineitem")
    _drop(q(source, ".//small"))
    cursor = source
    sources = (answer or {}).get("items", [])
    for item in sources:
        node = deepcopy(source)
        text(q(node, ".//b"), item["text"])
        href = item.get("url")
        if isinstance(href, str) and href.startswith("/") and not href.startswith(("//", "/\\")):
            _link(node, href)
        else:
            _drop(_find(node, "lineend"))
        cursor.addnext(node)
        cursor = node
    _drop(source)
    if answer is None:
        for message in messages:
            _drop(message)
        return
    text(messages[0], question)
    text(q(messages[1], "./p"), answer["text"])
    badge = _find(messages[1], "tag")
    if sources:
        text(badge, "Эх сурвалжтай")
    else:
        _drop(badge)


def _bind_unavailable(doc, query):
    # The retry preserves queue filters, but never carries an unchecked record ID.
    params = {key: query.get(key, "")[:100] for key in ("query", "scope", "state", "severity", "page")}
    _link(q(_find(doc, "blank"), "./button"), _url("I02", **params))
    button = q(_find(doc, "heading"), "./button")
    xmlid = INCIDENT_ACTION if _role(ANALYST, AUDITOR) else "university_isms.action_isms_incident_mine"
    _link(button, _action_url(xmlid))


def _incident_params(query):
    scope = query.get("scope") if query.get("scope") in ("mine", "overdue", "open") else ""
    filters = {key: query.get(key) for key in ("query", "state", "severity")}
    if scope:
        filters[scope] = True
    filters.update(page=_page_number(query.get("page")), page_size=6)
    return scope, filters


def _id(raw):
    if not raw or not raw.isascii() or not raw.isdecimal() or len(raw) > 10:
        raise NotFound()
    ident = int(raw)
    if not 0 < ident <= 2147483647:
        raise NotFound()
    return ident


def _incident_detail(service, ident):
    try:
        return service.get_incident_detail(ident)
    except (AccessError, MissingError):
        raise NotFound() from None


class AtlasSentinel(http.Controller):

    @http.route([BASE, BASE + "/<string:screen>"], type="http", auth="user",
                methods=["GET"], sitemap=False)
    def sentinel(self, screen="I01", **query):
        screen = screen.upper()
        _authorized(screen)
        if screen == "I18":
            view = query.get("view")
            return _render("I18", lambda doc: _bind_loading(doc, view if view in OVERVIEW else "I01"))
        if screen in OVERVIEW:
            appearance = query.get("appearance") or request.httprequest.cookies.get("atlas_appearance")
            if screen == "I01" and appearance == "dark":
                screen = "I01D"
            data = request.env["formula.command.center"].get_dashboard_data()
            return _render(screen, lambda doc: _bind_dashboard(doc, screen, data))
        if screen in ("I02", "I02A", "I19"):
            ident = _id(query["id"]) if "id" in query else None
            if screen == "I02A" and ident is None:
                return request.redirect(_url("I02"))
            return self._queue(query, ident)
        if screen in TABLES:
            return _render(screen, lambda doc: _bind_register(doc, screen, query))
        if screen == "I03":
            return _render(screen, lambda doc: _bind_risks(doc, query))
        if screen == "I04":
            return _render(screen, lambda doc: _bind_controls(doc, query))
        if screen == "I08":
            return _render(screen, lambda doc: _bind_findings(doc, query))
        if screen == "I13":
            return _render(screen, _bind_assistant)
        if screen == "I17":
            return _render(screen, _bind_reports)
        return _render("I20M", lambda doc: None)

    def _queue(self, query, ident=None, detail=None, flash=None, draft=None, status=200):
        if "formula.incident.console" not in request.env.registry:
            return _render("I19", lambda doc: _bind_unavailable(doc, query), status=503)
        service = request.env["formula.incident.console"]
        scope, filters = _incident_params(query)
        if ident and detail is None:
            detail = _incident_detail(service, ident)
        try:
            with request.env.cr.savepoint(flush=False):
                data = service.get_incident_rows(filters)
                investigation = request.env["isms.incident"].search_count([("state", "=", "investigate")])
        except AccessError:
            raise Forbidden() from None
        except UserError:
            return _render("I19", lambda doc: _bind_unavailable(doc, query), status=503)
        if ident and flash is None and request.session.get(FLASH_KEY) == ident:
            request.session.pop(FLASH_KEY)
            flash = ("good", "Шалгалтын тэмдэглэл хадгалагдлаа.")

        def bind(doc):
            close_url = _incident_rows(doc, data, scope, investigation, ident)
            if detail is not None:
                _incident_drawer(doc, detail, close_url, flash, draft)

        return _render("I02A" if detail is not None else "I02", bind, status=status)

    @http.route([BASE + "/I02", BASE + "/I02A"], type="http", auth="user",
                methods=["POST"], csrf=True, sitemap=False)
    def save_sentinel_investigation(self, **_kwargs):
        _authorized("I02A")
        if "formula.incident.console" not in request.env.registry:
            return _render("I19", lambda doc: _bind_unavailable(doc, {}), status=503)
        form = request.httprequest.form
        query = request.httprequest.args
        service = request.env["formula.incident.console"]
        ident = _id(form.get("id"))
        detail = _incident_detail(service, ident)
        if not detail["can_edit_investigation"]:
            raise Forbidden()
        note = form.get(NOTE_FIELD)
        if note is None:
            raise BadRequest()
        try:
            with request.env.cr.savepoint():
                service.save_investigation(ident, {NOTE_FIELD: note})
        except (AccessError, MissingError):
            raise Forbidden() from None
        except UserError as err:
            return self._queue(query, ident, detail, ("bad", str(err)), note, status=422)
        request.session[FLASH_KEY] = ident
        params = {key: query.get(key, "")[:100] for key in ("query", "scope", "state", "severity", "page")}
        return request.redirect(_url("I02", id=ident, **params), code=303)

    @http.route(BASE + "/I13", type="http", auth="user", methods=["POST"], csrf=True, sitemap=False)
    def ask_sentinel_assistant(self, **_kwargs):
        _authorized("I13")
        question = request.httprequest.form.get("question", "").strip()
        if not 0 < len(question) <= 500:
            raise BadRequest()
        answer = request.env["formula.assistant"]._answer(question)
        return _render("I13", lambda doc: _bind_assistant(doc, question, answer))
