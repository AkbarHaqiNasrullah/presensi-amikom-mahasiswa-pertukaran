"""Halaman untuk Admin DAN Dosen: beranda, jadwal, anggota kelas, rekap absen, ganti sandi."""
import csv
import io
from datetime import date, timedelta
from flask import Blueprint, render_template, request, jsonify, g, Response
from werkzeug.security import check_password_hash, generate_password_hash
from core import config
from core.db import query, one
from core.periode import periode
from core.queries import (daftar_jadwal, satu_jadwal, jadwal_milik, bentrok, hari_ini, urut_jadwal)
from core.security import login_required, role_required, deny, validasi_sandi

bp = Blueprint("views", __name__)


def _admin() -> bool:
    return g.user["role"] == "admin"


# =====================================================================
# BERANDA (Dashboard Umum)
# =====================================================================
@bp.get("/")
@login_required
def beranda():
    c = g.db
    n = lambda sql, a=(): one(c, sql, a)["n"]
    hari = hari_ini()
    stat = dict(
        mahasiswa=n("SELECT COUNT(*) n FROM mahasiswa"),
        dosen=n("SELECT COUNT(*) n FROM users WHERE role='dosen' AND aktif=1"),
        kelas=n("SELECT COUNT(*) n FROM kelas"),
        jadwal=n("SELECT COUNT(*) n FROM jadwal"),
        hadir_hari_ini=n("SELECT COUNT(*) n FROM presensi WHERE tanggal=?", (date.today().isoformat(),)),
    )
    # grafik 7 hari terakhir
    tgl = [(date.today() - timedelta(days=i)) for i in range(6, -1, -1)]
    per_hari = {r["tanggal"]: r["n"] for r in query(
        c, "SELECT tanggal, COUNT(*) n FROM presensi WHERE tanggal >= ? GROUP BY tanggal", (tgl[0].isoformat(),))}
    grafik = [dict(label=t.strftime("%d/%m"), hari=config.NAMA_HARI_PY[t.weekday()][:3], n=per_hari.get(t.isoformat(), 0))
              for t in tgl]
    maks = max([x["n"] for x in grafik] + [1])
    # jadwal per fakultas (ringkasan)
    per_fak = query(c, """SELECT f.nama, COUNT(DISTINCT m.id) AS mhs,
                          (SELECT COUNT(*) FROM users u WHERE u.fakultas_id=f.id AND u.role='dosen' AND u.aktif=1) AS dosen
                          FROM fakultas f LEFT JOIN prodi p ON p.fakultas_id=f.id
                          LEFT JOIN mahasiswa m ON m.prodi_id=p.id GROUP BY f.id ORDER BY f.nama""")
    jadwal_hari = daftar_jadwal(c, "j.hari = ?", (hari,))
    for j in jadwal_hari:
        j["milik_saya"] = g.user["id"] in (j["dosen_id"], j["pengganti_id"])
    terbaru = query(c, """SELECT p.waktu, p.status, p.tanggal, m.nama, m.nim, mk.nama AS mk FROM presensi p
                          JOIN mahasiswa m ON m.id=p.mahasiswa_id JOIN jadwal j ON j.id=p.jadwal_id
                          JOIN matakuliah mk ON mk.id=j.matakuliah_id ORDER BY p.id DESC LIMIT 8""")
    return render_template("dashboard/beranda.html", stat=stat, grafik=grafik, maks=maks, per_fak=per_fak,
                           jadwal_hari=jadwal_hari, hari=hari, terbaru=terbaru, periode=periode())


# =====================================================================
# JADWAL KULIAH  (Admin: penuh | Dosen: tambah & ubah jadwal miliknya)
# =====================================================================
def _opsi_jadwal():
    c = g.db
    return dict(
        fakultas=query(c, "SELECT id, nama FROM fakultas ORDER BY nama"),
        prodi=query(c, "SELECT id, jenjang || ' ' || nama AS nama, fakultas_id FROM prodi ORDER BY nama"),
        dosen=query(c, "SELECT id, nama, username AS nidn, fakultas_id FROM users WHERE role='dosen' AND aktif=1 ORDER BY nama"),
        kelas=query(c, "SELECT id, nama, prodi_id FROM kelas ORDER BY nama"),
        matakuliah=query(c, "SELECT id, kode || ' - ' || nama AS nama, prodi_id FROM matakuliah ORDER BY nama"),
        ruang=query(c, "SELECT id, kode AS nama FROM ruang ORDER BY kode"),
        jam=query(c, "SELECT mulai, selesai FROM jam_kuliah ORDER BY mulai"),
        hari=config.HARI,
    )


