"""Keep Odoo's sign-in, redirect and MFA handlers; replace only the rendered view."""
from urllib.parse import urlsplit

from lxml import etree, html
from odoo import http
from odoo.http import request
from odoo.service import security
from odoo.addons.auth_signup.controllers.main import AuthSignupHome
from odoo.addons.auth_totp.controllers.home import Home as TotpHome
from odoo.addons.website.controllers.main import Website

from .exact import class_xpath, q, render, text


def _insert_hidden(form, name, value):
    if value is not None and value is not False:
        field = html.Element("input", type="hidden", name=name, value=str(value))
        form.insert(0, field)


def _bind_login(doc, values, *, mfa=False):
    form = q(doc, f"//*[{class_xpath('loginform')}]")
    form.tag = "form"
    form.set("method", "post")
    form.set("action", "/web/login/totp" if mfa else "/web/login")
    _insert_hidden(form, "csrf_token", request.csrf_token())
    _insert_hidden(form, "redirect", values.get("redirect"))
    inputs = form.xpath(".//label/input")
    if mfa:
        inputs[0].attrib.update({
            "name": "totp_token", "type": "text", "autocomplete": "one-time-code", "inputmode": "numeric",
            "required": "required", "maxlength": "10",
        })
        assistance = q(form, f"//*[{class_xpath('rowbetween')}]/a")
        if assistance is not None:
            assistance.set("href", "/web/login")
            assistance.set("title", "Нэвтрэх хуудас руу буцах")
        # Odoo's optional trusted-device field is preserved in a compact details panel.
        more = html.Element("details", {"class": "atlas-login-options"})
        text(etree.SubElement(more, "summary"), "Нэвтрэх сонголт")
        remember = etree.SubElement(more, "label")
        etree.SubElement(remember, "input", type="checkbox", name="remember", value="1")
        remember[0].tail = " Энэ төхөөрөмжийг санах"
        if assistance is not None:
            assistance.addnext(more)
        else:
            form.append(more)
    else:
        inputs[0].attrib.update({
            "name": "login", "type": "text", "autocomplete": "username", "required": "required",
            "value": values.get("login") or "", "id": "login", "autocapitalize": "off",
        })
        inputs[1].attrib.update({
            "name": "password", "type": "password", "autocomplete": "current-password", "required": "required",
            "id": "password", "maxlength": "4096",
        })
        inputs[1].attrib.pop("value", None)
        inputs[1].set("placeholder", "••••••••")
        _insert_hidden(form, "type", "password")
        assistance = q(form, f"//*[{class_xpath('rowbetween')}]/a")
        if assistance is not None:
            assistance.set("href", "/web/reset_password")
            assistance.set("title", "Нууц үг шинэчлэх")
    submit = q(form, ".//button")
    submit.set("type", "submit")
    if values.get("error") or values.get("message"):
        notice = html.Element("div", {"class": "alert", "role": "alert" if values.get("error") else "status"})
        text(notice, values.get("error") or values.get("message"))
        submit.addprevious(notice)


def _landing(user):
    if user.has_group("campus_university.group_campus_student"):
        return "/my/campus"
    if user.has_group("campus_university.group_campus_lecturer"):
        return "/campus/teacher"
    if any(user.has_group("university_isms.group_isms_" + suffix)
           for suffix in ("manager", "analyst", "auditor")):
        return "/atlas/sentinel"
    if user.has_group("campus_university.group_campus_registrar"):
        return "/atlas/operations"
    return None


class AtlasLogin(Website, AuthSignupHome, TotpHome):
    @http.route()
    def index(self, **kw):
        return request.redirect("/university", code=302)

    def _login_redirect(self, uid, redirect=None):
        if not redirect or redirect.rstrip("?") in ("/web", "/odoo", "/my", "/my/home"):
            user = request.env["res.users"].with_user(uid).browse(uid)
            redirect = _landing(user) or redirect
        return super()._login_redirect(uid, redirect=redirect)

    @http.route()
    def web_login(self, *args, **kwargs):
        response = super().web_login(*args, **kwargs)
        if response.status_code != 200 or getattr(response, "template", None) != "web.login":
            return response
        return render("A01", lambda doc: _bind_login(doc, response.qcontext))

    @http.route()
    def web_totp(self, redirect=None, **kwargs):
        response = super().web_totp(redirect=redirect, **kwargs)
        if response.status_code != 200 or getattr(response, "template", None) != "auth_totp.auth_totp_form":
            return response
        return render("A02", lambda doc: _bind_login(doc, response.qcontext, mfa=True))

    @http.route()
    def web_client(self, s_action=None, **kwargs):
        response = super().web_client(s_action=s_action, **kwargs)
        if kwargs.get("atlas_native") == "1" or not request.session.uid or response.status_code not in (200, 303):
            return response
        path = urlsplit(request.httprequest.path).path.rstrip("/")
        user = request.env.user
        if path in ("/odoo", "/web") and not s_action and not kwargs:
            # Odoo redirects portal users before restoring the auth="none" environment.
            if response.status_code == 303 and response.location == "/web/login_successful":
                if not security.check_session(request.session, request.env, request):
                    return response
                user = request.env["res.users"].with_user(request.session.uid).browse(request.session.uid)
            elif response.status_code != 200:
                return response
            target = _landing(user)
            return request.redirect(target, code=303) if target else response
        if (response.status_code == 200 and user._is_internal() and path.startswith("/odoo/")
            and "/" not in path[len("/odoo/"):]):
            slug = path[len("/odoo/"):].removeprefix("action-")
            target = request.env["ir.ui.menu"]._atlas_action_entry(slug)
            if target:
                return request.redirect(target, code=303)
        return response
