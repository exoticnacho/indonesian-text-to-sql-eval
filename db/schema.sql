-- Schema P3: data pendidikan (non-sport)
CREATE TABLE IF NOT EXISTS provinsi (
    provinsi_id   SERIAL PRIMARY KEY,
    nama          TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS kota (
    kota_id       SERIAL PRIMARY KEY,
    nama          TEXT NOT NULL,
    provinsi_id   INT NOT NULL REFERENCES provinsi(provinsi_id)
);

CREATE TABLE IF NOT EXISTS sekolah (
    sekolah_id    SERIAL PRIMARY KEY,
    nama          TEXT NOT NULL,
    kota_id       INT NOT NULL REFERENCES kota(kota_id),
    jenjang       TEXT NOT NULL CHECK (jenjang IN ('SD','SMP','SMA','SMK')),
    tahun_berdiri INT NOT NULL,
    akreditasi    TEXT NOT NULL CHECK (akreditasi IN ('A','B','C'))
);

CREATE TABLE IF NOT EXISTS guru (
    guru_id       SERIAL PRIMARY KEY,
    nama          TEXT NOT NULL,
    sekolah_id    INT NOT NULL REFERENCES sekolah(sekolah_id),
    mata_pelajaran TEXT NOT NULL,
    pendidikan    TEXT NOT NULL,
    tahun_masuk   INT NOT NULL
);

CREATE TABLE IF NOT EXISTS siswa (
    siswa_id      SERIAL PRIMARY KEY,
    nama          TEXT NOT NULL,
    sekolah_id    INT NOT NULL REFERENCES sekolah(sekolah_id),
    kelas         INT NOT NULL,
    jenis_kelamin TEXT NOT NULL CHECK (jenis_kelamin IN ('L','P')),
    tanggal_lahir DATE NOT NULL,
    tahun_masuk   INT NOT NULL
);

CREATE TABLE IF NOT EXISTS mata_pelajaran (
    mapel_id      SERIAL PRIMARY KEY,
    nama          TEXT NOT NULL UNIQUE,
    kelompok      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS nilai (
    nilai_id      SERIAL PRIMARY KEY,
    siswa_id      INT NOT NULL REFERENCES siswa(siswa_id),
    mapel_id      INT NOT NULL REFERENCES mata_pelajaran(mapel_id),
    semester      INT NOT NULL CHECK (semester IN (1,2)),
    tahun_ajaran  TEXT NOT NULL,
    nilai         NUMERIC(5,2) NOT NULL,
    kkm           NUMERIC(5,2) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_siswa_sekolah ON siswa(sekolah_id);
CREATE INDEX IF NOT EXISTS idx_guru_sekolah ON guru(sekolah_id);
CREATE INDEX IF NOT EXISTS idx_nilai_siswa ON nilai(siswa_id);
CREATE INDEX IF NOT EXISTS idx_nilai_mapel ON nilai(mapel_id);