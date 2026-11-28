"""WEB ABSEN MANUAL untuk Mahasiswa (port 5001). Terpisah dari Dashboard dan tanpa login.

Mahasiswa memasukkan NIM -> Nama terisi otomatis, Waktu terisi otomatis -> pilih jadwal -> Absen.
Waktu yang DISIMPAN adalah jam server (bukan jam di browser), jadi tidak bisa dipalsukan.
"""
from datetime import datetime
from flask import Flask, render_template, request, jsonify, g
from core import config
from core.web import init_web
from core.db import query, one
from core.queries import daftar_jadwal, satu_jadwal, status_presensi, hari_ini


def create_app():
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    init_web(app, cookie_name="presensi_absen")

    @app.get("/")
    def halaman():
        return render_template("absen/absen.html", hari=hari_ini(), ketat=config.PRESENSI_KETAT,
                               url_dashboard=f"http://localhost:{config.PORT_DASHBOARD}")

    @app.get("/api/mahasiswa/<nim>")
    def api_mahasiswa(nim):
        m = one(g.db, """SELECT m.id, m.nim, m.nama, p.jenjang || ' ' || p.nama AS prodi FROM mahasiswa m
                         JOIN prodi p ON p.id=m.prodi_id WHERE m.nim=?""", (nim.strip(),))
        if not m:
            return jsonify(ok=False, pesan="NIM tidak ditemukan."), 404
        # Hanya jadwal dari kelas yang DIIKUTI mahasiswa ini (ribuan jadwal lain tidak perlu dimuat).
        jadwal = daftar_jadwal(g.db, "j.kelas_id IN (SELECT kelas_id FROM kelas_mahasiswa WHERE mahasiswa_id=?)", (m["id"],))
        hari = hari_ini()
        m["jadwal"] = sorted(({"id": j["id"], "mk": j["mk_nama"], "jenis": j["jenis"], "kelas": j["kelas"], "hari": j["hari"],
                               "jam": f'{j["jam_mulai"]}–{j["jam_selesai"]}', "ruang": j["ruang"], "hari_ini": j["hari"] == hari}
                              for j in jadwal), key=lambda x: not x["hari_ini"])
        return jsonify(ok=True, mahasiswa=m)

    @app.get("/api/presensi")
    def api_daftar():
        jid = request.args.get("jadwal_id", type=int)
        rows = query(g.db, """SELECT m.nim, m.nama, p.waktu, p.status FROM presensi p JOIN mahasiswa m ON m.id=p.mahasiswa_id
                              WHERE p.jadwal_id=? AND p.tanggal=? ORDER BY p.waktu DESC""",
                     (jid, datetime.now().date().isoformat()))
        return jsonify(ok=True, presensi=rows)

    @app.post("/api/presensi")
    def api_presensi():
        d = request.get_json(silent=True) or {}
        m = one(g.db, "SELECT id, nim, nama FROM mahasiswa WHERE nim=?", (str(d.get("nim", "")).strip(),))
        if not m:
            return jsonify(ok=False, pesan="NIM tidak ditemukan. Periksa kembali NIM Anda."), 404
        j = satu_jadwal(g.db, d.get("jadwal_id"))
        if not j:
            return jsonify(ok=False, pesan="Pilih mata kuliah/jadwal terlebih dahulu."), 400
        if not one(g.db, "SELECT 1 FROM kelas_mahasiswa WHERE kelas_id=? AND mahasiswa_id=?", (j["kelas_id"], m["id"])):
            return jsonify(ok=False, pesan=f'Anda belum terdaftar di kelas {j["kelas"]}. Hubungi dosen pengampu.'), 403
        sekarang = datetime.now()
        boleh, status = status_presensi(j, sekarang)
        if not boleh:
            return jsonify(ok=False, pesan=status), 403
        try:
            g.db.execute("INSERT INTO presensi(jadwal_id,mahasiswa_id,tanggal,waktu,status) VALUES(?,?,?,?,?)",
                         (j["id"], m["id"], sekarang.date().isoformat(), sekarang.strftime("%H:%M:%S"), status))
            g.db.commit()
        except Exception:
            g.db.rollback()
            return jsonify(ok=False, pesan="Anda sudah melakukan presensi untuk kuliah ini hari ini."), 409
        return jsonify(ok=True, pesan=f'Presensi {m["nama"]} berhasil ({status}).', nama=m["nama"],
                       waktu=sekarang.strftime("%H:%M:%S"), status=status)

    @app.errorhandler(404)
    def _404(_e):
        return jsonify(ok=False, pesan="Tidak ditemukan"), 404

    return app
