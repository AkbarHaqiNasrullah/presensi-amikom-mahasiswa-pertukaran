"""Mengisi database dari data/data_awal.json (data awal mudah diubah di file itu)."""
import json
from werkzeug.security import generate_password_hash
from . import config


def seed_if_empty(con):
    con.execute("BEGIN IMMEDIATE")          # kunci: cegah dua aplikasi mengisi bersamaan
    try:
        if con.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            _isi(con, json.loads(config.DATA_AWAL.read_text(encoding="utf8")))
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise


def _id(con, sql, *args):
    r = con.execute(sql, args).fetchone()
    if r is None:
        raise ValueError(f"Data awal tidak konsisten, tidak ditemukan: {args}")
    return r[0]


def _isi(con, d):
    for f in d["fakultas"]:
        con.execute("INSERT INTO fakultas(kode,nama) VALUES(?,?)", (f["kode"], f["nama"]))
    for p in d["prodi"]:
        con.execute("INSERT INTO prodi(kode,nama,singkatan,jenjang,akreditasi,fakultas_id) VALUES(?,?,?,?,?,?)",
                    (p["kode"], p["nama"], p["singkatan"], p["jenjang"], p["akreditasi"],
                     _id(con, "SELECT id FROM fakultas WHERE kode=?", p["fakultas"])))

    def prodi_id(kode):
        return None if kode is None else _id(con, "SELECT id FROM prodi WHERE kode=?", kode)

    def fak_dari_prodi(pid):
        return _id(con, "SELECT fakultas_id FROM prodi WHERE id=?", pid)

    # akun
    a = d["akun_contoh"]["admin"]
    con.execute("INSERT INTO users(username,nama,role,password_hash) VALUES(?,?,'admin',?)",
                (a["username"], a["nama"], generate_password_hash(a["password"])))
    c = d["akun_contoh"]["dosen"]
    pid = prodi_id(c["prodi"])
    con.execute("INSERT INTO users(username,nama,role,password_hash,fakultas_id,prodi_id) VALUES(?,?,'dosen',?,?,?)",
                (c["username"], c["nama"], generate_password_hash(c["password"]), fak_dari_prodi(pid), pid))
    awal = generate_password_hash(d["password_awal_dosen"])
    for x in d["dosen"]:
        pid = prodi_id(x["prodi"])
        con.execute("INSERT INTO users(username,nama,role,password_hash,fakultas_id,prodi_id) VALUES(?,?,'dosen',?,?,?)",
                    (x["username"], x["nama"], awal, fak_dari_prodi(pid), pid))
    for m in d["mahasiswa"]:
        con.execute("INSERT INTO mahasiswa(nim,nama,semester,prodi_id) VALUES(?,?,?,?)",
                    (m["nim"], m["nama"], m["semester"], prodi_id(m["prodi"])))
    for m in d["matakuliah"]:
        con.execute("INSERT INTO matakuliah(kode,nama,sks,semester,prodi_id) VALUES(?,?,?,?,?)",
                    (m["kode"], m["nama"], m["sks"], m["semester"], prodi_id(m.get("prodi"))))
    for r in d["ruang"]:
        con.execute("INSERT INTO ruang(kode,keterangan) VALUES(?,?)", (r["kode"], r.get("keterangan", "")))
    for j in d["jam_kuliah"]:
        con.execute("INSERT INTO jam_kuliah(mulai,selesai) VALUES(?,?)", (j["mulai"], j["selesai"]))
    _kelas_dan_jadwal(con, d.get("kelas", []), d.get("jadwal", []), prodi_id)

    # Jadwal kuliah nyata (file terpisah, opsional): dosen, mata kuliah, ruang, kelas, dan jadwal tambahan
    if config.DATA_JADWAL.exists():
        j = json.loads(config.DATA_JADWAL.read_text(encoding="utf8"))
        for x in j.get("dosen", []):
            pid = prodi_id(x["prodi"])
            con.execute("INSERT INTO users(username,nama,role,password_hash,fakultas_id,prodi_id) VALUES(?,?,'dosen',?,?,?)",
                        (x["username"], x["nama"], awal, fak_dari_prodi(pid), pid))
        for m in j.get("matakuliah", []):
            con.execute("INSERT OR IGNORE INTO matakuliah(kode,nama,sks,semester,prodi_id) VALUES(?,?,?,?,?)",
                        (m["kode"], m["nama"], m["sks"], m["semester"], prodi_id(m.get("prodi"))))
        for r in j.get("ruang", []):
            con.execute("INSERT OR IGNORE INTO ruang(kode,keterangan) VALUES(?,?)", (r["kode"], r.get("keterangan", "")))
        _kelas_dan_jadwal(con, j.get("kelas", []), j.get("jadwal", []), prodi_id)

    _terapkan_kurikulum(con, prodi_id)

    # mahasiswa otomatis masuk kelas dengan prodi & semester yang sama
    con.execute("""INSERT OR IGNORE INTO kelas_mahasiswa(kelas_id, mahasiswa_id)
                   SELECT k.id, m.id FROM kelas k JOIN mahasiswa m
                   ON m.prodi_id = k.prodi_id AND m.semester = k.semester""")