@bp.get("/jadwal")
@login_required
def jadwal():
    rows = daftar_jadwal(g.db)
    for r in rows:
        r["bisa_ubah"] = _admin() or g.user["id"] in (r["dosen_id"], r["pengganti_id"])
    # Hanya kolom yang dipakai form ubah (ribuan jadwal -> halaman jauh lebih ringan)
    kolom = ("fakultas_id", "prodi_id", "dosen_id", "pengganti_id", "kelas_id", "matakuliah_id", "jenis", "hari", "jam_mulai", "jam_selesai", "ruang_id")
    return render_template("dashboard/jadwal.html", rows=rows, rows_by_id={r["id"]: {k: r[k] for k in kolom} for r in rows},
                           opsi=_opsi_jadwal(), hari_ini=hari_ini())


def _validasi_jadwal(d: dict, lama=None):
    """Kembalikan (data_bersih, pesan_galat). Semua aturan ditegakkan di sini (backend)."""
    def ang(k):
        try:
            return int(d.get(k)) if d.get(k) not in (None, "") else None
        except (TypeError, ValueError):
            return None
    c = g.db
    b = dict(kelas_id=ang("kelas_id"), dosen_id=ang("dosen_id"), pengganti_id=ang("pengganti_id"),
             ruang_id=ang("ruang_id"), hari=str(d.get("hari", "")),
             jam_mulai=str(d.get("jam_mulai", "")), jam_selesai=str(d.get("jam_selesai", "")))
    # Dosen tidak boleh mengganti mata kuliah & jenis (T/P) pada jadwal yang sudah ada (hanya Admin).
    b["matakuliah_id"] = lama["matakuliah_id"] if (lama and not _admin()) else ang("matakuliah_id")
    b["jenis"] = lama["jenis"] if (lama and not _admin()) else str(d.get("jenis", "T")).upper()
    if b["jenis"] not in config.JENIS:
        return None, "Jenis harus T (Teori) atau P (Praktikum)."
    b["catatan"] = lama["catatan"] if lama else ""     # catatan hanya berasal dari data awal
    for k, label in [("matakuliah_id", "Mata kuliah"), ("kelas_id", "Kelas"), ("dosen_id", "Dosen"), ("ruang_id", "Ruang")]:
        if b[k] is None:
            return None, f"{label} wajib dipilih."
    if b["hari"] not in config.HARI:
        return None, "Hari tidak valid."
    if not one(c, "SELECT 1 FROM jam_kuliah WHERE mulai=? AND selesai=?", (b["jam_mulai"], b["jam_selesai"])):
        return None, "Jam kuliah tidak valid."
    kelas = one(c, "SELECT k.id, k.prodi_id, p.fakultas_id FROM kelas k JOIN prodi p ON p.id=k.prodi_id WHERE k.id=?", (b["kelas_id"],))
    if not kelas:
        return None, "Kelas tidak ditemukan."
    if not one(c, "SELECT 1 FROM ruang WHERE id=?", (b["ruang_id"],)):
        return None, "Ruang tidak ditemukan."
    mk = one(c, "SELECT prodi_id FROM matakuliah WHERE id=?", (b["matakuliah_id"],))
    if not mk:
        return None, "Mata kuliah tidak ditemukan."
    mk_tetap = lama and b["matakuliah_id"] == lama["matakuliah_id"] and b["kelas_id"] == lama["kelas_id"]   # jadwal asli lintas prodi boleh dipertahankan
    if mk["prodi_id"] is not None and mk["prodi_id"] != kelas["prodi_id"] and not mk_tetap:
        return None, "Mata kuliah ini bukan milik program studi kelas tersebut."
    if b["pengganti_id"] is not None and b["pengganti_id"] == b["dosen_id"]:
        return None, "Dosen pengganti tidak boleh sama dengan dosen utama."
    # Dosen hanya berasal dari fakultas yang sama dengan program studi kelas.
    for k, label in [("dosen_id", "Dosen"), ("pengganti_id", "Dosen pengganti")]:
        if b[k] is None:
            continue
        u = one(c, "SELECT fakultas_id FROM users WHERE id=? AND role='dosen' AND aktif=1", (b[k],))
        if not u:
            return None, f"{label} tidak ditemukan."
        tetap = lama and b[k] == lama["dosen_id" if k == "dosen_id" else "pengganti_id"]   # dosen lintas fakultas dari data asli boleh dipertahankan
        if u["fakultas_id"] != kelas["fakultas_id"] and not tetap:
            return None, f"{label} harus berasal dari fakultas yang sama dengan kelas."
    if not _admin() and kelas["fakultas_id"] != g.user["fakultas_id"]:
        return None, "Anda hanya boleh mengatur jadwal di fakultas Anda sendiri."
    # Saat mengubah: cek bentrok hanya jika waktu/ruang/pengajar benar-benar diubah (agar jadwal asli yang
    # sudah bertumpuk di sumber datanya tetap bisa diubah bagian lain).
    berubah = (not lama) or any(b[k] != lama[k] for k in ("hari", "jam_mulai", "jam_selesai", "ruang_id", "dosen_id", "pengganti_id", "kelas_id"))
    pesan = bentrok(c, b, lama["id"] if lama else None) if berubah else None
    if pesan:
        return None, pesan
    return b, None


