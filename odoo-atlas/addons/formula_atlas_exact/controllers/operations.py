"""Bind the Operations screens to the existing Odoo workflows."""

from copy import deepcopy
from urllib.parse import urlencode

from lxml import etree, html
from odoo.exceptions import AccessError, UserError
from odoo.http import request
from odoo.osv import expression
from werkzeug.exceptions import Forbidden

from odoo import fields, http

from .exact import bind_reference_filter, class_xpath, local_href, q, reference_source, render, text

BASE = "/atlas/operations"
REGISTRAR = "campus_university.group_campus_registrar"
GRADE_STUDIO = "formula.grade.studio"
ADMISSION = "formula.campus.admission"
PUBLIC_PROGRAM = "formula.public.program"
ACADEMIC_PREFERENCE = "formula.notification.preference"
PENDING_ADMISSION = ("submitted", "review")
CATALOG = {
    "course": ("campus.course", "credits", "campus_university.action_course"),
    "program": (
        "campus.program",
        "required_credits",
        "campus_university.action_program",
    ),
}
THEMES = ("light", "dark", "system")


def _url(screen, **params):
    query = urlencode({key: val for key, val in params.items() if val not in ("", None, False)})
    return BASE + "/" + screen + ("?" + query if query else "")


def _dom_class(token, tag="*", axis=".//"):
    return f"{axis}{tag}[{class_xpath(token)}]"


def _internal():
    if not request.env.user.has_group("base.group_user"):
        raise Forbidden()


def _can_read(model):
    return model in request.env and request.env[model].has_access("read")


def _readable(model):
    if not _can_read(model):
        raise Forbidden()
    return request.env[model]


def _admin():
    return request.env.user.has_group("base.group_system")


def _registrar():
    return request.env.user.has_group(REGISTRAR)


def allowed_screen(screen):
    if not request.env.user.has_group("base.group_user"):
        return False
    if screen == "O01":
        return (_registrar() or _admin()) and _can_read("campus.student")
    if screen == "O02":
        return (GRADE_STUDIO in request.env and request.env[GRADE_STUDIO]._studio_can_open()
                and _can_read("campus.grade.change"))
    if screen == "O03":
        return _registrar() and _can_read(ADMISSION)
    if screen == "O04":
        return _can_read("campus.course")
    if screen == "O05":
        return _can_read(PUBLIC_PROGRAM)
    return screen in ("O06", "O07")


def _action(external_id, record_id=None):
    return "/odoo/action-" + external_id + (f"/{record_id}" if record_id else "?atlas_native=1")


def _link(node, href):
    node.tag = "a"
    node.set("href", href)


def _link_label(node, href):
    anchor = html.Element("a", href=href, style="color:inherit")
    anchor.text = node.text
    node.text = None
    node.insert(0, anchor)


def _status(node, severity, label):
    node.set("class", "tag " + severity)
    text(node, label)


def _message(node, message, role="status"):
    node.set("role", role)
    text(node, message)


def _hidden(form, name, value):
    form.append(html.Element("input", type="hidden", name=name, value=str(value)))


def _post_form(parent, screen, form_id):
    form = html.Element("form", id=form_id, action=_url(screen), method="post", hidden="hidden")
    parent.append(form)
    _hidden(form, "csrf_token", request.csrf_token())
    return form


def _submit(button, form):
    button.set("type", "submit")
    button.set("form", form.get("id"))
    button.set("data-atlas-action", "submit")


def _select(old, name, options, value, **attributes):
    select = html.Element("select", name=name, **attributes)
    for key, label in options:
        option = html.Element("option", value=key)
        if key == value:
            option.set("selected", "selected")
        option.text = label
        select.append(option)
    if "filter" in (old.get("class") or "").split():
        bind_reference_filter(old, select, next((label for key, label in options if key == value), options[0][1]))
    else:
        old.getparent().replace(old, select)
    return select


def _positive_id(value):
    if not isinstance(value, str) or not value.isascii() or not value.isdecimal() or len(value) > 9:
        return None
    return int(value) or None


def _metric(model, domain=()):
    return request.env[model].search_count(list(domain)) if _can_read(model) else None


