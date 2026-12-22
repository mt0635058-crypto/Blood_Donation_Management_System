"""End-to-end API tests against the disposable CI database only."""

import os
import sys
import unittest
import uuid
from datetime import date, timedelta
from pathlib import Path

from werkzeug.security import check_password_hash

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import app as application


@unittest.skipUnless(os.getenv("CI_TEST_DATABASE") == "1", "Requires disposable CI MySQL")
class MySQLWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.getenv("DB_NAME") != "lifeline_ci_test" or os.getenv("DB_HOST") not in {"127.0.0.1", "localhost"}:
            raise RuntimeError("Refusing to run against a non-CI database.")

    def setUp(self):
        self.client = application.app.test_client()

    def register(self, role):
        email = f"ci-{uuid.uuid4().hex}@example.test"
        data = {
            "firstName": "Test", "lastName": "User", "email": email,
            "password": "Test-only-password-42", "phone": "01000000000",
            "dateOfBirth": "1995-01-01", "role": role,
        }
        response = self.client.post("/api/auth/register", json=data)
        self.assertEqual(response.status_code, 201, response.get_json())
        return data, response.get_json()["user"]["id"]

    def test_registration_login_and_password_hash(self):
        data, user_id = self.register("Donor")
        connection = application.get_db_connection()
        self.assertIsNotNone(connection)
        cursor = connection.cursor()
        try:
            cursor.execute("SELECT Password_Hash FROM users WHERE User_ID=%s", (user_id,))
            stored_hash = cursor.fetchone()[0]
            self.assertNotEqual(stored_hash, data["password"])
            self.assertTrue(check_password_hash(stored_hash, data["password"]))
        finally:
            cursor.close()
            connection.close()
        self.assertEqual(self.client.post("/api/auth/register", json=data).status_code, 409)
        self.assertEqual(self.client.post("/api/auth/logout").status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)
        self.assertEqual(self.client.post("/api/auth/login", json={
            "email": data["email"], "password": "incorrect",
        }).status_code, 401)
        self.assertEqual(self.client.post("/api/auth/login", json={
            "email": data["email"], "password": data["password"],
        }).status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me").get_json()["user"]["id"], user_id)

    def test_donor_onboarding_remains_pending(self):
        self.register("Donor")
        profile = self.client.put("/api/donor/profile", json={"city": "Cairo", "availability": "available"})
        self.assertEqual(profile.status_code, 202)
        form = {"bloodType": "O+", "consent": True, "answers": {str(i): "no" for i in range(1, 10)}}
        self.assertEqual(self.client.post("/api/donor/medical-form", json={**form, "consent": False}).status_code, 400)
        submitted = self.client.post("/api/donor/medical-form", json=form)
        self.assertEqual(submitted.status_code, 201)
        self.assertEqual(submitted.get_json()["reviewStatus"], "Pending")
        overview = self.client.get("/api/donor/overview")
        self.assertEqual(overview.status_code, 200)
        self.assertEqual(overview.get_json()["donor"]["screeningStatus"], "pending")
        self.assertEqual(self.client.post("/api/donor/responses", json={
            "requestId": 1, "response": "accept",
        }).status_code, 403)
        self.assertEqual(self.client.get("/api/requester/requests").status_code, 403)

    def test_requester_request_lifecycle(self):
        self.register("Requester")
        data = {
            "bloodType": "A+", "quantity": 2, "location": "Cairo",
            "hospitalName": "Fictional Test Hospital",
            "requiredDate": (date.today() + timedelta(days=7)).isoformat(),
        }
        self.assertEqual(self.client.post("/api/requester/requests", json={**data, "quantity": 0}).status_code, 400)
        created = self.client.post("/api/requester/requests", json=data)
        self.assertEqual(created.status_code, 201)
        request_id = created.get_json()["request"]["id"]
        listing = self.client.get("/api/requester/requests")
        self.assertEqual(listing.status_code, 200)
        self.assertIn(request_id, [item["id"] for item in listing.get_json()["requests"]])
        self.assertEqual(self.client.put(f"/api/requester/requests/{request_id}", json={"status": "Cancelled"}).status_code, 200)
        self.assertEqual(self.client.put(f"/api/requester/requests/{request_id}", json={"status": "Cancelled"}).status_code, 409)
        self.assertEqual(self.client.get("/api/donors/search?bloodType=invalid").status_code, 400)
        self.assertEqual(self.client.get("/api/stats").status_code, 200)
        self.assertEqual(self.client.get("/api/donor/profile").status_code, 403)


if __name__ == "__main__":
    unittest.main()
