import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv


# ============================================================
# SUPPLYSENSE DATABASE INSPECTOR
# ============================================================

# Load .env from project root
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


# ------------------------------------------------------------
# Database configuration
# ------------------------------------------------------------

DB_USER = os.getenv("POSTGRES_USER", "supplysense_admin")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "secure_supplysense_pwd_2026")
DB_HOST = os.getenv("POSTGRES_HOST", "127.0.0.1")
DB_PORT = os.getenv("POSTGRES_PORT", "5433")
DB_NAME = os.getenv("POSTGRES_DB", "supplysense")


# ------------------------------------------------------------
# Formatting helpers
# ------------------------------------------------------------

def line(char="=", length=70):
    print(char * length)


def section(title):
    print()
    line("=")
    print(title)
    line("=")


def format_value(value, max_length=80):
    """
    Make database values easier to read in the terminal.
    """
    if value is None:
        return "NULL"

    value = str(value)

    if len(value) > max_length:
        return value[:max_length - 3] + "..."

    return value


# ------------------------------------------------------------
# Connect
# ------------------------------------------------------------

def connect_database():
    print()
    print("Connecting to PostgreSQL...")
    print(f"Host:     {DB_HOST}")
    print(f"Port:     {DB_PORT}")
    print(f"Database: {DB_NAME}")
    print(f"User:     {DB_USER}")

    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASS,
        )

        print("Connection: OK")
        return conn

    except Exception as exc:
        print()
        print("DATABASE CONNECTION FAILED")
        print("----------------------------------------")
        print(exc)
        raise SystemExit(1)


# ------------------------------------------------------------
# Get tables
# ------------------------------------------------------------

def get_tables(cur):
    cur.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_type = 'BASE TABLE'
        ORDER BY table_name
        """
    )

    return [row[0] for row in cur.fetchall()]


# ------------------------------------------------------------
# Database size
# ------------------------------------------------------------

def show_database_size(cur):
    section("DATABASE SIZE")

    cur.execute(
        """
        SELECT
            pg_size_pretty(pg_database_size(current_database())),
            pg_database_size(current_database())
        """
    )

    pretty_size, bytes_size = cur.fetchone()

    print(f"Database: {DB_NAME}")
    print(f"Size:     {pretty_size}")
    print(f"Bytes:    {bytes_size:,}")


# ------------------------------------------------------------
# Table row counts
# ------------------------------------------------------------

def show_table_summary(cur, tables):
    section("TABLE SUMMARY")

    print(f"{'TABLE':<35} {'ROWS':>15}")
    line("-", 52)

    total_rows = 0

    for table in tables:
        cur.execute(
            f'SELECT COUNT(*) FROM "{table}"'
        )

        count = cur.fetchone()[0]
        total_rows += count

        print(f"{table:<35} {count:>15,}")

    line("-", 52)
    print(f"{'TOTAL ROWS':<35} {total_rows:>15,}")


# ------------------------------------------------------------
# Table sizes
# ------------------------------------------------------------

def show_table_sizes(cur, tables):
    section("TABLE STORAGE SIZE")

    print(f"{'TABLE':<35} {'SIZE':>15}")
    line("-", 52)

    for table in tables:
        cur.execute(
            """
            SELECT pg_size_pretty(
                pg_total_relation_size(%s::regclass)
            )
            """,
            (f"public.{table}",),
        )

        size = cur.fetchone()[0]

        print(f"{table:<35} {size:>15}")


# ------------------------------------------------------------
# Table columns
# ------------------------------------------------------------

def show_table_structure(cur, tables):
    section("TABLE STRUCTURE")

    for table in tables:
        print()
        print(f"[ {table} ]")
        line("-", 60)

        cur.execute(
            """
            SELECT
                column_name,
                data_type,
                is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = %s
            ORDER BY ordinal_position
            """,
            (table,),
        )

        columns = cur.fetchall()

        for column_name, data_type, nullable in columns:
            null_text = "NULL" if nullable == "YES" else "NOT NULL"

            print(
                f"  {column_name:<35}"
                f"{data_type:<20}"
                f"{null_text}"
            )


# ------------------------------------------------------------
# Primary keys
# ------------------------------------------------------------

def show_primary_keys(cur, tables):
    section("PRIMARY KEYS")

    found = False

    for table in tables:
        cur.execute(
            """
            SELECT kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
             AND tc.table_schema = kcu.table_schema
            WHERE tc.constraint_type = 'PRIMARY KEY'
              AND tc.table_schema = 'public'
              AND tc.table_name = %s
            ORDER BY kcu.ordinal_position
            """,
            (table,),
        )

        columns = [row[0] for row in cur.fetchall()]

        if columns:
            found = True
            print(f"{table}: {', '.join(columns)}")

    if not found:
        print("No primary keys found.")


# ------------------------------------------------------------
# Sample rows
# ------------------------------------------------------------

def show_sample_data(cur, tables, limit=5):
    section(f"SAMPLE DATA — FIRST {limit} ROWS")

    for table in tables:
        print()
        print(f"[ {table} ]")
        line("-", 70)

        # Get column names
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = %s
            ORDER BY ordinal_position
            """,
            (table,),
        )

        columns = [row[0] for row in cur.fetchall()]

        if not columns:
            print("No columns found.")
            continue

        # Get sample rows
        cur.execute(
            f'SELECT * FROM "{table}" LIMIT {limit}'
        )

        rows = cur.fetchall()

        if not rows:
            print("Table is empty.")
            continue

        # Print column names
        print()
        print("Columns:")
        print("  " + " | ".join(columns))

        print()
        print("Rows:")

        for index, row in enumerate(rows, start=1):
            values = [
                format_value(value)
                for value in row
            ]

            print(
                f"  {index}. "
                + " | ".join(values)
            )


