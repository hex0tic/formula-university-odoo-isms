from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    formula_tuition_ids = fields.One2many(
        "formula.campus.tuition", "invoice_id", readonly=True, copy=False,
        string="Campus tuition records",
    )
    formula_is_campus_invoice = fields.Boolean(compute="_compute_formula_is_campus_invoice", store=True)

    @api.depends("formula_tuition_ids")
    def _compute_formula_is_campus_invoice(self):
        for move in self:
            move.formula_is_campus_invoice = bool(move.formula_tuition_ids)
