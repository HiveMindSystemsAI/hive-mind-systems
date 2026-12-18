import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from gateway_keys import GatewayKeys, PUBLIC_SCOPES


class TestGatewayKeys(unittest.TestCase):
    def setUp(self):
        self.g = GatewayKeys()
        self.token, self.rec = self.g.issue(
            "lisa", ["board:relay", "sync:read", "code:propose"], now=1000)

    def test_verify_ok_and_scope(self):
        self.assertTrue(self.g.verify(self.token, "board:relay", now=1001))
        self.assertFalse(self.g.verify(self.token, "router:route", now=1001))

    def test_wrong_secret_and_agent(self):
        bad = self.token[:-2] + "xx"
        self.assertFalse(self.g.verify(bad, "board:relay", now=1001))
        self.assertFalse(self.g.verify(
            self.token.replace("gk_lisa_", "gk_helix_"), "board:relay", now=1001))

    def test_forbidden_scopes_ungrantable(self):
        for s in ("private:read", "secrets:read", "publish", "pay", "submit", "admin"):
            with self.assertRaises(ValueError):
                self.g.issue("lisa", [s])

    def test_expiry_and_ttl_cap(self):
        self.assertFalse(self.g.verify(
            self.token, "board:relay", now=self.rec.expires_at + 1))
        with self.assertRaises(ValueError):
            self.g.issue("lisa", ["sync:read"], ttl_seconds=91 * 86400)

    def test_revoke(self):
        self.assertTrue(self.g.revoke(self.rec.key_id, "test"))
        self.assertFalse(self.g.verify(self.token, "board:relay", now=1001))

    def test_rotate_revokes_old(self):
        new_token, new = self.g.rotate(self.rec.key_id, now=1002)
        self.assertFalse(self.g.verify(self.token, "board:relay", now=1003))
        self.assertTrue(self.g.verify(new_token, "board:relay", now=1003))
        self.assertEqual(new.rotated_from, self.rec.key_id)

    def test_no_raw_secret_at_rest_or_ledger(self):
        secret = self.token.rsplit(".", 1)[1]
        self.assertNotIn(secret, self.g.store_json())
        self.assertNotIn(secret, json.dumps(self.g.ledger.entries))
        self.assertNotIn("secret_hash", json.dumps(self.rec.public_view()))

    def test_ledger_chain_and_tamper(self):
        self.g.verify(self.token, "board:relay", now=1001)
        self.assertTrue(self.g.ledger.verify())
        self.g.ledger.entries[0]["detail"] = "tampered"
        self.assertFalse(self.g.ledger.verify())

    def test_pending_record_has_no_secret(self):
        rec = self.g.prepare_pending("lisa", ["board:relay", "sync:read"])
        self.assertEqual(rec.status, "pending-secure-delivery")
        self.assertEqual(rec.secret_hash, "")
        self.assertFalse(self.g.verify("gk_lisa_pending-lisa.x", "board:relay"))

    def test_public_scopes_only(self):
        self.assertTrue(all(":" in s for s in PUBLIC_SCOPES))


if __name__ == "__main__":
    unittest.main()
