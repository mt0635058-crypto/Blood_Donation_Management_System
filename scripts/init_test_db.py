"""Initialize only the explicitly selected disposable CI database."""

import os
import re
from pathlib import Path

import mysql.connector


def main():
    if (
        os.getenv("CI_TEST_DATABASE") != "1"
        or not re.fullmatch(r"lifeline_ci_test|lifeline_review_[a-f0-9]{16}", os.getenv("DB_NAME", ""))
        or os.getenv("DB_HOST") not in {"127.0.0.1", "localhost"}
    ):
        raise SystemExit("Refusing to initialize a database without the isolated CI configuration.")

    schema = (Path(__file__).resolve().parents[1] / "database" / "schema.sql").read_text(encoding="utf-8-sig")
    schema = re.sub(r"(?m)^\s*--.*$", "", schema)
    statements = [
        statement.strip()
        for statement in schema.split(";")
        if statement.strip().upper().startswith(("CREATE TABLE ", "CREATE OR REPLACE VIEW "))
    ]
    if not statements:
        raise SystemExit("No schema definitions found.")
    connection = mysql.connector.connect(
        host=os.environ["DB_HOST"],
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        connection_timeout=10,
    )
    try:
        cursor = connection.cursor()
        try:
            for statement in statements:
                cursor.execute(statement)
        finally:
            cursor.close()
    finally:
        connection.close()
    print("Isolated CI schema initialized.")


if __name__ == "__main__":
    main()
