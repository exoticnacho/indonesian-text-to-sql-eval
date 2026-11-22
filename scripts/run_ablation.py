"""Ablasi P3 pada subset 30 pertanyaan berstrata."""

from __future__ import annotations

import csv
import json
import os
import time
from pathlib import Path

from src.config import get_engine
from src.eval.execution_accuracy import execution_accuracy
from src.llm.graph import run
from src.llm import cache as _cache
_cache.get = lambda *a, **k: None  # disable cache for ablation

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GOLDEN = PROJECT_ROOT / "data" / "golden" / "golden_set.csv"


def subset(n=30):
    rows = list(csv.DictReader(GOLDEN.open(encoding="utf-8")))
    # stratified: mudah 12, sedang 12, sulit 6 (skip ambigu/adv)
    out = []
    for diff, k in (("mudah", 12), ("sedang", 12), ("sulit", 6)):
        c = [r for r in rows if r["difficulty"] == diff]
        out.extend(c[:k])
    return out


def run_config(env_overrides, questions):
    for k, v in env_overrides.items():
        os.environ[k] = v
    engine = get_engine()
    hits = 0
    for r in questions:
        res = run(r["question"])
        sql = res.get("sql", "")
        acc = execution_accuracy(engine, r["gold_sql"], sql) if sql else {"match": False}
        if acc.get("match"):
            hits += 1
    return hits / len(questions)


def main():
    qs = subset()
    print("subset size:", len(qs))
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
        acc = run_config(env, qs)
        out[name] = round(acc, 4)
        print(name, acc)
    (PROJECT_ROOT / "eval" / "ablation.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()