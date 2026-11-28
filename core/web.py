"""Pengaturan Flask yang sama untuk kedua aplikasi (sesi, database per-request, CSRF, header keamanan)."""
from datetime import timedelta
from flask import g, session
from . import config, db
from .security import csrf_token, check_csrf


def init_web(app, cookie_name: str):
    app.secret_key = config.secret_key()
    app.config.update(
        # Dua aplikasi sama-sama di 'localhost'; cookie tidak membedakan port,
        # jadi nama cookie HARUS berbeda agar sesi tidak saling menimpa.
        SESSION_COOKIE_NAME=cookie_name,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        MAX_CONTENT_LENGTH=1024 * 1024,
        JSON_AS_ASCII=False,
    )
    db.ensure_db()

    @app.before_request
    def _siapkan():
        g.db = db.connect()
        g.user = None
        uid = session.get("uid")
        if uid:
            g.user = db.one(g.db, "SELECT id,username,nama,role,fakultas_id,prodi_id FROM users "
                                  "WHERE id=? AND aktif=1", (uid,))
            if not g.user:
                session.clear()
        return check_csrf()

    @app.teardown_request
    def _tutup(_exc):
        con = g.pop("db", None)
        if con is not None:
            con.close()

    @app.context_processor
    def _konteks():
        return dict(csrf_token=csrf_token, NAMA_APP=config.NAMA_APP, NAMA_KAMPUS=config.NAMA_KAMPUS,
                    user=g.get("user"), HARI=config.HARI, JENIS=config.JENIS)

    @app.after_request
    def _header(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; frame-ancestors 'none'")
        if resp.mimetype in ("text/html", "application/json"):
            resp.headers["Cache-Control"] = "no-store"
        return resp
