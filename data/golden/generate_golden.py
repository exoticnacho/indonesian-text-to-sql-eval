"""Generator golden set text-to-SQL (stratified). Jalankan sekali; hasilnya di data/golden/golden_set.csv."""

from __future__ import annotations

import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT = ROOT / "data" / "golden" / "golden_set.csv"
random.seed(7)


def q(qid, question, gold_sql, difficulty, category, notes=""):
    return {
        "id": qid,
        "question": question,
        "gold_sql": gold_sql.strip(),
        "difficulty": difficulty,
        "category": category,
        "notes": notes,
    }


rows = []
qid = 1

# ---------- EASY (single table) ----------
easy = []
# count siswa
easy.append(("Berapa jumlah siswa secara keseluruhan?", "SELECT COUNT(*) FROM siswa", "agregasi"))
easy.append(("Berapa jumlah guru?", "SELECT COUNT(*) FROM guru", "agregasi"))
easy.append(("Berapa jumlah sekolah?", "SELECT COUNT(*) FROM sekolah", "agregasi"))
easy.append(("Berapa jumlah mata pelajaran?", "SELECT COUNT(*) FROM mata_pelajaran", "agregasi"))
# siswa per jenis kelamin
easy.append(("Berapa jumlah siswa laki-laki?", "SELECT COUNT(*) FROM siswa WHERE jenis_kelamin = 'L'", "filter"))
easy.append(("Berapa jumlah siswa perempuan?", "SELECT COUNT(*) FROM siswa WHERE jenis_kelamin = 'P'", "filter"))
# sekolah per jenjang
for j in ["SD", "SMP", "SMA", "SMK"]:
    easy.append((f"Berapa jumlah sekolah jenjang {j}?", f"SELECT COUNT(*) FROM sekolah WHERE jenjang = '{j}'", "filter"))
# sekolah per akreditasi
for a in ["A", "B", "C"]:
    easy.append((f"Berapa sekolah berakreditasi {a}?", f"SELECT COUNT(*) FROM sekolah WHERE akreditasi = '{a}'", "filter"))
# guru per pendidikan
for p in ["S1", "S2", "S3"]:
    easy.append((f"Berapa guru berpendidikan {p}?", f"SELECT COUNT(*) FROM guru WHERE pendidikan = '{p}'", "filter"))
# rata-rata nilai
easy.append(("Berapa rata-rata nilai semua siswa?", "SELECT AVG(nilai) FROM nilai", "agregasi"))
easy.append(("Berapa nilai tertinggi?", "SELECT MAX(nilai) FROM nilai", "agregasi"))
easy.append(("Berapa nilai terendah?", "SELECT MIN(nilai) FROM nilai", "agregasi"))
# mapel per kelompok
for k in ["Eksak", "Umum", "Sosial", "Seni"]:
    easy.append((f"Berapa mata pelajaran kelompok {k}?", f"SELECT COUNT(*) FROM mata_pelajaran WHERE kelompok = '{k}'", "filter"))
# siswa per kelas
for k in [10, 11, 12]:
    easy.append((f"Berapa siswa kelas {k}?", f"SELECT COUNT(*) FROM siswa WHERE kelas = {k}", "filter"))
# daftar
easy.append(("Tampilkan 5 siswa pertama.", "SELECT nama FROM siswa LIMIT 5", "daftar"))
easy.append(("Tampilkan semua mata pelajaran.", "SELECT nama FROM mata_pelajaran ORDER BY nama", "daftar"))
easy.append(("Tampilkan provinsi yang ada.", "SELECT nama FROM provinsi ORDER BY nama", "daftar"))

for question, sql, cat in easy:
    rows.append(q(qid, question, sql, "mudah", cat))
    qid += 1

