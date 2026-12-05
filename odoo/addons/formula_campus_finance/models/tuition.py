from odoo import _, api, Command, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import SQL


class CampusTuition(models.Model):
    _name = "formula.campus.tuition"
    _description = "Student tuition"
    _order = "id desc"
    _check_company_auto = True

    tariff_id = fields.Many2one("formula.campus.tariff", required=True, ondelete="restrict", check_company=True)
    company_id = fields.Many2one(related="tariff_id.company_id", store=True, index=True)
    currency_id = fields.Many2one("res.currency", required=True, readonly=True, ondelete="restrict")
    term_id = fields.Many2one(related="tariff_id.term_id")
    student_id = fields.Many2one("campus.student", required=True, ondelete="restrict", index=True)
    student_name = fields.Char(related="student_id.name")
    portal_user_id = fields.Many2one("res.users", required=True, readonly=True, ondelete="restrict", index=True)
    partner_id = fields.Many2one("res.partner", required=True, readonly=True, ondelete="restrict", check_company=True)
    amount = fields.Monetary(required=True, readonly=True)
    award_amount = fields.Monetary(readonly=True, string="Available scholarship")
    invoice_id = fields.Many2one("account.move", readonly=True, ondelete="restrict", check_company=True)
    scholarship_state = fields.Selection(
        [("none", "No request"), ("submitted", "Awaiting review"), ("approved", "Approved"), ("rejected", "Rejected")],
        default="none", required=True, readonly=True, index=True,
    )
    request_note = fields.Text(readonly=True)
    requested_by_id = fields.Many2one("res.users", readonly=True, ondelete="restrict")
    requested_at = fields.Datetime(readonly=True)
    decided_by_id = fields.Many2one("res.users", readonly=True, ondelete="restrict")
    decided_at = fields.Datetime(readonly=True)

    _sql_constraints = [
        ("student_tariff_unique", "unique(student_id, tariff_id)", "This student already has tuition for this term and company."),
        ("invoice_unique", "unique(invoice_id)", "An invoice can belong to only one tuition record."),
    ]

    @api.depends("student_name", "term_id.code")
    def _compute_display_name(self):
        for tuition in self:
            tuition.display_name = "%s / %s" % (tuition.student_name, tuition.term_id.code)

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access("create")
        prepared = []
        for vals in vals_list:
            if set(vals) != {"tariff_id", "student_id"} or not all(vals.values()):
                raise ValidationError(_("Select a tariff and a student. The workflow sets the other fields."))
            tariff = self.env["formula.campus.tariff"].browse(vals["tariff_id"])
            student = self.env["campus.student"].browse(vals["student_id"])
            tariff.check_access("read")
            student.check_access("read")
            portal_user = student.sudo().user_id
            if (
                not student.active or student.status != "active"
                or not portal_user or not portal_user.active or not portal_user.has_group("base.group_portal")
            ):
                raise ValidationError(_("The student must be active and linked to an active Portal user."))
            currency = tariff.currency_id
            prepared.append({
                **vals,
                "portal_user_id": portal_user.id,
                "partner_id": portal_user.partner_id.id,
                "currency_id": currency.id,
                "amount": currency.round(tariff.amount),
                "award_amount": currency.round(tariff.award_amount),
                "scholarship_state": "none",
                "invoice_id": False,
                "request_note": False,
                "requested_by_id": False,
                "requested_at": False,
                "decided_by_id": False,
                "decided_at": False,
            })
        return super().create(prepared)

    def _lock_workflow(self):
        self.ensure_one()
        # Competing submissions, decisions and issuance all update this row.
        self.env.cr.execute(SQL("SELECT id FROM %s WHERE id = %s FOR UPDATE", SQL.identifier(self._table), self.id))

    @api.model
    def _for_portal_user(self, tuition_id=None):
        user = self.env.user
        if not user.has_group("base.group_portal"):
            return self.sudo().browse()
        domain = [
            ("portal_user_id", "=", user.id),
            ("student_id.user_id", "=", user.id),
            ("partner_id", "=", user.partner_id.id),
        ]
        if tuition_id is not None:
            domain.append(("id", "=", tuition_id))
        return self.sudo().search(domain)

    def _submit_scholarship(self, note):
        self.ensure_one()
        actor = self.env.user
        owned = self._for_portal_user(self.id)
        if not owned:
            raise AccessError(_("You can only apply for your own tuition."))
        self = owned
        self._lock_workflow()
        if self.invoice_id or self.scholarship_state != "none" or not self.award_amount:
            raise UserError(_("This tuition is no longer open for a scholarship request."))
        note = (note or "").strip()
        if not 1 <= len(note) <= 1000:
            raise ValidationError(_("Enter a reason of 1 to 1,000 characters."))
        self.sudo().write({
            "scholarship_state": "submitted",
            "request_note": note,
            "requested_by_id": actor.id,
            "requested_at": fields.Datetime.now(),
        })

    def _decide_scholarship(self, decision):
        self.ensure_one()
        if not self.env.user.has_group("formula_campus_finance.group_scholarship_reviewer"):
            raise AccessError(_("Only scholarship reviewers can make a decision."))
        self.check_access("read")
        self._lock_workflow()
        if self.env.user in (self.create_uid | self.requested_by_id | self.portal_user_id):
            raise AccessError(_("A reviewer must be independent of the student, applicant and tuition preparer."))
        if self.invoice_id or self.scholarship_state != "submitted":
            raise UserError(_("Only a pending request on unbilled tuition can be reviewed."))
        self.sudo().write({
            "scholarship_state": decision,
            "decided_by_id": self.env.uid,
            "decided_at": fields.Datetime.now(),
        })

    def action_approve_scholarship(self):
        self._decide_scholarship("approved")

    def action_reject_scholarship(self):
        self._decide_scholarship("rejected")

    def action_issue_invoice(self):
        self.ensure_one()
        if not self.env.user.has_group("formula_campus_finance.group_billing_officer"):
            raise AccessError(_("Only billing officers can issue tuition invoices."))
        self.check_access("read")
        self._lock_workflow()
        if self.invoice_id:
            return self.action_open_invoice()
        if self.scholarship_state == "submitted":
            raise UserError(_("The scholarship request must be reviewed before invoicing."))
        user = self.student_id.sudo().user_id
        if user != self.portal_user_id or user.partner_id != self.partner_id or not user.active or not user.has_group("base.group_portal"):
            raise UserError(_("The student's Portal account has changed. Review the account link before invoicing."))
        product = self.tariff_id.product_id
        tuition_label = _("Tuition — %s", self.term_id.code)
        lines = [Command.create({"product_id": product.id, "name": tuition_label, "price_unit": self.amount})]
        if self.scholarship_state == "approved":
            lines.append(Command.create({
                "product_id": product.id,
                "name": _("Scholarship — %s", self.term_id.code),
                "price_unit": -self.award_amount,
            }))
        invoice = self.env["account.move"].with_context({}, allowed_company_ids=[self.company_id.id]).create({
            "company_id": self.company_id.id,
            "move_type": "out_invoice",
            "partner_id": self.partner_id.id,
            "currency_id": self.currency_id.id,
            "invoice_date": fields.Date.context_today(self),
            "invoice_origin": tuition_label,
            "invoice_line_ids": lines,
        })
        invoice.action_post()
        self.sudo().write({"invoice_id": invoice.id})
        return self.action_open_invoice()

    def action_open_invoice(self):
        self.ensure_one()
        self.check_access("read")
        if not self.invoice_id:
            raise UserError(_("No invoice has been issued."))
        self.invoice_id.check_access("read")
        return {
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "res_id": self.invoice_id.id,
            "view_mode": "form",
            "target": "current",
        }
