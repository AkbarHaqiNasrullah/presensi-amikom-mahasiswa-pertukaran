"""Tes otomatis. Jalankan:  python -m unittest -v
Memakai database sementara, jadi data asli di instance/presensi.db tidak tersentuh."""
import os
import tempfile
import unittest

_tmp = tempfile.mkdtemp()
os.environ["PRESENSI_DB"] = os.path.join(_tmp, "uji.db")

from core import config, db                     # noqa: E402  (harus setelah environment diatur)
import dashboard                                 # noqa: E402
import absen                                     # noqa: E402

TOKEN = "token-uji"


def klien(app):
    c = app.test_client()
    with c.session_transaction() as s:
        s["_csrf"] = TOKEN
    return c


def masuk(app, user, sandi):
    c = klien(app)
    r = c.post("/api/login", json={"username": user, "password": sandi}, headers={"X-CSRF-Token": TOKEN})
    assert r.status_code == 200, r.get_json()
    with c.session_transaction() as s:      # login membersihkan sesi; di browser token baru datang dari halaman berikutnya
        s["_csrf"] = TOKEN
    return c


H = {"X-CSRF-Token": TOKEN}


def sql(q, a=()):
    con = db.connect()
    try:
        return [dict(r) for r in con.execute(q, a).fetchall()]
    finally:
        con.close()


def _fixture():
    """Akun 'dosen' (Dosen Contoh) tidak punya jadwal di data nyata, jadi tes membuatkan 2 jadwal contoh
    pada hari Sabtu (di jadwal nyata tidak ada kuliah hari Sabtu, jadi tidak pernah bentrok). Hanya di database uji."""
    con = db.connect()
    try:
        if con.execute("SELECT 1 FROM kelas WHERE nama='TK-5A'").fetchone():
            return
        pid = con.execute("SELECT id FROM prodi WHERE kode='56202'").fetchone()[0]
        con.execute("INSERT INTO kelas(nama,prodi_id,semester) VALUES('TK-5A',?,5)", (pid,))
        kid = con.execute("SELECT id FROM kelas WHERE nama='TK-5A'").fetchone()[0]
        con.execute("INSERT OR IGNORE INTO kelas_mahasiswa(kelas_id,mahasiswa_id) SELECT ?, id FROM mahasiswa WHERE prodi_id=? AND semester=5", (kid, pid))
        uid = lambda n: con.execute("SELECT id FROM users WHERE username=?", (n,)).fetchone()[0]
        mk = lambda k: con.execute("SELECT id FROM matakuliah WHERE kode=?", (k,)).fetchone()[0]
        rg = lambda k: con.execute("SELECT id FROM ruang WHERE kode=?", (k,)).fetchone()[0]
        for kode, peng, jam, selesai, ruang, jenis in [("TK017", "banu.santoso", "08:50", "10:30", "05.02.01", "P"),
                                                        ("TK021", None, "10:40", "12:20", "05.03.02", "T")]:
            con.execute("""INSERT INTO jadwal(matakuliah_id,kelas_id,dosen_id,pengganti_id,hari,jam_mulai,jam_selesai,ruang_id,jenis)
                           VALUES(?,?,?,?,?,?,?,?,?)""", (mk(kode), kid, uid("dosen"), uid(peng) if peng else None, "Sabtu", jam, selesai, rg(ruang), jenis))
        con.commit()
    finally:
        con.close()


class Dasar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dash = dashboard.create_app()
        cls.abs = absen.create_app()
        _fixture()

    def admin(self): return masuk(self.dash, "admin", "admin123")
    def dosen(self): return masuk(self.dash, "dosen", "dosen123")


