import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_vercel_deployment import public_origin, verify


class VercelDeploymentTests(unittest.TestCase):
    def test_origin_validation(self):
        self.assertEqual(public_origin("https://example.vercel.app/"), "https://example.vercel.app")
        for value in ("http://example.vercel.app", "https://example.vercel.app.evil.test",
                      "https://example.vercel.app/path", "https://user@example.vercel.app"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                public_origin(value)

    @patch("verify_vercel_deployment.get_json")
    def test_matching_revision_and_database_required(self, get_json):
        revision = "a" * 40
        get_json.side_effect = [{"demo": True, "revision": revision}, {"status": "ready"}]
        self.assertTrue(verify("https://example.vercel.app", revision, attempts=1))
        get_json.side_effect = [{"demo": True, "revision": "b" * 40}]
        self.assertFalse(verify("https://example.vercel.app", revision, attempts=1))

    def test_invalid_revision_rejected(self):
        with self.assertRaises(ValueError):
            verify("https://example.vercel.app", "main", attempts=1)


if __name__ == "__main__":
    unittest.main()
