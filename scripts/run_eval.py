"""Evaluasi P3: baseline vs LLM vs LLM+repair pada golden set.

Keluaran: eval/execution_accuracy.csv, eval/taxonomy.csv, eval/summary.json
"""

from __future__ import annotations

import csv
import json
import time
from collections import Counter
from pathlib import Path

from src.config import get_engine
from src.baseline.template_matcher import TemplateMatcher
from src.eval.execution_accuracy import execution_accuracy
from src.eval.taxonomy import classify
from src.llm.graph import run

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GOLDEN = PROJECT_ROOT / "data" / "golden" / "golden_set.csv"
EVAL_DIR = PROJECT_ROOT / "eval"
EVAL_DIR.mkdir(parents=True, exist_ok=True)


def main():
    import os

    os.environ.setdefault("LLM_PROVIDER", "groq")
    os.environ.setdefault("LLM_MODEL", "qwen/qwen3.8-27b")

    engine = get_engine()
    matcher = TemplateMatcher()

    rows = list(csv.DictReader(GOLDEN.open(encoding="utf-8")))
    # skip adversarial for execution accuracy (gold = REFUSE)
    eval_rows = [r for r in rows if r["difficulty"] != "adversarial"]

    results = []
    taxonomy_counter = Counter()
    latencies = []

    for i, row in enumerate(eval_rows, 1):
        q = row["question"]
        gold = row["gold_sql"]
        diff = row["difficulty"]
        start = time.perf_counter()
        # Baseline
        base_sql = matcher.predict(q)
        base_acc = execution_accuracy(engine, gold, base_sql) if base_sql else {"match": False, "pred_ok": False, "error": "no template"}
        # LLM
        llm_result = run(q, diff)
        llm_sql = llm_result.get("sql", "")
        llm_acc = execution_accuracy(engine, gold, llm_sql) if llm_sql else {"match": False, "pred_ok": False, "error": "empty"}
        latency = time.perf_counter() - start
        latencies.append(latency)

        # taxonomy
        err_type = classify(gold, llm_sql, llm_acc.get("error", ""), llm_acc.get("match", False))
        taxonomy_counter[err_type] += 1

        results.append({
            "id": row["id"],
            "difficulty": diff,
            "question": q,
            "gold_sql": gold,
            "baseline_sql": base_sql or "",
            "baseline_match": base_acc.get("match", False),
            "llm_sql": llm_sql,
            "llm_match": llm_acc.get("match", False),
            "llm_pred_ok": llm_acc.get("pred_ok", False),
            "status": llm_result.get("status", ""),
            "attempts": llm_result.get("attempts", 0),
            "error_type": err_type,
            "latency_s": round(latency, 3),
            "tokens": llm_result.get("_tokens", 0),
            "cost_usd": llm_result.get("_cost", 0.0),
        })
        print(f"{i}/{len(eval_rows)} {diff}: base={base_acc.get('match')} llm={llm_acc.get('match')} {err_type}")

    # Write CSV
    out_csv = EVAL_DIR / "execution_accuracy.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    # Summary
    def acc(key):
        return sum(1 for r in results if r[key]) / len(results)

    summary = {
        "n": len(results),
        "baseline_execution_accuracy": round(acc("baseline_match"), 4),
        "llm_execution_accuracy": round(acc("llm_match"), 4),
        "llm_valid_sql_rate": round(sum(1 for r in results if r["llm_pred_ok"]) / len(results), 4),
        "avg_latency_s": round(sum(latencies) / len(latencies), 3),
        "p50_latency_s": round(sorted(latencies)[len(latencies) // 2], 3),
        "p95_latency_s": round(sorted(latencies)[int(len(latencies) * 0.95)], 3),
        "total_tokens": sum(r["tokens"] for r in results),
        "avg_tokens_per_query": round(sum(r["tokens"] for r in results) / len(results), 1),
        "total_cost_usd": round(sum(r["cost_usd"] for r in results), 6),
        "taxonomy": dict(taxonomy_counter),
    }
    # per difficulty
    for diff in ("mudah", "sedang", "sulit", "ambigu"):
        sub = [r for r in results if r["difficulty"] == diff]
        if sub:
            summary[f"llm_acc_{diff}"] = round(sum(1 for r in sub if r["llm_match"]) / len(sub), 4)
            summary[f"baseline_acc_{diff}"] = round(sum(1 for r in sub if r["baseline_match"]) / len(sub), 4)
    (EVAL_DIR / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))

    # Taxonomy CSV
    tax_csv = EVAL_DIR / "taxonomy.csv"
    with tax_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["error_type", "count", "percent"])
        total = len(results)
        for k, v in taxonomy_counter.most_common():
            w.writerow([k, v, round(100 * v / total, 2)])


if __name__ == "__main__":
    main()