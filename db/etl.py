"""ETL idempoten: isi database pendidikan dari data sintetis deterministik.

Jalankan: python db/etl.py
Idempoten: jalankan 2x hasilnya sama (truncate + reload).
"""

from __future__ import annotations

import os
import random
from datetime import date, timedelta

import psycopg2
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/text2sql")

random.seed(42)

PROVINSI = ["DKI Jakarta", "Jawa Barat", "Jawa Tengah", "Jawa Timur", "Banten", "DI Yogyakarta"]
KOTA = {
    "DKI Jakarta": ["Jakarta Pusat", "Jakarta Selatan", "Jakarta Timur"],
    "Jawa Barat": ["Bandung", "Bekasi", "Bogor", "Depok"],
    "Jawa Tengah": ["Semarang", "Solo", "Magelang"],
    "Jawa Timur": ["Surabaya", "Malang", "Sidoarjo"],
    "Banten": ["Tangerang", "Serang", "Cilegon"],
    "DI Yogyakarta": ["Yogyakarta", "Sleman", "Bantul"],
}
JENJANG = ["SD", "SMP", "SMA", "SMK"]
AKREDITASI = ["A", "B", "C"]
NAMA_DEPAN = ["Ahmad", "Budi", "Citra", "Dewi", "Eko", "Fitri", "Gilang", "Hana", "Indra", "Joko",
              "Kartika", "Lina", "Maya", "Nadia", "Omar", "Putri", "Qori", "Rina", "Sari", "Tono",
              "Umar", "Vina", "Wati", "Xena", "Yusuf", "Zahra", "Agus", "Bayu", "Cahyo", "Dian"]
NAMA_BELAKANG = ["Pratama", "Saputra", "Wijaya", "Kusuma", "Hidayat", "Nugroho", "Santoso",
                 "Permata", "Lestari", "Ramadhan", "Setiawan", "Utami", "Wibowo", "Yulianti"]
MAPEL = [
    ("Matematika", "Eksak"), ("Bahasa Indonesia", "Umum"), ("Bahasa Inggris", "Umum"),
    ("IPA", "Eksak"), ("IPS", "Sosial"), ("PKN", "Umum"), ("Seni Budaya", "Seni"),
    ("PJOK", "Seni"), ("Informatika", "Eksak"), ("Fisika", "Eksak"), ("Kimia", "Eksak"),
    ("Biologi", "Eksak"), ("Ekonomi", "Sosial"), ("Geografi", "Sosial"),
    ("Sejarah", "Sosial"), ("Sosiologi", "Sosial"), ("Bahasa Jawa", "Umum"),
    ("Bahasa Arab", "Umum"), ("Prakarya", "Seni"), ("Bimbingan Konseling", "Umum"),
]


def nama_random() -> str:
    return f"{random.choice(NAMA_DEPAN)} {random.choice(NAMA_BELAKANG)}"


def main():
    conn = psycopg2.connect(DB_URL)
    conn.autocommit = False
    cur = conn.cursor()

    # Jalankan schema
    with open("db/schema.sql", encoding="utf-8") as f:
        cur.execute(f.read())
    conn.commit()

    # Truncate (idempoten)
    for table in ("nilai", "siswa", "guru", "sekolah", "mata_pelajaran", "kota", "provinsi"):
        cur.execute(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE")
    conn.commit()

    # Provinsi & kota
    prov_ids = {}
    for p in PROVINSI:
        cur.execute("INSERT INTO provinsi(nama) VALUES (%s) RETURNING provinsi_id", (p,))
        prov_ids[p] = cur.fetchone()[0]
    kota_ids = []
    for p in PROVINSI:
        for k in KOTA[p]:
            cur.execute("INSERT INTO kota(nama, provinsi_id) VALUES (%s,%s) RETURNING kota_id", (k, prov_ids[p]))
            kota_ids.append(cur.fetchone()[0])
    conn.commit()

    # Mata pelajaran
    mapel_ids = []
    for nama, kelompok in MAPEL:
        cur.execute("INSERT INTO mata_pelajaran(nama, kelompok) VALUES (%s,%s) RETURNING mapel_id", (nama, kelompok))
        mapel_ids.append(cur.fetchone()[0])
    conn.commit()

    # Sekolah: 80
    sekolah_ids = []
    for _ in range(80):
        kota_id = random.choice(kota_ids)
        cur.execute(
            "INSERT INTO sekolah(nama, kota_id, jenjang, tahun_berdiri, akreditasi) VALUES (%s,%s,%s,%s,%s) RETURNING sekolah_id",
            (f"Sekolah {nama_random()}", kota_id, random.choice(JENJANG),
             random.randint(1980, 2015), random.choice(AKREDITASI)),
        )
        sekolah_ids.append(cur.fetchone()[0])
    conn.commit()

    # Guru: ~600
    for _ in range(600):
        cur.execute(
            "INSERT INTO guru(nama, sekolah_id, mata_pelajaran, pendidikan, tahun_masuk) VALUES (%s,%s,%s,%s,%s)",
            (nama_random(), random.choice(sekolah_ids), random.choice([m[0] for m in MAPEL]),
             random.choice(["S1", "S2", "S3"]), random.randint(2005, 2023)),
        )
    conn.commit()

    # Siswa: ~12000
    siswa_ids = []
    for _ in range(12000):
        sekolah_id = random.choice(sekolah_ids)
        jk = random.choice(["L", "P"])
        lahir = date(random.randint(2006, 2012), random.randint(1, 12), random.randint(1, 28))
        cur.execute(
            "INSERT INTO siswa(nama, sekolah_id, kelas, jenis_kelamin, tanggal_lahir, tahun_masuk) VALUES (%s,%s,%s,%s,%s,%s) RETURNING siswa_id",
            (nama_random(), sekolah_id, random.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
             jk, lahir, random.randint(2018, 2023)),
        )
        siswa_ids.append(cur.fetchone()[0])
    conn.commit()

    # Nilai: ~60000 (5 mapel per siswa)
    for siswa_id in siswa_ids:
        for _ in range(5):
            mapel_id = random.choice(mapel_ids)
            nilai = round(random.uniform(50, 100), 2)
            cur.execute(
                "INSERT INTO nilai(siswa_id, mapel_id, semester, tahun_ajaran, nilai, kkm) VALUES (%s,%s,%s,%s,%s,%s)",
                (siswa_id, mapel_id, random.choice([1, 2]), random.choice(["2022/2023", "2023/2024"]),
                 nilai, 75.0),
            )
    conn.commit()

    # Ringkasan
    for t in ("provinsi", "kota", "sekolah", "guru", "siswa", "mata_pelajaran", "nilai"):
        cur.execute(f"SELECT COUNT(*) FROM {t}")
        print(f"{t}: {cur.fetchone()[0]} baris")

    cur.close()
    conn.close()
    print("ETL selesai.")


if __name__ == "__main__":
    main()