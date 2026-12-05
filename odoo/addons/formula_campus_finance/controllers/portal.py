from odoo import http
from odoo.exceptions import AccessError, UserError
from odoo.http import request
from odoo.tools.misc import format_amount

from odoo.addons.portal.controllers.portal import CustomerPortal


class CampusFinancePortal(CustomerPortal):

    @http.route()
    def home(self, **kw):
        response = super().home(**kw)
        if response.is_qweb:
            response.qcontext["campus_finance_has_tuition"] = bool(
                request.env["formula.campus.tuition"]._for_portal_user()
            )
        return response

    @http.route("/my/campus-finance", type="http", auth="user", methods=["GET"], website=True)
    def campus_finance(self, **kw):
        if not request.env.user.has_group("base.group_portal"):
            return request.not_found()
        rows = []
        for tuition in request.env["formula.campus.tuition"]._for_portal_user():
            invoice = tuition.invoice_id
            row = {
                "id": tuition.id,
                "term": tuition.term_id.name,
                "company": tuition.company_id.name,
                "tuition": format_amount(request.env, tuition.amount, tuition.currency_id),
                "award": format_amount(request.env, tuition.award_amount, tuition.currency_id) if tuition.award_amount else None,
                "scholarship": dict(tuition._fields["scholarship_state"]._description_selection(request.env))[tuition.scholarship_state],
                "can_apply": not invoice and tuition.scholarship_state == "none" and bool(tuition.award_amount),
                "is_issued": bool(invoice),
            }
            if invoice.state == "posted":
                row["invoice"] = {
                    "name": invoice.name,
                    "total": format_amount(request.env, invoice.amount_total, invoice.currency_id),
                    "balance": format_amount(request.env, invoice.amount_residual, invoice.currency_id),
                    "payment": dict(invoice._fields["payment_state"]._description_selection(request.env))[invoice.payment_state],
                    "due": invoice.invoice_date_due,
                }
            rows.append(row)
        return request.render("formula_campus_finance.portal_campus_finance", {
            **self._prepare_portal_layout_values(),
            "tuition_rows": rows,
            "scholarship_notice": request.session.pop("campus_finance_notice", None),
        })

    @http.route("/my/campus-finance/<int:tuition_id>/scholarship", type="http", auth="user",
                methods=["POST"], csrf=True, website=True)
    def campus_scholarship_submit(self, tuition_id, note=None, **post):
        tuition_model = request.env["formula.campus.tuition"]
        if not tuition_model._for_portal_user(tuition_id):
            return request.not_found()
        try:
            tuition_model.browse(tuition_id)._submit_scholarship(note)
        except AccessError:
            return request.not_found()
        except UserError as error:
            request.session["campus_finance_notice"] = error.args[0]
        return request.redirect("/my/campus-finance", code=303)
