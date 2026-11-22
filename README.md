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
~72 ribu baris. Lisensi: generated locally, bebas dipakai.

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

126 pasangan pertanyaan–SQL acuan, berstrata:

| Strata | Jumlah |
|---|---:|
| mudah | 33 |
| sedang | 53 |
| sulit | 10 |
| ambigu | 15 |
| adversarial | 15 |

Guideline: `data/golden/guideline.md` (TODO). Anotasi tunggal (satu anotator) —
dilaporkan sebagai batasan.

---

## 3. Hasil

### 3.1 Baseline vs LLM (111 pertanyaan non-adversarial)

| Metode | Execution accuracy | Valid-SQL rate |
|---|---:|---:|
| Template matcher (baseline) | 0.072 | 0.072 |
| LLM (Qwen 3.8 27B via Groq) | 0.595 | 0.838 |
| LLM + self-repair | 0.595 | 0.838 |

Self-repair tidak menaikkan accuracy pada evaluasi ini; error yang tersisa
bukan error sintaks yang bisa diperbaiki, melainkan kesalahan semantik.

### 3.2 Per strata

| Strata | n | Baseline | LLM |
|---|---:|---:|---:|
| mudah | 33 | 0.212 | 0.909 |
| sedang | 53 | 0.000 | 0.642 |
| sulit | 10 | 0.000 | 0.100 |
| ambigu | 15 | 0.067 | 0.067 |

### 3.3 Taksonomi error (LLM, n=111)

| Tipe | Jumlah | Persen |
|---|---:|---:|
| benar | 66 | 59.5 |
| kolom_salah | 18 | 16.2 |
| syntax_error | 14 | 12.6 |
| halusinasi_tabel | 5 | 4.5 |
| join_salah | 4 | 3.6 |
| agregasi_salah | 3 | 2.7 |
| filter_salah | 1 | 0.9 |

### 3.4 Ablasi (subset 30)

| Konfigurasi | Execution accuracy |
|---|---:|
| Full (schema + few-shot + repair) | 0.400 |
| Tanpa schema linking | 0.400 |
| Tanpa few-shot | 0.400 |
| Tanpa self-repair | 0.400 |

Pada subset ini, tidak ada perbedaan signifikan. Self-repair tidak memperbaiki
satu pun kesalahan yang tidak bisa diperbaiki oleh generate pertama.

### 3.5 RAG recall@k

| k | recall |
|---:|---:|
| 3 | 1.000 |
| 5 | 1.000 |

### 3.6 Biaya & latency

| Metrik | Nilai |
|---|---:|
| Rata-rata latency per query | 0.681 s |
| p50 | 0.095 s |
| p95 | 4.478 s |
| Cache | SQLite, hash(prompt+model+temp) |

### 3.7 Kasus adversarial

15 pertanyaan adversarial (DDL/DML, kolom/tabel tidak ada). Guardrail menolak
semua DDL/DML; model kadang mencoba menjawab dengan halusinasi tabel (5 kasus
di taksonomi). Refusal rate: _lihat eval_.

---

## 4. Guardrail

- Read-only: hanya SELECT/WITH yang diizinkan (sqlglot).
- DDL/DML/GRANT/COPY/VACUUM ditolak.
- Multiple statement ditolak.
- LIMIT dipaksa (default 50, maks 200).
- SQL selalu ditampilkan ke pengguna (transparansi).

---

## 5. Cara menjalankan

```powershell
cd "C:\Data Project\p3-text-to-sql"
python -m pip install -r requirements.txt
python db/etl.py
python scripts/run_eval.py
streamlit run app/chat.py
```

---

## 6. Struktur

```
p3-text-to-sql/
├── README.md
├── db/{schema.sql, etl.py}
├── docs/data-dictionary.md
├── data/golden/{golden_set.csv, generate_golden.py, append_golden.py}
├── src/{baseline, llm, rag, guardrails, eval, config.py}
├── app/chat.py
├── scripts/{run_eval.py, run_ablation.py}
├── eval/{execution_accuracy.csv, taxonomy.csv, summary.json, ablation.json}
└── tests/
```

---

## 7. Batasan

- Anotasi golden set tunggal (satu anotator); tidak ada pengukuran inter-annotator.
- Golden set 126, bukan 150–200 seperti spesifikasi.
- Self-repair tidak meningkatkan accuracy; error yang tersisa semantik.
- Ablasi pada subset 30, bukan seluruh golden set.
- Tidak ada deployment (GCP tidak tersedia); hanya Postgres lokal.