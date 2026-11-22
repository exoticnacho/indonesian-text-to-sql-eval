"""Cache respons LLM berbasis hash(prompt + model + temperature).

Re-run harus menghasilkan 0 panggilan API.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "llm_cache.sqlite"


def _key(prompt: str, model: str, temperature: float) -> str:
    payload = f"{model}|{temperature}|{prompt}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT NOT NULL, model TEXT, created_at TEXT)"
    )
    conn.commit()
    return conn


def get(prompt: str, model: str, temperature: float = 0.0):
    conn = _conn()
    try:
        row = conn.execute("SELECT value FROM cache WHERE key = ?", (_key(prompt, model, temperature),)).fetchone()
        return json.loads(row[0]) if row else None
    finally:
        conn.close()


def put(prompt: str, model: str, value, temperature: float = 0.0) -> None:
    conn = _conn()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO cache (key, value, model, created_at) VALUES (?,?,?,datetime('now'))",
            (_key(prompt, model, temperature), json.dumps(value, ensure_ascii=False), model),
        )
        conn.commit()
    finally:
        conn.close()


def stats() -> dict:
    conn = _conn()
    try:
        total = conn.execute("SELECT COUNT(*) FROM cache").fetchone()[0]
        return {"entries": total}
    finally:
        conn.close()