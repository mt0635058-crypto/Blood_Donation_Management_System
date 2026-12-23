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
