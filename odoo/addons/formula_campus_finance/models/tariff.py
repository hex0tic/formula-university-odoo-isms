from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class CampusTariff(models.Model):
    _name = "formula.campus.tariff"
    _description = "Campus tuition tariff"
    _rec_name = "term_id"
    _order = "id desc"
    _check_company_auto = True

    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, ondelete="restrict",
    )
    term_id = fields.Many2one("campus.academic.term", required=True, ondelete="restrict")
    currency_id = fields.Many2one(related="company_id.currency_id")
    product_id = fields.Many2one(
        "product.product", required=True, check_company=True, ondelete="restrict",
        domain="[('type', '=', 'service'), ('sale_ok', '=', True)]",
    )
    amount = fields.Monetary(required=True)
    award_amount = fields.Monetary(string="Scholarship amount")

    _sql_constraints = [
        ("company_term_unique", "unique(company_id, term_id)", "This term already has a tuition tariff for the company."),
    ]

    @api.constrains("amount", "award_amount", "currency_id")
    def _check_amounts(self):
        for tariff in self:
            compare = tariff.currency_id.compare_amounts
            if (
                compare(tariff.amount, 0) <= 0
                or tariff.award_amount < 0
                or compare(tariff.award_amount, tariff.amount) >= 0
            ):
                raise ValidationError(_("Tuition must be positive. The scholarship must be zero or less than tuition."))

    @api.constrains("product_id")
    def _check_product(self):
        if any(tariff.product_id.type != "service" or not tariff.product_id.sale_ok for tariff in self):
            raise ValidationError(_("Choose a service product available for sale."))

    def write(self, vals):
        if {"company_id", "term_id", "product_id"} & vals.keys():
            raise UserError(_("The company, term and product are fixed once the tariff is saved."))
        return super().write(vals)