def _kelas_dan_jadwal(con, kelas, jadwal, prodi_id):
    for k in kelas:
        con.execute("INSERT INTO kelas(nama,prodi_id,semester) VALUES(?,?,?)",
                    (k["nama"], prodi_id(k["prodi"]), k["semester"]))
    # kamus kode -> id (jauh lebih cepat daripada satu query per baris untuk ribuan jadwal)
    mk = dict(con.execute("SELECT kode, id FROM matakuliah").fetchall())
    kl = dict(con.execute("SELECT nama, id FROM kelas").fetchall())
    us = dict(con.execute("SELECT username, id FROM users").fetchall())
    rg = dict(con.execute("SELECT kode, id FROM ruang").fetchall())
    jam = dict(con.execute("SELECT mulai, selesai FROM jam_kuliah").fetchall())
    try:
        for j in jadwal:
            con.execute("""INSERT INTO jadwal(matakuliah_id,kelas_id,dosen_id,pengganti_id,hari,jam_mulai,jam_selesai,ruang_id,jenis,catatan)
                           VALUES(?,?,?,?,?,?,?,?,?,?)""",
                        (mk[j["matakuliah"]], kl[j["kelas"]], us[j["dosen"]], us[j["pengganti"]] if j.get("pengganti") else None,
                         j["hari"], j["jam"], jam[j["jam"]], rg[j["ruang"]], j.get("jenis", "T"), j.get("catatan", "")))
    except KeyError as e:
        raise ValueError(f"Data jadwal tidak konsisten, tidak ditemukan: {e}") from None


def mirip(a, b):
    """Apakah dua nama mata kuliah sama (abaikan beda ejaan kecil)? Kode yang sama tetapi nama beda jauh TIDAK dicocokkan."""
    import difflib, re
    bersih = lambda t: re.sub(r"\b(dan|and|&)\b|\(.*?\)|[^a-z0-9]", "", t.lower().replace("&", "dan"))
    x, y = bersih(a), bersih(b)
    return x == y or (min(len(x), len(y)) >= 8 and (x in y or y in x)) or difflib.SequenceMatcher(None, x, y).ratio() >= 0.8


def _terapkan_kurikulum(con, prodi_id):
    """Kurikulum HANYA melengkapi SKS Teori/Praktikum dan sifat mata kuliah.

    Nama, semester, prodi, dan jadwal dari data jadwal TIDAK diubah. Mata kuliah yang belum ada
    ditambahkan. Jika SKS total di jadwal berbeda dengan kurikulum, data jadwal dipertahankan
    (perbedaannya dilaporkan oleh tools/bandingkan_kurikulum.py).
    """
    for berkas in config.DATA_KURIKULUM:
        if not berkas.exists():
            continue
        for m in json.loads(berkas.read_text(encoding="utf8"))["matakuliah"]:
            ada = con.execute("SELECT id, sks, nama FROM matakuliah WHERE kode=?", (m["kode"],)).fetchone()
            if ada is None:
                con.execute("""INSERT INTO matakuliah(kode,nama,sks,sks_teori,sks_praktik,semester,sifat,prodi_id)
                               VALUES(?,?,?,?,?,?,?,?)""",
                            (m["kode"], m["nama"], m["sks"], m.get("sks_teori", 0), m.get("sks_praktik", 0),
                             m["semester"], m.get("sifat", ""), prodi_id(m.get("prodi"))))
            elif ada["sks"] in (0, m["sks"]) and mirip(ada["nama"], m["nama"]):
                con.execute("UPDATE matakuliah SET sks=?, sks_teori=?, sks_praktik=?, sifat=? WHERE id=?",
                            (m["sks"], m.get("sks_teori", 0), m.get("sks_praktik", 0), m.get("sifat", ""), ada["id"]))