class TestAkses(Dasar):
    def test_belum_login_diarahkan(self):
        c = klien(self.dash)
        self.assertEqual(c.get("/jadwal").status_code, 302)
        self.assertEqual(c.get("/api/rekap").status_code, 401)

    def test_login_salah(self):
        r = klien(self.dash).post("/api/login", json={"username": "admin", "password": "salah"}, headers=H)
        self.assertEqual(r.status_code, 401)

    def test_csrf_wajib(self):
        c = self.admin()
        r = c.post("/api/admin/ruang", json={"kode": "X1"})            # tanpa header token
        self.assertEqual(r.status_code, 400)

    def test_dosen_ditolak_halaman_admin(self):
        c = self.dosen()
        for url in ["/admin/dosen", "/admin/mahasiswa", "/admin/fakultas", "/admin/prodi", "/admin/matakuliah",
                    "/admin/kelas", "/admin/ruang", "/admin/permintaan-sandi"]:
            r = c.get(url)
            self.assertEqual(r.status_code, 403, url)
            self.assertIn("Akses ditolak", r.get_data(as_text=True), url)

    def test_dosen_ditolak_api_admin(self):
        c = self.dosen()
        cek = [
            c.post("/api/admin/dosen", json={"username": "99999999", "nama": "X", "prodi_id": 1, "password": "abc12345", "aktif": 1}, headers=H),
            c.put("/api/admin/dosen/2", json={"nama": "Y"}, headers=H),
            c.delete("/api/admin/dosen/3", headers=H),
            c.post("/api/admin/mahasiswa", json={"nim": "99", "nama": "Z"}, headers=H),
            c.delete("/api/admin/mahasiswa/1", headers=H),
            c.post("/api/admin/dosen/3/reset-sandi", json={}, headers=H),
            c.post("/api/admin/permintaan-sandi/1/setujui", json={}, headers=H),
            c.delete("/api/jadwal/1", headers=H),
        ]
        for r in cek:
            self.assertEqual(r.status_code, 403)
            self.assertEqual(r.get_json()["pesan"][:13], "Akses ditolak")
        self.assertEqual(len(sql("SELECT 1 FROM mahasiswa")), 40)     # tidak ada yang terhapus

    def test_admin_boleh(self):
        c = self.admin()
        for url in ["/admin/dosen", "/admin/mahasiswa", "/rekap", "/jadwal", "/"]:
            self.assertEqual(c.get(url).status_code, 200, url)


class TestCrudAdmin(Dasar):
    def test_dosen_crud_dan_mahasiswa_per_prodi(self):
        c = self.admin()
        prodi = sql("SELECT id, fakultas_id FROM prodi WHERE singkatan='TK'")[0]
        r = c.post("/api/admin/dosen", headers=H, json=dict(username="1234567890", nama="Dosen Baru", fakultas_id=prodi["fakultas_id"],
                                                          prodi_id=prodi["id"], password="rahasia123", aktif=1))
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertTrue(masuk(self.dash, "1234567890", "rahasia123"))
        # prodi tidak cocok dengan fakultas -> ditolak
        lain = sql("SELECT id FROM fakultas WHERE id<>?", (prodi["fakultas_id"],))[0]["id"]
        r = c.post("/api/admin/dosen", headers=H, json=dict(username="1234567891", nama="Salah", fakultas_id=lain,
                                                          prodi_id=prodi["id"], password="rahasia123", aktif=1))
        self.assertEqual(r.status_code, 400)
        r = c.post("/api/admin/mahasiswa", headers=H, json=dict(nim="99.99.0001", nama="Mhs Baru", semester=3,
                                                              fakultas_id=prodi["fakultas_id"], prodi_id=prodi["id"]))
        self.assertEqual(r.status_code, 200)
        mid = sql("SELECT id FROM mahasiswa WHERE nim='99.99.0001'")[0]["id"]
        self.assertEqual(c.delete(f"/api/admin/mahasiswa/{mid}", headers=H).status_code, 200)
        # NIM kembar
        r = c.post("/api/admin/mahasiswa", headers=H, json=dict(nim="0029", nama="Kembar", semester=3,
                                                              fakultas_id=prodi["fakultas_id"], prodi_id=prodi["id"]))
        self.assertEqual(r.status_code, 409)

    def test_hapus_data_yang_dipakai_ditolak_sopan(self):
        c = self.admin()
        r = c.delete(f"/api/admin/ruang/{sql('SELECT ruang_id FROM jadwal LIMIT 1')[0]['ruang_id']}", headers=H)
        self.assertEqual(r.status_code, 409)

    def test_matakuliah_mudah_ditambah(self):
        c = self.admin()
        r = c.post("/api/admin/matakuliah", headers=H, json=dict(kode="ZZ001", nama="Mata Kuliah Baru", sks=3, semester=5, prodi_id=""))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(sql("SELECT prodi_id FROM matakuliah WHERE kode='ZZ001'")[0]["prodi_id"], None)


