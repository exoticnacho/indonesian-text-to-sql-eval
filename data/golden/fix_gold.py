import csv
from pathlib import Path

p = Path('data/golden/golden_set.csv')
rows = list(csv.DictReader(p.open(encoding='utf-8')))
sql = """SELECT provinsi, sekolah, rata_nilai FROM (
  SELECT p.nama AS provinsi, sc.nama AS sekolah, AVG(n.nilai) AS rata_nilai,
         ROW_NUMBER() OVER (PARTITION BY p.nama ORDER BY AVG(n.nilai) DESC) AS rn
  FROM provinsi p
  JOIN kota k ON k.provinsi_id = p.provinsi_id
  JOIN sekolah sc ON sc.kota_id = k.kota_id
  JOIN siswa s ON s.sekolah_id = sc.sekolah_id
  JOIN nilai n ON n.siswa_id = s.siswa_id
  GROUP BY p.nama, sc.nama
) t WHERE rn = 1 ORDER BY provinsi"""
for r in rows:
    if r['id'] == '45':
        r['gold_sql'] = sql
with p.open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['id', 'question', 'gold_sql', 'difficulty', 'category', 'notes'])
    w.writeheader()
    w.writerows(rows)
print('fixed id 45')
