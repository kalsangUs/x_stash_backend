"""
Create the bookmarked_tweets table in Supabase.
Uses the direct Postgres connection URL (Supabase Dashboard → Project Settings → Database → Connection string URI).
Run once: python create_tweets_table.py
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Supabase Dashboard → Project Settings → Database → Connection string (URI)
# Format: postgresql://postgres.[project-ref]:[YOUR-PASSWORD]@aws-0-[region].pooler.supabase.com:6543/postgres
DATABASE_URL = os.getenv("SUPABASE_DB_URL") or os.getenv("DATABASE_URL")


def main():
    if not DATABASE_URL:
        print("Set SUPABASE_DB_URL or DATABASE_URL in .env (Supabase → Project Settings → Database → Connection string URI).")
        print("Alternatively, run supabase_schema.sql in Supabase Dashboard → SQL Editor.")
        return

    try:
        import psycopg2
    except ImportError:
        print("Install psycopg2: pip install psycopg2-binary")
        return

    sql_path = Path(__file__).parent / "supabase_schema.sql"
    sql = sql_path.read_text()

    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
        print("Table bookmarked_tweets created (or already exists).")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
