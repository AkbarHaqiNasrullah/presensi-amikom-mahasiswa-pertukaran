"""Jalankan Web Dashboard Admin/Dosen:  python run_dashboard.py  ->  http://localhost:5000"""
from core import config
from dashboard import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=config.PORT_DASHBOARD, debug=True)
