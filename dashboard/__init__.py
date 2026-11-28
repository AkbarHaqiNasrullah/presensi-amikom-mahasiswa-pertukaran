"""WEB DASHBOARD Admin/Dosen (port 5000)."""
from flask import Flask, render_template, g
from core import config
from core.web import init_web
from core.db import one
from core.security import deny


def create_app():
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    init_web(app, cookie_name="presensi_dashboard")

    from .auth import bp as auth_bp
    from .views import bp as views_bp
    from .admin import bp as admin_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(views_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def _tautan():
        from flask import request
        return dict(url_absen=f"{request.scheme}://{request.host.split(':')[0]}:{config.PORT_ABSEN}")

    @app.context_processor
    def _badge():
        """Angka kecil di menu admin (akun dosen menunggu, permintaan sandi)."""
        u = g.get("user")
        if not u or u["role"] != "admin":
            return {}
        return dict(badge_dosen=one(g.db, "SELECT COUNT(*) n FROM users WHERE role='dosen' AND aktif=0")["n"],
                    badge_sandi=one(g.db, "SELECT COUNT(*) n FROM permintaan_sandi WHERE status='menunggu'")["n"])

    @app.errorhandler(403)
    def _403(_e):
        return deny()

    @app.errorhandler(404)
    def _404(_e):
        return deny("Halaman yang Anda cari tidak ditemukan.", 404, "Halaman tidak ditemukan")

    @app.errorhandler(413)
    def _413(_e):
        return deny("Data yang dikirim terlalu besar.", 413, "Terlalu besar")

    return app
