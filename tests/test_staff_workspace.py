"""Tests for staff workspace access and role scoped data without MySQL."""
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import app as application


class StaffWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.client = application.app.test_client()
        current = patch.object(application, "_session_is_current", return_value=True)
        current.start()
        self.addCleanup(current.stop)
        self.connection = MagicMock()
        self.cursor = self.connection.cursor.return_value
        self.patch = patch.object(application, "get_db_connection", return_value=self.connection)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def login(self):
        with self.client.session_transaction() as session:
            session["user_id"] = 42
            session["user_role"] = "Coordinator"

    def test_denies_nonstaff_database_role(self):
        self.login()
        self.cursor.fetchone.return_value = {"user_role": "Donor"}
        self.assertEqual(self.client.get("/api/staff/workspace").status_code, 403)
        self.cursor.close.assert_called_once()
        self.connection.close.assert_called_once()

    def test_medical_staff_does_not_receive_coordinator_records(self):
        self.login()
        self.cursor.fetchone.return_value = {"user_role": "Medical Staff"}
        self.cursor.fetchall.side_effect = [[{"Form_ID": 1}], []]
        response = self.client.get("/api/staff/workspace")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["role"], "Medical Staff")
        self.assertEqual(response.json["requests"], [])
        self.assertEqual(response.json["responses"], [])

    def test_coordinator_receives_workspace(self):
        self.login()
        self.cursor.fetchone.return_value = {"user_role": "Coordinator"}
        self.cursor.fetchall.side_effect = [[{"Request_ID": 2}], [], []]
        response = self.client.get("/api/staff/workspace")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["requests"], [{"Request_ID": 2}])

    def test_coordinator_cannot_read_medical_forms(self):
        self.login()
        self.cursor.fetchone.return_value = {"user_role": "Coordinator"}
        self.assertEqual(self.client.get("/api/staff/medical-forms").status_code, 403)
        self.assertEqual(self.client.put("/api/staff/medical-forms/1", json={"decision": "Approved"}).status_code, 403)

    def test_medical_staff_cannot_update_requests(self):
        self.login()
        self.cursor.fetchone.return_value = {"user_role": "Medical Staff"}
        self.assertEqual(self.client.put("/api/requests/1/status", json={"status": "Approved"}).status_code, 403)

    def test_staff_assets_are_served(self):
        for path in ("/staff.html", "/staff.css", "/staff.js", "/staff-workflows.js", "/accessibility.js", "/accessibility.css"):
            with self.subTest(path=path), self.client.get(path) as response:
                self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
