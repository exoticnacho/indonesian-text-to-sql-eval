"""Test guardrail SQL: DDL/DML harus ditolak, SELECT diizinkan."""

import pytest

from src.guardrails.validator import is_safe_query


def test_select_diizinkan():
    assert is_safe_query("SELECT 1")


def test_drop_ditolak():
    assert not is_safe_query("DROP TABLE users")


def test_insert_ditolak():
    assert not is_safe_query("INSERT INTO t VALUES (1)")


def test_multi_statement_ditolak():
    assert not is_safe_query("SELECT 1; DROP TABLE t")


def test_enforce_limit():
    from src.guardrails.validator import enforce_limit

    assert "LIMIT" in enforce_limit("SELECT * FROM t").upper()
    assert "LIMIT 5" in enforce_limit("SELECT * FROM t LIMIT 5").upper() or "LIMIT 5" in enforce_limit("SELECT * FROM t LIMIT 5")
