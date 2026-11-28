"""Jalankan Web Absen Mahasiswa:  python run_absen.py  ->  http://localhost:5001"""
from core import config
from absen import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=config.PORT_ABSEN, debug=True)