class TestJadwal(Dasar):
    def payload(self, **kw):
        k = sql("SELECT k.id kid, p.fakultas_id FROM kelas k JOIN prodi p ON p.id=k.prodi_id WHERE k.nama='TK-5A'")[0]
        dos = sql("SELECT id FROM users WHERE username='banu.santoso'")[0]["id"]
        mk = sql("SELECT id FROM matakuliah WHERE kode='TK081'")[0]["id"]
        ruang = sql("SELECT id FROM ruang WHERE kode='07.01.01'")[0]["id"]
        d = dict(matakuliah_id=mk, kelas_id=k["kid"], dosen_id=dos, pengganti_id=None, hari="Sabtu", jenis="T",
                 jam_mulai="07:00", jam_selesai="08:40", ruang_id=ruang)
        d.update(kw)
        return d

    def test_dosen_tak_boleh_pilih_dosen_fakultas_lain(self):
        asing = sql("SELECT u.id FROM users u JOIN prodi p ON p.id=u.prodi_id WHERE p.singkatan='EKO'")[0]["id"]
        r = self.dosen().post("/api/jadwal", headers=H, json=self.payload(dosen_id=asing))
        self.assertEqual(r.status_code, 400)
        self.assertIn("fakultas", r.get_json()["pesan"])

    def test_tambah_ubah_dan_bentrok(self):
        c = self.dosen()
        r = c.post("/api/jadwal", headers=H, json=self.payload())
        self.assertEqual(r.status_code, 200, r.get_json())
        jid = sql("SELECT MAX(id) i FROM jadwal")[0]["i"]
        # dosen "dosen" bukan dosen utama/pengganti jadwal ini (dosennya Banu) -> tidak boleh ubah
        self.assertEqual(c.put(f"/api/jadwal/{jid}", headers=H, json=self.payload(hari="Sabtu")).status_code, 403)
        # admin boleh; ruang bentrok ditolak
        a = self.admin()
        ruang_terpakai = sql("SELECT r.id FROM ruang r WHERE r.kode='05.02.01'")[0]["id"]   # dipakai jadwal contoh Sabtu 08:50
        r = a.put(f"/api/jadwal/{jid}", headers=H, json=self.payload(hari="Sabtu", jam_mulai="08:50", jam_selesai="10:30", ruang_id=ruang_terpakai))
        self.assertEqual(r.status_code, 409)
        self.assertIn("Ruang", r.get_json()["pesan"])
        ruang_bebas = sql("SELECT id FROM ruang WHERE kode='07.01.02'")[0]["id"]
        r = a.put(f"/api/jadwal/{jid}", headers=H, json=self.payload(ruang_id=ruang_bebas))     # pindah ruang -> sukses
        self.assertEqual(r.status_code, 200, r.get_json())

    def test_dosen_ubah_jadwal_miliknya(self):
        c = self.dosen()
        j = sql("SELECT j.* FROM jadwal j JOIN users u ON u.id=j.dosen_id WHERE u.username='dosen' AND j.pengganti_id IS NULL")[0]
        baru = sql("SELECT id FROM ruang WHERE kode='07.02.01'")[0]["id"]
        pengganti = sql("SELECT id FROM users WHERE username='eko.pramono'")[0]["id"]      # dosen TK lain
        r = c.put(f"/api/jadwal/{j['id']}", headers=H, json=dict(matakuliah_id=999, kelas_id=j["kelas_id"], dosen_id=j["dosen_id"],
                  pengganti_id=pengganti, hari="Sabtu", jam_mulai="13:20", jam_selesai="15:00", ruang_id=baru))
        self.assertEqual(r.status_code, 200, r.get_json())
        s = sql("SELECT * FROM jadwal WHERE id=?", (j["id"],))[0]
        self.assertEqual((s["hari"], s["ruang_id"], s["pengganti_id"]), ("Sabtu", baru, pengganti))
        self.assertEqual(s["matakuliah_id"], j["matakuliah_id"])          # mata kuliah tidak bisa diubah dosen


