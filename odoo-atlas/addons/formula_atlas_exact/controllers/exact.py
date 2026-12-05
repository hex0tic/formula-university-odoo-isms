"""Serve the ZIP's Atlas presentation, with authenticated data bound on the server."""
from functools import lru_cache
from pathlib import Path
import re

from lxml import etree, html

from odoo import http
from odoo.http import request

REF = Path(__file__).resolve().parents[1] / "reference"
SCREEN_RE = re.compile(r"([A-Z][0-9][A-Z0-9-]{0,4})\.html$")
ASSET = "/formula_atlas_exact/static/src/"
MOBILE_CSS = {"S01": "S01M", "S02": "S02M", "T01": "T01M", "T03": "T03M"}
# Unmodified reference header widths at 1440 px. Their ratios keep content
# changes from widening a column; short viewports scroll within the table.
REFERENCE_TABLES = {
    "S03": (510.6875, 138.421875, 112.4375, 100.171875, 222.28125),
    "S04": (165.671875, 631.375, 286.953125),
    "T02": (236.140625, 207.546875, 133.5625, 129.375, 377.375),
    "I02": (343.96875, 198.953125, 232.78125, 134.46875, 173.828125),
    "I03": (118.65625, 355.9375, 163.625, 178.453125, 267.328125),
    "I04": (168.828125, 396.5625, 302.328125, 216.28125),
    "I05": (121.484375, 329.609375, 209.765625, 225.71875, 197.421875),
    "I07": (241.546875, 342.8125, 287.75, 211.890625),
    "I14": (183.421875, 276.875, 172.875, 450.828125),
    "I15": (214.703125, 396.71875, 120.359375, 352.21875),
    "I16": (147.828125, 360.828125, 323.59375, 251.75),
    "O03": (238.09375, 243.96875, 322.28125, 279.65625),
    "O04": (154.0625, 546.953125, 153.0625, 229.921875),
}
CAMPUS = dict(zip(
    ("S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S13M"),
    ("/my/campus", "/my/campus/schedule", "/my/campus/grades", "/my/campus/attendance",
     "/my/campus/register", "/my/campus/requests", "/my/campus/notifications", "/my/campus/transcript",
     "/my/campus/incidents", "/my/campus/settings", "/my/campus/more"),
))
FACULTY = {
    "T01": "/campus/teacher",
    "T02": "/campus/teacher#teacher-classes",
    "T03": "/campus/teacher#teacher-attendance-work",
    "T04": "/campus/teacher#teacher-grade-work",
    "T05": "/campus/teacher/notifications",
    "T06": "/campus/teacher",
    "T07": "/my/campus/incidents",
    "T08": "/campus/teacher/settings",
    "T09M": "/campus/teacher/more",
}
PUBLIC = {
    "W01": "/university", "W02": "/university/programs", "W04": "/university/admissions",
    "W05": "/university/admissions/apply", "W06": "/university/admissions/receipt",
    "W07": "/university/admissions/status", "W08": "/university/admissions/received", "W09": "/university/news",
}
PROFILE_LABEL = {"Campus": "Оюутан", "Faculty": "Багш", "Sentinel": "Мэдээллийн аюулгүй байдал",
                 "Operations": "Сургалтын үйл ажиллагаа"}


def reference_term_label(term_name):
    """Render school-year names in the short format used by the ZIP sidebar."""
    full = str(term_name or "")
    match = re.fullmatch(r"(\d{4})[-–]\d{4}\s+оны хичээлийн жилийн\s+(.+)", full, re.IGNORECASE)
    return f"{match[1]} · {match[2].capitalize()}" if match else full


def q(node, xpath):
    if node is None:
        return None
    return next(iter(node.xpath(xpath)), None)


def class_xpath(token):
    return f"contains(concat(' ',normalize-space(@class),' '),' {token} ')"


def text(node, value):
    if node is not None:
        for child in list(node):
            node.remove(child)
        node.text = "" if value is None else str(value)
    return node


def bind_reference_filter(control, select, label):
    """Keep the ZIP's chevron and box; use the real select for mouse and keyboard."""
    control.tag = "span"
    control.attrib.pop("type", None)
    control.set("class", "filter atlas-reference-filter")
    control.text = None
    for child in control:
        child.set("aria-hidden", "true")
    if not len(control):
        etree.SubElement(control, "span", attrib={"aria-hidden": "true"}).text = "⌄"
    caption = etree.Element("span", attrib={"class": "atlas-reference-option", "aria-hidden": "true"})
    text(caption, label)
    control.insert(0, caption)
    select.attrib.pop("class", None)
    control.append(select)
    return control