# ------------------------------------------------------------
# Numeric statistics
# ------------------------------------------------------------

def show_numeric_summary(cur, tables):
    section("NUMERIC COLUMN SUMMARY")

    for table in tables:
        cur.execute(
            """
            SELECT
                column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = %s
              AND data_type IN (
                  'smallint',
                  'integer',
                  'bigint',
                  'numeric',
                  'real',
                  'double precision'
              )
            ORDER BY ordinal_position
            """,
            (table,),
        )

        numeric_columns = [row[0] for row in cur.fetchall()]

        if not numeric_columns:
            continue

        print()
        print(f"[ {table} ]")

        for column in numeric_columns:
            cur.execute(
                f'''
                SELECT
                    COUNT("{column}"),
                    MIN("{column}"),
                    MAX("{column}"),
                    AVG("{column}")
                FROM "{table}"
                '''
            )

            count, minimum, maximum, average = cur.fetchone()

            print(
                f"  {column}: "
                f"count={count:,}, "
                f"min={minimum}, "
                f"max={maximum}, "
                f"avg={average}"
            )


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------

def main():
    line("=")
    print("SUPPLYSENSE DATABASE INSPECTOR")
    line("=")

    conn = connect_database()
    cur = conn.cursor()

    try:
        tables = get_tables(cur)

        section("DATABASE OVERVIEW")

        print(f"Database : {DB_NAME}")
        print(f"Host     : {DB_HOST}")
        print(f"Port     : {DB_PORT}")
        print(f"Tables   : {len(tables)}")

        print()
        print("Tables found:")

        for index, table in enumerate(tables, start=1):
            print(f"  {index:>2}. {table}")

        show_database_size(cur)
        show_table_summary(cur, tables)
        show_table_sizes(cur, tables)
        show_primary_keys(cur, tables)
        show_table_structure(cur, tables)
        show_sample_data(cur, tables, limit=5)
        show_numeric_summary(cur, tables)

        section("INSPECTION COMPLETE")

        print("No database changes were made.")
        print("This script only reads data.")

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()