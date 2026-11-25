"""Anotasi dua pass pada subset 30 pertanyaan berstrata.

Pass A = SQL acuan manual di golden_set.csv.
Pass B = anotasi ulang independen oleh model (tanpa melihat Pass A).

Ini BUKAN inter-annotator manusia; kappa mengukur konsistensi antara anotasi
manual dan anotasi model. Dicatat sebagai batasan di README.
"""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from sklearn.metrics import cohen_kappa_score

from src.config import get_engine
from src.eval.execution_accuracy import execution_accuracy
from src.llm.free_policy import RequestBudget
from src.llm.graph import SCHEMA_TEXT
from src.llm.providers import LLMClient, ModelRef

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "data" / "golden" / "golden_set.csv"
ANN_DIR = ROOT / "data" / "golden" / "annotations"
ANN_DIR.mkdir(parents=True, exist_ok=True)

PROMPT = """Kamu adalah anotator SQL. Tanpa melihat jawaban siapa pun, tulis query PostgreSQL
untuk pertanyaan berikut. Kembalikan HANYA SQL, tanpa penjelasan.

Skema:
{schema}

Pertanyaan: {question}
SQL:"""


def subset():
    rows = list(csv.DictReader(GOLDEN.open(encoding="utf-8")))
    out = []
    for diff, k in (("mudah", 10), ("sedang", 12), ("sulit", 8)):
        out.extend([r for r in rows if r["difficulty"] == diff][:k])
    return out


def main():
    # Opsi 2: Pass B memakai model API KEDUA, bukan model yang sama dengan
    # Pass A/generate (Groq). Ini mengukur konsistensi antar-model independen.
    os.environ.setdefault("LLM_PROVIDER", "groq")
    os.environ.setdefault("LLM_MODEL", "openai/gpt-oss-120b")
    questions = subset()
    client = LLMClient(
        ModelRef(os.environ["LLM_PROVIDER"], os.environ["LLM_MODEL"]),
        RequestBudget(max_requests=60),
    )
    engine = get_engine()

    rows_a, rows_b = [], []
    for r in questions:
        prompt = PROMPT.format(schema=SCHEMA_TEXT, question=r["question"])
        try:
            raw = client.complete(prompt)
            sql_b = raw.strip().split(";")[0]
            if "```" in sql_b:
                sql_b = sql_b.split("```")[1].strip()
        except Exception as exc:  # noqa: BLE001
            sql_b = ""
            print("ERR", r["id"], exc)
        acc = execution_accuracy(engine, r["gold_sql"], sql_b) if sql_b else {"match": False}
        rows_a.append({"id": r["id"], "difficulty": r["difficulty"], "sql": r["gold_sql"]})
        rows_b.append({
            "id": r["id"], "difficulty": r["difficulty"], "sql": sql_b,
            "execution_equivalent": acc.get("match", False),
        })
        print(r["id"], r["difficulty"], acc.get("match"), flush=True)

    with (ANN_DIR / "pass_a.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "difficulty", "sql"])
        w.writeheader(); w.writerows(rows_a)
    with (ANN_DIR / "pass_b.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "difficulty", "sql", "execution_equivalent"])
        w.writeheader(); w.writerows(rows_b)

    y_true = [1] * len(rows_a)
    y_pred = [1 if r["execution_equivalent"] else 0 for r in rows_b]
    agreement = sum(y_pred) / len(y_pred)
    result = {
        "n": len(rows_a),
        "pass": "A=manual gold, B=model API kedua (Groq GPT-OSS-120B)",
        "agreement_execution": round(agreement, 4),
        "cohen_kappa": round(cohen_kappa_score(y_true, y_pred), 4),
        "catatan": "Pass B = model independen, bukan manusia; bukan inter-annotator agreement.",
    }
    (ANN_DIR / "agreement.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(result)


if __name__ == "__main__":
    main()