def _reference_table(doc, screen):
    widths = REFERENCE_TABLES.get("I02" if screen == "I02A" else screen)
    if widths is None:
        return
    table = q(doc, f"//main//*[{class_xpath('tablewrap')}]/table")
    if table is None or len(table.xpath("./thead/tr[1]/th")) != len(widths):
        return
    table.set("data-atlas-reference-columns", "")
    group = etree.Element("colgroup")
    table.insert(0, group)
    total = sum(widths)
    for width in widths:
        etree.SubElement(group, "col", style=f"width:{100 * width / total:.7f}%")
    for cell in table.xpath("./tbody/tr/td[not(@colspan)]"):
        if cell.get("title") is None:
            cell.set("title", " ".join(cell.text_content().split()))


def has_group(external_id):
    return bool(request.env.uid and request.env.user.has_group(external_id))


def local_href(url):
    return isinstance(url, str) and url.startswith("/") and not url.startswith(("//", "/\\"))


def _has_internal():
    return has_group("base.group_user")


def screen_routes():
    routes = {
        **CAMPUS, **FACULTY, **PUBLIC,
        "A01": "/web/login", "A02": "/web/login/totp", "A01M": "/web/login",
        "S01M": CAMPUS["S01"], "S02M": CAMPUS["S02"], "S10M": CAMPUS["S10"],
        "S05A": CAMPUS["S05"], "S05B": CAMPUS["S05"], "S05C": CAMPUS["S05"],
        "S09A": CAMPUS["S09"], "S11": CAMPUS["S01"], "S12": CAMPUS["S02"],
        "T01M": FACULTY["T01"], "W01M": PUBLIC["W01"], "W05M": PUBLIC["W05"],
        "W02A": PUBLIC["W02"], "W07A": PUBLIC["W07"],
    }
    if request.session.uid and _has_internal():
        # Share the route predicates used by the page itself. In particular,
        # AbstractModel services have no ACL of their own in standard Odoo.
        from .operations import allowed_screen as operations_allowed
        from .sentinel import allowed_screen as sentinel_allowed

        routes.update({f"I{i:02d}": f"/atlas/sentinel/I{i:02d}" for i in range(1, 19)
                       if sentinel_allowed(f"I{i:02d}")})
        if "I01" in routes:
            routes.update({"I01M": routes["I01"], "I01D": routes["I01"] + "?appearance=dark",
                           "I20M": "/atlas/sentinel/I20M"})
        if "I02" in routes:
            routes["I19"] = routes["I02"]
        routes.update({f"O{i:02d}": f"/atlas/operations/O{i:02d}" for i in range(1, 8)
                       if operations_allowed(f"O{i:02d}")})
    if request.session.uid and has_group("campus_university.group_campus_student"):
        routes.update({"P01": "/my/campus/learning", "P02": "/my/campus-finance"})
    return routes


@lru_cache(maxsize=120)
def reference_source(screen):
    if not SCREEN_RE.fullmatch(screen + ".html"):
        raise ValueError(screen)
    return (REF / (screen + ".html")).read_bytes()


def _body_profile(doc):
    user = request.env.user
    if not request.session.uid:
        return
    brand = (q(doc, "//body").get("class") or "").split()
    if not brand or brand[0] not in PROFILE_LABEL:
        return
    for node in doc.xpath(f"//*[{class_xpath('profile')}]/div/b"):
        if node.get("data-atlas-live") is None and node.get("data-bind") is None:
            text(node, user.name)
    for node in doc.xpath(f"//*[{class_xpath('profile')}]/div/small"):
        if node.get("data-atlas-live") is None and node.get("data-bind") is None:
            text(node, PROFILE_LABEL[brand[0]])
    initial = next((c.upper() for c in (user.name or "") if c.isalpha()), "F")
    for node in doc.xpath(f"//span[{class_xpath('avatar')}][ancestor::*[{class_xpath('topright')} or {class_xpath('profile')}]]"):
        text(node, initial)
    for node in doc.xpath(f"//*[{class_xpath('workspace')}]/div"):
        text(q(node, "./b"), user.company_id.name)
        small = q(node, "./small")
        if small is not None and small.get("data-atlas-live") is None and small.get("data-bind") is None:
            term = request.env.context.get("atlas_term")
            if not term and "campus.academic.term" in request.env:
                terms = request.env["campus.academic.term"]
                if terms.has_access("read"):
                    term = terms.search([("state", "=", "open")], order="date_start desc", limit=1).name
            text(small, reference_term_label(term) or str(user.company_id.name))
            if term:
                small.set("title", term)
    notice = q(doc, f"//*[{class_xpath('topright')}]//button[{class_xpath('iconbtn')}]")
    if notice is not None and notice.get("data-atlas-action") is None:
        destination = {"Campus": CAMPUS["S07"], "Faculty": FACULTY["T05"]}.get(brand[0], "/odoo/discuss")
        notice.tag = "a"
        notice.set("href", destination)
        notice.set("aria-label", "Мэдэгдэл")
        emblem = q(notice, "./i")
        if emblem is not None:
            notice.remove(emblem)


