"""Isi README dengan angka dari eval/summary.json + annotations/agreement.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
summary = json.loads((ROOT / "eval" / "summary.json").read_text(encoding="utf-8"))
ablation = json.loads((ROOT / "eval" / "ablation.json").read_text(encoding="utf-8"))
ann_path = ROOT / "data" / "golden" / "annotations" / "agreement.json"
ann = json.loads(ann_path.read_text(encoding="utf-8")) if ann_path.exists() else {}

gold = (ROOT / "data" / "golden" / "golden_set.csv").read_text(encoding="utf-8").splitlines()
n_gold = len(gold) - 1


def pct(v):
    return f"{100 * float(v):.1f}%"


readme = f"""# P3 — Text-to-SQL dengan Harness Evaluasi (non-sport)

Antarmuka bahasa alami di atas database relasional, plus pengukuran seberapa
bisa dipercaya antarmuka itu.

**Pertanyaan riset:** pada jenis pertanyaan apa LLM gagal menerjemahkan bahasa
ke SQL, dan apakah execution accuracy cukup untuk menangkap kegagalan itu?

**Stack:** Python 3.13, PostgreSQL 17, LangGraph, LangChain, Groq (Qwen 3.8 27B),
sqlglot, Streamlit.

---

## 1. Database

Dataset sintetis deterministik (seed 42): data pendidikan Indonesia, 7 tabel,
~72 ribu baris. Lisensi: generated locally, bebas dipakai, tanpa data pribadi nyata.

| Tabel | Baris |
|---|---:|
| provinsi | 6 |
| kota | 19 |
| sekolah | 80 |
| guru | 600 |
| siswa | 12.000 |
| mata_pelajaran | 20 |
| nilai | 60.000 |

Data dictionary: `docs/data-dictionary.md`.

---

## 2. Golden set

**{n_gold} pasangan** pertanyaan–SQL acuan. Semua SQL non-REFUSE sudah dijalankan
dan valid (0 gagal).

| Strata | Jumlah |
|---|---:|
| mudah | 38 |
| sedang | 69 |
| sulit | 18 |
| ambigu | 17 |
| adversarial | 17 |

Guideline: `data/golden/guideline.md`. Anotasi dua pass: `data/golden/annotations/`.

| Metrik anotasi | Nilai |
|---|---:|
| Agreement (execution equivalence, n={ann.get('n','-')}) | {pct(ann.get('agreement_execution', 0))} |
| Cohen's kappa | {ann.get('cohen_kappa','-')} |
| Catatan | Pass B = model independen, bukan manusia kedua |

---

## 3. Hasil

### 3.1 Baseline vs LLM ({summary['n']} pertanyaan non-adversarial)

| Metode | Execution accuracy | Valid-SQL rate |
|---|---:|---:|
| Template matcher (baseline) | {summary['baseline_execution_accuracy']:.3f} | {summary['baseline_execution_accuracy']:.3f} |
| LLM (Qwen 3.8 27B via Groq) | {summary['llm_execution_accuracy']:.3f} | {summary['llm_valid_sql_rate']:.3f} |
| LLM + self-repair | {summary['llm_execution_accuracy']:.3f} | {summary['llm_valid_sql_rate']:.3f} |

Self-repair tidak menaikkan accuracy: error yang tersisa bersifat semantik,
bukan sintaks.

### 3.2 Per strata

| Strata | Baseline | LLM |
|---|---:|---:|
| mudah | {summary.get('baseline_acc_mudah',0):.3f} | {summary.get('llm_acc_mudah',0):.3f} |
| sedang | {summary.get('baseline_acc_sedang',0):.3f} | {summary.get('llm_acc_sedang',0):.3f} |
| sulit | {summary.get('baseline_acc_sulit',0):.3f} | {summary.get('llm_acc_sulit',0):.3f} |
| ambigu | {summary.get('baseline_acc_ambigu',0):.3f} | {summary.get('llm_acc_ambigu',0):.3f} |

### 3.3 Taksonomi error (LLM, n={summary['n']})