def _dashboard():
    if not (_registrar() or _admin()) or not _can_read("campus.student"):
        raise Forbidden()

    term_name = None
    if _can_read("campus.academic.term"):
        terms = request.env["campus.academic.term"]
        today = fields.Date.context_today(terms)
        term = terms.search(
            [
                ("date_start", "<=", today),
                ("date_end", ">=", today),
                ("state", "=", "open"),
            ],
            limit=1,
        )
        term_name = term.name

    published = _metric(PUBLIC_PROGRAM, [("published", "=", True)])
    students = _metric("campus.student")
    admissions = _metric(ADMISSION, [("state", "in", PENDING_ADMISSION)])
    grades = _metric("campus.grade.change", [("state", "=", "submitted")])
    programs = _metric("campus.program")
    courses = _metric("campus.course")

    def bind(doc):
        main = q(doc, "//main")
        if term_name:
            text(
                q(main, ".//h1/following-sibling::p"),
                f"{term_name} · Хянах шаардлагатай ажил",
            )
        else:
            text(q(main, ".//h1/following-sibling::p"), "Хянах шаардлагатай ажил")

        metrics = main.xpath(_dom_class("metric"))
        for tile, value, caption, href in zip(
            metrics,
            (published, students, admissions, grades),
            ("Нийтэлсэн", "Идэвхтэй бүртгэл", "Хүлээгдэж буй", "Хянах"),
            (
                _url("O05"),
                _action("campus_university.action_student"),
                _url("O03"),
                _url("O02"),
            ),
        ):
            if value is None:
                tile.drop_tree()
                continue
            text(q(tile, "./strong"), value)
            text(q(tile, "./small"), caption)
            _link_label(q(tile, _dom_class("muted", "span")), href)
        if courses is not None:
            _link(q(main, "./div[1]/button"), _url("O04"))

        work = main.xpath(_dom_class("lineitem"))
        for row, value, label, href in zip(
            work,
            (grades, admissions, programs, courses),
            ("{} хүлээгдэж буй", "{} хүлээгдэж буй", "{} хөтөлбөр", "{} хичээл"),
            (
                _url("O02"),
                _url("O03", view="review"),
                _url("O04", kind="program"),
                _url("O04"),
            ),
        ):
            if value is None:
                row.drop_tree()
                continue
            _link_label(q(row, ".//b"), href)
            text(q(row, ".//small"), label.format(value))

    return render("O01", bind)


def _grade_service():
    studio = request.env[GRADE_STUDIO]
    if not studio._studio_can_open() or not _can_read("campus.grade.change"):
        raise Forbidden()
    return studio


def _grade_detail(studio, grade_id):
    try:
        return studio.get_request(grade_id)
    except (AccessError, UserError):
        # An inaccessible record and a missing record have the same response.
        return None


