"""Halaman & API KHUSUS ADMIN.

Pengamanan: satu gerbang `before_request` di bawah ini berlaku untuk SEMUA route blueprint ini.
Dosen yang membuka URL admin langsung (mis. /admin/dosen atau /api/admin/dosen) akan mendapat "Akses ditolak".

Tiap tabel master (fakultas, prodi, dosen, mahasiswa, mata kuliah, kelas, ruang) didefinisikan di
dictionary ENTITAS; satu set route generik membuat halaman + API tambah/ubah/hapus untuk semuanya.
Untuk menambah tabel master baru cukup menambah satu entri ENTITAS.
"""
import re
import sqlite3
from flask import Blueprint, render_template, request, jsonify, g, redirect, url_for, abort
from werkzeug.security import generate_password_hash
from core.db import query, one
from core.security import deny, validasi_sandi

bp = Blueprint("admin", __name__)


@bp.before_request
def hanya_admin():
    if not g.get("user"):
        if request.path.startswith("/api/"):
            return jsonify(ok=False, pesan="Silakan login terlebih dahulu"), 401
        return redirect(url_for("auth.login", next=request.path))
    if g.user["role"] != "admin":
        return deny("Akses ditolak. Halaman ini hanya untuk Admin.")


# ---------------- sumber pilihan dropdown ----------------
def _fakultas(c):
    return query(c, "SELECT id AS value, nama AS label FROM fakultas ORDER BY nama")


def _prodi(c):
    return query(c, "SELECT id AS value, jenjang || ' ' || nama AS label, fakultas_id AS parent FROM prodi ORDER BY nama")


SUMBER = {
    "fakultas": _fakultas,
    "prodi": _prodi,
    "sifat": lambda c: [dict(value=x, label=x) for x in ("Wajib", "Konsentrasi", "Pilihan")],
    "jenjang": lambda c: [dict(value=x, label=x) for x in ("D3", "D4", "S1", "S2")],
    "aktif": lambda c: [dict(value=1, label="Aktif"), dict(value=0, label="Menunggu / Nonaktif")],
}