@bp.post("/api/jadwal")
@login_required
def api_jadwal_tambah():
    b, galat = _validasi_jadwal(request.get_json(silent=True) or {})
    if galat:
        return jsonify(ok=False, pesan=galat), 409 if "sudah" in galat else 400
    g.db.execute("""INSERT INTO jadwal(matakuliah_id,kelas_id,dosen_id,pengganti_id,hari,jam_mulai,jam_selesai,ruang_id,jenis,catatan)
                    VALUES(:matakuliah_id,:kelas_id,:dosen_id,:pengganti_id,:hari,:jam_mulai,:jam_selesai,:ruang_id,:jenis,:catatan)""", b)
    g.db.commit()
    return jsonify(ok=True, pesan="Jadwal berhasil ditambahkan.")


@bp.put("/api/jadwal/<int:jid>")
@login_required
def api_jadwal_ubah(jid):
    lama = satu_jadwal(g.db, jid)
    if not lama:
        return jsonify(ok=False, pesan="Jadwal tidak ditemukan."), 404
    if not _admin() and g.user["id"] not in (lama["dosen_id"], lama["pengganti_id"]):
        return deny("Akses ditolak. Anda hanya dapat mengubah jadwal yang Anda ampu.")
    b, galat = _validasi_jadwal(request.get_json(silent=True) or {}, lama)
    if galat:
        return jsonify(ok=False, pesan=galat), 409 if "sudah" in galat else 400
    b["id"] = jid
    g.db.execute("""UPDATE jadwal SET matakuliah_id=:matakuliah_id,kelas_id=:kelas_id,dosen_id=:dosen_id,
                    pengganti_id=:pengganti_id,hari=:hari,jam_mulai=:jam_mulai,jam_selesai=:jam_selesai,ruang_id=:ruang_id,
                    jenis=:jenis
                    WHERE id=:id""", b)
    g.db.commit()
    return jsonify(ok=True, pesan="Jadwal berhasil diperbarui.")


@bp.delete("/api/jadwal/<int:jid>")
@role_required("admin")        # menghapus jadwal hanya Admin
def api_jadwal_hapus(jid):
    g.db.execute("DELETE FROM jadwal WHERE id=?", (jid,))
    g.db.commit()
    return jsonify(ok=True, pesan="Jadwal dihapus.")


# =====================================================================
# ANGGOTA KELAS  (Dosen: kelas yang diampu | Admin: semua kelas)
# =====================================================================
def _kelas_boleh(kelas_id: int) -> bool:
    if _admin():
        return True
    return bool(one(g.db, "SELECT 1 FROM jadwal WHERE kelas_id=? AND (dosen_id=? OR pengganti_id=?)",
                    (kelas_id, g.user["id"], g.user["id"])))


@bp.get("/kelas")
@login_required
def kelas_saya():
    if _admin():
        kelas = query(g.db, """SELECT k.id, k.nama, p.nama AS prodi FROM kelas k JOIN prodi p ON p.id=k.prodi_id ORDER BY k.nama""")
    else:
        kelas = query(g.db, """SELECT DISTINCT k.id, k.nama, p.nama AS prodi FROM jadwal j JOIN kelas k ON k.id=j.kelas_id
                               JOIN prodi p ON p.id=k.prodi_id WHERE j.dosen_id=? OR j.pengganti_id=? ORDER BY k.nama""",
                      (g.user["id"], g.user["id"]))
    return render_template("dashboard/kelas_saya.html", kelas=kelas)


@bp.get("/api/kelas/<int:kid>/anggota")
@login_required
def api_anggota(kid):
    if not _kelas_boleh(kid):
        return deny("Akses ditolak. Kelas ini bukan kelas yang Anda ampu.")
    rows = query(g.db, """SELECT m.id, m.nim, m.nama, m.semester, p.nama AS prodi FROM kelas_mahasiswa km
                          JOIN mahasiswa m ON m.id=km.mahasiswa_id JOIN prodi p ON p.id=m.prodi_id
                          WHERE km.kelas_id=? ORDER BY m.nim""", (kid,))
    return jsonify(ok=True, anggota=rows)


