"""Deployment configuration tests without network access."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))
from deployment_settings import validate_demo_environment
from trigger_render_deploy import demo_origin, hook_for_revision


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.env = {
            "LIFELINE_DEPLOYMENT": "demo", "FLASK_SECRET_KEY": "x" * 32,
            "DB_NAME": "lifeline_demo", "DB_HOST": "127.0.0.1",
            "DB_USER": "test", "DB_PASSWORD": "test-only",
            "PUBLIC_BASE_URL": "https://demo.example.test", "FLASK_DEBUG": "false",
        }

    def test_local_mode_and_valid_demo(self):
        self.assertFalse(validate_demo_environment({}))
        self.assertTrue(validate_demo_environment(self.env))

    def test_demo_rejects_unsafe_settings(self):
        for key, value in (("FLASK_SECRET_KEY", "short"), ("DB_NAME", "blood_donation_db"),
                           ("PUBLIC_BASE_URL", "http://demo.example.test"), ("FLASK_DEBUG", "true"),
                           ("DB_PASSWORD", ""), ("DB_HOST", "db.example.test"), ("DB_SSL_CA", "missing-ca.pem")):
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                validate_demo_environment({**self.env, key: value})

    def test_hook_pins_exact_commit_and_validates_origin(self):
        revision = "a" * 40
        hook = hook_for_revision("https://api.render.com/deploy/srv-test?key=example", revision)
        self.assertIn("ref=" + revision, hook)
        with self.assertRaises(ValueError):
            hook_for_revision("https://other.example/deploy/srv-test?key=example", revision)
        with self.assertRaises(ValueError):
            hook_for_revision("https://api.render.com/deploy/srv-test?key=example", "main")
        self.assertEqual(demo_origin("https://demo.example.test/"), "https://demo.example.test")
        with self.assertRaises(ValueError):
            demo_origin("http://demo.example.test")


if __name__ == "__main__":
    unittest.main()