# ---------------- definisi tabel master ----------------
# field: name, label, type (text|number|select|password), required, sumber (select), parent (cascade),
#        virtual=True -> hanya untuk memilih induk dropdown, tidak disimpan
ENTITAS = {
    "dosen": dict(
        judul="Akun Dosen", tabel="users", ikon="user",
        sql="""SELECT u.id, u.username AS nidn, u.nama, f.nama AS fakultas, p.jenjang || ' ' || p.nama AS prodi,
               CASE u.aktif WHEN 1 THEN 'Aktif' ELSE 'Menunggu' END AS status,
               u.fakultas_id, u.prodi_id, u.aktif
               FROM users u LEFT JOIN fakultas f ON f.id=u.fakultas_id LEFT JOIN prodi p ON p.id=u.prodi_id
               WHERE u.role='dosen' ORDER BY u.aktif, u.nama""",
        kolom=[("nidn", "NIDN"), ("nama", "Nama"), ("fakultas", "Fakultas"), ("prodi", "Program Studi"), ("status", "Status")],
        field=[dict(name="username", label="NIDN", type="text", required=True, kunci="nidn", pola=r"\d{8,20}", bantuan="Angka 8-20 digit"),
               dict(name="nama", label="Nama Lengkap", type="text", required=True, maks=100),
               dict(name="fakultas_id", label="Fakultas", type="select", sumber="fakultas", virtual=True, required=True),
               dict(name="prodi_id", label="Program Studi", type="select", sumber="prodi", parent="fakultas_id", required=True),
               dict(name="password", label="Kata Sandi", type="password", bantuan="Kosongkan saat mengubah jika tidak ingin mengganti sandi"),
               dict(name="aktif", label="Status Akun", type="select", sumber="aktif", required=True)],
        aksi=[dict(label="Reset Sandi", url="/api/admin/dosen/{id}/reset-sandi", konfirmasi="Reset kata sandi dosen ini menjadi 'dosen123'?")],
        filter=[dict(name="fakultas_id", label="Fakultas", sumber="fakultas"),
                dict(name="prodi_id", label="Program Studi", sumber="prodi", parent="fakultas_id")],
        badge="status", pesan_hapus="Hapus akun dosen ini?"),
    "mahasiswa": dict(
        judul="Data Mahasiswa", tabel="mahasiswa", ikon="users",
        sql="""SELECT m.id, m.nim, m.nama, m.semester, f.nama AS fakultas, p.jenjang || ' ' || p.nama AS prodi,
               m.prodi_id, p.fakultas_id FROM mahasiswa m JOIN prodi p ON p.id=m.prodi_id JOIN fakultas f ON f.id=p.fakultas_id
               ORDER BY m.nim""",
        kolom=[("nim", "NIM"), ("nama", "Nama"), ("semester", "Smt"), ("fakultas", "Fakultas"), ("prodi", "Program Studi")],
        field=[dict(name="nim", label="NIM", type="text", required=True, maks=20, kunci="nim"),
               dict(name="nama", label="Nama Lengkap", type="text", required=True, maks=100),
               dict(name="semester", label="Semester", type="number", required=True, min=1, maks=14),
               dict(name="fakultas_id", label="Fakultas", type="select", sumber="fakultas", virtual=True, required=True),
               dict(name="prodi_id", label="Program Studi", type="select", sumber="prodi", parent="fakultas_id", required=True)],
        filter=[dict(name="fakultas_id", label="Fakultas", sumber="fakultas"),
                dict(name="prodi_id", label="Program Studi", sumber="prodi", parent="fakultas_id")],
        pesan_hapus="Hapus data mahasiswa ini? Riwayat presensinya ikut terhapus."),
    "fakultas": dict(
        judul="Fakultas", tabel="fakultas", ikon="building",
        sql="""SELECT f.id, f.kode, f.nama, (SELECT COUNT(*) FROM prodi p WHERE p.fakultas_id=f.id) AS jumlah_prodi
               FROM fakultas f ORDER BY f.nama""",
        kolom=[("kode", "Kode"), ("nama", "Nama Fakultas"), ("jumlah_prodi", "Jumlah Prodi")],
        field=[dict(name="kode", label="Kode", type="text", required=True, maks=20),
               dict(name="nama", label="Nama Fakultas", type="text", required=True, maks=100)]),
    "prodi": dict(
        judul="Program Studi", tabel="prodi", ikon="book",
        sql="""SELECT p.id, p.kode, p.nama, p.singkatan, p.jenjang, p.akreditasi, f.nama AS fakultas, p.fakultas_id
               FROM prodi p JOIN fakultas f ON f.id=p.fakultas_id ORDER BY f.nama, p.nama""",
        kolom=[("kode", "Kode"), ("nama", "Program Studi"), ("jenjang", "Jenjang"), ("akreditasi", "Akreditasi"), ("fakultas", "Fakultas")],
        field=[dict(name="kode", label="Kode Prodi", type="text", required=True, maks=20),
               dict(name="nama", label="Nama Program Studi", type="text", required=True, maks=100),
               dict(name="singkatan", label="Singkatan", type="text", maks=10, bantuan="Dipakai untuk nama kelas, mis. TK"),
               dict(name="jenjang", label="Jenjang", type="select", sumber="jenjang", required=True),
               dict(name="akreditasi", label="Akreditasi", type="text", maks=30),
               dict(name="fakultas_id", label="Fakultas", type="select", sumber="fakultas", required=True)],
        filter=[dict(name="fakultas_id", label="Fakultas", sumber="fakultas")]),
    "matakuliah": dict(
        judul="Mata Kuliah", tabel="matakuliah", ikon="book",
        sql="""SELECT m.id, m.kode, m.nama, CASE WHEN m.sks > 0 THEN m.sks ELSE '–' END AS sks,
               CASE WHEN m.sks_teori+m.sks_praktik=0 THEN '–' ELSE TRIM(CASE WHEN m.sks_teori>0 THEN m.sks_teori||'T ' ELSE '' END || CASE WHEN m.sks_praktik>0 THEN m.sks_praktik||'P' ELSE '' END) END AS tp,
               m.sifat, m.sks_teori, m.sks_praktik, m.semester, COALESCE(p.jenjang || ' ' || p.nama, 'Umum (semua prodi)') AS prodi,
               m.prodi_id, p.fakultas_id FROM matakuliah m LEFT JOIN prodi p ON p.id=m.prodi_id ORDER BY m.kode""",
        kolom=[("kode", "Kode"), ("nama", "Mata Kuliah"), ("sks", "SKS"), ("tp", "T/P"), ("semester", "Smt"), ("sifat", "Sifat"), ("prodi", "Program Studi")],
        field=[dict(name="kode", label="Kode", type="text", required=True, maks=20),
               dict(name="nama", label="Nama Mata Kuliah", type="text", required=True, maks=100),
               dict(name="sks", label="SKS", type="number", required=True, min=1, maks=8),
               dict(name="sks_teori", label="SKS Teori", type="number", min=0, maks=8, bantuan="Isi 0 jika tidak ada"),
               dict(name="sks_praktik", label="SKS Praktikum", type="number", min=0, maks=8, bantuan="Isi 0 jika tidak ada"),
               dict(name="sifat", label="Sifat", type="select", sumber="sifat", kosong="(tidak ditentukan)"),
               dict(name="semester", label="Semester", type="number", required=True, min=1, maks=14),
               dict(name="prodi_id", label="Program Studi", type="select", sumber="prodi", kosong="Umum (tampil di semua prodi)",
                    bantuan="Kosongkan jika mata kuliah umum")],
        filter=[dict(name="fakultas_id", label="Fakultas", sumber="fakultas"),
                dict(name="prodi_id", label="Program Studi", sumber="prodi", parent="fakultas_id")],
        pilih_dulu=True),
    "kelas": dict(
        judul="Kelas", tabel="kelas", ikon="users",
        sql="""SELECT k.id, k.nama, k.semester, p.jenjang || ' ' || p.nama AS prodi, k.prodi_id, p.fakultas_id,
               (SELECT COUNT(*) FROM kelas_mahasiswa km WHERE km.kelas_id=k.id) AS anggota
               FROM kelas k JOIN prodi p ON p.id=k.prodi_id ORDER BY k.nama""",
        kolom=[("nama", "Kelas"), ("prodi", "Program Studi"), ("semester", "Smt"), ("anggota", "Jumlah Mahasiswa")],
        field=[dict(name="nama", label="Nama Kelas", type="text", required=True, maks=30, bantuan="Contoh: TK-5A"),
               dict(name="fakultas_id", label="Fakultas", type="select", sumber="fakultas", virtual=True, required=True),
               dict(name="prodi_id", label="Program Studi", type="select", sumber="prodi", parent="fakultas_id", required=True),
               dict(name="semester", label="Semester", type="number", required=True, min=1, maks=14)]),
    "ruang": dict(
        judul="Ruang Kelas", tabel="ruang", ikon="door",
        sql="SELECT id, kode, keterangan FROM ruang ORDER BY kode",
        kolom=[("kode", "Kode Ruang"), ("keterangan", "Keterangan")],
        field=[dict(name="kode", label="Kode Ruang", type="text", required=True, maks=30),
               dict(name="keterangan", label="Keterangan", type="text", maks=100)]),
}


