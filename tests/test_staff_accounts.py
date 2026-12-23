import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from staff_accounts import migrate_staff_roles, provision_accounts


class StaffAccountsTests(unittest.TestCase):
    def setUp(self):
        self.connection = MagicMock()
        self.cursor = self.connection.cursor.return_value

    def test_legacy_migration_and_current_schema(self):
        column = {"COLUMN_TYPE": "enum('Donor','Requester')", "IS_NULLABLE": "NO", "COLUMN_DEFAULT": None, "EXTRA": ""}
        self.cursor.fetchone.return_value = column
        self.assertTrue(migrate_staff_roles(self.connection))
        self.assertIn("ALTER TABLE users", self.cursor.execute.call_args.args[0])
        self.cursor.reset_mock()
        column["COLUMN_TYPE"] = "enum('Donor','Requester','Coordinator','Medical Staff')"
        self.assertFalse(migrate_staff_roles(self.connection))
        self.assertEqual(self.cursor.execute.call_count, 1)

    def test_unexpected_schema_is_not_changed(self):
        self.cursor.fetchone.return_value = {"COLUMN_TYPE": "varchar(20)", "IS_NULLABLE": "NO", "COLUMN_DEFAULT": None, "EXTRA": ""}
        with self.assertRaises(ValueError):
            migrate_staff_roles(self.connection)
        self.assertEqual(self.cursor.execute.call_count, 1)

    def test_existing_account_cannot_be_reassigned(self):
        self.cursor.fetchone.return_value = {"user_role": "Donor", "Password_Hash": "unused"}
        with self.assertRaises(ValueError):
            provision_accounts(self.connection, [("staff@example.test", "Test", "Staff", "Coordinator", "test-password")])
        self.connection.rollback.assert_called_once()
        self.connection.commit.assert_not_called()

    def test_duplicate_emails_rejected_before_writing(self):
        account = ("staff@example.test", "Test", "Staff", "Coordinator", "test-password")
        with self.assertRaises(ValueError):
            provision_accounts(self.connection, [account, account])
        self.cursor.execute.assert_not_called()
