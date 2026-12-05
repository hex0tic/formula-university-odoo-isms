from copy import deepcopy
from urllib.parse import quote, urlencode

from lxml import etree
from odoo import fields, http
from odoo.addons.formula_campus_web.controllers.campus import FormulaCampusWebsite
from odoo.http import request

from .exact import class_xpath, q, render, text


HOME = "/university"
PROGRAMS = HOME + "/programs"
ADMISSIONS = HOME + "/admissions"
APPLY = ADMISSIONS + "/apply"
STATUS = ADMISSIONS + "/status"
NEWS = HOME + "/news"

NAV_LINKS = {
    "W01.html": HOME,
    "W02.html": PROGRAMS,
    "W04.html": ADMISSIONS,
    "W09.html": NEWS,
    "S01.html": "/my/campus",
}
SCREENS = {
    "home": "W01",
    "programs": "W02",
    "program": "W03",
    "admissions": "W04",
    "apply": "W05",
    "application_receipt": "W06",
    "application_status": "W07",
    "received": "W08",
    "news": "W09",
    "program_not_found": "W10",
}
AREA_ART = {"technology": "art0", "business": "art1", "design": "art2"}
PROGRAM_MARKS = {"cybersecurity": "CY", "business-analytics": "BA", "digital-design": "DX"}

FORM_CSS = """
.formfield select{font:inherit;background:var(--paper);color:var(--ink);
  border:1px solid var(--line);border-radius:10px;padding:12px;min-height:44px;width:100%}
.atlas-site-error{margin-bottom:15px}
.atlas-site-prose{white-space:pre-line;overflow-wrap:anywhere}
"""
NAV_CSS = """
.atlas-webmenu{display:none;position:relative}
.atlas-webmenu summary{list-style:none;cursor:pointer}
.atlas-webmenu summary::-webkit-details-marker{display:none}
.atlas-webmenu-panel{position:absolute;z-index:5;right:0;top:calc(100% + 8px);
  min-width:180px;padding:9px;background:var(--paper);border:1px solid var(--line);
  border-radius:11px;box-shadow:var(--shadow)}
.atlas-webmenu-panel a{display:block;padding:7px 9px;white-space:nowrap}
@media(max-width:760px){.atlas-webmenu{display:block}}
"""
CATALOG_CSS = """
.filters .search input,.filters .filter select{font:inherit;color:inherit;background:transparent;
  border:0;min-width:0;width:100%;padding:0}
.filters .search input::placeholder{color:inherit;opacity:1}
.filters .search button{display:grid;place-items:center;background:transparent;color:inherit;padding:0}
.filters .filter select{appearance:none;cursor:pointer}
.filters .filter option{color:var(--ink);background:var(--paper)}
.filters .filter span{pointer-events:none}
"""


def _with_class(node, token):
    return q(node, f".//*[{class_xpath(token)}]")


def _style(doc, css):
    etree.SubElement(q(doc, "//head"), "style").text = css


def _link(node, url):
    node.tag = "a"
    node.attrib.pop("type", None)
    node.set("href", url)


def _bind_navigation(doc, current):
    for anchor in doc.xpath("//a[@href]"):
        url = NAV_LINKS.get(anchor.get("href"))
        if url:
            _link(anchor, url)
    header = _with_class(doc, "webnav")
    nav = q(header, "./nav")
    for anchor in nav.xpath("./a[@href]"):
        if anchor.get("href") == current:
            anchor.set("aria-current", "page")

    actions = _with_class(header, "webactions")
    login = q(actions, f"./button[{class_xpath('primary')}]")
    _link(login, "/web/login")

    menu = _with_class(actions, "webmenu")
    detail = html_element("details", "atlas-webmenu")
    menu.addprevious(detail)
    menu.tag = "summary"
    menu.set("aria-label", "Үндсэн цэс")
    detail.append(menu)
    panel = etree.SubElement(detail, "div", {"class": "atlas-webmenu-panel"})
    for anchor in [*nav.xpath("./a"), _with_class(actions, "portal-link"), login]:
        item = deepcopy(anchor)
        item.attrib.pop("class", None)
        panel.append(item)
    _style(doc, NAV_CSS)


def html_element(tag, classes=None, **attrs):
    node = etree.Element(tag, attrs)
    if classes:
        node.set("class", classes)
    return node


def _program_url(program):
    return PROGRAMS + "/" + quote(program["slug"], safe="")


def _selected_url(url, program):
    return url + "?" + urlencode({"program": program["slug"]})