def _ent(nama):
    e = ENTITAS.get(nama)
    if not e:
        abort(404)
    return e


# ---------------- halaman ----------------
@bp.get("/admin/<ent>")
def halaman(ent):
    if ent == "permintaan-sandi":
        return halaman_sandi()
    e = _ent(ent)
    opsi = {s: SUMBER[s](g.db) for s in {f["sumber"] for f in e["field"] + e.get("filter", []) if f.get("sumber")}}
    rows = query(g.db, e["sql"])
    cfg = dict(ent=ent, field=e["field"], filter=e.get("filter", []), opsi=opsi, rows={r["id"]: r for r in rows},
               pilih_dulu=e.get("pilih_dulu", False), aksi=e.get("aksi", []), pesan_hapus=e.get("pesan_hapus", "Hapus data ini?"), judul=e["judul"])
    return render_template("dashboard/admin_crud.html", e=e, ent=ent, rows=rows, cfg=cfg)


# ---------------- validasi & simpan ----------------
def _bersihkan(e, d, lama=None):
    """Validasi satu baris sesuai definisi field. Kembalikan (dict_simpan, galat_per_field)."""
    out, galat = {}, {}
    opsi_cache = {}
    for f in e["field"]:
        n, v = f["name"], d.get(f["name"])
        v = v.strip() if isinstance(v, str) else v
        if f["type"] == "password":
            if v:
                msg = validasi_sandi(v)
                if msg:
                    galat[n] = msg
                else:
                    out[n] = v
            elif lama is None:
                galat[n] = "Kata sandi wajib diisi."
            continue
        kosong = v in (None, "")
        if kosong:
            if f.get("required"):
                galat[n] = f'{f["label"]} wajib diisi.'
            elif not f.get("virtual"):
                out[n] = None if f["type"] in ("select", "number") else ""
            continue
        if f["type"] == "number":
            try:
                v = int(v)
            except (TypeError, ValueError):
                galat[n] = f'{f["label"]} harus berupa angka.'; continue
            if v < f.get("min", 0) or v > f.get("maks", 10 ** 6):
                galat[n] = f'{f["label"]} di luar rentang yang diizinkan.'; continue
        elif f["type"] == "select":
            if f["sumber"] not in opsi_cache:
                opsi_cache[f["sumber"]] = {str(o["value"]): o for o in SUMBER[f["sumber"]](g.db)}
            o = opsi_cache[f["sumber"]].get(str(v))
            if o is None:
                galat[n] = f'{f["label"]} tidak valid.'; continue
            v = o["value"]
        else:
            v = str(v)
            if len(v) > f.get("maks", 200):
                galat[n] = f'{f["label"]} terlalu panjang.'; continue
            if f.get("pola") and not re.fullmatch(f["pola"], v):
                galat[n] = f'{f["label"]} tidak valid. {f.get("bantuan", "")}'; continue
        if not f.get("virtual"):
            out[n] = v
    # cek konsistensi dropdown berjenjang: prodi harus milik fakultas yang dipilih
    for f in e["field"]:
        if f.get("parent") and f["name"] in out and out[f["name"]] is not None and f["parent"] in d:
            o = one(g.db, "SELECT fakultas_id FROM prodi WHERE id=?", (out[f["name"]],))
            if o and str(o["fakultas_id"]) != str(d.get(f["parent"])):
                galat[f["name"]] = "Program studi tidak sesuai dengan fakultas yang dipilih."
    return out, galat


