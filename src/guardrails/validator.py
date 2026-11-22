"""Guardrail SQL: read-only, tolak DDL/DML, paksa LIMIT, timeout."""

from __future__ import annotations

import re

import sqlglot
from sqlglot import exp

FORBIDDEN_KEYWORDS = {
    "insert", "update", "delete", "drop", "alter", "truncate",
    "create", "grant", "revoke", "copy", "vacuum", "attach",
    "detach", "pragma",
}

MAX_LIMIT = 200
DEFAULT_LIMIT = 50


def _strip_comments(sql: str) -> str:
    # Hapus komentar baris dan blok
    sql = re.sub(r"--.*?$", "", sql, flags=re.MULTILINE)
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
    return sql.strip()


def is_safe_query(sql: str) -> bool:
    """True hanya kalau statement adalah SELECT/WITH tunggal tanpa DDL/DML."""
    sql = _strip_comments(sql)
    if not sql:
        return False
    # Tolak multiple statements
    if ";" in sql.rstrip(";"):
        return False
    try:
        parsed = sqlglot.parse_one(sql, read="postgres")
    except Exception:  # noqa: BLE001
        return False
    if parsed is None:
        return False
    # Hanya SELECT atau WITH (CTE) yang diizinkan
    if not isinstance(parsed, (exp.Select, exp.With, exp.Union, exp.Intersect, exp.Except)):
        return False
    # Cek node berbahaya
    for node in parsed.walk():
        if isinstance(node, (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create,
                            exp.Alter, exp.TruncateTable, exp.Command)):
            return False
    # Cek keyword terlarang (case-insensitive) pada teks
    lower = sql.lower()
    for kw in FORBIDDEN_KEYWORDS:
        if re.search(rf"\b{kw}\b", lower):
            return False
    return True


def enforce_limit(sql: str, max_limit: int = MAX_LIMIT) -> str:
    """Tambahkan LIMIT kalau belum ada; batasi kalau melebihi max_limit."""
    sql = _strip_comments(sql).rstrip(";").strip()
    try:
        parsed = sqlglot.parse_one(sql, read="postgres")
    except Exception:  # noqa: BLE001
        return sql
    if not isinstance(parsed, (exp.Select, exp.With, exp.Union, exp.Intersect, exp.Except)):
        return sql
    # Cari LIMIT yang ada
    limit_node = parsed.find(exp.Limit)
    if limit_node is None:
        parsed = parsed.copy()
        parsed.set("limit", exp.Limit(expression=exp.Literal.number(DEFAULT_LIMIT)))
        return parsed.sql(dialect="postgres")
    # Batasi
    try:
        current = int(limit_node.expression.this)
    except (AttributeError, ValueError, TypeError):
        return parsed.sql(dialect="postgres")
    if current > max_limit:
        limit_node.set("expression", exp.Literal.number(max_limit))
    return parsed.sql(dialect="postgres")


def validate(sql: str) -> tuple[bool, str]:
    """Kembalikan (aman?, sql_aman_atau_alasan)."""
    if not is_safe_query(sql):
        return False, "Query ditolak: hanya SELECT yang diizinkan."
    return True, enforce_limit(sql)