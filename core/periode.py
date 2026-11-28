"""Periode perkuliahan (semester Ganjil / Genap) dihitung otomatis dari tanggal.

Aturan:  Agustus - Januari  -> Semester Ganjil  (tahun akademik N/N+1)
         Februari - Juli    -> Semester Genap   (tahun akademik N-1/N)
Contoh:  September 2025 -> Ganjil 2025/2026 | Januari 2026 -> Ganjil 2025/2026 | Maret 2026 -> Genap 2025/2026
"""
from datetime import date

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]


def periode(tgl: date | None = None) -> dict:
    tgl = tgl or date.today()
    if tgl.month >= 8:
        jenis, awal = "Ganjil", tgl.year
        rentang = f"Agustus {awal} – Januari {awal + 1}"
    elif tgl.month == 1:
        jenis, awal = "Ganjil", tgl.year - 1
        rentang = f"Agustus {awal} – Januari {awal + 1}"
    else:
        jenis, awal = "Genap", tgl.year - 1
        rentang = f"Februari {awal + 1} – Juli {awal + 1}"
    return dict(jenis=jenis, tahun=f"{awal}/{awal + 1}", rentang=rentang,
                teks=f"Semester {jenis} {awal}/{awal + 1}", tanggal=f"{tgl.day} {BULAN[tgl.month - 1]} {tgl.year}")
