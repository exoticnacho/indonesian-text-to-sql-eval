"""Ablasi P3 pada subset 60 pertanyaan berstrata (cache dimatikan).

Mengukur execution accuracy dan berapa kali self-repair benar-benar dipakai.
"""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from src.config import get_engine
from src.eval.execution_accuracy import execution_accuracy
from src.llm import cache as _cache
from src.llm.graph import run

_cache.get = lambda *a, **k: None  # ablasi tidak boleh memakai cache

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GOLDEN = PROJECT_ROOT / "data" / "golden" / "golden_set.csv"


def subset():
    rows = list(csv.DictReader(GOLDEN.open(encoding="utf-8")))
    out = []
    for diff, k in (("mudah", 20), ("sedang", 25), ("sulit", 15)):
        out.extend([r for r in rows if r["difficulty"] == diff][:k])
    return out


def run_config(env_overrides, questions):
    for k, v in env_overrides.items():
        os.environ[k] = v
    engine = get_engine()
    hits = 0
    repair_calls = 0
    for r in questions:
        res = run(r["question"], r["difficulty"])
        sql = res.get("sql", "")
        acc = execution_accuracy(engine, r["gold_sql"], sql) if sql else {"match": False}
        hits += bool(acc.get("match"))
        repair_calls += res.get("attempts", 0)
    return {"accuracy": round(hits / len(questions), 4), "avg_repairs": round(repair_calls / len(questions), 3)}


def main():
    qs = subset()
    print("subset size:", len(qs), flush=True)
    base = {"ABLATE_NO_SCHEMA": "false", "ABLATE_NO_FEWSHOT": "false", "ABLATE_NO_REPAIR": "false"}
    configs = {
        "full": {},
        "no_schema_linking": {"ABLATE_NO_SCHEMA": "true"},
        "no_few_shot": {"ABLATE_NO_FEWSHOT": "true"},
        "no_repair": {"ABLATE_NO_REPAIR": "true"},
    }
    out = {}
    for name, overrides in configs.items():
        env = dict(base)
        env.update(overrides)
        result = run_config(env, qs)
        out[name] = result
        print(name, result, flush=True)
    (PROJECT_ROOT / "eval" / "ablation.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