@bp.get("/api/kelas/<int:kid>/kandidat")
@login_required
def api_kandidat(kid):
    """Mahasiswa yang BELUM ada di kelas ini (untuk dimasukkan). Boleh dicari dengan ?q="""
    if not _kelas_boleh(kid):
        return deny("Akses ditolak. Kelas ini bukan kelas yang Anda ampu.")
    q = f"%{request.args.get('q', '').strip()}%"
    rows = query(g.db, """SELECT m.id, m.nim, m.nama, m.semester, p.nama AS prodi FROM mahasiswa m
                          JOIN prodi p ON p.id=m.prodi_id
                          WHERE m.id NOT IN (SELECT mahasiswa_id FROM kelas_mahasiswa WHERE kelas_id=?)
                          AND (m.nama LIKE ? OR m.nim LIKE ?) ORDER BY m.nama LIMIT 30""", (kid, q, q))
    return jsonify(ok=True, kandidat=rows)


@bp.post("/api/kelas/<int:kid>/anggota")
@login_required
def api_anggota_tambah(kid):
    if not _kelas_boleh(kid):
        return deny("Akses ditolak. Kelas ini bukan kelas yang Anda ampu.")
    mid = (request.get_json(silent=True) or {}).get("mahasiswa_id")
    m = one(g.db, "SELECT nama FROM mahasiswa WHERE id=?", (mid,))
    if not m:
        return jsonify(ok=False, pesan="Mahasiswa tidak ditemukan."), 404
    g.db.execute("INSERT OR IGNORE INTO kelas_mahasiswa(kelas_id, mahasiswa_id) VALUES(?,?)", (kid, mid))
    g.db.commit()
    return jsonify(ok=True, pesan=f"{m['nama']} dimasukkan ke kelas.")


@bp.delete("/api/kelas/<int:kid>/anggota/<int:mid>")
@login_required
def api_anggota_keluar(kid, mid):
    if not _kelas_boleh(kid):
        return deny("Akses ditolak. Kelas ini bukan kelas yang Anda ampu.")
    g.db.execute("DELETE FROM kelas_mahasiswa WHERE kelas_id=? AND mahasiswa_id=?", (kid, mid))
    g.db.commit()
    return jsonify(ok=True, pesan="Mahasiswa dikeluarkan dari kelas.")


# =====================================================================
# REKAP ABSENSI  (Admin: semua | Dosen: jadwal yang diampu)
# =====================================================================
def _jadwal_rekap():
    return daftar_jadwal(g.db) if _admin() else jadwal_milik(g.db, g.user["id"])


@bp.get("/rekap")
@login_required
def rekap():
    return render_template("dashboard/rekap.html", jadwal=_jadwal_rekap())


def _hitung_rekap(jadwal_id, dari, sampai):
    boleh = {j["id"]: j for j in _jadwal_rekap()}
    ids = [jadwal_id] if jadwal_id else list(boleh)
    if jadwal_id and jadwal_id not in boleh:
        return None
    if not ids:
        return dict(ringkasan=[], mahasiswa=[], detail=[])
    ph = ",".join("?" * len(ids))
    filt, arg = f"p.jadwal_id IN ({ph})", list(ids)
    if dari:
        filt += " AND p.tanggal >= ?"; arg.append(dari)
    if sampai:
        filt += " AND p.tanggal <= ?"; arg.append(sampai)
    detail = query(g.db, f"""SELECT p.id, p.tanggal, p.waktu, p.status, m.nim, m.nama, p.jadwal_id,
                             mk.nama || ' (' || j.jenis || ')' AS mk, k.nama AS kelas FROM presensi p
                             JOIN mahasiswa m ON m.id=p.mahasiswa_id JOIN jadwal j ON j.id=p.jadwal_id
                             JOIN matakuliah mk ON mk.id=j.matakuliah_id JOIN kelas k ON k.id=j.kelas_id
                             WHERE {filt} ORDER BY p.tanggal DESC, p.waktu DESC""", arg)
    ringkasan = []
    for jid in ids:
        j = boleh[jid]
        rows = [d for d in detail if d["jadwal_id"] == jid]
        anggota = one(g.db, "SELECT COUNT(*) n FROM kelas_mahasiswa WHERE kelas_id=?", (j["kelas_id"],))["n"]
        pertemuan = len({d["tanggal"] for d in rows})
        hadir = sum(1 for d in rows if d["status"] == "Hadir")
        telat = sum(1 for d in rows if d["status"] == "Terlambat")
        pct = round(100 * (hadir + telat) / (anggota * pertemuan)) if anggota and pertemuan else 0
        ringkasan.append(dict(jadwal_id=jid, mk=f'{j["mk_nama"]} ({j["jenis"]})', kelas=j["kelas"], hari=j["hari"], dosen=j["pengganti"] or j["dosen"],
                              anggota=anggota, pertemuan=pertemuan, hadir=hadir, terlambat=telat, persen=pct))
    per_mhs = []
    if jadwal_id:
        j = boleh[jadwal_id]
        pertemuan = len({d["tanggal"] for d in detail})
        for m in query(g.db, """SELECT m.id, m.nim, m.nama FROM kelas_mahasiswa km JOIN mahasiswa m ON m.id=km.mahasiswa_id
                                WHERE km.kelas_id=? ORDER BY m.nim""", (j["kelas_id"],)):
            mine = [d for d in detail if d["nim"] == m["nim"]]
            h = sum(1 for d in mine if d["status"] == "Hadir"); t = sum(1 for d in mine if d["status"] == "Terlambat")
            per_mhs.append(dict(nim=m["nim"], nama=m["nama"], hadir=h, terlambat=t, alpa=max(pertemuan - h - t, 0),
                                persen=round(100 * (h + t) / pertemuan) if pertemuan else 0))
    return dict(ringkasan=ringkasan, mahasiswa=per_mhs, detail=detail)


