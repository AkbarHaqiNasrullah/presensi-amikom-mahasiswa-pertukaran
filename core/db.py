"""Koneksi database SQLite + fungsi bantu kecil.

SQLite dipilih agar proyek bisa langsung jalan tanpa memasang MySQL/XAMPP.
Semua query memakai tanda tanya (?) -> aman dari SQL Injection.
"""
import sqlite3
from pathlib import Path
from . import config

SCHEMA = Path(__file__).with_name("schema.sql")


def connect(path=None) -> sqlite3.Connection:
    path = Path(path or config.DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")   # dua aplikasi boleh membuka database bersamaan
    return con


def query(con, sql, args=()):
    return [dict(r) for r in con.execute(sql, args).fetchall()]


def one(con, sql, args=()):
    r = con.execute(sql, args).fetchone()
    return dict(r) if r else None


def _migrasi(con):
    """Database buatan versi lama belum punya kolom jenis (T/P) dan catatan pada tabel jadwal -> tambahkan."""
    kolom = {r["name"] for r in con.execute("PRAGMA table_info(jadwal)")}
    if "jenis" not in kolom:
        con.execute("ALTER TABLE jadwal ADD COLUMN jenis TEXT NOT NULL DEFAULT 'T' CHECK (jenis IN ('T','P'))")
    if "catatan" not in kolom:
        con.execute("ALTER TABLE jadwal ADD COLUMN catatan TEXT NOT NULL DEFAULT ''")
    kolom = {r["name"] for r in con.execute("PRAGMA table_info(matakuliah)")}
    for nama, ddl in (("sks_teori", "INTEGER NOT NULL DEFAULT 0"), ("sks_praktik", "INTEGER NOT NULL DEFAULT 0"), ("sifat", "TEXT NOT NULL DEFAULT ''")):
        if nama not in kolom:
            con.execute(f"ALTER TABLE matakuliah ADD COLUMN {nama} {ddl}")
    con.commit()


def ensure_db():
    """Buat tabel + isi data awal jika database belum ada. Aman dipanggil berulang."""
    from .seed import seed_if_empty
    con = connect()
    try:
        con.executescript(SCHEMA.read_text(encoding="utf8"))
        _migrasi(con)
        seed_if_empty(con)
    finally:
        con.close()
