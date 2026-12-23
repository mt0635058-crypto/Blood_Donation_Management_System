"""Verify the public Vercel deployment without exposing credentials."""
import json
import os
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def public_origin(value):
    parsed = urlsplit(value)
    if (parsed.scheme != "https" or not re.fullmatch(r"[a-z0-9-]+\.vercel\.app", parsed.netloc)
            or parsed.path not in ("", "/") or parsed.query or parsed.fragment):
        raise ValueError("Expected an HTTPS Vercel application origin.")
    return value.rstrip("/")


def get_json(url):
    request = Request(url, headers={"Accept": "application/json", "Cache-Control": "no-cache"})
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def verify(origin, revision, attempts=30):
    origin = public_origin(origin)
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Expected a full Git revision.")
    for attempt in range(attempts):
        try:
            health = get_json(origin + "/api/health")
            if health.get("demo") is True and health.get("revision") == revision:
                if get_json(origin + "/api/ready").get("status") == "ready":
                    return True
        except (ValueError, HTTPError, URLError, TimeoutError):
            pass
        if attempt + 1 < attempts:
            time.sleep(10)
    return False


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--validate-url":
            public_origin(sys.argv[2])
        elif not verify(os.environ.get("LIFELINE_PUBLIC_URL", ""), os.environ.get("GITHUB_SHA", "")):
            raise SystemExit("The requested revision did not become ready.")
        else:
            print("The requested revision and database are ready.")
    except ValueError as error:
        raise SystemExit(str(error)) from None
