# Data Dictionary — Database Pendidikan

Database: `text2sql` (PostgreSQL 17). Sumber: data sintetis deterministik
(seed 42), lisensi bebas (generated locally). Semua nama siswa/guru/sekolah
dibuat dari kumpulan nama umum Indonesia; tidak merepresentasikan individu nyata.

## Tabel

### provinsi
| Kolom | Tipe | Keterangan |
|---|---|---|
| provinsi_id | serial PK | |
| nama | text | Nama provinsi (6 provinsi di Pulau Jawa) |

### kota
| Kolom | Tipe | Keterangan |
|---|---|---|
| kota_id | serial PK | |
| nama | text | Nama kota/kabupaten |
| provinsi_id | int FK → provinsi | |

### sekolah
| Kolom | Tipe | Keterangan | Nilai valid |
|---|---|---|---|
| sekolah_id | serial PK | | |
| nama | text | Nama sekolah | |
| kota_id | int FK → kota | | |
| jenjang | text | Jenjang pendidikan | SD, SMP, SMA, SMK |
| tahun_berdiri | int | Tahun berdiri | 1980–2015 |
| akreditasi | text | Akreditasi sekolah | A, B, C |

### guru
| Kolom | Tipe | Keterangan |
|---|---|---|
| guru_id | serial PK | |
| nama | text | |
| sekolah_id | int FK → sekolah | |
| mata_pelajaran | text | Nama mata pelajaran yang diampu |
| pendidikan | text | Tingkat pendidikan terakhir (S1, S2, S3) |
| tahun_masuk | int | Tahun masuk mengajar (2005–2023) |

### siswa
| Kolom | Tipe | Keterangan | Nilai valid |
|---|---|---|---|
| siswa_id | serial PK | | |
| nama | text | | |
| sekolah_id | int FK → sekolah | | |
| kelas | int | Tingkat kelas | 1–12 |
| jenis_kelamin | text | | L, P |
| tanggal_lahir | date | | |
| tahun_masuk | int | Tahun masuk sekolah | 2018–2023 |

### mata_pelajaran
| Kolom | Tipe | Keterangan | Nilai valid |
|---|---|---|---|
| mapel_id | serial PK | | |
| nama | text (unique) | Nama mata pelajaran | 20 mapel |
| kelompok | text | Kelompok mapel | Eksak, Umum, Sosial, Seni |

### nilai
| Kolom | Tipe | Keterangan |
|---|---|---|
| nilai_id | serial PK | |
| siswa_id | int FK → siswa | |
| mapel_id | int FK → mata_pelajaran | |
| semester | int | 1 atau 2 |
| tahun_ajaran | text | Format "2022/2023" |
| nilai | numeric(5,2) | 50.00–100.00 |
| kkm | numeric(5,2) | Kriteria Ketuntasan Minimal (75.00) |

## Relasi

- sekolah.kota_id → kota.kota_id
- kota.provinsi_id → provinsi.provinsi_id
- guru.sekolah_id → sekolah.sekolah_id
- siswa.sekolah_id → sekolah.sekolah_id
- nilai.siswa_id → siswa.siswa_id
- nilai.mapel_id → mata_pelajaran.mapel_id

## Contoh join 3 tabel

```sql
SELECT s.nama AS siswa, sc.nama AS sekolah, p.nama AS provinsi
FROM siswa s
JOIN sekolah sc ON sc.sekolah_id = s.sekolah_id
JOIN kota k ON k.kota_id = sc.kota_id
JOIN provinsi p ON p.provinsi_id = k.provinsi_id;
```

## Contoh agregasi bertingkat

```sql
SELECT sc.nama, AVG(n.nilai) AS rata_nilai
FROM sekolah sc
JOIN siswa s ON s.sekolah_id = sc.sekolah_id
JOIN nilai n ON n.siswa_id = s.siswa_id
GROUP BY sc.nama
HAVING AVG(n.nilai) > 75
ORDER BY rata_nilai DESC;
```