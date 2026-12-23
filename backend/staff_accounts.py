"""Provision staff accounts without storing credentials in source control."""
import re

from werkzeug.security import check_password_hash, generate_password_hash

STAFF_ROLES = {"Coordinator", "Medical Staff"}


def validate_account(account):
    email, first, last, role, password = account
    if not isinstance(email, str) or len(email) > 100 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()):
        raise ValueError("A valid staff email is required.")
    if not all(isinstance(name, str) and 0 < len(name.strip()) <= 50 for name in (first, last)):
        raise ValueError("Staff names must contain 1 to 50 characters.")
    if role not in STAFF_ROLES or not isinstance(password, str) or len(password) < 8:
        raise ValueError("A staff role and password of at least 8 characters are required.")
    return email.strip().lower(), first.strip(), last.strip(), role, password


def provision_accounts(connection, accounts):
    """Create missing accounts atomically. Never reset or repurpose an existing account."""
    accounts = [validate_account(account) for account in accounts]
    if len({account[0] for account in accounts}) != len(accounts):
        raise ValueError("Staff emails must be distinct.")
    cursor = connection.cursor(dictionary=True)
    results = []
    try:
        for email, first, last, role, password in accounts:
            cursor.execute("SELECT user_role, Password_Hash FROM users WHERE Email=%s FOR UPDATE", (email,))
            existing = cursor.fetchone()
            if existing:
                if existing["user_role"] != role or not check_password_hash(existing["Password_Hash"], password):
                    raise ValueError("An existing account does not match the requested staff role or password.")
                results.append(False)
                continue
            cursor.execute(
                "INSERT INTO users (First_Name,Last_Name,Email,Password_Hash,user_role) VALUES (%s,%s,%s,%s,%s)",
                (first, last, email, generate_password_hash(password), role),
            )
            results.append(True)
        connection.commit()
        return results
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()

def migrate_staff_roles(connection):
    """Extend the legacy role enum without changing existing role values."""
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, EXTRA FROM information_schema.COLUMNS "
                       "WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='users' AND COLUMN_NAME='user_role'")
        column = cursor.fetchone()
        current = "enum('Donor','Requester')"
        target = "enum('Donor','Requester','Coordinator','Medical Staff')"
        if not column or column["IS_NULLABLE"] != "NO" or column["COLUMN_DEFAULT"] is not None or column["EXTRA"]:
            raise ValueError("Unexpected role column definition; manual review is required.")
        if column["COLUMN_TYPE"] == target:
            return False
        if column["COLUMN_TYPE"] != current:
            raise ValueError("Unexpected role values; manual review is required.")
        cursor.execute("ALTER TABLE users MODIFY COLUMN user_role "
                       "ENUM('Donor','Requester','Coordinator','Medical Staff') NOT NULL")
        return True
    finally:
        cursor.close()