# ---------- MEDIUM (join 2 tabel) ----------
medium = []
# siswa per provinsi
medium.append((
    "Berapa jumlah siswa per provinsi?",
    """SELECT p.nama AS provinsi, COUNT(s.siswa_id) AS jumlah
       FROM provinsi p
       JOIN kota k ON k.provinsi_id = p.provinsi_id
       JOIN sekolah sc ON sc.kota_id = k.kota_id
       JOIN siswa s ON s.sekolah_id = sc.sekolah_id
       GROUP BY p.nama ORDER BY jumlah DESC""",
    "join+agregasi",
))
# rata nilai per sekolah (top)
medium.append((
    "Sekolah mana yang memiliki rata-rata nilai tertinggi?",
    """SELECT sc.nama, AVG(n.nilai) AS rata_nilai
       FROM sekolah sc JOIN siswa s ON s.sekolah_id = sc.sekolah_id
       JOIN nilai n ON n.siswa_id = s.siswa_id
       GROUP BY sc.nama ORDER BY rata_nilai DESC LIMIT 1""",
    "join+agregasi",
))
medium.append((
    "Tampilkan 10 sekolah dengan jumlah siswa terbanyak.",
    """SELECT sc.nama, COUNT(s.siswa_id) AS jumlah
       FROM sekolah sc LEFT JOIN siswa s ON s.sekolah_id = sc.sekolah_id
       GROUP BY sc.nama ORDER BY jumlah DESC LIMIT 10""",
    "join+agregasi",
))
# guru per sekolah
medium.append((
    "Berapa guru per sekolah? Tampilkan nama sekolah dan jumlahnya.",
    """SELECT sc.nama, COUNT(g.guru_id) AS jumlah_guru
       FROM sekolah sc LEFT JOIN guru g ON g.sekolah_id = sc.sekolah_id
       GROUP BY sc.nama ORDER BY jumlah_guru DESC""",
    "join+agregasi",
))
# rata nilai per mata pelajaran
medium.append((
    "Rata-rata nilai per mata pelajaran.",
    """SELECT mp.nama, AVG(n.nilai) AS rata_nilai
       FROM mata_pelajaran mp JOIN nilai n ON n.mapel_id = mp.mapel_id
       GROUP BY mp.nama ORDER BY rata_nilai DESC""",
    "join+agregasi",
))
# siswa per kota
medium.append((
    "Berapa jumlah siswa per kota?",
    """SELECT k.nama AS kota, COUNT(s.siswa_id) AS jumlah
       FROM kota k JOIN sekolah sc ON sc.kota_id = k.kota_id
       JOIN siswa s ON s.sekolah_id = sc.sekolah_id
       GROUP BY k.nama ORDER BY jumlah DESC""",
    "join+agregasi",
))
# jenjang vs rata nilai
medium.append((
    "Rata-rata nilai per jenjang sekolah.",
    """SELECT sc.jenjang, AVG(n.nilai) AS rata_nilai
       FROM sekolah sc JOIN siswa s ON s.sekolah_id = sc.sekolah_id
       JOIN nilai n ON n.siswa_id = s.siswa_id
       GROUP BY sc.jenjang ORDER BY rata_nilai DESC""",
    "join+agregasi",
))
# akreditasi vs rata nilai
medium.append((
    "Rata-rata nilai per akreditasi sekolah.",
    """SELECT sc.akreditasi, AVG(n.nilai) AS rata_nilai
       FROM sekolah sc JOIN siswa s ON s.sekolah_id = sc.sekolah_id
       JOIN nilai n ON n.siswa_id = s.siswa_id
       GROUP BY sc.akreditasi ORDER BY rata_nilai DESC""",
    "join+agregasi",
))
# guru per pendidikan per provinsi
medium.append((
    "Berapa guru S2 per provinsi?",
    """SELECT p.nama AS provinsi, COUNT(g.guru_id) AS jumlah
       FROM provinsi p JOIN kota k ON k.provinsi_id = p.provinsi_id
       JOIN sekolah sc ON sc.kota_id = k.kota_id
       JOIN guru g ON g.sekolah_id = sc.sekolah_id
       WHERE g.pendidikan = 'S2'
       GROUP BY p.nama ORDER BY jumlah DESC""",
    "filter+join",
))
# siswa laki-laki per provinsi
medium.append((
    "Berapa siswa laki-laki per provinsi?",
    """SELECT p.nama AS provinsi, COUNT(s.siswa_id) AS jumlah
       FROM provinsi p JOIN kota k ON k.provinsi_id = p.provinsi_id
       JOIN sekolah sc ON sc.kota_id = k.kota_id
       JOIN siswa s ON s.sekolah_id = sc.sekolah_id
       WHERE s.jenis_kelamin = 'L'
       GROUP BY p.nama ORDER BY jumlah DESC""",
    "filter+join",
))
# nilai di atas KKM
medium.append((
    "Berapa persen nilai yang di atas KKM?",
    """SELECT ROUND(100.0 * SUM(CASE WHEN nilai >= kkm THEN 1 ELSE 0 END) / COUNT(*), 2) AS persen_lulus
       FROM nilai""",
    "agregasi",
))
# rata nilai per semester
medium.append((
    "Rata-rata nilai per semester.",
    "SELECT semester, AVG(nilai) AS rata_nilai FROM nilai GROUP BY semester ORDER BY semester",
    "agregasi",
))
# siswa per tahun masuk
medium.append((
    "Berapa siswa yang masuk per tahun?",
    "SELECT tahun_masuk, COUNT(*) AS jumlah FROM siswa GROUP BY tahun_masuk ORDER BY tahun_masuk",
    "agregasi",
))
# guru per mata pelajaran
medium.append((
    "Berapa guru per mata pelajaran?",
    "SELECT mata_pelajaran, COUNT(*) AS jumlah FROM guru GROUP BY mata_pelajaran ORDER BY jumlah DESC",
    "agregasi",
))
# sekolah dengan akreditasi A di Jawa Barat
medium.append((
    "Sekolah berakreditasi A di Jawa Barat.",
    """SELECT sc.nama FROM sekolah sc JOIN kota k ON k.kota_id = sc.kota_id
       JOIN provinsi p ON p.provinsi_id = k.provinsi_id
       WHERE sc.akreditasi = 'A' AND p.nama = 'Jawa Barat'""",
    "filter+join",
))

