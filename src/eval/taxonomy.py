"""Taksonomi error: kolom salah, join salah, agregasi salah, filter salah,
salah tafsir, halusinasi tabel."""

from __future__ import annotations

import re


ERROR_TYPES = [
    "kolom_salah",
    "join_salah",
    "agregasi_salah",
    "filter_salah",
    "salah_tafsir",
    "halusinasi_tabel",
    "syntax_error",
    "refusal",
    "lainnya",
]


def classify(gold_sql: str, pred_sql: str, error: str, match: bool) -> str:
    if match:
        return "benar"
    if not pred_sql or pred_sql.strip().upper() == "REFUSE":
        return "refusal"
    if error:
        if "does not exist" in error.lower() or "relation" in error.lower():
            return "halusinasi_tabel"
        return "syntax_error"
    gold_l = gold_sql.lower()
    pred_l = pred_sql.lower()
    # tabel halusinasi
    for t in ("provinsi", "kota", "sekolah", "guru", "siswa", "mata_pelajaran", "nilai"):
        if t in pred_l and t not in gold_l:
            return "halusinasi_tabel"
    # join
    if gold_l.count("join") != pred_l.count("join"):
        return "join_salah"
    # agregasi
    for agg in ("avg", "count", "sum", "max", "min"):
        if (agg in gold_l) != (agg in pred_l):
            return "agregasi_salah"
    # filter
    if "where" in gold_l and "where" not in pred_l:
        return "filter_salah"
    if "where" in pred_l and "where" not in gold_l:
        return "filter_salah"
    return "kolom_salah"