def _program_mark(program):
    mark = PROGRAM_MARKS.get(program["slug"])
    return mark or "".join(word[0] for word in program["name"].split()[:3]).upper()


def _program_cards(doc, programs):
    grid = _with_class(doc, "programgrid")
    blueprints = list(grid)
    for child in blueprints:
        grid.remove(child)
    for index, program in enumerate(programs, 1):
        art_class = AREA_ART[program["area"]]
        blueprint = next(card for card in blueprints if _with_class(card, art_class) is not None)
        card = deepcopy(blueprint)
        art = _with_class(card, "programart")
        text(q(art, "./b"), _program_mark(program))
        text(q(art, "./span"), f"{index:02d} / FORMULA")
        text(q(card, "./div/small"), f"{program['degree']} · {program['duration']}".upper())
        text(q(card, ".//h3"), program["name"])
        paragraph = q(card, "./div/p")
        text(paragraph, program["summary"])
        # Preserve the reference card's one-row blurb with longer live
        # descriptions. The full overview remains on the linked detail.
        paragraph.set("class", "atlas-program-summary")
        paragraph.set("title", program["summary"])
        _link(q(card, ".//a"), _program_url(program))
        grid.append(card)
    _style(doc, """
      .atlas-program-summary{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
      .programcard{min-width:0}
    """)
    if not programs:
        text(etree.SubElement(grid, "p"), "Одоогоор нийтэлсэн хөтөлбөр алга.")


def _home(doc, values):
    actions = _with_class(doc, "webctas")
    catalogue, apply = actions.xpath("./button")
    _link(catalogue, PROGRAMS)
    _link(apply, APPLY)
    _link(q(_with_class(doc, "websection"), ".//a"), PROGRAMS)
    # The supplied W01M PNG wraps the section heading and arrow on two
    # lines; the HTML's flex heading stays on one line in local Chromium.
    _style(doc, """@media(max-width:760px){
        .websection .rowbetween h2{max-width:230px}
        .websection .rowbetween>a{flex:0 0 78px}
    }""")
    _with_class(doc, "campuslife").set("id", "campus")

    facts = _with_class(doc, "webfacts")
    groups = request.env["formula.public.program"].sudo()._read_group(
        [("published", "=", True)], ["degree", "duration"], ["__count"],
    )
    text(q(facts, "./div[1]/b"), str(sum(count for _, _, count in groups)))
    degree_fact = q(facts, "./div[2]")
    if len(groups) == 1:
        degree, duration, _ = groups[0]
        text(q(degree_fact, "./b"), duration)
        text(q(degree_fact, "./small"), degree)
    else:
        facts.remove(degree_fact)
    _program_cards(doc, values["programs"])


def _options(select, options, selected):
    for value, label in options:
        option = etree.SubElement(select, "option", value=value)
        if value == selected:
            option.set("selected", "selected")
        text(option, label)


def _catalog(doc, values):
    filters = _with_class(doc, "filters")
    filters.tag = "form"
    filters.attrib.update({"method": "get", "action": PROGRAMS, "role": "search",
                           "aria-label": "Хөтөлбөр шүүх"})
    search = _with_class(filters, "search")
    icon = q(search, "./svg")
    label = q(search, "./span").text_content()
    search.remove(q(search, "./span"))
    submit = etree.SubElement(search, "button", {
        "type": "submit", "aria-label": "Хайх ба шүүлтүүр хэрэгжүүлэх",
        "title": "Хайх ба шүүлтүүр хэрэгжүүлэх",
    })
    submit.append(icon)
    etree.SubElement(search, "input", {
        "type": "search", "name": "q", "maxlength": "80", "aria-label": "Хөтөлбөр хайх",
        "placeholder": label, "value": values["q"],
    })

    for button, name, choices in zip(filters.xpath("./button"), ("area", "degree"), (
        values["areas"], [(degree, degree) for degree in values["degrees"]],
    )):
        title = button.text.strip()
        button.tag = "label"
        button.text = None
        select = html_element("select", name=name, **{"aria-label": title})
        _options(select, [("", title), *choices], values[name])
        button.insert(0, select)
        q(button, "./span").set("aria-hidden", "true")
    _style(doc, CATALOG_CSS)

    if values["programs"]:
        _program_cards(doc, values["programs"])
        if any(values.get(key) for key in ("q", "area", "degree")):
            clear = html_element("a", "filter", href=PROGRAMS)
            text(clear, "Шүүлтүүр цэвэрлэх")
            filters.append(clear)
    else:
        empty = _with_class(doc, "blank")
        _link(q(empty, "./button"), PROGRAMS)
        if not any(values.get(key) for key in ("q", "area", "degree")):
            text(q(empty, "./p"), "Одоогоор нийтэлсэн хөтөлбөр алга.")


