"""Ablasi P3 pada subset SULIT (18 soal), cache dimatikan.

Kondisi dibuat benar-benar merusak supaya kontribusi komponen terukur:
- full: skema + contoh mirip + repair
- no_schema_linking: hanya nama tabel, tanpa kolom/relasi
- no_few_shot: tidak ada contoh sama sekali
- no_repair: self-repair dimatikan
"""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path

from src.config import get_engine
from src.eval.execution_accuracy import execution_accuracy
from src.llm import graph as _graph
from src.llm.graph import run

# graph.py meng-import cache_get langsung, jadi patch modul cache saja tidak
# cukup — harus patch referensi di dalam graph.
_graph.cache_get = lambda *a, **k: None

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GOLDEN = PROJECT_ROOT / "data" / "golden" / "golden_set.csv"


def subset():
    return [r for r in csv.DictReader(GOLDEN.open(encoding="utf-8"))
            if r["difficulty"] == "sulit"]


def run_config(env_overrides, questions):
    for k, v in env_overrides.items():
        os.environ[k] = v
    engine = get_engine()
    hits = 0
    repairs = 0
    for r in questions:
        res = run(r["question"], r["difficulty"])
        sql = res.get("sql", "")
        acc = execution_accuracy(engine, r["gold_sql"], sql) if sql else {"match": False}
        hits += bool(acc.get("match"))
        repairs += res.get("attempts", 0)
    return {"accuracy": round(hits / len(questions), 4), "avg_repairs": round(repairs / len(questions), 3)}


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
