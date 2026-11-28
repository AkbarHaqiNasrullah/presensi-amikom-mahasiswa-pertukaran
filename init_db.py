"""Membuat / mereset database.

  python init_db.py            -> buat database jika belum ada
  python init_db.py --reset    -> HAPUS database lama lalu isi ulang dari data/data_awal.json
"""
import sys
from core import config
from core.db import ensure_db

if __name__ == "__main__":
    if "--reset" in sys.argv:
        for suf in ("", "-wal", "-shm"):
            p = config.DB_PATH.parent / (config.DB_PATH.name + suf)
            if p.exists():
                p.unlink()
        print("Database lama dihapus.")
    ensure_db()
    print("Database siap:", config.DB_PATH)
