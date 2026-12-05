from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestCampusRequestThrottle(TransactionCase):
    def test_counter_and_purpose_separation(self):
        limiter = self.env["formula.campus.rate.bucket"]
        for _attempt in range(limiter.LIMITS["application"]):
            self.assertTrue(limiter._allow_peer("application", "192.0.2.18"))
        self.assertFalse(limiter._allow_peer("application", "192.0.2.18"))
        self.assertTrue(limiter._allow_peer("status", "192.0.2.18"))
        self.assertTrue(limiter._allow_peer("application", "192.0.2.19"))
