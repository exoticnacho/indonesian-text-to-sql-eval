"""Baseline non-LLM: pencocokan template/keyword ke query siap pakai.

Tanpa baseline ini, seluruh evaluasi P3 tidak sah.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

TEMPLATES = [
    # (keywords, sql)
    (["jumlah", "siswa"], "SELECT COUNT(*) FROM siswa"),
    (["jumlah", "guru"], "SELECT COUNT(*) FROM guru"),
    (["jumlah", "sekolah"], "SELECT COUNT(*) FROM sekolah"),
    (["rata-rata", "nilai"], "SELECT AVG(nilai) FROM nilai"),
    (["rata rata", "nilai"], "SELECT AVG(nilai) FROM nilai"),
    (["nilai tertinggi", "max"], "SELECT MAX(nilai) FROM nilai"),
    (["nilai terendah", "min"], "SELECT MIN(nilai) FROM nilai"),
    (["siswa", "laki"], "SELECT COUNT(*) FROM siswa WHERE jenis_kelamin = 'L'"),
    (["siswa", "perempuan"], "SELECT COUNT(*) FROM siswa WHERE jenis_kelamin = 'P'"),
    (["akreditasi", "a"], "SELECT COUNT(*) FROM sekolah WHERE akreditasi = 'A'"),
    (["provinsi"], "SELECT nama FROM provinsi"),
    (["mata pelajaran"], "SELECT nama FROM mata_pelajaran"),
]


def match(question: str) -> str | None:
    q = question.lower()
    best = None
    best_score = 0
    for keywords, sql in TEMPLATES:
        score = sum(1 for kw in keywords if kw in q)
        if score > best_score and score == len(keywords):
            best_score = score
            best = sql
    return best


class TemplateMatcher:
    def predict(self, question: str) -> str | None:
        return match(question)