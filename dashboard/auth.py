"""Login, Sign Up (pendaftaran Dosen), dan Logout."""
import re
from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, g
from werkzeug.security import check_password_hash, generate_password_hash
from core.db import query, one
from core.security import (login_terkunci, catat_gagal, reset_gagal, validasi_sandi)

bp = Blueprint("auth", __name__)


@bp.get("/login")
def login():
    if g.user:
        return redirect(url_for("views.beranda"))
    return render_template("dashboard/login.html")


@bp.post("/api/login")
def api_login():
    d = request.get_json(silent=True) or {}
    username = str(d.get("username", "")).strip()
    sandi = str(d.get("password", ""))
    if not username or not sandi:
        return jsonify(ok=False, pesan="Username/NIDN dan kata sandi wajib diisi."), 400
    kunci = f"{request.remote_addr}|{username.lower()}"
    sisa = login_terkunci(kunci)
    if sisa:
        return jsonify(ok=False, pesan=f"Terlalu banyak percobaan gagal. Coba lagi dalam {sisa // 60 + 1} menit."), 429
    u = one(g.db, "SELECT * FROM users WHERE username = ?", (username,))
    if not u or not check_password_hash(u["password_hash"], sandi):
        catat_gagal(kunci)
        return jsonify(ok=False, pesan="Username/NIDN atau kata sandi salah."), 401
    if not u["aktif"]:
        return jsonify(ok=False, pesan="Akun Anda masih menunggu persetujuan Admin."), 403
    reset_gagal(kunci)
    session.clear()                      # buang sesi lama (cegah session fixation)
    session["uid"] = u["id"]
    session.permanent = True
    nxt = request.args.get("next") or ""
    tujuan = nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("views.beranda")
    return jsonify(ok=True, pesan=f"Selamat datang, {u['nama']}!", redirect=tujuan)


@bp.get("/daftar")
def daftar():
    if g.user:
        return redirect(url_for("views.beranda"))
    fak = query(g.db, "SELECT id, nama FROM fakultas ORDER BY nama")
    prodi = query(g.db, "SELECT id, jenjang || ' ' || nama AS nama, fakultas_id FROM prodi ORDER BY nama")
    return render_template("dashboard/daftar.html", fakultas=fak, prodi=prodi)


@bp.post("/api/daftar")
def api_daftar():
    d = request.get_json(silent=True) or {}
    nidn = str(d.get("nidn", "")).strip()
    nama = " ".join(str(d.get("nama", "")).split())
    sandi = str(d.get("password", ""))
    galat = {}
    if not re.fullmatch(r"\d{8,20}", nidn):
        galat["nidn"] = "NIDN harus berupa angka 8-20 digit."
    if len(nama) < 3 or len(nama) > 100:
        galat["nama"] = "Nama lengkap 3-100 karakter."
    p = one(g.db, "SELECT id, fakultas_id FROM prodi WHERE id = ?", (d.get("prodi_id"),))
    if not p:
        galat["prodi_id"] = "Pilih fakultas dan program studi."
    msg = validasi_sandi(sandi)
    if msg:
        galat["password"] = msg
    elif sandi != str(d.get("konfirmasi", "")):
        galat["konfirmasi"] = "Konfirmasi kata sandi tidak sama."
    if not galat and one(g.db, "SELECT 1 FROM users WHERE username = ?", (nidn,)):
        galat["nidn"] = "NIDN ini sudah terdaftar."
    if galat:
        return jsonify(ok=False, pesan="Periksa kembali isian Anda.", galat=galat), 400
    # aktif = 0 : akun baru harus disetujui Admin dulu (supaya orang asing tidak bisa langsung masuk)
    g.db.execute("INSERT INTO users(username,nama,role,password_hash,fakultas_id,prodi_id,aktif) "
                 "VALUES(?,?,'dosen',?,?,?,0)",
                 (nidn, nama, generate_password_hash(sandi), p["fakultas_id"], p["id"]))
    g.db.commit()
    return jsonify(ok=True, pesan="Pendaftaran berhasil! Akun akan aktif setelah disetujui Admin.")


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
