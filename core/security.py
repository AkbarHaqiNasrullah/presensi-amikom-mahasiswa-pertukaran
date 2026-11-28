"""Fungsi keamanan bersama: CSRF, pembatasan login, dan dekorator hak akses."""
import hmac
import secrets
import time
from functools import wraps
from flask import session, request, jsonify, render_template, redirect, url_for, g

# ---------- CSRF ----------
def csrf_token() -> str:
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(24)
    return session["_csrf"]


def check_csrf():
    """Dipanggil sebelum setiap POST/PUT/DELETE. Token dikirim lewat header atau form."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return None
    sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
    if not hmac.compare_digest(str(sent), str(session.get("_csrf", "x"))):
        return deny("Sesi tidak valid. Muat ulang halaman lalu coba lagi.", 400, "Permintaan ditolak")
    return None


# ---------- Respons "Akses ditolak" ----------
def wants_json() -> bool:
    return request.path.startswith("/api/") or request.is_json or \
        request.accept_mimetypes.best == "application/json"


def deny(pesan="Akses ditolak", code=403, judul="Akses ditolak"):
    if wants_json():
        return jsonify(ok=False, pesan=pesan), code
    return render_template("shared/error.html", kode=code, judul=judul, pesan=pesan,
                           user=g.get("user")), code


# ---------- Dekorator hak akses ----------
def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not g.get("user"):
            if wants_json():
                return jsonify(ok=False, pesan="Silakan login terlebih dahulu"), 401
            return redirect(url_for("auth.login", next=request.path))
        return fn(*a, **kw)
    return wrapper


def role_required(*roles):
    """Contoh: @role_required('admin'). Ditegakkan di BACKEND, bukan sekadar menyembunyikan menu."""
    def deco(fn):
        @wraps(fn)
        @login_required
        def wrapper(*a, **kw):
            if g.user["role"] not in roles:
                return deny("Akses ditolak. Anda tidak memiliki izin untuk membuka halaman ini.")
            return fn(*a, **kw)
        return wrapper
    return deco


# ---------- Batas percobaan login (sederhana, di memori) ----------
_gagal: dict = {}
MAKS, JENDELA = 5, 300  # 5 kali gagal dalam 5 menit -> tunggu


def login_terkunci(kunci: str) -> int:
    """Kembalikan sisa detik terkunci (0 jika boleh mencoba)."""
    now = time.time()
    percobaan = [t for t in _gagal.get(kunci, []) if now - t < JENDELA]
    _gagal[kunci] = percobaan
    if len(percobaan) >= MAKS:
        return int(JENDELA - (now - percobaan[0]))
    return 0


def catat_gagal(kunci: str):
    _gagal.setdefault(kunci, []).append(time.time())


def reset_gagal(kunci: str):
    _gagal.pop(kunci, None)


# ---------- Validasi kata sandi ----------
def validasi_sandi(sandi: str):
    """Kembalikan pesan kesalahan, atau None jika sandi memenuhi syarat."""
    if len(sandi) < 8:
        return "Kata sandi minimal 8 karakter."
    if not any(c.isalpha() for c in sandi) or not any(c.isdigit() for c in sandi):
        return "Kata sandi harus mengandung huruf dan angka."
    return None
