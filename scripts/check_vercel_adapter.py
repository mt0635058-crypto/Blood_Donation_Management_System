"""Check deployment configuration and frontend routes without a database."""
import json
import os
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.pop("LIFELINE_DEPLOYMENT", None)

config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
assert config["tool"]["vercel"]["entrypoint"] == "vercel_entry:app"
requirements = set((ROOT / "backend/requirements.txt").read_text(encoding="utf-8").splitlines())
assert requirements.issubset(set(config["project"]["dependencies"]))
vercel = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
assert "vercel_entry.py" in vercel["functions"]

from vercel_entry import app  # noqa: E402

with app.test_client() as client:
    for path in ("/", "/style.css", "/script.js", "/staff.html", "/api/health"):
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code)
    assert client.get("/backend/.env").status_code == 404
print("Vercel adapter checks passed.")
