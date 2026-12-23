"""MySQL connection factory."""
import os

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error

load_dotenv()


def get_db_connection():
    try:
        tls = {}
        if os.getenv("DB_SSL_CA"):
            tls = {"ssl_ca": os.environ["DB_SSL_CA"], "ssl_verify_cert": True, "ssl_verify_identity": True}
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT", 3306)),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
            connection_timeout=5,
            **tls,
        )
        if connection.is_connected():
            # Lock parent rows explicitly in workflow transactions. READ COMMITTED
            # avoids gap locks on absent responses and bookings.
            connection.start_transaction(isolation_level="READ COMMITTED")
            return connection
        connection.close()
    except (Error, ValueError):
        # The API returns a generic unavailable message without credentials.
        return None
