-- Skema database SQLite. Dibaca otomatis oleh core/db.py
CREATE TABLE IF NOT EXISTS fakultas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kode TEXT NOT NULL UNIQUE,
  nama TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS prodi (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kode TEXT NOT NULL UNIQUE,
  nama TEXT NOT NULL,
  singkatan TEXT NOT NULL DEFAULT '',
  jenjang TEXT NOT NULL DEFAULT 'S1',
  akreditasi TEXT NOT NULL DEFAULT '',
  fakultas_id INTEGER NOT NULL REFERENCES fakultas(id)
);
-- Akun login (Admin dan Dosen). username Dosen = NIDN.
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  nama TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('admin','dosen')),
  password_hash TEXT NOT NULL,
  fakultas_id INTEGER REFERENCES fakultas(id),
  prodi_id INTEGER REFERENCES prodi(id),
  aktif INTEGER NOT NULL DEFAULT 1           -- 0 = menunggu persetujuan / nonaktif
);
CREATE TABLE IF NOT EXISTS mahasiswa (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nim TEXT NOT NULL UNIQUE,
  nama TEXT NOT NULL,
  semester INTEGER NOT NULL DEFAULT 1,
  prodi_id INTEGER NOT NULL REFERENCES prodi(id)
);
CREATE TABLE IF NOT EXISTS matakuliah (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kode TEXT NOT NULL UNIQUE,
  nama TEXT NOT NULL,
  sks INTEGER NOT NULL DEFAULT 2,
  semester INTEGER NOT NULL DEFAULT 1,
  sks_teori INTEGER NOT NULL DEFAULT 0,
  sks_praktik INTEGER NOT NULL DEFAULT 0,
  sifat TEXT NOT NULL DEFAULT '',             -- Wajib / Konsentrasi / Pilihan
  prodi_id INTEGER REFERENCES prodi(id)       -- NULL = mata kuliah umum (tampil di semua prodi)
);
CREATE TABLE IF NOT EXISTS ruang (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kode TEXT NOT NULL UNIQUE,
  keterangan TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS jam_kuliah (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  mulai TEXT NOT NULL,
  selesai TEXT NOT NULL,
  UNIQUE (mulai, selesai)
);
CREATE TABLE IF NOT EXISTS kelas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nama TEXT NOT NULL UNIQUE,
  prodi_id INTEGER NOT NULL REFERENCES prodi(id),
  semester INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS kelas_mahasiswa (
  kelas_id INTEGER NOT NULL REFERENCES kelas(id) ON DELETE CASCADE,
  mahasiswa_id INTEGER NOT NULL REFERENCES mahasiswa(id) ON DELETE CASCADE,
  PRIMARY KEY (kelas_id, mahasiswa_id)
);
CREATE TABLE IF NOT EXISTS jadwal (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  matakuliah_id INTEGER NOT NULL REFERENCES matakuliah(id),
  kelas_id INTEGER NOT NULL REFERENCES kelas(id),
  dosen_id INTEGER NOT NULL REFERENCES users(id),
  pengganti_id INTEGER REFERENCES users(id),   -- dosen pengajar kedua / pengganti
  hari TEXT NOT NULL,
  jam_mulai TEXT NOT NULL,
  jam_selesai TEXT NOT NULL,
  ruang_id INTEGER NOT NULL REFERENCES ruang(id),
  jenis TEXT NOT NULL DEFAULT 'T' CHECK (jenis IN ('T','P')),   -- T = Teori, P = Praktikum
  catatan TEXT NOT NULL DEFAULT ''                              -- mis. program kelas, dosen tambahan
);
CREATE TABLE IF NOT EXISTS presensi (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  jadwal_id INTEGER NOT NULL REFERENCES jadwal(id) ON DELETE CASCADE,
  mahasiswa_id INTEGER NOT NULL REFERENCES mahasiswa(id) ON DELETE CASCADE,
  tanggal TEXT NOT NULL,                       -- YYYY-MM-DD
  waktu TEXT NOT NULL,                         -- HH:MM:SS (dicatat SERVER, bukan browser)
  status TEXT NOT NULL DEFAULT 'Hadir',
  UNIQUE (jadwal_id, mahasiswa_id, tanggal)
);
CREATE TABLE IF NOT EXISTS permintaan_sandi (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  hash_baru TEXT NOT NULL,
  alasan TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'menunggu' CHECK (status IN ('menunggu','disetujui','ditolak')),
  dibuat TEXT NOT NULL,
  diproses TEXT
);
CREATE INDEX IF NOT EXISTS ix_jadwal_hari ON jadwal(hari);
CREATE INDEX IF NOT EXISTS ix_presensi_tgl ON presensi(tanggal);
