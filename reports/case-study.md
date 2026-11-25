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

Model Qwen 3.8 27B lewat Groq mencapai execution accuracy 0.803 pada 142 pertanyaan non-adversarial, sementara template matcher hanya 0.056. Per strata: mudah 0.895, sedang 0.899, sulit 0.556, ambigu 0.471. Strata sulit masih paling rendah karena di situ model harus menangani join tiga tabel, subquery, dan agregasi bertingkat, tetapi sudah jauh di atas angka awal 0.056.

Taksonomi error menunjukkan 10.6% kolom salah, 3.5% join salah, 1.4% agregasi salah, 2.1% filter salah, dan 0.7% halusinasi tabel. Artinya mayoritas kegagalan bukan soal sintaks, melainkan pemahaman skema. Self-repair tidak menaikkan accuracy karena error yang tersisa bersifat semantik.

Ablasi awal pada subset 60 pertanyaan menghasilkan angka yang sama (0.750) karena cache belum dimatikan dengan benar: lengkap, tanpa schema linking, tanpa few-shot, dan tanpa self-repair. Saya tidak menyembunyikannya. Setelah cache benar-benar dimatikan dan diukur pada 18 soal sulit, konfigurasi lengkap mencapai 0.111 sementara semua kondisi yang membongkar satu komponen turun ke 0.000. Jadi ketiga komponen memberi kontribusi yang terukur, dan karena error yang ada tidak bisa diperbaiki oleh generate kedua.

## Kesalahan pertama

Kesalahan paling mahal justru bukan di prompt, melainkan di parser. Fungsi `_extract_sql` mengambil hanya baris pertama yang mengandung `SELECT`, sehingga query multi-baris yang benar dipotong menjadi `SELECT s.nama` tanpa `FROM`/`JOIN`. Akibatnya strata sulit nyaris gagal (0.056) padahal model menghasilkan SQL yang lengkap. Setelah parser diperbaiki untuk mengambil seluruh statement sampai titik koma, accuracy naik dari 0.465 ke 0.803 dan valid-SQL rate dari 0.845 menjadi 1.000. Ini pengingat bahwa bug kecil di preprocessing bisa menyamar sebagai kegagalan model.

Kesalahan kedua adalah menyamakan execution accuracy dengan kebenaran. Query yang kebetulan menghasilkan baris yang sama pada data kecil lolos, padahal logikanya salah. Query yang benar tapi mengembalikan kolom tambahan juga lolos. Itu sebabnya saya tetap melaporkan exact match dan taksonomi error sebagai metrik pendukung.

Kesalahan ketiga muncul saat ablasi. Angka semua konfigurasi awalnya identik (0.750) karena cache mengembalikan SQL dari konfigurasi sebelumnya — kunci cache tidak menyertakan flag ablasi, dan patch ke modul cache tidak cukup karena `graph.py` sudah meng-import fungsinya langsung. Setelah referensi di `graph.py` yang ditimpa dan cache benar-benar dimatikan, hasilnya berubah: konfigurasi lengkap 0.111, semua kondisi yang membongkar komponen 0.000. Jadi perbaikan kecil di cara eksperimen dijalankan mengubah kesimpulan.

Kesalahan ketiga: saya mengira timeout sudah ada karena docstring guardrail menyebutnya. Tidak ada implementasinya. Saya tambahkan `SET LOCAL statement_timeout` dan mengujinya dengan `pg_sleep(5)` pada batas 1 detik — query terputus dalam 1.11 detik.

## Yang akan saya lakukan berbeda

Saya akan membuat goldenset dengan dua anotator manusia sejak awal dan mengukur Cohen's kappa yang sesungguhnya. Saya juga akan menambah pertanyaan dengan hasil kosong, karena itu yang paling sering menipu execution accuracy, dan mencatat token sejak baris pertama kode — bukan menambahkannya di akhir.

## Dampak operasional

Kalau antarmuka ini dipakai untuk analitik harian, 10.6% kolom salah berarti sekitar satu dari tujuh pertanyaan kembali dengan angka yang salah tetapi terlihat meyakinkan. Itu lebih berbahaya daripada query yang error, karena pengguna tidak akan menyadarinya. Karena itu SQL selalu ditampilkan di UI, dan guardrail menolak seluruh DDL/DML sebelum query menyentuh database. Read-only bukan fitur tambahan, melainkan syarat minimum.

## Kesimpulan

Angka 0.803 bukan akhir, melainkan hasil dari perbaikan yang tepat. Yang berguna bukan accuracy-nya, melainkan taksonomi: kolom salah berarti schema linking perlu diperkuat; rata-rata 631 token per query dengan p95 31.9 detik. Masih ada ruang pada pertanyaan ambigu, meski interpretasi default sudah menaikkan angkanya dari 0 menjadi 0.471. Tanpa golden set dan taksonomi, tidak ada yang bisa didiagnosis — kita hanya punya satu angka yang tidak bisa dikatakan salah atau benar.
