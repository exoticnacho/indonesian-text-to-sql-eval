"""Execution accuracy: bandingkan hasil query model vs SQL acuan."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text

from src.guardrails.validator import validate


def run_sql(engine, sql: str) -> tuple[bool, list[dict], str]:
    safe, validated = validate(sql)
    if not safe:
        return False, [], validated
    try:
        from src.config import with_timeout

        with engine.connect() as conn:
            with_timeout(conn)
            rows = conn.execute(text(validated)).fetchall()
            return True, [dict(r._mapping) for r in rows], ""
    except Exception as e:  # noqa: BLE001
        return False, [], str(e)


def normalize_rows(rows: list[dict]) -> list[tuple]:
    if not rows:
        return []
    keys = list(rows[0].keys())
    out = []
    for r in rows:
        out.append(tuple(sorted((k, _norm(v)) for k, v in r.items())))
    return sorted(out)


def _norm(v: Any):
    if isinstance(v, float):
        return round(v, 4)
    return v


def execution_accuracy(engine, gold_sql: str, pred_sql: str) -> dict:
    gold_ok, gold_rows, gold_err = run_sql(engine, gold_sql)
    pred_ok, pred_rows, pred_err = run_sql(engine, pred_sql)

    if not gold_ok:
        return {"gold_ok": False, "pred_ok": pred_ok, "match": False, "error": gold_err}
    if not pred_ok:
        return {"gold_ok": True, "pred_ok": False, "match": False, "error": pred_err}
    match = normalize_rows(gold_rows) == normalize_rows(pred_rows)
    return {"gold_ok": True, "pred_ok": True, "match": match, "error": ""}