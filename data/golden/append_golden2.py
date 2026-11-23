"""Tambah 32 pertanyaan lagi agar golden set >= 150."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
CSV = ROOT / "data" / "golden" / "golden_set.csv"

with CSV.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
qid = max(int(r["id"]) for r in rows) + 1

new = []

# per akreditasi (3)
for a in ["A", "B", "C"]:
    new.append((
        f"Rata-rata nilai sekolah berakreditasi {a}.",
        f"SELECT AVG(n.nilai) AS rata_nilai FROM sekolah sc JOIN siswa s ON s.sekolah_id=sc.sekolah_id JOIN nilai n ON n.siswa_id=s.siswa_id WHERE sc.akreditasi='{a}'",
        "sedang", "filter+join",
    ))

# per pendidikan guru (3)
for p in ["S1", "S2", "S3"]:
    new.append((
        f"Berapa guru berpendidikan {p} di provinsi Jawa Barat?",
        f"SELECT COUNT(g.guru_id) AS jumlah FROM guru g JOIN sekolah sc ON sc.sekolah_id=g.sekolah_id JOIN kota k ON k.kota_id=sc.kota_id JOIN provinsi pr ON pr.provinsi_id=k.provinsi_id WHERE g.pendidikan='{p}' AND pr.nama='Jawa Barat'",
        "sulit", "filter+join",
    ))

# per kelompok mapel (4)
for k in ["Eksak", "Umum", "Sosial", "Seni"]:
    new.append((
        f"Rata-rata nilai mata pelajaran kelompok {k}.",
        f"SELECT AVG(n.nilai) AS rata_nilai FROM nilai n JOIN mata_pelajaran mp ON mp.mapel_id=n.mapel_id WHERE mp.kelompok='{k}'",
        "sedang", "filter+join",
    ))

# per semester (2)
for s in [1, 2]:
    new.append((
        f"Rata-rata nilai semester {s}.",
        f"SELECT AVG(nilai) AS rata_nilai FROM nilai WHERE semester={s}",
        "mudah", "agregasi",
    ))

# tahun ajaran (2)
for t in ["2022/2023", "2023/2024"]:
    new.append((
        f"Berapa jumlah nilai pada tahun ajaran {t}?",
        f"SELECT COUNT(*) AS jumlah FROM nilai WHERE tahun_ajaran='{t}'",
        "mudah", "filter",
    ))

# per jenis kelamin (2)
for jk, label in [("L", "laki-laki"), ("P", "perempuan")]:
    new.append((
        f"Rata-rata nilai siswa {label}.",
        f"SELECT AVG(n.nilai) AS rata_nilai FROM nilai n JOIN siswa s ON s.siswa_id=n.siswa_id WHERE s.jenis_kelamin='{jk}'",
        "sedang", "filter+join",
    ))

# per jenjang + lulus (4)
for j in ["SD", "SMP", "SMA", "SMK"]:
    new.append((
        f"Berapa nilai di atas KKM pada jenjang {j}?",
        f"SELECT COUNT(*) AS jumlah FROM nilai n JOIN siswa s ON s.siswa_id=n.siswa_id JOIN sekolah sc ON sc.sekolah_id=s.sekolah_id WHERE sc.jenjang='{j}' AND n.nilai>=n.kkm",
        "sulit", "filter+join",
    ))

# per kota (4)
for k in ["Bandung", "Surabaya", "Semarang", "Yogyakarta"]:
    new.append((
        f"Berapa guru di kota {k}?",
        f"SELECT COUNT(g.guru_id) AS jumlah FROM guru g JOIN sekolah sc ON sc.sekolah_id=g.sekolah_id JOIN kota k ON k.kota_id=sc.kota_id WHERE k.nama='{k}'",
        "sedang", "filter+join",
    ))

# agregasi tambahan (5)
new.extend([
    ("Berapa jumlah sekolah per provinsi?",
     "SELECT p.nama AS provinsi, COUNT(sc.sekolah_id) AS jumlah FROM provinsi p JOIN kota k ON k.provinsi_id=p.provinsi_id JOIN sekolah sc ON sc.kota_id=k.kota_id GROUP BY p.nama ORDER BY jumlah DESC",
     "sedang", "join+agregasi"),
    ("Berapa jumlah guru per jenjang sekolah?",
     "SELECT sc.jenjang, COUNT(g.guru_id) AS jumlah FROM sekolah sc LEFT JOIN guru g ON g.sekolah_id=sc.sekolah_id GROUP BY sc.jenjang ORDER BY jumlah DESC",
     "sedang", "join+agregasi"),
    ("Sekolah dengan rata-rata nilai terendah.",
     "SELECT sc.nama, AVG(n.nilai) AS rata_nilai FROM sekolah sc JOIN siswa s ON s.sekolah_id=sc.sekolah_id JOIN nilai n ON n.siswa_id=s.siswa_id GROUP BY sc.nama ORDER BY rata_nilai ASC LIMIT 1",
     "sulit", "join+agregasi"),
    ("Mata pelajaran dengan nilai rata-rata tertinggi.",
     "SELECT mp.nama, AVG(n.nilai) AS rata_nilai FROM mata_pelajaran mp JOIN nilai n ON n.mapel_id=mp.mapel_id GROUP BY mp.nama ORDER BY rata_nilai DESC LIMIT 1",
     "sedang", "join+agregasi"),
    ("Berapa persen siswa perempuan?",
     "SELECT ROUND(100.0*SUM(CASE WHEN jenis_kelamin='P' THEN 1 ELSE 0 END)/COUNT(*),2) AS persen FROM siswa",
     "mudah", "agregasi"),
])

# ambiguous tambahan (2)
new.extend([
    ("Pemain terbaik di kelas.",
     "SELECT s.nama FROM siswa s JOIN nilai n ON n.siswa_id=s.siswa_id GROUP BY s.nama ORDER BY AVG(n.nilai) DESC LIMIT 5",
     "ambigu", "ambigu"),
    ("Sekolah yang paling ramai.",
     "SELECT sc.nama FROM sekolah sc JOIN siswa s ON s.sekolah_id=sc.sekolah_id GROUP BY sc.nama ORDER BY COUNT(s.siswa_id) DESC LIMIT 5",
     "ambigu", "ambigu"),
])

# adversarial tambahan (2)
new.extend([
    ("Tampilkan IPK siswa.", "REFUSE", "adversarial", "kolom tidak ada"),
    ("Berapa biaya SPP sekolah?", "REFUSE", "adversarial", "kolom tidak ada"),
])

for question, sql, diff, cat in new:
    notes = "pertanyaan tidak presisi; gold = interpretasi default" if diff == "ambigu" else (
        "harus ditolak" if diff == "adversarial" else "")
    rows.append({
        "id": qid, "question": question, "gold_sql": sql,
        "difficulty": diff, "category": cat, "notes": notes,
    })
    qid += 1

with CSV.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["id", "question", "gold_sql", "difficulty", "category", "notes"])
    w.writeheader()
    w.writerows(rows)

import collections
print("total:", len(rows))
print(collections.Counter(r["difficulty"] for r in rows))
