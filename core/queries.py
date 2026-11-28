"""Query & aturan bisnis jadwal yang dipakai bersama."""
from datetime import datetime, date
from . import config
from .db import query, one

JADWAL_SQL = """
SELECT j.id, j.hari, j.jam_mulai, j.jam_selesai, j.jenis, j.catatan,
       j.matakuliah_id, j.kelas_id, j.dosen_id, j.pengganti_id, j.ruang_id,
       mk.kode AS mk_kode, mk.nama AS mk_nama, k.nama AS kelas,
       p.id AS prodi_id, p.nama AS prodi, p.jenjang AS jenjang,
       f.id AS fakultas_id, f.nama AS fakultas,
       d.nama AS dosen, d2.nama AS pengganti, r.kode AS ruang
FROM jadwal j
JOIN matakuliah mk ON mk.id = j.matakuliah_id
JOIN kelas k       ON k.id  = j.kelas_id
JOIN prodi p       ON p.id  = k.prodi_id
JOIN fakultas f    ON f.id  = p.fakultas_id
JOIN users d       ON d.id  = j.dosen_id
LEFT JOIN users d2 ON d2.id = j.pengganti_id
JOIN ruang r       ON r.id  = j.ruang_id
"""


def hari_ini() -> str:
    return config.NAMA_HARI_PY[date.today().weekday()]


def urut_jadwal(rows):
    idx = {h: i for i, h in enumerate(config.NAMA_HARI_PY)}
    return sorted(rows, key=lambda r: (idx.get(r["hari"], 9), r["jam_mulai"], r["kelas"]))


def daftar_jadwal(con, where="", args=()):
    return urut_jadwal(query(con, JADWAL_SQL + (" WHERE " + where if where else ""), args))


def satu_jadwal(con, jid):
    return one(con, JADWAL_SQL + " WHERE j.id = ?", (jid,))


def jadwal_milik(con, user_id):
    """Jadwal yang diampu seorang dosen (sebagai dosen utama ATAU pengganti)."""
    return daftar_jadwal(con, "(j.dosen_id = ? OR j.pengganti_id = ?)", (user_id, user_id))


def bentrok(con, data: dict, abaikan_id=None):
    """Cari jadwal lain di hari yang sama dengan jam yang bertumpuk pada ruang / pengajar / kelas yang sama.
    Pengajar efektif = dosen pengganti (jika ada), kalau tidak dosen utama."""
    efektif = data.get("pengganti_id") or data["dosen_id"]
    sql = """SELECT j.id, j.matakuliah_id, mk.nama AS mk, k.nama AS kelas, r.kode AS ruang, j.jam_mulai, j.jam_selesai,
                    j.ruang_id, j.kelas_id, COALESCE(j.pengganti_id, j.dosen_id) AS efektif,
                    COALESCE(u.nama,'') AS pengajar
             FROM jadwal j JOIN matakuliah mk ON mk.id=j.matakuliah_id JOIN kelas k ON k.id=j.kelas_id
             JOIN ruang r ON r.id=j.ruang_id JOIN users u ON u.id=COALESCE(j.pengganti_id,j.dosen_id)
             WHERE j.hari=? AND j.jam_mulai < ? AND ? < j.jam_selesai AND j.id <> ?"""
    for r in query(con, sql, (data["hari"], data["jam_selesai"], data["jam_mulai"], abaikan_id or -1)):
        jam = f'{r["jam_mulai"]}-{r["jam_selesai"]}'
        if r["matakuliah_id"] == data.get("matakuliah_id"):
            continue     # mata kuliah yang sama = kelas paralel/gabungan (satu dosen atau satu ruang bersama), wajar
        if r["ruang_id"] == data["ruang_id"]:
            return f'Ruang {r["ruang"]} sudah dipakai {r["mk"]} ({r["kelas"]}) pada {data["hari"]} {jam}. Pilih ruang atau jam lain.'
        if r["efektif"] == efektif:
            return f'{r["pengajar"]} sudah mengajar {r["mk"]} ({r["kelas"]}) pada {data["hari"]} {jam}.'
        if r["kelas_id"] == data["kelas_id"]:
            return f'Kelas {r["kelas"]} sudah punya jadwal {r["mk"]} pada {data["hari"]} {jam}.'
    return None


def status_presensi(jadwal: dict, sekarang: datetime):
    """Kembalikan (boleh, status/pesan). Dipakai Web Absen."""
    if config.PRESENSI_KETAT:
        if jadwal["hari"] != config.NAMA_HARI_PY[sekarang.weekday()]:
            return False, f'Jadwal ini hari {jadwal["hari"]}, bukan hari ini.'
        h, m = map(int, jadwal["jam_mulai"].split(":"))
        h2, m2 = map(int, jadwal["jam_selesai"].split(":"))
        mulai = sekarang.replace(hour=h, minute=m, second=0, microsecond=0)
        selesai = sekarang.replace(hour=h2, minute=m2, second=0, microsecond=0)
        menit = (sekarang - mulai).total_seconds() / 60
        if menit < -15:
            return False, f'Presensi dibuka 15 menit sebelum kuliah ({jadwal["jam_mulai"]}).'
        if sekarang > selesai:
            return False, f'Kuliah sudah selesai pukul {jadwal["jam_selesai"]}.'
    h, m = map(int, jadwal["jam_mulai"].split(":"))
    mulai = sekarang.replace(hour=h, minute=m, second=0, microsecond=0)
    terlambat = (sekarang - mulai).total_seconds() / 60 > config.BATAS_TERLAMBAT_MENIT
    # Pada mode tidak ketat (demo), jadwal hari lain selalu dianggap Hadir.
    if not config.PRESENSI_KETAT and jadwal["hari"] != config.NAMA_HARI_PY[sekarang.weekday()]:
        terlambat = False
    return True, "Terlambat" if terlambat else "Hadir"
