"""Jalankan KEDUA web sekaligus (praktis untuk demo):  python run_all.py
 - Dashboard Admin/Dosen : http://localhost:5000
 - Absen Mahasiswa       : http://localhost:5001
Tekan Ctrl+C untuk menghentikan keduanya."""
import subprocess
import sys
import time
from core.db import ensure_db

if __name__ == "__main__":
    ensure_db()   # siapkan database sekali dulu agar kedua web tidak berebut
    procs = [subprocess.Popen([sys.executable, f]) for f in ("run_dashboard.py", "run_absen.py")]
    print("\nDashboard : http://localhost:5000\nAbsen     : http://localhost:5001\n(Ctrl+C untuk berhenti)\n")
    try:
        while all(p.poll() is None for p in procs):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in procs:
            p.terminate()