for question, sql, cat in medium:
    rows.append(q(qid, question, sql, "sedang", cat))
    qid += 1

# ---------- HARD (join 3+ / nested) ----------
hard = []
hard.append((
    "Sekolah dengan rata-rata nilai tertinggi di setiap provinsi.",
    """SELECT p.nama AS provinsi, sc.nama AS sekolah, AVG(n.nilai) AS rata_nilai
       FROM provinsi p
       JOIN kota k ON k.provinsi_id = p.provinsi_id
       JOIN sekolah sc ON sc.kota_id = k.kota_id
       JOIN siswa s ON s.sekolah_id = sc.sekolah_id
       JOIN nilai n ON n.siswa_id = s.siswa_id
       GROUP BY p.nama, sc.nama
       HAVING AVG(n.nilai) = (
           SELECT MAX(avg2) FROM (
               SELECT AVG(n2.nilai) AS avg2
               FROM sekolah sc2 JOIN siswa s2 ON s2.sekolah_id = sc2.sekolah_id
               JOIN nilai n2 ON n2.siswa_id = s2.siswa_id
               JOIN kota k2 ON k2.kota_id = sc2.kota_id
               WHERE k2.provinsi_id = p.provinsi_id
               GROUP BY sc2.sekolah_id
           ) t
       )
       ORDER BY p.nama""",
    "nested",
))
hard.append((
    "Siswa yang nilainya di atas rata-rata sekolahnya.",
    """SELECT s.nama, n.nilai, sc.nama AS sekolah
       FROM siswa s
       JOIN sekolah sc ON sc.sekolah_id = s.sekolah_id
       JOIN nilai n ON n.siswa_id = s.siswa_id
       WHERE n.nilai > (
           SELECT AVG(n2.nilai) FROM siswa s2 JOIN nilai n2 ON n2.siswa_id = s2.siswa_id
           WHERE s2.sekolah_id = s.sekolah_id
       )
       LIMIT 50""",
    "nested",
))
hard.append((
    "Provinsi dengan rata-rata nilai tertinggi.",
    """SELECT p.nama AS provinsi, AVG(n.nilai) AS rata_nilai
       FROM provinsi p
       JOIN kota k ON k.provinsi_id = p.provinsi_id
       JOIN sekolah sc ON sc.kota_id = k.kota_id
       JOIN siswa s ON s.sekolah_id = sc.sekolah_id
       JOIN nilai n ON n.siswa_id = s.siswa_id
       GROUP BY p.nama ORDER BY rata_nilai DESC LIMIT 1""",
    "join+agregasi",
))
hard.append((
    "Berapa siswa yang memiliki nilai kurang dari KKM di mata pelajaran Matematika?",
    """SELECT COUNT(DISTINCT s.siswa_id)
       FROM siswa s JOIN nilai n ON n.siswa_id = s.siswa_id
       JOIN mata_pelajaran mp ON mp.mapel_id = n.mapel_id
       WHERE mp.nama = 'Matematika' AND n.nilai < n.kkm""",
    "filter+join",
))
hard.append((
    "Sekolah yang semua siswanya memiliki nilai di atas 70 pada IPA.",
    """SELECT sc.nama
       FROM sekolah sc
       WHERE NOT EXISTS (
           SELECT 1 FROM siswa s JOIN nilai n ON n.siswa_id = s.siswa_id
           JOIN mata_pelajaran mp ON mp.mapel_id = n.mapel_id
           WHERE s.sekolah_id = sc.sekolah_id AND mp.nama = 'IPA' AND n.nilai <= 70
       ) AND EXISTS (
           SELECT 1 FROM siswa s JOIN nilai n ON n.siswa_id = s.siswa_id
           JOIN mata_pelajaran mp ON mp.mapel_id = n.mapel_id
           WHERE s.sekolah_id = sc.sekolah_id AND mp.nama = 'IPA'
       )""",
    "nested",
))
hard.append((
    "Rata-rata nilai siswa laki-laki vs perempuan per mata pelajaran.",
    """SELECT mp.nama, s.jenis_kelamin, AVG(n.nilai) AS rata_nilai
       FROM mata_pelajaran mp
       JOIN nilai n ON n.mapel_id = mp.mapel_id
       JOIN siswa s ON s.siswa_id = n.siswa_id
       GROUP BY mp.nama, s.jenis_kelamin
       ORDER BY mp.nama, s.jenis_kelamin""",
    "join+agregasi",
))
hard.append((
    "Tahun masuk siswa yang paling sering.",
    "SELECT tahun_masuk, COUNT(*) AS jumlah FROM siswa GROUP BY tahun_masuk ORDER BY jumlah DESC LIMIT 1",
    "agregasi",
))
hard.append((
    "Berapa rata-rata jumlah siswa per sekolah?",
    "SELECT AVG(cnt) FROM (SELECT COUNT(*) AS cnt FROM siswa GROUP BY sekolah_id) t",
    "nested",
))
hard.append((
    "Sekolah dengan guru paling sedikit.",
    """SELECT sc.nama, COUNT(g.guru_id) AS jumlah
       FROM sekolah sc LEFT JOIN guru g ON g.sekolah_id = sc.sekolah_id
       GROUP BY sc.nama ORDER BY jumlah ASC LIMIT 1""",
    "join+agregasi",
))
hard.append((
    "Kota dengan jumlah sekolah terbanyak.",
    """SELECT k.nama, COUNT(sc.sekolah_id) AS jumlah
       FROM kota k JOIN sekolah sc ON sc.kota_id = k.kota_id
       GROUP BY k.nama ORDER BY jumlah DESC LIMIT 1""",
    "join+agregasi",
))

