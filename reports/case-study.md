# Case Study — Mengukur Kepercayaan Text-to-SQL, Bukan Sekadar Accuracy

## Masalah

Chatbot database biasanya dinilai dari satu angka: apakah jawabannya benar. Saya ingin tahu lebih dari itu — pada jenis pertanyaan apa model gagal, dan apakah satu metrik cukup untuk menangkap kegagalan itu. Tanpa golden set, baseline non-LLM, taksonomi error, dan ablasi, angka accuracy tidak bisa diinterpretasikan. Itu yang membedakan project ini dari tutorial text-to-SQL biasa.

## Data dan batasan

Saya membangun database pendidikan sintetis dengan tujuh tabel dan sekitar 72 ribu baris: provinsi, kota, sekolah, guru, siswa, mata pelajaran, dan nilai. Datanya deterministik dari seed 42, bebas dipakai, dan tidak berisi data pribadi nyata. Sengaja non-sport supaya portfolio tidak terkunci pada satu domain.

Golden set berisi 159 pasangan pertanyaan–SQL: 38 mudah, 69 sedang, 18 sulit, 17 ambigu, dan 17 adversarial. Semua SQL acuan saya jalankan satu per satu; nol yang gagal. Guideline penulisan ada di `data/golden/guideline.md`, termasuk definisi strata dan aturan penyelesaian beda anotasi.

Batasan yang saya akui: anotasi Pass B dihasilkan model independen, bukan manusia kedua. Jadi koefisien kesepakatan yang saya laporkan mengukur konsistensi antara anotasi manual dan anotasi model — bukan inter-annotator agreement manusia.

## Metode

Pipeline LangGraph punya lima node: schema_linking, retrieve_examples, generate, execute, dan repair. Self-repair dibatasi dua percobaan dan setiap percobaan dicatat. Few-shot hanya diambil dari subset latih, tidak dari pertanyaan yang diuji. Cache memakai hash prompt + model + temperature, sehingga re-run tidak memanggil API lagi.

Guardrail memakai sqlglot: hanya SELECT/WITH, DDL/DML ditolak, multiple statement ditolak, LIMIT dipaksa maksimal 200, dan query dibatalkan setelah 10 detik lewat `SET LOCAL statement_timeout`. Baseline non-LLM berupa template matcher keyword — lantai pembanding yang harus dikalahkan.

Evaluasi memakai execution accuracy: hasil query dibandingkan dengan hasil SQL acuan, bukan teks SQL-nya. Metrik pendukung: valid-SQL rate, exact match, refusal pada kasus adversarial, taksonomi error, dan biaya/latency per query.

## Hasil

Model Qwen 3.8 27B lewat Groq mencapai execution accuracy 0.465 pada 142 pertanyaan non-adversarial, sementara template matcher hanya 0.056. Per strata: mudah 0.789, sedang 0.493, sulit 0.056, ambigu 0.059. Penurunan tajam di strata sulit masuk akal — di situ model harus menangani join tiga tabel, subquery, dan agregasi bertingkat.

Taksonomi error menunjukkan 31.0% kolom salah, 12.7% syntax error, 3.5% halusinasi tabel, 2.8% join salah, 2.8% agregasi salah, dan 0.7% filter salah. Artinya mayoritas kegagalan bukan soal sintaks, melainkan pemahaman skema. Self-repair tidak menaikkan accuracy karena error yang tersisa bersifat semantik.

Ablasi pada subset 30 pertanyaan menghasilkan angka yang sama (0.400) untuk empat konfigurasi: lengkap, tanpa schema linking, tanpa few-shot, dan tanpa self-repair. Saya tidak menyembunyikannya. Pada subset ini, ketiga komponen tidak memberi perubahan yang terukur — kemungkinan karena skema hanya tujuh tabel sehingga model sudah melihat semuanya di prompt, dan karena error yang ada tidak bisa diperbaiki oleh generate kedua.

## Kesalahan pertama

Kesalahan pertama adalah menyamakan execution accuracy dengan kebenaran. Query yang kebetulan menghasilkan baris yang sama pada data kecil lolos, padahal logikanya salah. Query yang benar tapi mengembalikan kolom tambahan juga lolos. Itu sebabnya saya tetap melaporkan exact match dan taksonomi error sebagai metrik pendukung.

Kesalahan kedua muncul saat ablasi pertama. Angka semua konfigurasi identik karena cache mengembalikan SQL dari konfigurasi sebelumnya — kunci cache tidak menyertakan flag ablasi. Saya menonaktifkan cache saat ablasi dan mengulang. Hasilnya tetap 0.400, jadi kali ini angka itu benar-benar hasil, bukan artefak.

Kesalahan ketiga: saya mengira timeout sudah ada karena docstring guardrail menyebutnya. Tidak ada implementasinya. Saya tambahkan `SET LOCAL statement_timeout` dan mengujinya dengan `pg_sleep(5)` pada batas 1 detik — query terputus dalam 1.11 detik.

## Yang akan saya lakukan berbeda

Saya akan membuat goldenset dengan dua anotator manusia sejak awal dan mengukur Cohen's kappa yang sesungguhnya. Saya juga akan menambah pertanyaan dengan hasil kosong, karena itu yang paling sering menipu execution accuracy, dan mencatat token sejak baris pertama kode — bukan menambahkannya di akhir.

## Dampak operasional

Kalau antarmuka ini dipakai untuk analitik harian, 31.0% kolom salah berarti hampir satu dari tiga pertanyaan kembali dengan angka yang salah tetapi terlihat meyakinkan. Itu lebih berbahaya daripada query yang error, karena pengguna tidak akan menyadarinya. Karena itu SQL selalu ditampilkan di UI, dan guardrail menolak seluruh DDL/DML sebelum query menyentuh database. Read-only bukan fitur tambahan, melainkan syarat minimum.

## Kesimpulan

Angka 0.465 bukan jawaban, melainkan titik awal diagnosis. Yang berguna bukan accuracy-nya, melainkan taksonomi: kolom salah berarti schema linking perlu diperkuat, dan syntax error berarti prompt repair perlu diperbaiki; rata-rata 298 token per query dengan p95 7.7 detik. Tanpa golden set dan taksonomi, tidak ada yang bisa didiagnosis — kita hanya punya satu angka yang tidak bisa dikatakan salah atau benar.
