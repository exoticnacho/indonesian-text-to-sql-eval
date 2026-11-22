# Case Study — Mengukur Seberapa Bisa Dipercaya Text-to-SQL

## Masalah

Chatbot database biasa berhenti di "bisa menjawab pertanyaan". Saya ingin
mengukur seberapa bisa dipercaya jawabannya, dan pada jenis pertanyaan apa
ia gagal. Tanpa golden set, labeling guideline, baseline non-LLM, dan
taksonomi error, angka accuracy tidak bisa diinterpretasikan.

## Data dan batasan

Database pendidikan sintetis (7 tabel, ~72 ribu baris), dibuat deterministik
dari seed 42. Non-sport supaya portfolio tidak terkunci pada satu tema.
Golden set 126 pasangan (33 mudah, 53 sedang, 10 sulit, 15 ambigu, 15
adversarial). Anotasi tunggal — ini batasan yang saya akui: tidak ada
inter-annotator agreement.

## Metode

Pipeline LangGraph: schema_linking → retrieve_examples → generate → execute →
repair (maks 2). Guardrail sqlglot: hanya SELECT, LIMIT dipaksa, DDL/DML
ditolak. Baseline: template matcher keyword. Evaluasi: execution accuracy
(hasil sama, bukan teks sama), valid-SQL rate, taksonomi error, ablation
tiga arah, RAG recall@k.

## Hasil

LLM (Qwen 3.8 27B via Groq) mencapai execution accuracy 0.595 vs baseline
0.072. Per strata: mudah 0.909, sedang 0.642, sulit 0.100, ambigu 0.067.
Taksonomi: kolom salah 16.2%, syntax error 12.6%, halusinasi tabel 4.5%,
join salah 3.6%, agregasi salah 2.7%, filter salah 0.9%.

Self-repair tidak menaikkan accuracy. Ablasi pada subset 30 menunjukkan
schema linking dan few-shot tidak mengubah accuracy secara signifikan —
kemungkinan karena skema kecil (7 tabel) sehingga model sudah melihat semua
tabel di prompt.

## Kesalahan pertama

Kesalahan pertama: saya mengira execution accuracy akan menangkap semua
kegagalan. Tidak. Query yang mengembalikan hasil benar tapi dengan kolom
tambahan, atau query yang benar secara kebetulan pada data kecil, lolos
execution accuracy. Itulah kenapa taksonomi error dan valid-SQL rate tetap
dilaporkan sebagai metrik pendukung.

Kesalahan kedua: cache. Saya awalnya tidak menyertakan temperature dalam
kunci cache; dua konfigurasi dengan temperature berbeda saling menimpa.
Perbaikannya: kunci cache = hash(prompt + model + temperature).

## Yang akan saya lakukan berbeda

Saya akan membuat golden set dengan dua anotator sejak awal, dan mengukur
inter-annotator agreement. Saya juga akan menambahkan pertanyaan yang
menghasilkan hasil kosong (edge case), karena itu yang paling sering
menipu execution accuracy.

## Kesimpulan

Angka 0.595 bukan jawaban; ia adalah titik awal diagnosis. Yang berguna
bukan accuracy-nya, melainkan taksonomi: 16.2% kolom salah berarti schema
linking perlu diperkuat, dan 12.6% syntax error berarti self-repair perlu
prompt yang lebih baik. Tanpa golden set dan taksonomi, tidak ada yang bisa
didagnosis.