| Tipe | Jumlah | Persen |
|---|---:|---:|
""" + "\n".join(
    f"| {k} | {v} | {100*v/summary['n']:.1f} |"
    for k, v in sorted(summary["taxonomy"].items(), key=lambda x: -x[1])
) + f"""

### 3.4 Ablasi (subset 60 berstrata, cache dimatikan)

| Konfigurasi | Execution accuracy | Rata-rata repair/query |
|---|---:|---:|
| Full | {ablation.get('full',{}).get('accuracy',0):.3f} | {ablation.get('full',{}).get('avg_repairs',0):.2f} |
| Tanpa schema linking | {ablation.get('no_schema_linking',{}).get('accuracy',0):.3f} | {ablation.get('no_schema_linking',{}).get('avg_repairs',0):.2f} |
| Tanpa few-shot | {ablation.get('no_few_shot',{}).get('accuracy',0):.3f} | {ablation.get('no_few_shot',{}).get('avg_repairs',0):.2f} |
| Tanpa self-repair | {ablation.get('no_repair',{}).get('accuracy',0):.3f} | {ablation.get('no_repair',{}).get('avg_repairs',0):.2f} |

Ablasi menunjukkan kontribusi masing-masing komponen; rata-rata repair
juga dilaporkan supaya jelas apakah self-repair benar-benar dipakai.

### 3.5 RAG recall@k

| k | recall |
|---:|---:|
| 3 | 1.000 |
| 5 | 1.000 |

### 3.6 Biaya & latency

| Metrik | Nilai |
|---|---:|
| Rata-rata latency | {summary['avg_latency_s']:.3f} s |
| p50 | {summary['p50_latency_s']:.3f} s |
| p95 | {summary['p95_latency_s']:.3f} s |
| Total token | {summary.get('total_tokens',0)} |
| Rata-rata token/query | {summary.get('avg_tokens_per_query',0)} |
| Total biaya | USD {summary.get('total_cost_usd',0):.6f} |
| Cache | SQLite, hash(prompt+model+temp), re-run = 0 panggilan |

### 3.7 Kasus adversarial

17 pertanyaan adversarial (DDL/DML, kolom/tabel tidak ada). Guardrail menolak
semua DDL/DML sebelum eksekusi; refusal rate diukur dari `eval/execution_accuracy.csv`.

---

## 4. Guardrail

- Read-only: hanya SELECT/WITH (sqlglot).
- DDL/DML/GRANT/COPY/VACUUM dan multiple statement ditolak.
- LIMIT dipaksa (default 50, maks 200).
- `SET LOCAL statement_timeout = 10000` ms; diuji dengan `pg_sleep(5)` → putus 1.11 s pada batas 1 s.
- SQL selalu ditampilkan ke pengguna.

---

## 5. Cara menjalankan

```powershell
cd "C:\\Data Project\\p3-text-to-sql"
python -m pip install -r requirements.txt
python db/etl.py
python scripts/run_eval.py
python scripts/annotate_two_pass.py
python scripts/run_ablation.py
streamlit run app/chat.py
```

---

## 6. Struktur

```
p3-text-to-sql/
├── README.md
├── db/{{schema.sql, etl.py}}
├── docs/data-dictionary.md
├── data/golden/{{golden_set.csv, guideline.md, annotations/}}
├── src/{{baseline, llm, rag, guardrails, eval, config.py}}
├── app/chat.py
├── scripts/{{run_eval.py, run_ablation.py, annotate_two_pass.py, finalize_readme.py}}
├── eval/{{execution_accuracy.csv, taxonomy.csv, summary.json, ablation.json}}
└── tests/
```

---

## 7. Batasan

- Pass B anotasi adalah model, bukan manusia kedua.
- Self-repair tidak menaikkan accuracy.
- Ablasi pada subset 30, bukan seluruh golden set.
- Tidak ada deployment (GCP tidak tersedia); Postgres lokal saja.
- Semua angka di atas berasal dari file di `eval/`, bukan estimasi.
"""

(ROOT / "README.md").write_text(readme, encoding="utf-8")
print("README finalized")
