"""Tambah pertanyaan tambahan ke golden set (per mapel, per provinsi, per kota)."""

from __future__ import annotations

import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
CSV = ROOT / "data" / "golden" / "golden_set.csv"
random.seed(9)

# baca id terakhir
with CSV.open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
qid = max(int(r["id"]) for r in rows) + 1

MAPEL = ["Matematika", "Bahasa Indonesia", "IPA", "IPS", "Bahasa Inggris", "Fisika", "Kimia", "Biologi"]
PROV = ["DKI Jakarta", "Jawa Barat", "Jawa Tengah", "Jawa Timur", "Banten", "DI Yogyakarta"]
KOTA = ["Bandung", "Surabaya", "Semarang", "Yogyakarta", "Malang", "Bekasi"]
JENJANG = ["SD", "SMP", "SMA", "SMK"]

new = []
for m in MAPEL:
    new.append((f"Rata-rata nilai mata pelajaran {m}.",
                f"SELECT AVG(n.nilai) FROM nilai n JOIN mata_pelajaran mp ON mp.mapel_id = n.mapel_id WHERE mp.nama = '{m}'",
                "sedang", "join+agregasi"))
    new.append((f"Berapa nilai di bawah KKM pada {m}?",
                f"SELECT COUNT(*) FROM nilai n JOIN mata_pelajaran mp ON mp.mapel_id = n.mapel_id WHERE mp.nama = '{m}' AND n.nilai < n.kkm",
                "sedang", "filter+join"))
for p in PROV:
    new.append((f"Berapa jumlah siswa di provinsi {p}?",
                f"SELECT COUNT(s.siswa_id) FROM siswa s JOIN sekolah sc ON sc.sekolah_id = s.sekolah_id JOIN kota k ON k.kota_id = sc.kota_id JOIN provinsi pr ON pr.provinsi_id = k.provinsi_id WHERE pr.nama = '{p}'",
                "sedang", "join+agregasi"))
    new.append((f"Berapa jumlah sekolah di provinsi {p}?",
                f"SELECT COUNT(sc.sekolah_id) FROM sekolah sc JOIN kota k ON k.kota_id = sc.kota_id JOIN provinsi pr ON pr.provinsi_id = k.provinsi_id WHERE pr.nama = '{p}'",
                "sedang", "join+agregasi"))
for k in KOTA:
    new.append((f"Berapa siswa di kota {k}?",
                f"SELECT COUNT(s.siswa_id) FROM siswa s JOIN sekolah sc ON sc.sekolah_id = s.sekolah_id JOIN kota k ON k.kota_id = sc.kota_id WHERE k.nama = '{k}'",
                "sedang", "join+agregasi"))
for j in JENJANG:
    new.append((f"Rata-rata nilai siswa jenjang {j}.",
                f"SELECT AVG(n.nilai) FROM nilai n JOIN siswa s ON s.siswa_id = n.siswa_id JOIN sekolah sc ON sc.sekolah_id = s.sekolah_id WHERE sc.jenjang = '{j}'",
                "sedang", "join+agregasi"))
    new.append((f"Berapa siswa jenjang {j}?",
                f"SELECT COUNT(*) FROM siswa s JOIN sekolah sc ON sc.sekolah_id = s.sekolah_id WHERE sc.jenjang = '{j}'",
                "mudah", "filter+join"))

for question, sql, diff, cat in new:
    rows.append({"id": qid, "question": question, "gold_sql": sql, "difficulty": diff, "category": cat, "notes": ""})
    qid += 1

with CSV.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["id", "question", "gold_sql", "difficulty", "category", "notes"])
    writer.writeheader()
    writer.writerows(rows)

from collections import Counter
print("total:", len(rows))
print(Counter(r["difficulty"] for r in rows))