"""Trigger and verify a configured Render demo deployment without logging secrets."""
import json
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen


def hook_for_revision(hook, revision):
    url = urlsplit(hook)
    query = dict(parse_qsl(url.query))
    if (url.scheme != "https" or url.hostname != "api.render.com" or url.username or url.password
            or not url.path.startswith("/deploy/") or not query.get("key")
            or not re.fullmatch(r"[0-9a-f]{40}", revision)):
        raise ValueError("Invalid deploy configuration.")
    query["ref"] = revision
    return urlunsplit((url.scheme, url.netloc, url.path, urlencode(query), ""))


def demo_origin(value):
    url = urlsplit(value)
    if (url.scheme != "https" or not url.hostname or url.username or url.password
            or url.path not in ("", "/") or url.query or url.fragment):
        raise ValueError("Invalid demo origin.")
    return value.rstrip("/")


def main():
    revision = os.environ.get("DEPLOY_REVISION", "")
    try:
        hook = hook_for_revision(os.environ.get("RENDER_DEPLOY_HOOK_URL", ""), revision)
        origin = demo_origin(os.environ.get("LIFELINE_DEMO_URL", ""))
        with urlopen(Request(hook, method="POST"), timeout=30) as response:
            if response.status not in (200, 202):
                raise ValueError("Deploy was not accepted.")
    except (ValueError, HTTPError, URLError, TimeoutError):
        raise SystemExit("Deploy trigger failed. Check the private configuration.") from None
    print("Deploy accepted. Waiting for the requested revision and database readiness.")
    for _ in range(60):
        try:
            with urlopen(origin + "/api/health", timeout=10) as response:
                health = json.load(response)
            if health.get("demo") is True and health.get("revision") == revision:
                with urlopen(origin + "/api/ready", timeout=10) as response:
                    if response.status == 200 and json.load(response).get("status") == "ready":
                        print("Requested demo revision is healthy.")
                        return
        except (ValueError, HTTPError, URLError, TimeoutError):
            pass
        time.sleep(10)
    raise SystemExit("Deployment did not become healthy within the wait period. Check Render logs.")


if __name__ == "__main__":
    main()