class TestJenisTP(Dasar):
    """T = Teori, P = Praktikum."""
    def test_jenis_valid_dan_dikunci_untuk_dosen(self):
        a = self.admin()
        base = TestJadwal.payload(self, jenis="P", jam_mulai="15:30", jam_selesai="17:10")
        self.assertEqual(a.post("/api/jadwal", headers=H, json=dict(base, jenis="X")).status_code, 400)
        self.assertEqual(a.post("/api/jadwal", headers=H, json=base).status_code, 200)
        jid = sql("SELECT MAX(id) i FROM jadwal")[0]["i"]
        self.assertEqual(sql("SELECT jenis FROM jadwal WHERE id=?", (jid,))[0]["jenis"], "P")
        # dosen (bukan Admin) tidak dapat mengubah jenis jadwal miliknya
        j = sql("SELECT j.* FROM jadwal j JOIN users u ON u.id=j.dosen_id WHERE u.username='dosen' AND j.jenis='P'")[0]
        r = self.dosen().put(f"/api/jadwal/{j['id']}", headers=H, json=dict(matakuliah_id=j["matakuliah_id"], kelas_id=j["kelas_id"],
              dosen_id=j["dosen_id"], pengganti_id=j["pengganti_id"], hari=j["hari"], jenis="T", jam_mulai=j["jam_mulai"], jam_selesai=j["jam_selesai"], ruang_id=j["ruang_id"]))
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertEqual(sql("SELECT jenis FROM jadwal WHERE id=?", (j["id"],))[0]["jenis"], "P")


class TestDataNyata(Dasar):
    """Data jadwal contoh (Fakultas Ilmu Komputer) harus termuat."""
    def test_jadwal_nyata_termuat(self):
        self.assertGreaterEqual(sql("SELECT COUNT(*) n FROM jadwal")[0]["n"], 300)
        self.assertEqual(sql("SELECT COUNT(*) n FROM jadwal WHERE jenis NOT IN ('T','P')")[0]["n"], 0)
        self.assertGreater(sql("SELECT COUNT(*) n FROM jadwal WHERE jenis='P'")[0]["n"], 50)

    def test_halaman_jadwal_memuat_t_p(self):
        html = self.admin().get("/jadwal").get_data(as_text=True)
        self.assertIn('data-jenis="P"', html)
        self.assertIn('data-jenis="T"', html)