def _simpan(ent, rid=None):
    e = _ent(ent)
    d = request.get_json(silent=True) or {}
    lama = one(g.db, f"SELECT * FROM {e['tabel']} WHERE id=?" + (" AND role='dosen'" if ent == "dosen" else ""), (rid,)) if rid else None
    if rid and not lama:
        return jsonify(ok=False, pesan="Data tidak ditemukan."), 404
    out, galat = _bersihkan(e, d, lama)
    if galat:
        return jsonify(ok=False, pesan="Periksa kembali isian Anda.", galat=galat), 400
    # aturan khusus Dosen: sandi di-hash, role tetap 'dosen', fakultas diturunkan dari prodi
    if ent == "dosen":
        out["role"] = "dosen"
        out["fakultas_id"] = one(g.db, "SELECT fakultas_id FROM prodi WHERE id=?", (out["prodi_id"],))["fakultas_id"]
        if "password" in out:
            out["password_hash"] = generate_password_hash(out.pop("password"))
        else:
            out.pop("password", None)
    if ent == "matakuliah":      # kolom ini tidak boleh NULL
        for k in ("sks_teori", "sks_praktik"):
            if out.get(k) is None:
                out[k] = 0
        if out.get("sifat") is None:
            out["sifat"] = ""
        if out["sks_teori"] + out["sks_praktik"] not in (0, out["sks"]):
            return jsonify(ok=False, pesan="Periksa kembali isian Anda.",
                           galat={"sks_teori": "SKS Teori + SKS Praktikum harus sama dengan SKS total."}), 400
    try:
        if rid:
            kol = ", ".join(f"{k}=?" for k in out)
            g.db.execute(f"UPDATE {e['tabel']} SET {kol} WHERE id=?", (*out.values(), rid))
        else:
            kol = ", ".join(out)
            g.db.execute(f"INSERT INTO {e['tabel']}({kol}) VALUES({','.join('?' * len(out))})", tuple(out.values()))
        g.db.commit()
    except sqlite3.IntegrityError as ex:
        g.db.rollback()
        kunci = next((f for f in e["field"] if f.get("kunci") or f["name"] in ("kode", "nama")), None)
        return jsonify(ok=False, pesan="Data dengan kode/nama/NIM yang sama sudah ada.",
                       galat={kunci["name"]: "Sudah dipakai."} if kunci else {}), 409
    return jsonify(ok=True, pesan="Data berhasil " + ("diperbarui." if rid else "ditambahkan."))