def _grade_queue(grade_id=None, confirmation=None, error=None, status=200, note=""):
    studio = _grade_service()
    queue = studio.get_queue({"filter": "pending"})
    if queue["access_denied"]:
        raise Forbidden()
    items = queue["items"]
    params = request.httprequest.args
    requested = _positive_id(params.get("page"))
    selected = next((idx for idx, item in enumerate(items) if item["id"] == grade_id), None)
    source = html.document_fromstring(reference_source("O02"))
    size = len(q(source, "//main/div/section[1]").xpath(_dom_class("lineitem")))
    last = max(1, (len(items) + size - 1) // size)
    current = min(requested or (selected // size + 1 if selected is not None else 1), last)
    start = (current - 1) * size
    if grade_id is None and items:
        grade_id = items[start]["id"]
    detail = _grade_detail(studio, grade_id) if grade_id else None
    if grade_id and detail is None:
        return request.not_found()
    rejecting = bool(confirmation == "reject" and detail and detail["actions"]["reject"]["allowed"])

    def bind(doc):
        main = q(doc, "//main")
        queue_card, detail_card = main.xpath("./div/section")
        samples = queue_card.xpath(_dom_class("lineitem"))
        if last > 1:
            pager = etree.SubElement(q(queue_card, _dom_class("cardhead")), "nav", attrib={
                "class": "atlas-grade-pager", "aria-label": "Хүсэлтийн хуудсууд",
            })
            if current > 1:
                text(etree.SubElement(pager, "a", href=_url("O02", page=current - 1), rel="prev"), "‹")
            text(etree.SubElement(pager, "span", attrib={"aria-current": "page"}), f"{current} / {last}")
            if current < last:
                text(etree.SubElement(pager, "a", href=_url("O02", page=current + 1), rel="next"), "›")
        for item in items[start:start + size]:
            row = deepcopy(samples[0])
            text(q(row, ".//b"), item["name"])
            link = q(row, ".//b")
            _link_label(link, _url("O02", grade_id=item["id"], page=current if current > 1 else None))
            if item["id"] == grade_id:
                q(link, "./a").set("aria-current", "true")
            student, offering = item["student"], item["offering"]
            label = " · ".join(filter(None, (student["name"], offering["code"] or offering["course"] or offering["name"])))
            text(q(row, ".//small"), label)
            _status(
                q(row, _dom_class("tag")),
                "warn",
                "Хуучирсан" if item["stale"] else "Илгээсэн",
            )
            queue_card.append(row)
        for row in samples:
            row.drop_tree()
        if not items:
            _message(etree.SubElement(queue_card, "p"), "Хүлээгдэж буй хүсэлт алга.")
        if queue["truncated"]:
            link = etree.SubElement(
                queue_card,
                "a",
                href=_action("formula_grade_studio.action_formula_grade_studio"),
            )
            text(link, "Бүх хүсэлтийг Grade Studio-д харах")

        summary = q(detail_card, "./p")
        evidence = q(detail_card, _dom_class("lineitem"))
        controls = q(detail_card, _dom_class("rowbetween"))
        scores = q(detail_card, _dom_class("compare"))
        if not detail:
            for node in (scores, evidence, controls):
                node.drop_tree()
            _message(summary, "Дүнгийн хүсэлт сонгоогүй байна.")
            return

        q(detail_card, ".//h3").set("title", detail["name"])
        old, new = scores.xpath(".//strong")
        text(old, f"{detail['old_score']:g}")
        text(new, f"{detail['proposed_score']:g}")
        reason = "Үндэслэл: " + detail["reason"]
        if detail["stale"] and detail["state"] == "submitted":
            reason += " · " + str(detail["actions"]["approve"]["reason"])
        if detail["state"] != "submitted":
            reason += " · " + detail["state_label"]
            if detail["review_note"]:
                reason += " · " + detail["review_note"]
        if error and not rejecting:
            _message(summary, error, "alert")
        else:
            more = etree.Element("details", attrib={"class": "atlas-grade-reason"})
            summary.addnext(more)
            summary.drop_tree()
            caption = etree.SubElement(more, "summary", title=reason)
            text(caption, reason)
            text(etree.SubElement(more, "p"), reason)
        if detail["evidence_ref"] or detail["evidence_count"]:
            text(
                q(evidence, ".//b"),
                detail["evidence_ref"] or f"{detail['evidence_count']} хавсралт",
            )
            _link_label(
                q(evidence, ".//b"),
                _action("campus_university.action_grade_change", grade_id),
            )
        else:
            evidence.drop_tree()

        reject, approve = controls.xpath("./button")
        for button, decision in ((reject, "reject"), (approve, "approve")):
            verdict = detail["actions"][decision]
            if not verdict["allowed"]:
                button.set("disabled", "disabled")
                button.set("title", str(verdict["reason"]))
        if detail["actions"]["reject"]["allowed"]:
            _link(reject, _url("O02", grade_id=grade_id, confirmation="reject", page=current if current > 1 else None))
        if detail["actions"]["approve"]["allowed"]:
            form = _post_form(detail_card, "O02", "atlas-grade-approval")
            _hidden(form, "grade_id", grade_id)
            _hidden(form, "decision", "approve")
            _hidden(form, "page", current)
            _submit(approve, form)
            approve.set("onclick", "return window.confirm('Дүнгийн өөрчлөлтийг батлах уу?')")

        if rejecting:
            scrim = q(main, _dom_class("scrim"))
            dialog = q(scrim, _dom_class("dialog"))
            dialog.set("role", "dialog")
            dialog.set("aria-modal", "true")
            dialog.set("aria-labelledby", "atlas-reject-title")
            title = q(dialog, "./h2")
            title.set("id", "atlas-reject-title")
            title.set("tabindex", "-1")
            for node in [*main, *doc.xpath("//*[" + class_xpath("sidebar") + " or " + class_xpath("topbar") + " or " + class_xpath("bottomnav") + "]")]:
                if node is not scrim:
                    node.set("inert", "inert")
            textarea = q(dialog, ".//textarea")
            cancel, confirm = dialog.xpath(".//button")
            _link(cancel, _url("O02", grade_id=grade_id, page=current if current > 1 else None))
            cancel.set("data-atlas-dialog-cancel", "")
            form = _post_form(dialog, "O02", "atlas-grade-rejection")
            _hidden(form, "grade_id", grade_id)
            _hidden(form, "decision", "reject")
            _hidden(form, "page", current)
            textarea.set("form", form.get("id"))
            textarea.set("name", "note")
            textarea.set("required", "required")
            textarea.set("maxlength", "4000")
            text(textarea, note)
            _submit(confirm, form)
            if error:
                _message(q(dialog, "./p"), error, "alert")

    return render("O02A" if rejecting else "O02", bind, status=status)


def _grade_decision(form):
    studio = _grade_service()
    grade_id = _positive_id(form.get("grade_id"))
    decision = form.get("decision")
    if not grade_id or decision not in ("approve", "reject"):
        return request.not_found()
    detail = _grade_detail(studio, grade_id)
    if not detail:
        return request.not_found()
    if not _registrar():
        raise Forbidden()
    if not detail["actions"][decision]["allowed"]:
        return _grade_queue(grade_id, error=detail["actions"][decision]["reason"], status=409)
    note = form.get("note", "").strip()
    if decision == "reject" and (not note or len(note) > 4000):
        return _grade_queue(
            grade_id,
            "reject",
            "1–4000 тэмдэгттэй үндэслэл бичнэ үү.",
            status=400,
            note=note[:4000],
        )

    try:
        with request.env.cr.savepoint():
            if decision == "approve":
                request.env["campus.grade.change"].browse(grade_id).action_approve()
            else:
                studio.reject_with_note(grade_id, note)
    except AccessError:
        raise Forbidden() from None
    except UserError as exc:
        return _grade_queue(grade_id, decision, str(exc), status=409, note=note)
    page = _positive_id(form.get("page"))
    return request.redirect(_url("O02", grade_id=grade_id, page=page if page and page > 1 else None), code=303)


def _selection(model, field):
    return dict(model._fields[field]._description_selection(model.env))


def _table_view(screen, params):
    query = params.get("q", "").strip()[:120]
    review = params.get("view") == "review"
    kind = "program" if params.get("kind") == "program" else "course"
    newest = params.get("order") != "oldest"
    page = _positive_id(params.get("page")) or 1

    if screen == "O03":
        if not _registrar():
            raise Forbidden()
        model, action = _readable(ADMISSION), "formula_campus_web.action_admissions"
        states = _selection(model, "state")
        filters = [(key, key, label) for key, label in states.items()]
        state_field, review_domain = "state", [("state", "in", PENDING_ADMISSION)]
        search_fields = ("reference", "name", "program_id.name")
        other = None

        def cells(record):
            severity = {
                "submitted": "neutral",
                "review": "warn",
                "accepted": "good",
                "declined": "bad",
            }
            return (
                (record.reference, record.name, record.program_id.name),
                states[record.state],
                severity[record.state],
            )

    elif screen == "O04":
        model_name, credits, action = CATALOG[kind]
        model = _readable(model_name).with_context(active_test=False)
        state_field, review_domain = "active", [("active", "=", False)]
        filters = [("active", True, "Идэвхтэй"), ("inactive", False, "Идэвхгүй")]
        search_fields = ("code", "name")
        other_kind = "course" if kind == "program" else "program"
        other = (
            (
                _url("O04", kind=other_kind),
                "Хичээл" if other_kind == "course" else "Хөтөлбөр",
            )
            if _can_read(CATALOG[other_kind][0])
            else None
        )

        def cells(record):
            return (
                (record.code, record.name, record[credits]),
                ("Идэвхтэй" if record.active else "Идэвхгүй"),
                "good" if record.active else "warn",
            )

    else:
        model, action = _readable(PUBLIC_PROGRAM), "formula_campus_web.action_program"
        areas = _selection(model, "area")
        state_field, review_domain = "published", [("published", "=", False)]
        filters = [("published", True, "Нийтэлсэн"), ("draft", False, "Ноорог")]
        search_fields = ("name", "school")
        other = ("/university/programs", "Нийтийн каталог харах")

        def cells(record):
            publication = "Нийтэлсэн" if record.published else "Ноорог"
            return (
                (record.name, areas.get(record.area, record.school), publication),
                publication,
                ("good" if record.published else "warn"),
            )

    active_filter = params.get("state", "")
    filter_values = {key: value for key, value, _label in filters}
    domain = list(review_domain) if review else []
    if active_filter in filter_values:
        domain.append((state_field, "=", filter_values[active_filter]))
    else:
        active_filter = ""
    if query:
        domain = expression.AND(
            [
                domain,
                expression.OR([[(field, "ilike", query)] for field in search_fields]),
            ]
        )

    count = model.search_count(domain)
    model_write = model.has_access("write")

    def bind(doc):
        main = q(doc, "//main")
        tbody = q(main, ".//tbody")
        table_card = q(main, "./section[1]")
        size = len(tbody)
        last = max(1, (count + size - 1) // size)
        current = min(page, last)
        direction = "desc" if newest else "asc"
        records = model.search(domain, order=f"create_date {direction}, id {direction}",
                               limit=size, offset=(current - 1) * size)
        _link(q(main, "./div[1]/button"), _action(action))
        filter_bar = q(main, _dom_class("filters"))
        filter_bar.tag = "form"
        filter_bar.set("id", "atlas-list-filters")
        filter_bar.set("action", _url(screen))
        filter_bar.set("method", "get")
        if screen == "O04":
            _hidden(filter_bar, "kind", kind)
        _hidden(filter_bar, "view", "review" if review else "all")

        tab_bar = q(main, _dom_class("tabs"))
        tabs = tab_bar.xpath("./button")
        tab_form = etree.SubElement(
            tab_bar,
            "form",
            id="atlas-list-view",
            action=_url(screen),
            method="get",
            hidden="hidden",
        )
        if screen == "O04":
            _hidden(tab_form, "kind", kind)
        _hidden(tab_form, "q", query)
        _hidden(tab_form, "order", "newest" if newest else "oldest")
        for tab, value in zip(tabs, ("all", "review")):
            tab.set("class", "selected" if (value == "review") == review else "")
            tab.set("aria-pressed", "true" if (value == "review") == review else "false")
            _submit(tab, tab_form)
            tab.set("name", "view")
            tab.set("value", value)
        if screen == "O04":
            text(tabs[1], "Идэвхгүй")
        if screen == "O05":
            text(tabs[1], "Ноорог")

        search = q(filter_bar, _dom_class("search"))
        icon = q(search, "./*[local-name()='svg']")
        if icon is not None:
            submit = html.Element(
                "button",
                type="submit",
                title="Шүүх",
                style="padding:0;color:inherit;background:none",
            )
            search.insert(0, submit)
            submit.append(icon)
        search.replace(
            q(search, "./span"),
            html.Element(
                "input",
                type="search",
                name="q",
                value=query,
                maxlength="120",
                placeholder="Хайх...",
                style="min-width:0;width:100%;border:0;background:transparent;color:inherit",
                **{"aria-label": "Хайх"},
            ),
        )
        state, order = filter_bar.xpath("./button")
        _select(
            state,
            "state",
            [("", "Төлөв")] + [(key, label) for key, _value, label in filters],
            active_filter,
            **{"class": "filter", "aria-label": "Төлөв"},
        )
        _select(
            order,
            "order",
            [("newest", "Огноо"), ("oldest", "Хуучнаас")],
            "newest" if newest else "oldest",
            **{"class": "filter", "aria-label": "Огноо"},
        )

        sample = deepcopy(tbody[0])
        for row in list(tbody):
            row.drop_tree()
        for record in records:
            row = deepcopy(sample)
            values, label, severity = cells(record)
            columns = row.xpath("./td")
            for col, value in zip(columns[:3], values):
                text(col, value)
            _link_label(columns[0], _action(action, record.id))
            _status(q(columns[3], "./span"), severity, label)
            tbody.append(row)
        if not records:
            empty = etree.SubElement(etree.SubElement(tbody, "tr"), "td", colspan="4")
            _message(empty, "Тохирох бүртгэл алга.")

        summary, related = main.xpath("./section[2]/div[" + class_xpath("lineitem") + "]")
        text(q(summary, ".//small"), f"{count} бүртгэл")
        _link_label(q(summary, ".//b"), _action(action))
        if other:
            other_href, other_label = other
            text(q(related, ".//b"), other_label)
            _link_label(q(related, ".//b"), other_href)
            text(q(related, ".//small"), "Холбоотой каталог")
        elif screen == "O03":
            text(q(related, ".//b"), "Өргөдлийн шийдвэр ба урилга")
            text(q(related, ".//small"), "Сонгосон өргөдлийн бүртгэлээс шийдвэрлэнэ.")
        if screen == "O05":
            text(
                q(summary, ".//small"),
                f"{count} бүртгэл · " + ("Нийтлэх эрхтэй" if model_write else "Зөвхөн унших эрхтэй"),
            )

        if last > 1:
            pager = etree.SubElement(q(table_card, _dom_class("cardhead")), "nav", attrib={
                "class": "atlas-grade-pager atlas-list-pager", "aria-label": "Бүртгэлийн хуудсууд",
            })
            route_params = {
                "q": query,
                "view": "review" if review else "all",
                "state": active_filter,
                "order": "newest" if newest else "oldest",
                "kind": kind if screen == "O04" else None,
            }
            if current > 1:
                text(
                    etree.SubElement(pager, "a", href=_url(screen, page=current - 1, **route_params), rel="prev"),
                    "← Өмнөх",
                )
            text(etree.SubElement(pager, "span", attrib={"aria-current": "page"}), f"{current} / {last}")
            if current < last:
                text(
                    etree.SubElement(pager, "a", href=_url(screen, page=current + 1, **route_params), rel="next"),
                    "Дараах →",
                )

    return render(screen, bind)


def _appearance():
    cookies = request.httprequest.cookies
    appearance = cookies.get("atlas_appearance", cookies.get("color_scheme"))
    return appearance if appearance in THEMES else "system"


def _academic_channels():
    if not _can_read(ACADEMIC_PREFERENCE):
        return None, None
    model = request.env[ACADEMIC_PREFERENCE]
    pref = model.search([("user_id", "=", request.env.uid), ("category", "=", "academic")], limit=1)
    return pref, (pref.has_access("write") if pref else model.has_access("create"))


def _switch(line, form, name, enabled):
    mock = q(line, _dom_class("switch"))
    label = q(line, ".//b").text_content()
    control = html.Element(
        "input",
        type="checkbox",
        name=name,
        form=form.get("id"),
        value="1",
        **{"aria-label": label, "class": "switch"},
    )
    if enabled:
        control.set("checked", "checked")
    line.replace(mock, control)


def _settings(error=None, status=200):
    user = request.env.user
    languages = request.env["res.lang"].get_installed()
    appearance = _appearance()
    academic, academic_edit = _academic_channels()
    saved = request.session.pop("atlas_operations_settings_saved", None) == user.id

    def bind(doc):
        main = q(doc, "//main")
        form = _post_form(main, "O06", "atlas-operations-settings")
        heading = q(main, "./div[1]")
        _submit(q(heading, "./button"), form)
        if error or saved:
            _message(
                q(heading, ".//p"),
                error or "Тохиргоог хадгаллаа.",
                "alert" if error else "status",
            )

        for tile, mode in zip(main.xpath(_dom_class("themechoice")), THEMES):
            tile.tag = "label"
            tile.set("class", "themechoice" + (" chosen" if mode == appearance else ""))
            radio = html.Element(
                "input",
                type="radio",
                name="appearance",
                value=mode,
                form=form.get("id"),
            )
            if mode == appearance:
                radio.set("checked", "checked")
            tile.insert(0, radio)

        density, name = main.xpath(".//label/input[not(@type)]")
        density.attrib.pop("value", None)
        density.set("placeholder", "Стандарт")
        density.set("title", "Энэ тохиргоог өөрчлөх боломжгүй.")
        swatches = q(main, _dom_class("swatches"))
        swatches.set("aria-hidden", "true")
        swatches.set("title", "Өнгөний тохиргоог өөрчлөх боломжгүй.")
        name.set("form", form.get("id"))
        name.set("name", "name")
        name.set("value", user.name or "")
        name.set("required", "required")
        name.set("maxlength", "120")

        academic_line, email_line, motion, language = main.xpath(_dom_class("toggleline"))
        if academic_edit:
            _switch(
                academic_line,
                form,
                "academic",
                not academic or academic.email or academic.inbox,
            )
        else:
            q(academic_line, _dom_class("switch")).drop_tree()
            text(q(academic_line, ".//small"), "Тохиргоо идэвхгүй")
        _switch(email_line, form, "email", user.notification_type == "email")
        text(q(email_line, ".//small"), "Odoo мэдэгдлийн суваг")
        q(motion, _dom_class("switch")).drop_tree()
        text(q(motion, ".//small"), "Төхөөрөмжийн тохиргоогоор")
        q(language, ".//small").drop_tree()
        _select(
            q(language, _dom_class("switch")),
            "lang",
            languages,
            user.lang,
            form=form.get("id"),
            **{"class": "filter", "aria-label": "Хэл"},
        )

        style = etree.SubElement(q(doc, "//head"), "style")
        style.text = (
            "label.themechoice{cursor:pointer}"
            "label.themechoice.chosen:not(:has(:checked)){border:1px solid var(--line)}"
            "label.themechoice:has(:checked){border:2px solid var(--accent)}"
            "label.themechoice:focus-within{outline:2px solid var(--focus)}"
            ".themechoice input{position:absolute;opacity:0;width:1px;height:1px}"
            "input.switch{appearance:none;border:0;margin:0;cursor:pointer}"
            "input.switch:checked{background:var(--accent)}"
            "input.switch:checked:before{left:21px}"
        )
        body = q(doc, "//body")
        if appearance == "dark":
            body.set("class", body.get("class", "") + " dark")
        elif appearance == "system":
            script = etree.SubElement(body, "script")
            script.text = """(() => {
    const scheme = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => document.body.classList.toggle("dark", scheme.matches);
    apply();
    scheme.addEventListener("change", apply);
})();"""

    return render("O06", bind, status=status)


def _save_settings(form):
    name, lang, appearance = (form.get(key, "").strip() for key in ("name", "lang", "appearance"))
    languages = dict(request.env["res.lang"].get_installed())
    if not name or len(name) > 120 or lang not in languages or appearance not in THEMES:
        return _settings("Нэр, хэл, харагдацын сонголтоо шалгана уу.", 400)
    user = request.env.user
    values = {
        "name": name,
        "lang": lang,
        "notification_type": "email" if form.get("email") == "1" else "inbox",
    }
    changes = {key: value for key, value in values.items() if user[key] != value}
    try:
        with request.env.cr.savepoint():
            if changes:
                user.write(changes)
            academic, academic_edit = _academic_channels()
            if academic_edit:
                enabled = form.get("academic") == "1"
                if academic and bool(academic.email or academic.inbox) != enabled:
                    academic.write({"email": enabled, "inbox": enabled})
                elif not academic and not enabled:
                    request.env[ACADEMIC_PREFERENCE].create(
                        {
                            "user_id": user.id,
                            "category": "academic",
                            "email": False,
                            "inbox": False,
                        }
                    )
    except AccessError:
        raise Forbidden() from None
    except UserError as exc:
        return _settings(str(exc), 400)

    request.session["atlas_operations_settings_saved"] = user.id
    response = request.redirect(_url("O06"), code=303)
    options = {
        "max_age": 31536000,
        "samesite": "Lax",
        "secure": request.httprequest.is_secure,
    }
    response.set_cookie("atlas_appearance", appearance, **options)
    if appearance != "system":
        response.set_cookie("color_scheme", appearance, **options)
    return response


def _assistant(question=None):
    if "formula.assistant" not in request.env:
        raise Forbidden()
    service = request.env["formula.assistant"]
    status = 200
    if question is None:
        answer = service._briefing()
    elif not question or len(question) > 300:
        status = 400
        answer = {"text": "1–300 тэмдэгттэй асуулт бичнэ үү.", "items": []}
    else:
        answer = service._answer(question)

    def bind(doc):
        main = q(doc, "//main")
        user_message = q(main, _dom_class("user"))
        if question and status == 200:
            text(user_message, question)
        else:
            user_message.drop_tree()
        bot = q(main, _dom_class("bot"))
        _message(q(bot, "./p"), answer["text"], "alert" if status == 400 else "status")
        sample = q(main, _dom_class("lineitem"))
        target = sample.getparent()
        index = target.index(sample)
        items = answer["items"]
        if items:
            _status(q(bot, _dom_class("tag")), "good", "Эх сурвалжтай")
        else:
            q(bot, _dom_class("tag")).drop_tree()
        for item in items:
            row = deepcopy(sample)
            text(q(row, ".//b"), item["text"])
            text(q(row, ".//small"), "Зөвшөөрөгдсөн бүртгэл")
            url = item.get("url")
            if local_href(url) and not any(c in url for c in ("\\", "\n", "\r", "\t")):
                _link_label(q(row, ".//b"), url)
            else:
                q(row, _dom_class("lineend")).drop_tree()
            target.insert(index, row)
            index += 1
        sample.drop_tree()

        form = _post_form(main, "O07", "atlas-operations-assistant")
        field = q(main, ".//label/input")
        field.set("form", form.get("id"))
        field.set("name", "question")
        field.set("required", "required")
        field.set("maxlength", "300")
        _submit(q(bot.getparent(), "./button"), form)

    return render("O07", bind, status=status)


class AtlasOperations(http.Controller):
    @http.route(
        [BASE, BASE + "/<string:screen>"],
        type="http",
        auth="user",
        methods=["GET"],
        sitemap=False,
    )
    def operations(self, screen="O01", **params):
        _internal()
        screen = screen.upper()
        gate = "O02" if screen == "O02A" else screen
        if gate in ("O01", "O02", "O03", "O04", "O05", "O06", "O07") and not allowed_screen(gate):
            if gate != "O04" or params.get("kind") != "program" or not _can_read("campus.program"):
                raise Forbidden()
        if screen == "O01":
            return _dashboard()
        if screen in ("O02", "O02A"):
            raw_id = params.get("grade_id")
            grade_id = _positive_id(raw_id)
            if raw_id and not grade_id:
                return request.not_found()
            if screen == "O02A":
                return request.redirect(_url("O02", grade_id=grade_id, confirmation="reject"))
            return _grade_queue(grade_id, params.get("confirmation"))
        if screen in ("O03", "O04", "O05"):
            return _table_view(screen, params)
        if screen == "O06":
            return _settings()
        if screen == "O07":
            return _assistant()
        return request.not_found()

    @http.route(
        [BASE + "/O02", BASE + "/O06", BASE + "/O07"],
        type="http",
        auth="user",
        methods=["POST"],
        csrf=True,
        sitemap=False,
    )
    def operations_post(self, **kwargs):
        _internal()
        path = request.httprequest.path.rstrip("/")
        form = request.httprequest.form
        if path.endswith("/O02"):
            return _grade_decision(form)
        if path.endswith("/O06"):
            return _save_settings(form)
        return _assistant(form.get("question", "").strip())