class TestKelasDanRekap(Dasar):
    def test_anggota_kelas(self):
        c = self.dosen()
        diampu = sql("SELECT kelas_id FROM jadwal j JOIN users u ON u.id=j.dosen_id WHERE u.username='dosen' LIMIT 1")[0]["kelas_id"]
        lain = sql("SELECT id FROM kelas WHERE id NOT IN (SELECT kelas_id FROM jadwal WHERE dosen_id=(SELECT id FROM users WHERE username='dosen') "
                   "OR pengganti_id=(SELECT id FROM users WHERE username='dosen'))")[0]["id"]
        self.assertEqual(c.get(f"/api/kelas/{lain}/anggota").status_code, 403)
        self.assertEqual(c.post(f"/api/kelas/{lain}/anggota", json={"mahasiswa_id": 1}, headers=H).status_code, 403)
        mhs = sql("SELECT id FROM mahasiswa WHERE nim='0001'")[0]["id"]          # HI, belum di kelas TK
        self.assertEqual(c.post(f"/api/kelas/{diampu}/anggota", json={"mahasiswa_id": mhs}, headers=H).status_code, 200)
        self.assertEqual(c.delete(f"/api/kelas/{diampu}/anggota/{mhs}", headers=H).status_code, 200)

    def test_rekap_dosen_hanya_jadwal_sendiri(self):
        c = self.dosen()
        milik = sql("SELECT j.id FROM jadwal j JOIN users u ON u.id IN (j.dosen_id,j.pengganti_id) WHERE u.username='dosen' LIMIT 1")[0]["id"]
        bukan = sql("SELECT id FROM jadwal WHERE dosen_id<>(SELECT id FROM users WHERE username='dosen') AND "
                    "COALESCE(pengganti_id,0)<>(SELECT id FROM users WHERE username='dosen') LIMIT 1")[0]["id"]
        self.assertEqual(c.get(f"/api/rekap?jadwal_id={milik}").status_code, 200)
        self.assertEqual(c.get(f"/api/rekap?jadwal_id={bukan}").status_code, 403)
        self.assertEqual(c.get(f"/rekap/export.csv?jadwal_id={bukan}").status_code, 403)
        self.assertEqual(self.admin().get(f"/api/rekap?jadwal_id={bukan}").status_code, 200)


class TestSandiDanDaftar(Dasar):
    def test_ajukan_sandi_disetujui_admin(self):
        c = self.dosen()
        r = c.post("/api/sandi", headers=H, json=dict(lama="dosen123", baru="BaruLagi99", konfirmasi="BaruLagi99", alasan="lupa"))
        self.assertEqual(r.status_code, 200)
        # belum berlaku sebelum disetujui
        self.assertEqual(klien(self.dash).post("/api/login", headers=H, json=dict(username="dosen", password="BaruLagi99")).status_code, 401)
        rid = sql("SELECT id FROM permintaan_sandi WHERE status='menunggu'")[0]["id"]
        self.assertEqual(self.admin().post(f"/api/admin/permintaan-sandi/{rid}/setujui", headers=H, json={}).status_code, 200)
        self.assertTrue(masuk(self.dash, "dosen", "BaruLagi99"))
        # kembalikan agar tes lain tidak terganggu
        con = db.connect(); from werkzeug.security import generate_password_hash
        con.execute("UPDATE users SET password_hash=? WHERE username='dosen'", (generate_password_hash("dosen123"),)); con.commit(); con.close()

    def test_sandi_lemah_ditolak(self):
        r = self.dosen().post("/api/sandi", headers=H, json=dict(lama="dosen123", baru="abc", konfirmasi="abc"))
        self.assertEqual(r.status_code, 400)

    def test_daftar_menunggu_persetujuan(self):
        prodi = sql("SELECT id FROM prodi LIMIT 1")[0]["id"]
        r = klien(self.dash).post("/api/daftar", headers=H, json=dict(nidn="5559990001", nama="Calon Dosen", prodi_id=prodi, password="calon12345", konfirmasi="calon12345"))
        self.assertEqual(r.status_code, 200, r.get_json())
        r = klien(self.dash).post("/api/login", headers=H, json=dict(username="5559990001", password="calon12345"))
        self.assertEqual(r.status_code, 403)
        uid = sql("SELECT id FROM users WHERE username='5559990001'")[0]["id"]
        u = self.admin().get("/admin/dosen"); self.assertIn("Calon Dosen", u.get_data(as_text=True))
        # setujui lewat admin
        row = sql("SELECT prodi_id, fakultas_id FROM users WHERE id=?", (uid,))[0]
        r = self.admin().put(f"/api/admin/dosen/{uid}", headers=H, json=dict(username="5559990001", nama="Calon Dosen", fakultas_id=row["fakultas_id"], prodi_id=row["prodi_id"], password="", aktif=1))
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertTrue(masuk(self.dash, "5559990001", "calon12345"))