def _program(doc, values):
    program = values["program"]
    heading = _with_class(doc, "heading")
    art = _with_class(doc, "programart")
    art.set("class", f"programart {AREA_ART[program['area']]} tall")
    mark = _program_mark(program)
    text(q(art, "./b"), mark)
    subject = "SECURITY" if program["slug"] == "cybersecurity" else program["area"].upper()
    text(q(art, "./span"), "FORMULA / " + subject)
    text(_with_class(heading, "eyebrow"), "ХӨТӨЛБӨР / " + mark)
    text(q(heading, ".//h1"), program["name"])
    text(q(heading, "./div/p"), f"{program['degree']} · {program['duration']}")
    text(q(heading.getparent(), "./h2"), program["school"])
    text(q(heading.getparent(), "./p"), program["summary"])
    button = q(heading, "./button")
    if program["accepting"]:
        _link(button, _selected_url(APPLY, program))
    else:
        _link(button, _selected_url(ADMISSIONS, program) + "#fu-inquiry")
        button.text = "Элсэлтийн талаар асуух"
        note = etree.SubElement(q(heading, "./div"), "span", {"class": "tag warn"})
        text(note, "Элсэлт нээгдээгүй")

    card = _with_class(doc, "card")
    lines = card.xpath(f"./*[{class_xpath('lineitem')}]")
    for row, title, field in zip(lines, ("Сургалтын агуулга", "Ажиллах боломж"), ("curriculum", "outcome")):
        text(q(row, ".//b"), title)
        summary = q(row, ".//small")
        summary.set("class", "atlas-site-prose")
        text(summary, program[field])
    card.remove(lines[-1])
    _style(doc, FORM_CSS)


def _post_form(card, action, *, honeypot=False):
    card.tag = "form"
    card.attrib.update({"method": "post", "action": action, "autocomplete": "off"})
    title = q(card, ".//h3")
    title_id = "atlas-" + action.rsplit("/", 1)[-1] + "-title"
    title.set("id", title_id)
    card.set("aria-labelledby", title_id)
    etree.SubElement(card, "input", type="hidden", name="csrf_token", value=request.csrf_token())
    if honeypot:
        trap = etree.SubElement(card, "div", hidden="hidden", inert="inert", **{"aria-hidden": "true"})
        etree.SubElement(trap, "input", name="website", tabindex="-1", autocomplete="off")
    q(card, "./button").set("type", "submit")


def _error(card, message):
    if message:
        note = html_element("p", "notice bad atlas-site-error", role="alert")
        text(note, message)
        _with_class(card, "cardhead").addnext(note)


def _input(node, name, maxlength, value="", **attrs):
    node.attrib.update({
        "name": name, "required": "required", "maxlength": str(maxlength), **attrs,
    })
    node.attrib.pop("value", None)
    if value:
        node.set("value", value)


def _program_select(label, programs, selected):
    select = html_element("select", name="program", required="required")
    _options(select, [("", "Хөтөлбөрөө сонгоно уу"),
                      *((program["slug"], program["name"]) for program in programs)], selected or "")
    control = q(label, "./input")
    if control is not None:
        label.replace(control, select)
    else:
        label.append(select)


def _submission_form(card, values, *, inquiry=False):
    form = values["form"]
    programs = values["programs"]
    action = ADMISSIONS + "/inquiry" if inquiry else APPLY
    if not programs and not inquiry:
        heading = _with_class(card, "cardhead")
        for child in list(card)[1:]:
            card.remove(child)
        _error(card, values.get("error"))
        text(etree.SubElement(card, "p"), "Өргөдөл авч буй хөтөлбөр одоогоор алга.")
        text(q(heading, ".//h3"), "Өргөдөл түр авахгүй байна")
        return

    _post_form(card, action, honeypot=True)
    name, email = card.xpath("./label/input")[:2]
    _input(name, "name", 100, form.get("name"), minlength="2", autocomplete="name")
    _input(email, "email", 160, form.get("email"), type="email", autocomplete="email")
    comment = q(card, "./label/textarea")
    field, minimum = ("message", "12") if inquiry else ("motivation", "20")
    comment.attrib.update({"name": field, "required": "required", "minlength": minimum, "maxlength": "1200"})
    text(comment, form.get(field) or "")

    if inquiry:
        # The reference inquiry has three fields. A link from a public program
        # carries its context without adding a required field to general inquiries.
        selected = next((p for p in programs if p["slug"] == values.get("selected")), None)
        if selected:
            etree.SubElement(card, "input", type="hidden", name="program", value=selected["slug"])
            context = html_element("p", "atlas-site-prose")
            text(context, "Хөтөлбөр: " + selected["name"])
            _with_class(card, "cardhead").addnext(context)
    else:
        label = q(card, "./label[3]")
        _program_select(label, programs, form.get("program"))
    _error(card, values.get("error"))