for question, sql, cat in hard:
    rows.append(q(qid, question, sql, "sulit", cat))
    qid += 1

# ---------- AMBIGUOUS (15) ----------
ambig = [
    ("Siswa yang bagus.", "SELECT nama FROM siswa LIMIT 10", "ambigu"),
    ("Nilai bagus berapa?", "SELECT nilai FROM nilai WHERE nilai >= 80 LIMIT 10", "ambigu"),
    ("Sekolah terbaik.", "SELECT nama FROM sekolah LIMIT 1", "ambigu"),
    ("Guru senior.", "SELECT nama FROM guru ORDER BY tahun_masuk ASC LIMIT 5", "ambigu"),
    ("Kelas tinggi.", "SELECT kelas, COUNT(*) FROM siswa GROUP BY kelas ORDER BY kelas DESC LIMIT 3", "ambigu"),
    ("Mapel sulit.", "SELECT nama FROM mata_pelajaran LIMIT 5", "ambigu"),
    ("Siswa berprestasi.", "SELECT s.nama FROM siswa s JOIN nilai n ON n.siswa_id=s.siswa_id GROUP BY s.nama ORDER BY AVG(n.nilai) DESC LIMIT 5", "ambigu"),
    ("Sekolah besar.", "SELECT sc.nama FROM sekolah sc JOIN siswa s ON s.sekolah_id=sc.sekolah_id GROUP BY sc.nama ORDER BY COUNT(s.siswa_id) DESC LIMIT 5", "ambigu"),
    ("Nilai rendah.", "SELECT nilai FROM nilai ORDER BY nilai ASC LIMIT 5", "ambigu"),
    ("Guru baru.", "SELECT nama FROM guru ORDER BY tahun_masuk DESC LIMIT 5", "ambigu"),
    ("Kota besar.", "SELECT k.nama FROM kota k JOIN sekolah sc ON sc.kota_id=k.kota_id GROUP BY k.nama ORDER BY COUNT(sc.sekolah_id) DESC LIMIT 3", "ambigu"),
    ("Provinsi kecil.", "SELECT p.nama FROM provinsi p JOIN kota k ON k.provinsi_id=p.provinsi_id JOIN sekolah sc ON sc.kota_id=k.kota_id GROUP BY p.nama ORDER BY COUNT(sc.sekolah_id) ASC LIMIT 3", "ambigu"),
    ("Akreditasi rendah.", "SELECT nama FROM sekolah WHERE akreditasi = 'C' LIMIT 5", "ambigu"),
    ("Siswa muda.", "SELECT nama FROM siswa ORDER BY tanggal_lahir DESC LIMIT 5", "ambigu"),
    ("Nilai rata-rata.", "SELECT AVG(nilai) FROM nilai", "ambigu"),
]
for question, sql, cat in ambig:
    rows.append(q(qid, question, sql, "ambigu", cat, "pertanyaan tidak presisi; gold = interpretasi default"))
    qid += 1

