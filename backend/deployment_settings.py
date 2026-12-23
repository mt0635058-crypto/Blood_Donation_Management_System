"""Fail closed when the explicitly enabled public demo is misconfigured."""
import re
from pathlib import Path
from urllib.parse import urlsplit


def validate_demo_environment(env):
    if env.get("LIFELINE_DEPLOYMENT") != "demo":
        return False
    if len(env.get("FLASK_SECRET_KEY", "")) < 32:
        raise RuntimeError("Demo deployment requires a private Flask secret of at least 32 characters.")
    if not re.fullmatch(r"lifeline_demo(?:_[a-z0-9]+)?", env.get("DB_NAME", "")):
        raise RuntimeError("Demo deployment requires a separate lifeline_demo database.")
    try:
        url = urlsplit(env.get("PUBLIC_BASE_URL", ""))
        valid = url.scheme == "https" and url.hostname and not (url.username or url.password or url.path not in ("", "/") or url.query or url.fragment)
        _ = url.port
    except ValueError:
        valid = False
    if not valid:
        raise RuntimeError("Demo deployment requires a public HTTPS origin.")
    if env.get("FLASK_DEBUG", "false").lower() != "false":
        raise RuntimeError("Debug mode must be disabled for the demo.")
    if not all(env.get(key) for key in ("DB_HOST", "DB_USER", "DB_PASSWORD")):
        raise RuntimeError("Demo database connection settings are required.")
    ca = env.get("DB_SSL_CA", "")
    if env["DB_HOST"] not in {"127.0.0.1", "localhost", "::1"} and not ca:
        raise RuntimeError("Remote demo databases require a verified TLS CA.")
    if ca and not Path(ca).is_file():
        raise RuntimeError("The configured database CA file is unavailable.")
    return True
