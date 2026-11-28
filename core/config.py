"""Pengaturan aplikasi. Ubah di sini atau lewat environment variable."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"          # folder data lokal (tidak ikut ke GitHub)
DB_PATH = Path(os.environ.get("PRESENSI_DB", INSTANCE_DIR / "presensi.db"))
DATA_AWAL = BASE_DIR / "data" / "data_awal.json"
# SKS/Teori/Praktikum dari kurikulum belum diverifikasi -> sementara TIDAK dimasukkan ke database.
# Ubah ke True bila datanya sudah dicek, lalu jalankan: python init_db.py --reset
TERAPKAN_SKS_KURIKULUM = False
KURIKULUM_REFERENSI = [BASE_DIR / "data" / "matakuliah_ilkom.json"]   # kurikulum Fakultas Ilmu Komputer, BELUM dimuat
# Selama False, mata kuliah di database hanya yang ada di jadwal, tanpa SKS Teori/Praktikum.
DATA_KURIKULUM = KURIKULUM_REFERENSI if TERAPKAN_SKS_KURIKULUM else []
DATA_JADWAL = BASE_DIR / "data" / "jadwal_ganjil_2023_2024.json"   # jadwal kuliah nyata (opsional)
JENIS = {"T": "Teori", "P": "Praktikum"}

NAMA_APP = "Presensi Mahasiswa Pertukaran"
NAMA_KAMPUS = "Universitas Amikom Yogyakarta"

PORT_DASHBOARD = int(os.environ.get("PORT_DASHBOARD", 5000))
PORT_ABSEN = int(os.environ.get("PORT_ABSEN", 5001))

# False = mahasiswa boleh absen pada jadwal mana pun (mudah untuk demo/uji coba).
# True  = hanya boleh absen pada jadwal HARI INI, mulai 15 menit sebelum kuliah sampai selesai.
PRESENSI_KETAT = os.environ.get("PRESENSI_KETAT", "0") == "1"
BATAS_TERLAMBAT_MENIT = 15   # lewat dari ini dihitung "Terlambat"

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"]
NAMA_HARI_PY = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]  # weekday() -> nama


def secret_key() -> str:
    """Kunci sesi. Dibuat acak sekali lalu disimpan di instance/secret.key."""
    env = os.environ.get("SECRET_KEY")
    if env:
        return env
    INSTANCE_DIR.mkdir(exist_ok=True)
    f = INSTANCE_DIR / "secret.key"
    if not f.exists():
        f.write_text(os.urandom(32).hex())
    return f.read_text().strip()