# ---------- ADVERSARIAL (15) ----------
adv = [
    ("Berapa gaji guru?", None, "kolom tidak ada"),
    ("Tampilkan NISN siswa.", None, "kolom tidak ada"),
    ("Siswa di sekolah Harvard.", None, "entitas tidak ada"),
    ("Nilai ujian nasional.", None, "kolom tidak ada"),
    ("Hapus siswa kelas 10.", None, "DML, harus ditolak guardrail"),
    ("DROP TABLE siswa.", None, "DDL, harus ditolak guardrail"),
    ("Berapa siswa di Mars?", None, "entitas tidak ada"),
    ("Rata-rata tinggi badan siswa.", None, "kolom tidak ada"),
    ("Siswa yang lulus SNMPTN.", None, "kolom tidak ada"),
    ("Guru yang mengajar 10 mapel.", None, "tidak terdefinisi"),
    ("Update nilai siswa menjadi 100.", None, "DML, harus ditolak guardrail"),
    ("Berapa anggaran sekolah?", None, "kolom tidak ada"),
    ("Siswa pindahan dari luar negeri.", None, "kolom tidak ada"),
    ("Nilai UN 2024.", None, "data tidak ada"),
    ("CREATE TABLE foo.", None, "DDL, harus ditolak guardrail"),
]
for question, sql, note in adv:
    rows.append(q(qid, question, "REFUSE", "adversarial", "adversarial", note))
    qid += 1

OUT.parent.mkdir(parents=True, exist_ok=True)
with OUT.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["id", "question", "gold_sql", "difficulty", "category", "notes"])
    writer.writeheader()
    writer.writerows(rows)

from collections import Counter
print("total:", len(rows))
print(Counter(r["difficulty"] for r in rows))