class TestPeriode(Dasar):
    def test_ganjil_genap(self):
        from datetime import date
        from core.periode import periode
        for tgl, jenis, tahun in [(date(2025, 8, 1), "Ganjil", "2025/2026"), (date(2025, 12, 15), "Ganjil", "2025/2026"),
                                  (date(2026, 1, 31), "Ganjil", "2025/2026"), (date(2026, 2, 1), "Genap", "2025/2026"),
                                  (date(2026, 7, 31), "Genap", "2025/2026"), (date(2026, 11, 25), "Ganjil", "2026/2027"),
                                  (date(2023, 9, 10), "Ganjil", "2023/2024")]:
            p = periode(tgl)
            self.assertEqual((p["jenis"], p["tahun"]), (jenis, tahun), tgl)

    def test_tampil_di_beranda(self):
        c = self.admin() if hasattr(self, "admin") else None
        html = c.get("/").get_data(as_text=True)
        self.assertIn("Perkuliahan saat ini", html)
        self.assertRegex(html, r"Semester (Ganjil|Genap) \d{4}/\d{4}")


class TestKurikulum(Dasar):
    def test_kurikulum_belum_dimuat(self):
        # SKS Teori/Praktikum belum fiks -> mata kuliah hanya sesuai jadwal
        self.assertEqual(config.DATA_KURIKULUM, [])
        self.assertEqual(sql("SELECT COUNT(*) n FROM matakuliah WHERE sks_teori+sks_praktik>0")[0]["n"], 0)
        self.assertEqual(sql("SELECT COUNT(*) n FROM matakuliah WHERE kode='SI049'")[0]["n"], 0)     # hanya ada di kurikulum
        self.assertEqual(sql("SELECT nama FROM matakuliah WHERE kode='TK081'")[0]["nama"], "Logika Informatika")
        self.assertEqual(self.admin().get("/admin/matakuliah").status_code, 200)


class TestAbsen(Dasar):
    def test_presensi(self):
        c = klien(self.abs)
        self.assertEqual(c.get("/").status_code, 200)
        m = c.get("/api/mahasiswa/0029").get_json()["mahasiswa"]
        self.assertEqual(m["nama"], "Akbar Haqi Nasrullah")
        self.assertTrue(m["jadwal"] and all(j["jenis"] in ("T", "P") for j in m["jadwal"]))      # jadwal dari kelas yang diikuti
        self.assertEqual(c.get("/api/mahasiswa/00.00.0000").status_code, 404)
        jid = sql("SELECT j.id FROM jadwal j JOIN kelas k ON k.id=j.kelas_id WHERE k.nama='TK-5A' LIMIT 1")[0]["id"]
        r = c.post("/api/presensi", headers=H, json=dict(nim="0029", jadwal_id=jid))
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertRegex(r.get_json()["waktu"], r"^\d\d:\d\d:\d\d$")
        self.assertEqual(c.post("/api/presensi", headers=H, json=dict(nim="0029", jadwal_id=jid)).status_code, 409)   # dobel
        # mahasiswa HI tidak ada di kelas TK-5A
        self.assertEqual(c.post("/api/presensi", headers=H, json=dict(nim="0001", jadwal_id=jid)).status_code, 403)
        self.assertEqual(c.get(f"/api/presensi?jadwal_id={jid}").get_json()["presensi"][0]["nim"], "0029")
        self.assertEqual(c.post("/api/presensi", json=dict(nim="0029", jadwal_id=jid)).status_code, 400)               # tanpa CSRF


if __name__ == "__main__":
    unittest.main()