def _admissions(doc, values):
    heading = _with_class(doc, "heading")
    selected = next((program for program in values["programs"]
                     if program["slug"] == values.get("selected") and program["accepting"]), None)
    _link(q(heading, "./button"), _selected_url(APPLY, selected) if selected else APPLY)

    steps, form = _with_class(doc, "two").xpath("./section")
    _link(q(steps, "./button"), STATUS)
    first = q(_with_class(steps, "steps"), "./p/b")
    label = first.tail.strip()
    first.tail = " "
    text(etree.SubElement(first.getparent(), "a", href=PROGRAMS), label)
    form.set("id", "fu-inquiry")
    _submission_form(form, values, inquiry=True)
    _style(doc, FORM_CSS)


def _apply(doc, values):
    _submission_form(_with_class(doc, "card"), values)
    notice = _with_class(doc, "notice")
    if notice is not None and "good" in notice.get("class", "").split():
        text(q(notice, ".//p"), "Төлөв шалгах кодыг бусдад дамжуулахгүй. Өргөдөлд нууц мэдээлэл бүү оруул.")
    _style(doc, FORM_CSS)


def _receipt(doc, values):
    _link(q(_with_class(doc, "blank"), "./button"), STATUS)
    receipt = _with_class(doc, "receiptcode")
    reference, token = receipt.xpath("./b")
    reference.set("id", "admission-reference")
    token.set("id", "admission-token")
    text(reference, values["reference"])
    text(token, "")
    text(etree.SubElement(token, "code"), values["token"])
    text(q(receipt, "./small[2]"), "ШАЛГАХ КОД")
    text(q(_with_class(doc, "blank"), "./p"),
         "Дугаар, шалгах кодоо найдвартай газар хадгалаарай. Кодыг дахин харуулахгүй.")
    _style(doc, ".receiptcode b{overflow-wrap:anywhere}.receiptcode code{font:inherit}")


def _status(doc, values, status):
    form, panel = _with_class(doc, "two").xpath("./section")
    _post_form(form, STATUS)
    reference, code = form.xpath("./label/input")
    _input(reference, "reference", 25, id="fu-status-reference", autocomplete="off", spellcheck="false")
    _input(code, "code", 32, type="password", autocomplete="off")

    if values["error"]:
        notice = _with_class(panel, "notice")
        notice.set("role", "alert")
        if status == 429:
            text(q(notice, ".//b"), "Түр хүлээнэ үү")
        text(q(notice, ".//p"), values["error"])
        return

    result = values["result"]
    if not result:
        for child in list(panel)[1:]:
            panel.remove(child)
        text(etree.SubElement(panel, "p"), "Дугаар болон кодоо оруулсны дараа төлөв энд харагдана.")
        return

    badge = q(panel, "./span")
    title = q(panel, "./h2")
    paragraph = q(panel, "./p")
    stage = result["stage"]
    panel.set("role", "status")
    badge.set("class", "tag " + ("good" if result["accepted"] else "bad" if stage == 3 else "warn"))
    text(badge, result["state"])
    text(title, result["reference"])
    if result["decision"]:
        paragraph.set("class", "atlas-site-prose")
        text(paragraph, result["decision"])
    elif stage < 3:
        text(paragraph, "Таны өргөдлийг сургалтын алба хянана." if stage == 1 else
             "Таны өргөдлийг сургалтын алба хянаж байна.")
    else:
        panel.remove(paragraph)
    if result["accepted"]:
        steps = _with_class(panel, "steps")
        note = html_element("p")
        text(note, "Порталд анх нэвтрэх урилгыг сургалтын албанаас авна.")
        steps.addprevious(note)

    rows = _with_class(panel, "steps").xpath("./p")
    rows[stage - 1].set("aria-current", "step")
    if stage == 1:
        q(rows[1], "./b").tail = " Сургалтын алба хянана"
    if stage == 3:
        q(rows[1], "./b").tail = " Хянасан"
        q(rows[-1], "./b").tail = " Шийдвэр гарсан"
    _style(doc, FORM_CSS + '.steps p[aria-current="step"]{font-weight:700}')


