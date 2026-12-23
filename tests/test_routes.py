"""Fast tests that never connect to a real database."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import app as application
import requesters


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.client = application.app.test_client()
        current = patch.object(application, "_session_is_current", return_value=True)
        current.start()
        self.addCleanup(current.stop)
        for target in (application, requesters):
            mock = patch.object(target, "get_db_connection", return_value=None)
            mock.start()
            self.addCleanup(mock.stop)

    def test_frontend_and_health(self):
        for path in ("/", "/style.css", "/script.js", "/blood-request.html", "/forms.css", "/forms.js"):
            with self.subTest(path=path):
                with self.client.get(path) as response:
                    self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/health").json["status"], "running")
        self.assertEqual(self.client.get("/backend/.env").status_code, 404)

    def test_authentication_required(self):
        for path in ("/api/auth/me", "/api/donor/profile", "/api/donor/overview",
                     "/api/requester/profile", "/api/requester/requests", "/api/donors/search"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 401)

    def test_registration_validation(self):
        response = self.client.post("/api/auth/register", json={})
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json)

    def test_registration_requires_acknowledgement_and_valid_types(self):
        valid = {"firstName": "Test", "lastName": "User", "email": "test@example.test",
                 "password": "test-password", "phone": "01000000000",
                 "dateOfBirth": "1995-01-01", "role": "Donor", "termsAccepted": True}
        self.assertEqual(self.client.post("/api/auth/register", json={**valid, "termsAccepted": False}).status_code, 400)
        self.assertEqual(self.client.post("/api/auth/register", json={**valid, "firstName": None}).status_code, 400)
        self.assertEqual(self.client.post("/api/auth/register", json={**valid, "phone": "not-a-number"}).status_code, 400)

    def test_policy_assets_and_private_cache(self):
        for path in ("/policies.html", "/support.html", "/recovery.js"):
            with self.client.get(path) as response:
                self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/health").headers["Cache-Control"], "no-store")

    def test_role_restrictions(self):
        with self.client.session_transaction() as session:
            session["user_id"] = 1
            session["user_role"] = "Requester"
        self.assertEqual(self.client.get("/api/donor/profile").status_code, 403)
        with self.client.session_transaction() as session:
            session["user_role"] = "Donor"
        self.assertEqual(self.client.get("/api/requester/requests").status_code, 403)

    def test_database_unavailable(self):
        self.assertEqual(self.client.get("/api/stats").status_code, 503)

    def test_invalid_json_and_untrusted_origins(self):
        self.assertEqual(self.client.post("/api/auth/register", json=[]).status_code, 400)
        self.assertEqual(self.client.post("/api/auth/login", json={}, headers={"Origin": "https://untrusted.example"}).status_code, 403)
        self.assertEqual(self.client.post("/api/auth/logout", headers={"Origin": "https://untrusted.example"}).status_code, 403)

    def test_stale_role_is_rejected(self):
        from unittest.mock import MagicMock
        connection = MagicMock()
        connection.cursor.return_value.fetchone.return_value = ("Requester",)
        with self.client.session_transaction() as session:
            session["user_id"] = 1
            session["user_role"] = "Donor"
        with patch.object(application, "get_db_connection", return_value=connection):
            self.assertEqual(self.client.get("/api/donor/profile").status_code, 401)
        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)

    def test_logout_clears_session(self):
        with self.client.session_transaction() as session:
            session["user_id"] = 1
            session["user_role"] = "Donor"
        self.assertEqual(self.client.post("/api/auth/logout").status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)


if __name__ == "__main__":
    unittest.main()
