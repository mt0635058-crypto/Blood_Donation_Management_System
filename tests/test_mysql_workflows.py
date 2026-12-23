"""End-to-end API tests against the disposable CI database only."""

import os
import re
import sys
import unittest
import uuid
import threading
from unittest.mock import patch
from datetime import date, timedelta
from pathlib import Path

from werkzeug.security import check_password_hash

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import app as application


@unittest.skipUnless(os.getenv("CI_TEST_DATABASE") == "1", "Requires disposable CI MySQL")
class MySQLWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not re.fullmatch(r"lifeline_ci_test|lifeline_review_[a-f0-9]{16}", os.getenv("DB_NAME", "")) or os.getenv("DB_HOST") not in {"127.0.0.1", "localhost"}:
            raise RuntimeError("Refusing to run against a non-CI database.")

    def setUp(self):
        self.client = application.app.test_client()

    def register(self, role):
        email = f"ci-{uuid.uuid4().hex}@example.test"
        data = {
            "firstName": "Test", "lastName": "User", "email": email,
            "password": "Test-only-password-42", "phone": "01000000000",
            "dateOfBirth": "1995-01-01", "role": role, "termsAccepted": True,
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
        self.assertEqual(self.client.put("/api/donor/availability", json={"availability": "available"}).status_code, 403)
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

    def test_staff_booking_workflow(self):
        from datetime import datetime
        from werkzeug.security import generate_password_hash

        donor_client = self.client
        self.register("Donor")
        self.assertEqual(donor_client.put("/api/donor/profile", json={"city": "Cairo", "availability": "available"}).status_code, 202)
        form = donor_client.post("/api/donor/medical-form", json={
            "bloodType": "O+", "consent": True, "answers": {str(i): "no" for i in range(1, 10)},
        })
        self.assertEqual(form.status_code, 201)
        form_id = form.json["formId"]

        self.client = application.app.test_client()
        requester = self.client
        self.register("Requester")
        created = requester.post("/api/requester/requests", json={
            "bloodType": "O+", "quantity": 1, "location": "Cairo",
            "hospitalName": "Fictional CI Hospital",
            "requiredDate": (date.today() + timedelta(days=7)).isoformat(),
        })
        self.assertEqual(created.status_code, 201)
        request_id = created.json["request"]["id"]

        def staff_client(role):
            email = f"ci-{uuid.uuid4().hex}@example.test"
            connection = application.get_db_connection()
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "INSERT INTO users (First_Name,Last_Name,Email,Password_Hash,user_role) VALUES (%s,%s,%s,%s,%s)",
                    ("Test", "Staff", email, generate_password_hash("Test-only-password-42"), role),
                )
                connection.commit()
            finally:
                cursor.close()
                connection.close()
            client = application.app.test_client()
            self.assertEqual(client.post("/api/auth/login", json={"email": email, "password": "Test-only-password-42"}).status_code, 200)
            return client

        coordinator = staff_client("Coordinator")
        medical = staff_client("Medical Staff")
        self.assertEqual(donor_client.get("/api/staff/workspace").status_code, 403)
        self.assertEqual(medical.put(f"/api/staff/medical-forms/{form_id}", json={"decision": "Approved"}).status_code, 200)
        self.assertNotIn(request_id, [r["id"] for r in donor_client.get("/api/donor/overview").json["donor"]["requests"]])
        self.assertEqual(donor_client.post("/api/donor/responses", json={"requestId": request_id, "response": "accept"}).status_code, 409)
        self.assertEqual(coordinator.put(f"/api/requests/{request_id}/status", json={"status": "Approved"}).status_code, 200)
        self.assertIn(request_id, [r["id"] for r in donor_client.get("/api/donor/overview").json["donor"]["requests"]])
        from concurrent.futures import ThreadPoolExecutor
        cookie = donor_client.get_cookie("session").value
        def respond(_):
            client = application.app.test_client()
            client.set_cookie("session", cookie)
            return client.post("/api/donor/responses", json={"requestId": request_id, "response": "accept"}).status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(respond, range(2))), [201, 409])
        workspace = coordinator.get("/api/staff/workspace")
        self.assertEqual(workspace.status_code, 200)
        response_id = next(r["Response_ID"] for r in workspace.json["responses"] if r["Request_ID"] == request_id)
        self.assertEqual(requester.get(f"/api/requests/{request_id}/responses").status_code, 200)
        appointment = (datetime.now() + timedelta(days=2)).replace(microsecond=0).isoformat()
        booking = coordinator.post("/api/staff/bookings", json={"responseId": response_id, "appointment": appointment})
        self.assertEqual(booking.status_code, 201)
        booking_id = booking.json["bookingId"]
        self.assertEqual(coordinator.put(f"/api/staff/bookings/{booking_id}/status", json={"status": "Confirmed"}).status_code, 200)
        self.assertEqual(medical.put(f"/api/staff/bookings/{booking_id}/donation-status", json={"status": "In_Progress"}).status_code, 409)
        self.assertEqual(medical.get("/api/staff/workspace").json["requests"], [])
        second = requester.post("/api/requester/requests", json={
            "bloodType": "O+", "quantity": 1, "location": "Cairo",
            "hospitalName": "Fictional Second Hospital",
            "requiredDate": (date.today() + timedelta(days=7)).isoformat(),
        })
        self.assertEqual(second.status_code, 201)
        second_id = second.json["request"]["id"]
        self.assertEqual(coordinator.put(f"/api/requests/{second_id}/status", json={"status": "Approved"}).status_code, 200)
        self.assertEqual(donor_client.post("/api/donor/responses", json={"requestId": second_id, "response": "accept"}).status_code, 201)
        responses = coordinator.get("/api/staff/workspace").json["responses"]
        second_response = next(r["Response_ID"] for r in responses if r["Request_ID"] == second_id)
        self.assertEqual(coordinator.post("/api/staff/bookings", json={"responseId": second_response, "appointment": appointment}).status_code, 409)
        later = (datetime.fromisoformat(appointment) + timedelta(hours=1)).isoformat()
        second_booking = coordinator.post("/api/staff/bookings", json={"responseId": second_response, "appointment": later})
        self.assertEqual(second_booking.status_code, 201)
        second_booking_id = second_booking.json["bookingId"]
        self.assertEqual(coordinator.put(f"/api/staff/bookings/{second_booking_id}/status", json={"status": "Cancelled"}).status_code, 200)
        self.assertEqual(coordinator.put(f"/api/requests/{second_id}/status", json={"status": "Cancelled"}).status_code, 200)
        self.assertEqual(coordinator.post("/api/staff/bookings", json={"responseId": second_response, "appointment": later}).status_code, 409)
        self.assertEqual(coordinator.put(f"/api/requests/{request_id}/status", json={"status": "Completed", "confirmFulfilled": True}).status_code, 409)
        connection = application.get_db_connection()
        cursor = connection.cursor()
        try:
            # Only the disposable CI database is used by this test class.
            cursor.execute("UPDATE booking SET Appointment_Date=NOW() - INTERVAL 1 DAY WHERE Booking_ID=%s", (booking_id,))
            connection.commit()
        finally:
            cursor.close()
            connection.close()
        self.assertEqual(medical.put(f"/api/staff/bookings/{booking_id}/donation-status", json={"status": "In_Progress"}).status_code, 400)
        self.assertEqual(medical.put(f"/api/staff/bookings/{booking_id}/donation-status", json={"status": "In_Progress", "confirmEligibility": True}).status_code, 200)
        self.assertEqual(coordinator.put(f"/api/staff/bookings/{booking_id}/status", json={"status": "Cancelled"}).status_code, 409)
        self.assertEqual(medical.put(f"/api/staff/bookings/{booking_id}/donation-status", json={"status": "Completed"}).status_code, 200)
        self.assertEqual(coordinator.put(f"/api/requests/{request_id}/status", json={"status": "Completed"}).status_code, 400)
        self.assertEqual(coordinator.put(f"/api/requests/{request_id}/status", json={"status": "Completed", "confirmFulfilled": True}).status_code, 200)
        self.assertEqual(donor_client.get("/api/donor/overview").json["donor"]["totalDonations"], 1)
        newer = donor_client.post("/api/donor/medical-form", json={
            "bloodType": "O+", "consent": True, "answers": {str(i): "no" for i in range(1, 10)},
        })
        self.assertEqual(newer.status_code, 201)
        self.assertEqual(donor_client.put("/api/donor/availability", json={"availability": "available"}).status_code, 403)
        self.assertEqual(medical.put(f"/api/staff/medical-forms/{form_id}", json={"decision": "Approved"}).status_code, 409)
        self.assertEqual(donor_client.post("/api/donor/medical-form", json={
            "bloodType": "O+", "consent": True, "answers": {str(i): "no" for i in range(1, 10)},
        }).status_code, 409)



    def test_booking_capacity_prevents_overbooking_and_releases_cancelled_slots(self):
        from datetime import datetime
        from werkzeug.security import generate_password_hash

        donors = []
        forms = []
        for _ in range(2):
            self.client = application.app.test_client()
            self.register("Donor")
            donors.append(self.client)
            self.assertEqual(self.client.put("/api/donor/profile", json={"city": "Cairo", "availability": "available"}).status_code, 202)
            form = self.client.post("/api/donor/medical-form", json={
                "bloodType": "O+", "consent": True, "answers": {str(i): "no" for i in range(1, 10)},
            })
            self.assertEqual(form.status_code, 201)
            forms.append(form.json["formId"])

        def staff_client(role):
            email = f"ci-{uuid.uuid4().hex}@example.test"
            connection = application.get_db_connection()
            cursor = connection.cursor()
            try:
                cursor.execute("INSERT INTO users (First_Name,Last_Name,Email,Password_Hash,user_role) VALUES (%s,%s,%s,%s,%s)",
                               ("Test", "Staff", email, generate_password_hash("Test-only-password-42"), role))
                connection.commit()
            finally:
                cursor.close()
                connection.close()
            client = application.app.test_client()
            self.assertEqual(client.post("/api/auth/login", json={"email": email, "password": "Test-only-password-42"}).status_code, 200)
            return client

        medical = staff_client("Medical Staff")
        coordinator = staff_client("Coordinator")
        for form_id in forms:
            self.assertEqual(medical.put(f"/api/staff/medical-forms/{form_id}", json={"decision": "Approved"}).status_code, 200)
        self.client = application.app.test_client()
        self.register("Requester")
        request = self.client.post("/api/requester/requests", json={
            "bloodType": "O+", "quantity": 1, "location": "Cairo", "hospitalName": "Fictional Capacity Hospital",
            "requiredDate": (date.today() + timedelta(days=7)).isoformat(),
        })
        request_id = request.json["request"]["id"]
        self.assertEqual(coordinator.put(f"/api/requests/{request_id}/status", json={"status": "Approved"}).status_code, 200)
        for donor in donors:
            self.assertEqual(donor.post("/api/donor/responses", json={"requestId": request_id, "response": "accept"}).status_code, 201)
        responses = [r["Response_ID"] for r in coordinator.get("/api/staff/workspace").json["responses"] if r["Request_ID"] == request_id]
        self.assertEqual(len(responses), 2)
        appointment = (datetime.now() + timedelta(days=2)).replace(microsecond=0).isoformat()
        first = coordinator.post("/api/staff/bookings", json={"responseId": responses[0], "appointment": appointment})
        self.assertEqual(first.status_code, 201)
        self.assertEqual(coordinator.post("/api/staff/bookings", json={"responseId": responses[1], "appointment": appointment}).status_code, 409)
        self.assertNotIn(request_id, [r["id"] for r in donors[1].get("/api/donor/overview").json["donor"]["requests"]])
        self.assertEqual(coordinator.put(f"/api/staff/bookings/{first.json['bookingId']}/status", json={"status": "Cancelled"}).status_code, 200)
        self.assertEqual(coordinator.post("/api/staff/bookings", json={"responseId": responses[1], "appointment": appointment}).status_code, 201)

    def test_password_recovery_revokes_sessions_and_token(self):
        data, _ = self.register("Requester")
        second = application.app.test_client()
        self.assertEqual(second.post("/api/auth/login", json={
            "email": data["email"], "password": data["password"],
        }).status_code, 200)
        delivered = threading.Event()
        messages = []
        def capture(_settings, recipient, _subject, body):
            messages.append((recipient, body))
            delivered.set()
        with patch("account_recovery.mail_settings", return_value=("http://localhost:5000",)), \
             patch("account_recovery.send_mail", side_effect=capture):
            response = self.client.post("/api/auth/forgot-password", json={"email": data["email"]})
            self.assertEqual(response.status_code, 200)
            self.assertTrue(delivered.wait(5))
        self.assertEqual(messages[0][0], data["email"])
        token = messages[0][1].split("#reset=", 1)[1].split()[0]
        payload = {"token": token, "password": "New-test-password-42"}
        self.assertEqual(self.client.post("/api/auth/reset-password", json=payload).status_code, 200)
        self.assertEqual(second.get("/api/auth/me").status_code, 401)
        self.assertEqual(self.client.post("/api/auth/reset-password", json=payload).status_code, 400)
        self.assertEqual(second.post("/api/auth/login", json={
            "email": data["email"], "password": data["password"],
        }).status_code, 401)
        self.assertEqual(second.post("/api/auth/login", json={
            "email": data["email"], "password": payload["password"],
        }).status_code, 200)


if __name__ == "__main__":
    unittest.main()
