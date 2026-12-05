from secrets import token_urlsafe

from lxml import html

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingHttpCommon


@tagged("post_install", "-at_install")
class TestCampusFinance(AccountTestInvoicingHttpCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = cls.env
        billing_group = "formula_campus_finance.group_billing_officer"
        reviewer_group = "formula_campus_finance.group_scholarship_reviewer"
        cls.billing = new_test_user(env, login="test_campus_billing", groups=f"{billing_group},{reviewer_group}")
        cls.reviewer = new_test_user(env, login="test_campus_reviewer", groups=reviewer_group)
        cls.auditor = new_test_user(
            env, login="test_campus_auditor", groups="formula_campus_finance.group_finance_auditor",
        )
        cls.portal_password = token_urlsafe()
        cls.portal_user, cls.other_user = (
            new_test_user(env, login=f"test_campus_{label}", groups="base.group_portal", password=cls.portal_password)
            for label in ("student", "other")
        )
        household = env["res.partner"].create({"name": "Test household", "is_company": True})
        (cls.portal_user | cls.other_user).partner_id.parent_id = household
        program = env["campus.program"].sudo().create({"name": "Test program", "code": "CF-PROG", "department": "Testing"})
        cls.student, cls.other_student = env["campus.student"].sudo().create([
            {"name": name, "user_id": user.id, "student_code": code, "program_id": program.id}
            for name, user, code in (
                ("Test student", cls.portal_user, "CF-A"), ("Other student", cls.other_user, "CF-B"),
            )
        ])
        term = env["campus.academic.term"].sudo().create({
            "name": "Campus Finance Test Term", "code": "CF-TERM",
            "date_start": "2027-01-10", "date_end": "2027-05-01",
            "registration_start": "2027-01-01", "registration_end": "2027-01-10", "add_drop_end": "2027-01-15",
        })
        product = env["product.product"].create({
            "name": "Test tuition service",
            "type": "service",
            "taxes_id": [Command.clear()],
            "property_account_income_id": cls.company_data["default_account_revenue"].id,
        })
        cls.tariff = env["formula.campus.tariff"].with_user(cls.billing).create({
            "term_id": term.id, "product_id": product.id, "amount": 1000, "award_amount": 250,
        })
        cls.cash = cls.company_data["default_journal_cash"]
        cls.manual = cls.cash.inbound_payment_method_line_ids.filtered(lambda line: line.code == "manual")
        cls.manual.payment_account_id = cls.cash.default_account_id

    def _prepare_tuition(self, student):
        return self.env["formula.campus.tuition"].with_user(self.billing).create({
            "tariff_id": self.tariff.id, "student_id": student.id,
        })

    def test_portal_scholarship_approval_invoice_and_cash_payment(self):
        tuition = self._prepare_tuition(self.student)
        self.tariff.write({"amount": 1200, "award_amount": 300})
        self.assertEqual((tuition.amount, tuition.award_amount), (1000, 250))
        other = self._prepare_tuition(self.other_student)

        self.authenticate(self.portal_user.login, self.portal_password)
        self.assertIn("/my/campus-finance", self.url_open("/my").text)
        page = self.url_open("/my/campus-finance")
        self.assertEqual(page.status_code, 200)
        path = f"/my/campus-finance/{tuition.id}/scholarship"
        other_path = f"/my/campus-finance/{other.id}/scholarship"
        self.assertIn(path, page.text)
        self.assertNotIn(other_path, page.text)
        token, = html.fromstring(page.content).xpath(f"//form[@action='{path}']/input[@name='csrf_token']/@value")
        self.assertEqual(self.url_open(path, data={"note": "Without a token"}).status_code, 400)
        self.assertEqual(self.url_open(other_path, data={"csrf_token": token, "note": "Wrong account"}).status_code, 404)
        self.assertEqual(self.url_open(path, data={
            "csrf_token": token, "note": "A test scholarship application",
        }, allow_redirects=False).status_code, 303)
        self.assertEqual(tuition.scholarship_state, "submitted")
        self.assertEqual(other.scholarship_state, "none")

        with self.assertRaises(UserError):
            tuition.action_issue_invoice()
        with self.assertRaises(AccessError):
            tuition.action_approve_scholarship()
        tuition.with_user(self.reviewer).action_approve_scholarship()
        audit = tuition.with_user(self.auditor).read([
            "scholarship_state", "requested_by_id", "requested_at", "decided_by_id", "decided_at",
        ])[0]
        self.assertEqual(audit["scholarship_state"], "approved")
        self.assertEqual(audit["requested_by_id"][0], self.portal_user.id)
        self.assertEqual(audit["decided_by_id"][0], self.reviewer.id)
        self.assertTrue(audit["requested_at"] and audit["decided_at"])

        invoice_action = tuition.action_issue_invoice()
        invoice = tuition.invoice_id
        self.assertEqual(tuition.action_issue_invoice()["res_id"], invoice_action["res_id"])
        self.assertEqual(invoice.state, "posted")
        self.assertEqual(sorted(invoice.invoice_line_ids.mapped("price_unit")), [-250, 1000])
        self.assertEqual(invoice.amount_residual, 750)
        self.assertEqual(invoice.partner_id, self.portal_user.partner_id)
        self.assertTrue(invoice.formula_is_campus_invoice)
        self.assertFalse(invoice.access_token)

        for user in (self.portal_user, self.other_user):
            self.assertFalse(invoice.with_user(user).has_access("read"))
            self.assertFalse(invoice.invoice_line_ids.with_user(user).has_access("read"))

        wizard = self.env["account.payment.register"].with_user(self.billing).with_context(
            active_model="account.move", active_ids=invoice.ids,
        ).create({"journal_id": self.cash.id, "payment_method_line_id": self.manual.id})
        wizard.action_create_payments()
        self.assertEqual(invoice.payment_state, "paid")
        self.assertEqual(invoice.amount_residual, 0)
        settled = self.url_open("/my/campus-finance")
        self.assertIn(invoice.name, settled.text)
        self.assertIn(">Paid<", settled.text)
        self.authenticate(self.other_user.login, self.portal_password)
        self.assertNotIn(invoice.name, self.url_open("/my/campus-finance").text)

    def test_rejection_and_least_privilege(self):
        tuition = self._prepare_tuition(self.student)
        with self.assertRaises(AccessError):
            tuition.with_user(self.portal_user).read(["request_note"])
        with self.assertRaises(AccessError):
            tuition.with_user(self.other_user)._submit_scholarship("Wrong account")
        with self.assertRaises(AccessError):
            tuition.with_user(self.reviewer).action_issue_invoice()
        with self.assertRaises(AccessError):
            tuition.with_user(self.auditor).action_reject_scholarship()
        with self.assertRaises(AccessError):
            tuition.write({"scholarship_state": "approved"})
        with self.assertRaises(ValidationError):
            self.env["formula.campus.tuition"].with_user(self.billing).create({
                "tariff_id": self.tariff.id, "student_id": self.student.id, "scholarship_state": "approved",
            })
        with self.assertRaises(ValidationError):
            tuition.with_user(self.portal_user)._submit_scholarship(" ")
        tuition.with_user(self.portal_user)._submit_scholarship("Test rejection")
        with self.assertRaises(UserError):
            tuition.with_user(self.portal_user)._submit_scholarship("Duplicate request")
        tuition.with_user(self.reviewer).action_reject_scholarship()
        with self.assertRaises(UserError):
            tuition.with_user(self.reviewer).action_approve_scholarship()
        tuition.action_issue_invoice()
        self.assertEqual(tuition.invoice_id.amount_total, 1000)
        self.assertEqual(tuition.scholarship_state, "rejected")
