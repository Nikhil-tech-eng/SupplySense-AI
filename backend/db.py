"""Shared synchronous PostgreSQL engine and session dependency.

The validated warehouse schema is provisioned separately. This module only
connects to it and verifies that the required tables are present.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env")

DB_USER = os.getenv("POSTGRES_USER", "supplysense_admin")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "secure_supplysense_pwd_2026")
DB_HOST = os.getenv("POSTGRES_HOST", "127.0.0.1")
DB_PORT = os.getenv("POSTGRES_PORT", "5433")
DB_NAME = os.getenv("POSTGRES_DB", "supplysense")

DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=10, max_overflow=20)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


REQUIRED_TABLES = [
    "dim_products",
    "dim_warehouses",
    "dim_suppliers",
    "bridge_supplier_sku",
    "fact_daily_demand",
    "fact_daily_inventory",
    "fact_daily_features",
    "fact_purchase_orders",
]


def ensure_database_initialized() -> None:
    """Verify connectivity and required tables without changing PostgreSQL."""
    try:
        with engine.connect() as conn:
            existing = {
                row[0]
                for row in conn.execute(text(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'public'"
                ))
            }
            missing = [table for table in REQUIRED_TABLES if table not in existing]
            if missing:
                raise RuntimeError(
                    "Missing authoritative PostgreSQL tables: " + ", ".join(missing)
                )
        print("Connected to PostgreSQL; authoritative schema verified.")
    except Exception as exc:  # pragma: no cover - startup guard
        print(f"PostgreSQL schema verification failed: {exc}")


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