def _wire(doc, screen, routes):
    for anchor in doc.xpath("//a"):
        href = anchor.get("href", "")
        match = SCREEN_RE.fullmatch(href)
        if match:
            route = routes.get(match.group(1))
            if route:
                anchor.set("href", route)
                if "active" in anchor.get("class", "").split():
                    anchor.set("aria-current", "page")
            else:
                anchor.attrib.pop("href", None)
                anchor.set("aria-disabled", "true")
                if "navlink" in anchor.get("class", "").split() and screen[:1] in ("I", "O"):
                    anchor.drop_tree()
        elif not href and anchor.get("data-atlas-action") is None:
            anchor.set("aria-disabled", "true")
    for button in doc.xpath("//button"):
        if button.get("data-atlas-action") is not None or button.get("onclick") or button.get("formaction") or button.get("form") or q(button, "ancestor::form[@action]") is not None:
            continue
        button.set("type", "button")
        button.set("aria-disabled", "true")
    for field in doc.xpath("//input|//select|//textarea"):
        if field.get("data-atlas-action") or field.get("name") or field.get("form") or q(field, "ancestor::form[@action]") is not None:
            continue
        field.set("disabled", "disabled")


def _svg_case(serialized):
    # libxml lowercases HTML attribute names; embedded SVG uses selected mixed-case names.
    for key in ("viewBox", "preserveAspectRatio", "gradientUnits", "gradientTransform",
                "patternUnits", "patternContentUnits", "patternTransform", "clipPathUnits",
                "markerWidth", "markerHeight", "refX", "refY"):
        serialized = re.sub(r"(\s)" + key.lower() + r"(?==)", r"\1" + key, serialized)
    for key in ("linearGradient", "radialGradient", "clipPath", "textPath", "foreignObject"):
        serialized = re.sub(r"(<\/?)(?:" + key.lower() + r")(?=[\s>])", r"\1" + key, serialized)
    return serialized


def render(screen, bind=None, status=200, *, private=True):
    doc = html.document_fromstring(reference_source(screen).decode("utf-8"))
    body = q(doc, "//body")
    body.set("data-atlas-screen", screen)
    head = q(doc, "//head")
    mobile = MOBILE_CSS.get(screen)
    if mobile:
        original_style = q(doc, "//style").text
        alternate = q(html.document_fromstring(reference_source(mobile).decode("utf-8")), "//style").text
        if alternate.startswith(original_style):
            q(doc, "//style").text = alternate
        elif "@media(max-width:760px)" in alternate:
            q(doc, "//style").text = alternate
    if bind:
        bind(doc)
    _reference_table(doc, screen)
    _body_profile(doc)
    _wire(doc, screen, screen_routes())
    head.append(etree.Element("link", rel="stylesheet", href=ASSET + "live.css"))
    head.append(etree.Element("script", src=ASSET + "live.js", defer="defer"))
    # Security is enforced by the owning Odoo controller/model. Do not cache pages with live data.
    markup = _svg_case(html.tostring(doc, encoding="unicode", method="html", doctype="<!doctype html>"))
    return request.make_response(markup, headers=[
        ("Content-Type", "text/html; charset=utf-8"),
        ("Cache-Control", "private, no-store" if private else "no-store"),
        ("Referrer-Policy", "same-origin"),
        ("X-Frame-Options", "SAMEORIGIN"),
        ("Content-Security-Policy", "frame-ancestors 'self'; object-src 'none'; base-uri 'self'"),
    ], status=status)


class AtlasReference(http.Controller):
    @http.route("/atlas/reference/<string:screen>", type="http", auth="user",
                methods=["GET"], sitemap=False)
    def atlas_reference(self, screen, **kwargs):
        # Review fixtures are unmistakably separate from the live product URLs.
        if not has_group("base.group_system"):
            return request.not_found()
        try:
            content = reference_source(screen)
        except (OSError, ValueError):
            return request.not_found()
        return request.make_response(content, headers=[
            ("Content-Type", "text/html; charset=utf-8"),
            ("Cache-Control", "private, no-store"),
            ("X-Frame-Options", "SAMEORIGIN"),
            ("Content-Security-Policy", "frame-ancestors 'self'; script-src 'none'; object-src 'none'; base-uri 'none'"),
        ])
