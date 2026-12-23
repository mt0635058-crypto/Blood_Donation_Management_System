"""Initialize an explicitly selected, empty demo database. Never run automatically."""
import argparse
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
load_dotenv(ROOT / "backend" / ".env")
from database import get_db_connection
from deployment_settings import validate_demo_environment


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm-empty-demo", action="store_true", required=True)
    parser.parse_args()
    if os.getenv("LIFELINE_DEPLOYMENT") != "demo" or not re.fullmatch(r"lifeline_demo(?:_[a-z0-9]+)?", os.getenv("DB_NAME", "")):
        raise SystemExit("Refusing to initialize a non-demo database.")
    validate_demo_environment(os.environ)
    connection = get_db_connection()
    if connection is None:
        raise SystemExit("Database unavailable.")
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT DATABASE()")
        if cursor.fetchone()[0] != os.environ["DB_NAME"]:
            raise SystemExit("Unexpected database.")
        cursor.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()")
        if cursor.fetchone()[0]:
            raise SystemExit("Database must be empty. No changes made.")
        schema = (ROOT / "database" / "schema.sql").read_text(encoding="utf-8-sig")
        schema = re.sub(r"(?m)^\s*--.*$", "", schema)
        statements = [s.strip() for s in schema.split(";") if s.strip().upper().startswith(("CREATE TABLE ", "CREATE OR REPLACE VIEW "))]
        if not statements:
            raise SystemExit("No schema definitions found.")
        for statement in statements:
            cursor.execute(statement)
        connection.commit()
        print("Empty demo database initialized.")
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
