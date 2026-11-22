"""Self-repair: kirim error eksekusi + SQL gagal, minta perbaikan."""

from __future__ import annotations

REPAIR_PROMPT = """Kamu adalah asisten SQL. Query berikut gagal dieksekusi.

Pertanyaan: {question}
SQL gagal: {sql}
Error: {error}

Perbaiki query sehingga valid dan menjawab pertanyaan. Kembalikan HANYA SQL, tanpa penjelasan.
"""


def build_repair_prompt(question: str, sql: str, error: str) -> str:
    return REPAIR_PROMPT.format(question=question, sql=sql, error=error)