@bp.post("/api/admin/<ent>")
def api_tambah(ent):
    return _simpan(ent)


@bp.put("/api/admin/<ent>/<int:rid>")
def api_ubah(ent, rid):
    return _simpan(ent, rid)


@bp.delete("/api/admin/<ent>/<int:rid>")
def api_hapus(ent, rid):
    e = _ent(ent)
    try:
        g.db.execute(f"DELETE FROM {e['tabel']} WHERE id=?" + (" AND role='dosen'" if ent == "dosen" else ""), (rid,))
        g.db.commit()
    except sqlite3.IntegrityError:
        g.db.rollback()
        return jsonify(ok=False, pesan="Data masih dipakai data lain (mis. jadwal atau kelas), jadi tidak bisa dihapus. "
                                       "Ubah/hapus data yang memakainya terlebih dahulu."), 409
    return jsonify(ok=True, pesan="Data berhasil dihapus.")


@bp.post("/api/admin/dosen/<int:rid>/reset-sandi")
def api_reset_sandi(rid):
    if not one(g.db, "SELECT 1 FROM users WHERE id=? AND role='dosen'", (rid,)):
        return jsonify(ok=False, pesan="Dosen tidak ditemukan."), 404
    g.db.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash("dosen123"), rid))
    g.db.commit()
    return jsonify(ok=True, pesan="Kata sandi direset menjadi 'dosen123'.")


# ---------------- persetujuan penggantian sandi ----------------
def halaman_sandi():
    rows = query(g.db, """SELECT r.id, u.username AS nidn, u.nama, r.alasan, r.status, r.dibuat FROM permintaan_sandi r
                          JOIN users u ON u.id=r.user_id ORDER BY (r.status='menunggu') DESC, r.id DESC LIMIT 100""")
    return render_template("dashboard/admin_sandi.html", rows=rows)


@bp.post("/api/admin/permintaan-sandi/<int:rid>/<aksi>")
def api_proses_sandi(rid, aksi):
    if aksi not in ("setujui", "tolak"):
        abort(404)
    r = one(g.db, "SELECT * FROM permintaan_sandi WHERE id=? AND status='menunggu'", (rid,))
    if not r:
        return jsonify(ok=False, pesan="Permintaan tidak ditemukan atau sudah diproses."), 404
    if aksi == "setujui":
        g.db.execute("UPDATE users SET password_hash=? WHERE id=?", (r["hash_baru"], r["user_id"]))
    g.db.execute("UPDATE permintaan_sandi SET status=?, diproses=datetime('now','localtime') WHERE id=?",
                 ("disetujui" if aksi == "setujui" else "ditolak", rid))
    g.db.commit()
    return jsonify(ok=True, pesan="Permintaan disetujui." if aksi == "setujui" else "Permintaan ditolak.")
