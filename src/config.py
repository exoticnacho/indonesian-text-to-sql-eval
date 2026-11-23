"""Konfigurasi P3: .env + engine Postgres."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def database_url() -> str:
    return os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/text2sql")


def get_engine():
    url = database_url()
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return create_engine(url)


def max_query_seconds() -> int:
    """Batas waktu eksekusi query (guardrail)."""
    return int(os.getenv("MAX_QUERY_SECONDS", "10"))


def with_timeout(conn, seconds: int | None = None):
    """Terapkan statement_timeout pada transaksi saat ini (Postgres)."""
    seconds = seconds or max_query_seconds()
    if conn.dialect.name == "postgresql":
        conn.execute(text(f"SET LOCAL statement_timeout = {int(seconds) * 1000}"))
    return conn