"""Account recovery and support through a privately configured SMTP service."""
import hashlib
import hmac
import logging
import os
import re
import smtplib
import ssl
import threading
import time
from collections import OrderedDict
from email.message import EmailMessage
from urllib.parse import urlsplit

from flask import Blueprint, jsonify, request, session
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.security import generate_password_hash

recovery = Blueprint("account_recovery", __name__, url_prefix="/api/auth")
EMAIL = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
_limits = OrderedDict()
_limit_lock = threading.Lock()


def password_stamp(password_hash):
    return hashlib.sha256(password_hash.encode("utf-8")).hexdigest()


def valid_email(value):
    return isinstance(value, str) and len(value) <= 100 and bool(EMAIL.fullmatch(value))


def mail_settings():
    if len(os.getenv("FLASK_SECRET_KEY", "")) < 32:
        return None
    base = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
    try:
        url = urlsplit(base)
        local = url.hostname in {"localhost", "127.0.0.1", "::1"}
        if (not url.netloc or url.username or url.password or url.query or url.fragment
                or url.path or (url.scheme != "https" and not (local and url.scheme == "http"))):
            return None
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError:
        return None
    host, sender = os.getenv("SMTP_HOST", ""), os.getenv("SMTP_FROM", "")
    user, password = os.getenv("SMTP_USER", ""), os.getenv("SMTP_PASSWORD", "")
    if not host or not valid_email(sender) or bool(user) != bool(password) or not 1 <= port <= 65535:
        return None
    return base, host, port, sender, user, password


def send_mail(settings, recipient, subject, body):
    _, host, port, sender, user, password = settings
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = sender, recipient, subject
    message.set_content(body)
    with smtplib.SMTP(host, port, timeout=10) as smtp:
        smtp.ehlo()
        smtp.starttls(context=ssl.create_default_context())
        smtp.ehlo()
        if user:
            smtp.login(user, password)
        smtp.send_message(message)


def limited(key, maximum=5, window=900):
    now = time.monotonic()
    with _limit_lock:
        count, start = _limits.pop(key, (0, now))
        if now - start >= window:
            count, start = 0, now
        _limits[key] = (count + 1, start)
        while len(_limits) > 10000:
            _limits.popitem(last=False)
        return count >= maximum


def clear_limit(key):
    with _limit_lock:
        _limits.pop(key, None)


def create_recovery(db_cursor, api_error, secret_key):
    signer = URLSafeTimedSerializer(secret_key, salt="lifeline-password-reset-v1")

    @recovery.post("/forgot-password")
    def forgot_password():
        data = request.get_json(silent=True)
        email = data.get("email", "").strip().lower() if isinstance(data, dict) and isinstance(data.get("email"), str) else ""
        if not valid_email(email):
            raise api_error("Enter a valid email address.")
        if limited(("forgot", request.remote_addr)):
            raise api_error("Too many attempts. Try again later.", 429)
        settings = mail_settings()
        if not settings:
            raise api_error("Password recovery is not configured. Contact the project administrator.", 503)
        connection, cursor = db_cursor()
        try:
            cursor.execute("SELECT User_ID, Password_Hash FROM users WHERE Email=%s", (email,))
            row = cursor.fetchone()
        finally:
            cursor.close()
            connection.close()
        if row:
            token = signer.dumps({"id": row[0], "stamp": password_stamp(row[1])})
            link = settings[0] + "/support.html#reset=" + token

            def deliver():
                try:
                    send_mail(settings, email, "Lifeline password reset",
                              "Use this link within 20 minutes to reset your password: " + link +
                              "\nIf you did not request this, ignore this message.")
                except (OSError, smtplib.SMTPException, ValueError):
                    logging.getLogger("lifeline.mail").warning("Password reset delivery failed.")
            threading.Thread(target=deliver, daemon=True).start()
        return jsonify({"message": "If the account exists, a reset link will be sent."})

    @recovery.post("/reset-password")
    def reset_password():
        if limited(("reset", request.remote_addr), maximum=10):
            raise api_error("Too many attempts. Try again later.", 429)
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not isinstance(data.get("token"), str):
            raise api_error("A valid reset link is required.")
        password = data.get("password")
        if not isinstance(password, str) or not 8 <= len(password) <= 128:
            raise api_error("Use a password between 8 and 128 characters.")
        try:
            payload = signer.loads(data["token"], max_age=1200)
            if not isinstance(payload, dict) or type(payload.get("id")) is not int or not isinstance(payload.get("stamp"), str):
                raise ValueError
        except (BadSignature, ValueError):
            raise api_error("This reset link is invalid or expired.") from None
        connection, cursor = db_cursor()
        try:
            cursor.execute("SELECT Password_Hash FROM users WHERE User_ID=%s FOR UPDATE", (payload["id"],))
            row = cursor.fetchone()
            if not row or not hmac.compare_digest(password_stamp(row[0]), payload["stamp"]):
                raise api_error("This reset link is invalid or expired.")
            cursor.execute("UPDATE users SET Password_Hash=%s WHERE User_ID=%s",
                           (generate_password_hash(password), payload["id"]))
            connection.commit()
            session.clear()
            return jsonify({"message": "Password updated. Sign in again."})
        finally:
            cursor.close()
            connection.close()

    @recovery.post("/support")
    def support():
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not valid_email(data.get("email")):
            raise api_error("Enter a valid reply email.")
        message = data.get("message")
        if not isinstance(message, str) or not 10 <= len(message.strip()) <= 2000:
            raise api_error("Enter a message between 10 and 2000 characters.")
        if limited(("support", request.remote_addr), maximum=3):
            raise api_error("Too many attempts. Try again later.", 429)
        settings, recipient = mail_settings(), os.getenv("SUPPORT_EMAIL", "")
        if not settings or not valid_email(recipient):
            raise api_error("Support email is not configured. Contact the project administrator.", 503)
        try:
            send_mail(settings, recipient, "Lifeline support request",
                      "Reply email: " + data["email"] + "\n\n" + message.strip())
        except (OSError, smtplib.SMTPException, ValueError):
            raise api_error("Support delivery failed. Please try again later.", 503) from None
        return jsonify({"message": "Your support request was sent."})

    return recovery
