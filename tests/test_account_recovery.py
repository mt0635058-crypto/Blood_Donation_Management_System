import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import account_recovery as recovery
import app as application


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        recovery._limits.clear()
        self.client = application.app.test_client()

    def test_mail_requires_secure_origin_and_stable_secret(self):
        env = {"PUBLIC_BASE_URL": "http://example.test", "FLASK_SECRET_KEY": "x" * 32,
               "SMTP_HOST": "smtp.example.test", "SMTP_FROM": "sender@example.test"}
        with patch.dict(os.environ, env, clear=True):
            self.assertIsNone(recovery.mail_settings())
            os.environ["PUBLIC_BASE_URL"] = "https://example.test"
            self.assertIsNotNone(recovery.mail_settings())
            os.environ["FLASK_SECRET_KEY"] = "short"
            self.assertIsNone(recovery.mail_settings())

    def test_invalid_tokens_and_missing_configuration(self):
        with patch("account_recovery.mail_settings", return_value=None):
            self.assertEqual(self.client.post("/api/auth/forgot-password", json={"email": "a@example.test"}).status_code, 503)
            self.assertEqual(self.client.post("/api/auth/support", json={"email": "a@example.test", "message": "Test message"}).status_code, 503)
        self.assertEqual(self.client.post("/api/auth/reset-password", json={"token": "invalid", "password": "test-password"}).status_code, 400)

    def test_support_uses_configured_recipient(self):
        with patch("account_recovery.mail_settings", return_value=("https://example.test",)), \
             patch.dict(os.environ, {"SUPPORT_EMAIL": "help@example.test"}), \
             patch("account_recovery.send_mail") as send:
            result = self.client.post("/api/auth/support", json={"email": "user@example.test", "message": "Test support request"})
            self.assertEqual(result.status_code, 200)
            self.assertEqual(send.call_args.args[1], "help@example.test")

    def test_rejects_cross_origin_and_limits_requests(self):
        self.assertEqual(self.client.post("/api/auth/forgot-password", json={"email": "a@example.test"},
                         headers={"Origin": "https://untrusted.example"}).status_code, 403)
        for _ in range(10):
            self.client.post("/api/auth/reset-password", json={})
        self.assertEqual(self.client.post("/api/auth/reset-password", json={}).status_code, 429)


if __name__ == "__main__":
    unittest.main()
