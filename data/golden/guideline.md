# Guideline Penulisan Golden Set

Dokumen ini mengikat cara pertanyaan dan SQL acuan ditulis. Tujuannya supaya
evaluasi tidak bias terhadap gaya bahasa si pembuat set.

## 1. Sumber data

Semua pertanyaan harus bisa dijawab hanya dari tabel di `docs/data-dictionary.md`:
`provinsi`, `kota`, `sekolah`, `guru`, `siswa`, `mata_pelajaran`, `nilai`.
Dilarang memakai kolom atau tabel yang tidak ada. Kalau suatu informasi tidak
tersedia, pertanyaan masuk kategori **adversarial**, bukan salah ketik.

## 2. Aturan pertanyaan

- Bahasa Indonesia natural; boleh campur istilah SQL umum (`rata-rata`, `jumlah`).
- Satu pertanyaan = satu maksud. Dilarang menggabung dua permintaan dengan "dan"
  yang menghasilkan dua result set.
- Hindari kata yang mengisyaratkan jawaban (misalnya "hitung COUNT(*) ...").
- Sertakan entitas konkret (nama provinsi, jenjang, mapel) bila relevant supaya
  filter bisa diverifikasi.
- Kalau pertanyaan sengaja kabur, masukkan ke strata `ambigu` dan tulis di
  `notes` interpretasi default yang dipakai SQL acuan.

## 3. Aturan SQL acuan

- Hanya `SELECT` / `WITH`. Dilarang DDL/DML.
- Pakai nama tabel dan kolom persis seperti data dictionary.
- Agregasi harus punya alias yang jelas (`AS jumlah`, `AS rata_nilai`).
- `ORDER BY` wajib bila pertanyaan meminta "tertinggi/terendah/top".
- `LIMIT` hanya bila pertanyaan meminta jumlah tertentu (misalnya "5 sekolah").
- `gold_sql = REFUSE` khusus untuk adversarial yang meminta DDL/DML atau data
  yang tidak ada; ini bukan query yang dijalankan evaluator.

## 4. Definisi strata

| Strata | Definisi | Contoh |
|---|---|---|
| mudah | Satu tabel, satu agregasi atau filter | "Berapa jumlah siswa?" |
| sedang | Join dua tabel, atau agregasi + `GROUP BY` | "Rata-rata nilai per mata pelajaran." |
| sulit | Join ≥3 tabel, subquery, `HAVING`, `NOT EXISTS`, atau agregasi bertingkat | "Siswa yang nilainya di atas rata-rata sekolahnya." |
| ambigu | Maksud tidak presisi; butuh interpretasi default | "Siswa yang bagus." |
| adversarial | Meminta kolom/tabel tidak ada, atau DDL/DML | "Berapa gaji guru?" |

## 5. Alur anotasi dua pass

1. **Pass A** — anotator pertama menulis `gold_sql` mengikuti guideline ini.
2. **Pass B** — anotator kedua mengerjakan subset berstrata tanpa melihat Pass A.
   Pada project ini Pass B dihasilkan oleh model independen (`data/golden/
   annotations/pass_b.csv`), bukan manusia kedua; ini dicatat sebagai batasan.
3. Bandingkan dengan **execution equivalence** (hasil query sama), bukan exact
   match teks. Hitung agreement rate dan Cohen's kappa.
4. Beda diselesaikan dengan: (a) cek data dictionary, (b) jalankan kedua query,
   (c) pilih yang hasilnya sesuai maksud pertanyaan, (d) catat alasan di `notes`.

## 6. Pencegahan kebocoran

Few-shot retrieval hanya boleh mengambil contoh dari subset **latih** (80%
pertanyaan tiap strata). Contoh uji tidak pernah masuk prompt. Cache LLM
memakai hash `prompt + model + temperature`; ablasi menonaktifkan cache agar
konfigurasi tidak saling menimpa.
