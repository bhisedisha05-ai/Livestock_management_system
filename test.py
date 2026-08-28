import os
from urllib.parse import urlparse

import psycopg
from dotenv import load_dotenv

load_dotenv(".env")
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set in the .env file. Copy it from the Neon dashboard.")

parsed = urlparse(DATABASE_URL)
print(f"Testing PostgreSQL connection for host: {parsed.hostname}")

try:
    conn = psycopg.connect(DATABASE_URL, connect_timeout=30, sslmode="require")
    print("CONNECTED")

    with conn.cursor() as cur:
        cur.execute("SELECT 1")
        print(cur.fetchone())

    conn.close()

except Exception as exc:
    print(type(exc).__name__)
    print(repr(exc))