def _param_rekap():
    jid = request.args.get("jadwal_id", type=int)
    return jid, request.args.get("dari") or None, request.args.get("sampai") or None


@bp.get("/api/rekap")
@login_required
def api_rekap():
    hasil = _hitung_rekap(*_param_rekap())
    if hasil is None:
        return deny("Akses ditolak. Jadwal ini bukan jadwal yang Anda ampu.")
    return jsonify(ok=True, **hasil)


@bp.get("/rekap/export.csv")
@login_required
def rekap_csv():
    hasil = _hitung_rekap(*_param_rekap())
    if hasil is None:
        return deny("Akses ditolak. Jadwal ini bukan jadwal yang Anda ampu.")
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Tanggal", "Waktu", "NIM", "Nama", "Mata Kuliah", "Kelas", "Status"])
    for d in hasil["detail"]:
        w.writerow([d["tanggal"], d["waktu"], d["nim"], d["nama"], d["mk"], d["kelas"], d["status"]])
    return Response("﻿" + out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=rekap-presensi.csv"})


# =====================================================================
# GANTI KATA SANDI  (Dosen: mengajukan ke Admin | Admin: langsung)
# =====================================================================
@bp.get("/sandi")
@login_required
def sandi():
    riwayat = query(g.db, "SELECT alasan, status, dibuat FROM permintaan_sandi WHERE user_id=? ORDER BY id DESC LIMIT 10",
                    (g.user["id"],))
    return render_template("dashboard/sandi.html", riwayat=riwayat)


@bp.post("/api/sandi")
@login_required
def api_sandi():
    d = request.get_json(silent=True) or {}
    lama, baru = str(d.get("lama", "")), str(d.get("baru", ""))
    u = one(g.db, "SELECT password_hash FROM users WHERE id=?", (g.user["id"],))
    if not check_password_hash(u["password_hash"], lama):
        return jsonify(ok=False, pesan="Kata sandi lama salah.", galat={"lama": "Kata sandi lama salah."}), 400
    msg = validasi_sandi(baru)
    if msg:
        return jsonify(ok=False, pesan=msg, galat={"baru": msg}), 400
    if baru != str(d.get("konfirmasi", "")):
        return jsonify(ok=False, pesan="Konfirmasi kata sandi tidak sama.", galat={"konfirmasi": "Tidak sama."}), 400
    h = generate_password_hash(baru)
    if _admin():
        g.db.execute("UPDATE users SET password_hash=? WHERE id=?", (h, g.user["id"]))
        g.db.commit()
        return jsonify(ok=True, pesan="Kata sandi berhasil diganti.")
    g.db.execute("DELETE FROM permintaan_sandi WHERE user_id=? AND status='menunggu'", (g.user["id"],))
    g.db.execute("INSERT INTO permintaan_sandi(user_id,hash_baru,alasan,dibuat) VALUES(?,?,?,datetime('now','localtime'))",
                 (g.user["id"], h, str(d.get("alasan", ""))[:200]))
    g.db.commit()
    return jsonify(ok=True, pesan="Pengajuan terkirim. Kata sandi baru berlaku setelah disetujui Admin.")