def _published_news():
    website = getattr(request, "website", None)
    if not website:
        return []

    public = request.env(user=website.user_id.id, su=False)
    site = website.website_domain()
    published = [*site, ("is_published", "=", True)]
    now = fields.Datetime.now()
    entries = []

    if "blog.post" in public:
        posts = public["blog.post"].search(
            published + [("post_date", "<=", now)], order="post_date desc, id desc", limit=6,
        )
        entries.extend(
            (post.post_date, post.name, post.subtitle or "Мэдээ", post.website_url) for post in posts
        )
    if "event.event" in public and "website_visibility" in public["event.event"]._fields:
        events = public["event.event"].search(
            published + [("website_visibility", "=", "public")], order="date_begin desc, id desc", limit=6,
        )
        entries.extend(
            (event.date_begin, event.name, "Арга хэмжээ", event.website_url) for event in events
        )

    # Native website pages under the news namespace can be used without installing Blog.
    # Match Website's site-specific page priority before checking publication and visibility.
    pages = public["website.page"].sudo().search(
        site + [("url", "=like", NEWS + "/%")], order="website_id asc, id asc",
    )
    for group in pages.grouped("url").values():
        page = group[0]
        if not page.is_visible or page.visibility or not page.website_indexed:
            continue
        if not page.website_id and website.id in page.view_id._get_specific_views().website_id.ids:
            continue
        entries.append((page.date_publish or page.create_date, page.name, "Мэдээ", page.url))
    return sorted(entries, key=lambda entry: entry[0] or fields.Datetime.to_datetime("1970-01-01"),
                  reverse=True)[:6]


def _news(doc, values):
    text(_with_class(doc, "eyebrow"), "КАМПУСЫН МЭДЭЭ")
    grid = _with_class(doc, "coursegrid")
    blueprints = list(grid)
    for child in blueprints:
        grid.remove(child)
    for index, (date, title, summary, url) in enumerate(values["entries"]):
        card = deepcopy(blueprints[index % len(blueprints)])
        text(q(card, ".//b"), f"{index + 1:02d}")
        text(q(card, "./small"), date.strftime("%Y.%m.%d") if date else "")
        heading = q(card, "./h3")
        text(heading, "")
        text(etree.SubElement(heading, "a", href=url), title)
        text(q(card, "./p"), summary)
        grid.append(card)
    if not values["entries"]:
        empty = etree.SubElement(grid, "p")
        text(empty, "Одоогоор нийтэлсэн мэдээ, арга хэмжээ алга.")


class FormulaAtlasPublic(FormulaCampusWebsite):
    _inquiry_requires_program = False

    def _render(self, template, title, *, status=200, **values):
        if template not in SCREENS:
            return super()._render(template, title, status=status, **values)

        screen = SCREENS[template]
        if template == "programs" and not values["programs"]:
            screen = "W02A"
        elif template == "application_status" and values["error"]:
            screen = "W07A"

        def bind(doc):
            current = {
                "home": HOME, "programs": PROGRAMS, "program": PROGRAMS,
                "program_not_found": PROGRAMS, "news": NEWS,
            }.get(template, ADMISSIONS)
            _bind_navigation(doc, current)
            _with_class(doc, "website").set("data-formula-atlas", "1")
            text(q(doc, "//title"), title + " · Formula University")

            handlers = {
                "home": _home, "programs": _catalog, "program": _program,
                "admissions": _admissions, "apply": _apply,
                "application_receipt": _receipt, "news": _news,
            }
            if template in handlers:
                handlers[template](doc, values)
            elif template == "application_status":
                _status(doc, values, status)
            elif template in ("received", "program_not_found"):
                _link(q(_with_class(doc, "blank"), "./button"), PROGRAMS)

        # W01M and W05M use the exact same DOM and responsive CSS as W01/W05.
        return render(screen, bind, status=status)

    @http.route(NEWS, type="http", auth="public", methods=["GET"], website=True)
    def news(self, **kwargs):
        return self._render("news", "Мэдээ ба арга хэмжээ", entries=_published_news())
