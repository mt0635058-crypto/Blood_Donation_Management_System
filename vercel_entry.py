"""Vercel adapter for the existing Flask application."""
import os

import certifi

os.environ.setdefault("DB_SSL_CA", certifi.where())

from backend.app import app  # noqa: E402,F401
