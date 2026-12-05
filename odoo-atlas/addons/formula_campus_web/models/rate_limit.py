"""Short lived pseudonymous request counters shared by all Odoo HTTP workers."""
import hashlib
import hmac
import ipaddress
import time

from odoo import api, fields, models


class CampusRateBucket(models.TransientModel):
    _name = "formula.campus.rate.bucket"
    _description = "Public campus request throttle"
    _transient_max_hours = 0.15
    WINDOW = 300
    # Shared labs may have one NAT address. Retain the stricter per-session
    # form guard and leave enough peer capacity for students to work together.
    LIMITS = {"application": 18, "inquiry": 24, "status": 50}

    peer = fields.Char(required=True)
    purpose = fields.Char(required=True)
    slot = fields.Integer(required=True, index=True)
    attempts = fields.Integer(required=True, default=1)

    _sql_constraints = [("peer_window_unique", "unique(peer, purpose, slot)", "A distinct request bucket is required.")]

    @api.model
    def _allow_peer(self, purpose, address):
        limit = self.LIMITS[purpose]
        slot = int(time.time()) // self.WINDOW
        try:
            ip = ipaddress.ip_address(address)
            # Keep a single bucket when a device rotates IPv6 privacy addresses.
            address = str(ipaddress.IPv6Network((ip, 64), strict=False)) if ip.version == 6 else str(ip)
        except ValueError:
            address = "unknown"
        secret = self.env["ir.config_parameter"].sudo().get_param("database.secret")
        if not secret:
            return False
        peer = hmac.new(secret.encode(), f"formula-campus:{slot}:{address}".encode(), hashlib.sha256).hexdigest()
        # Scoped parameterized upsert serializes count changes across sessions/workers.
        # Keep expiration explicit because cron is disabled in the presentation profile.
        self.env.cr.execute("DELETE FROM formula_campus_rate_bucket WHERE slot < %s", (slot - 2,))
        self.env.cr.execute("""
            INSERT INTO formula_campus_rate_bucket
                (peer, purpose, slot, attempts, create_uid, write_uid, create_date, write_date)
            VALUES (%s, %s, %s, 1, %s, %s, now(), now())
            ON CONFLICT (peer, purpose, slot)
            DO UPDATE SET attempts = LEAST(formula_campus_rate_bucket.attempts + 1, %s), write_date = now()
            RETURNING attempts
        """, (peer, purpose, slot, self.env.uid, self.env.uid, limit + 1))
        return self.env.cr.fetchone()[0] <= limit
