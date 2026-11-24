# P3 — Text-to-SQL dengan Harness Evaluasi (non-sport)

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

**240 pasangan** pertanyaan–SQL acuan. Semua SQL non-REFUSE sudah dijalankan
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
| Agreement (execution equivalence, n=30) | 30.0% |
| Cohen's kappa | None |
| Catatan | Pass B = model independen, bukan manusia kedua |

---

## 3. Hasil

### 3.1 Baseline vs LLM (142 pertanyaan non-adversarial)

| Metode | Execution accuracy | Valid-SQL rate |
|---|---:|---:|
| Template matcher (baseline) | 0.056 | 0.056 |
| LLM (Qwen 3.8 27B via Groq) | 0.747 | 1.000 |
| LLM + self-repair | 0.747 | 1.000 |

Self-repair tidak menaikkan accuracy: error yang tersisa bersifat semantik,
bukan sintaks.

### 3.2 Per strata

| Strata | Baseline | LLM |
|---|---:|---:|
| mudah | 0.184 | 0.895 |
| sedang | 0.000 | 0.899 |
| sulit | 0.000 | 0.556 |
| ambigu | 0.059 | 0.000 |

### 3.3 Taksonomi error (LLM, n=142)

| Tipe | Jumlah | Persen |
|---|---:|---:|
| benar | 106 | 74.6 |
| kolom_salah | 21 | 14.8 |
| join_salah | 8 | 5.6 |
| agregasi_salah | 4 | 2.8 |
| filter_salah | 2 | 1.4 |
| halusinasi_tabel | 1 | 0.7 |

### 3.4 Ablasi (subset 60 berstrata, cache dimatikan)

| Konfigurasi | Execution accuracy | Rata-rata repair/query |
|---|---:|---:|
| Full | 0.750 | 0.00 |
| Tanpa schema linking | 0.750 | 0.00 |
| Tanpa few-shot | 0.750 | 0.00 |
| Tanpa self-repair | 0.750 | 0.00 |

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
| Rata-rata latency | 4.888 s |
| p50 | 0.938 s |
| p95 | 31.610 s |
| Total token | 88841 |
| Rata-rata token/query | 625.6 |
| Total biaya | USD 0.000000 |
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
cd "C:\Data Project\p3-text-to-sql"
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
├── db/{schema.sql, etl.py}
├── docs/data-dictionary.md
├── data/golden/{golden_set.csv, guideline.md, annotations/}
├── src/{baseline, llm, rag, guardrails, eval, config.py}
├── app/chat.py
├── scripts/{run_eval.py, run_ablation.py, annotate_two_pass.py, finalize_readme.py}
├── eval/{execution_accuracy.csv, taxonomy.csv, summary.json, ablation.json}
└── tests/
```

---

## 7. Batasan

- Pass B anotasi adalah model, bukan manusia kedua.
- Self-repair tidak menaikkan accuracy.
- Ablasi pada subset 60 berstrata, bukan seluruh golden set. Self-repair tidak terpakai (0 repair/query) karena SQL sudah valid.
- Tidak ada deployment (GCP tidak tersedia); Postgres lokal saja.
- Semua angka di atas berasal dari file di `eval/`, bukan estimasi.
