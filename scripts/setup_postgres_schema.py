"""Verify the provisioned authoritative PostgreSQL schema without changing it."""
from backend.db import REQUIRED_TABLES, engine
from sqlalchemy import text

if __name__ == "__main__":
    with engine.connect() as conn:
        tables = {row[0] for row in conn.execute(text("""
            SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'
        """))}
    missing = [table for table in REQUIRED_TABLES if table not in tables]
    if missing:
        raise SystemExit("Missing authoritative tables: " + ", ".join(missing))
    print("Authoritative PostgreSQL schema verified; no changes made.")
