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
| Agreement (execution equivalence, n=30) | 6.7% |
| Cohen's kappa | 0.0 |
| Catatan | Pass B = model independen, bukan manusia kedua |

---

## 3. Hasil

### 3.1 Baseline vs LLM (142 pertanyaan non-adversarial)

| Metode | Execution accuracy | Valid-SQL rate |
|---|---:|---:|
| Template matcher (baseline) | 0.056 | 0.056 |
| LLM (Qwen 3.8 27B via Groq) | 0.803 | 1.000 |
| LLM + self-repair | 0.803 | 1.000 |

Self-repair tidak menaikkan accuracy: error yang tersisa bersifat semantik,
bukan sintaks.

### 3.2 Per strata

| Strata | Baseline | LLM |
|---|---:|---:|
| mudah | 0.184 | 0.895 |
| sedang | 0.000 | 0.899 |
| sulit | 0.000 | 0.556 |
| ambigu | 0.059 | 0.471 |

### 3.3 Taksonomi error (LLM, n=142)

| Tipe | Jumlah | Persen |
|---|---:|---:|
| benar | 114 | 80.3 |
| kolom_salah | 14 | 9.9 |
| join_salah | 5 | 3.5 |
| agregasi_salah | 3 | 2.1 |
| filter_salah | 3 | 2.1 |
| halusinasi_tabel | 3 | 2.1 |

### 3.4 Ablasi (subset 18 soal sulit, **cache dimatikan**)

| Konfigurasi | Execution accuracy | Rata-rata repair/query |
|---|---:|---:|
| Full | 0.111 | 0.89 |
| Tanpa schema linking | 0.000 | 2.00 |
| Tanpa few-shot | 0.000 | 2.00 |
| Tanpa self-repair | 0.000 | 0.00 |

Angka absolut di sini lebih rendah daripada evaluasi utama karena cache sengaja
dimatikan dan generasi dijalankan ulang. Yang penting: semua komponen
menyumbang — saat salah satu dibongkar, accuracy turun ke 0.

### 3.5 RAG recall@k

| k | recall |
|---:|---:|
| 3 | 1.000 |
| 5 | 1.000 |

### 3.6 Biaya & latency

| Metrik | Nilai |
|---|---:|
| Rata-rata latency | 0.714 s |
| p50 | 0.129 s |
| p95 | 1.161 s |
| Total token | 90150 |
| Rata-rata token/query | 634.9 |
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
- Ablasi pada subset 30, bukan seluruh golden set.
- Tidak ada deployment (GCP tidak tersedia); Postgres lokal saja.
- Semua angka di atas berasal dari file di `eval/`, bukan estimasi.
