# Presensi Mahasiswa Pertukaran Universitas Amikom Yogyakarta

> **Catatan:** proyek ini **hanya sekadar tugas kuliah** saya untuk mata kuliah **Pemrograman Web**. Tujuannya belajar
> membuat aplikasi web, bukan sistem resmi Universitas Amikom Yogyakarta dan tidak berafiliasi dengan pihak kampus.
> Data jadwal diadaptasi dari jadwal perkuliahan yang saya terima saat mengikuti **program pertukaran mahasiswa
> (September 2023 - Januari 2024)**. Ini adalah **versi publik dengan data contoh**: hanya sebagian kelas dari Fakultas Ilmu Komputer,
> hari, jam, dan ruang sudah diacak (tidak sama dengan aslinya), ID mahasiswa diganti nomor urut `0001`-`0040`, dan NIDN dosen tidak dicantumkan.
> Akun, kata sandi, dan data di dalamnya hanya untuk uji coba.

Aplikasi web berbasis **Flask (Python)** untuk mengelola jadwal kuliah dan mencatat presensi mahasiswa pertukaran
di Universitas Amikom Yogyakarta.

Terdiri dari **dua web yang terpisah**, memakai satu database SQLite:

| Web | Untuk siapa | Alamat lokal |
|---|---|---|
| **Dashboard** | Admin dan Dosen (wajib login) | http://localhost:5000 |
| **Absen Manual** | Mahasiswa (tanpa login) | http://localhost:5001 |

![Halaman login](docs/screenshots/01-login.jpg)

## Tampilan

| Dashboard Admin | Jadwal (filter T/P) | Edit jadwal | Web Absen (HP) |
|---|---|---|---|
| ![Dashboard](docs/screenshots/03-beranda-admin.jpg) | ![Jadwal](docs/screenshots/14-jadwal-tp.jpg) | ![Edit jadwal](docs/screenshots/09-edit-jadwal.jpg) | ![Absen](docs/screenshots/12-absen-mobile.jpg) |

Halaman "Akses ditolak" (Dosen membuka alamat Admin): ![Akses Ditolak](docs/screenshots/11-akses-ditolak.jpg)

## Catatan penting: GitHub tidak bisa menjalankan proyek ini

GitHub hanya **menyimpan** kode. GitHub (termasuk GitHub Pages) hanya bisa menampilkan web statis (HTML/CSS/JS),
sedangkan proyek ini butuh **server Python (Flask)** dan database. Karena itu tombol "jalankan" tidak ada di GitHub.
Untuk mencobanya, unduh proyek ini lalu jalankan di komputer sendiri (langkah di bawah). Gambar di folder
`docs/screenshots/` menunjukkan tampilan aplikasi tanpa perlu menjalankannya.

Folder virtual environment (`venv`/`FlaskEnv`) **tidak ikut di-upload** karena besar dan bisa dibuat ulang dari
`requirements.txt`. File database (`instance/`) juga tidak di-upload; database dibuat otomatis saat pertama dijalankan.

## Cara instalasi dan menjalankan (lokal)

Syarat: **Python 3.9 atau lebih baru** (cek dengan `python --version`).

```bash
# 1. Masuk ke folder proyek
cd presensi-amikom

# 2. Buat virtual environment
python -m venv venv

# 3. Aktifkan virtual environment
venv\Scripts\activate            # Windows (CMD / PowerShell)
source venv/bin/activate         # macOS / Linux

# 4. Pasang kebutuhan
pip install -r requirements.txt

# 5. Jalankan KEDUA web sekaligus
python run_all.py
```

Lalu buka **http://localhost:5000** (Dashboard) dan **http://localhost:5001** (Absen).
Hentikan dengan `Ctrl + C`. Database dibuat otomatis dari `data/data_awal.json` saat pertama kali dijalankan.

Alternatif: jalankan terpisah di dua terminal: `python run_dashboard.py` dan `python run_absen.py`.

Mereset database ke data awal: `python init_db.py --reset`

> **Pernah menjalankan versi lama?** Jalankan `python init_db.py --reset` sekali agar database memuat jadwal terbaru
> (database lama otomatis mendapat kolom baru T/P, tetapi jadwal contoh baru terisi setelah reset).

## Akun contoh untuk uji coba

| Peran | Username | Kata sandi |
|---|---|---|
| Admin | `admin` | `admin123` |
| Dosen | `dosen` | `dosen123` |

Akun `dosen` (Dosen Contoh) memiliki jadwal contoh pada kelas `TK-5A` (hari Sabtu). Dosen lain berasal dari data jadwal dengan username
`nama.depan.belakang` (misalnya `banu.santoso`), kata sandi awal `dosen123` (daftar lengkap ada di menu **Akun Dosen** pada akun Admin).
`dosen.ekonomi` adalah dosen fiktif dari fakultas lain untuk mencoba aturan fakultas. **Ganti semua kata sandi ini sebelum dipakai sungguhan.** Dosen yang mendaftar sendiri lewat halaman Sign Up harus **disetujui Admin** dulu.

## Peran dan hak akses

Pembatasan dijaga di **backend** (server), bukan hanya dengan menyembunyikan menu. Jika dosen membuka alamat admin
langsung lewat URL (misalnya `/admin/dosen`), server menjawab **403 "Akses ditolak"**.

| Fitur | Admin | Dosen |
|---|:---:|:---:|
| Dashboard umum | Ya | Ya |
| Tambah / ubah / hapus **akun Dosen** | Ya | Tidak |
| Tambah / ubah / hapus **Mahasiswa** per prodi | Ya | Tidak |
| Kelola fakultas, program studi, mata kuliah, kelas, ruang | Ya | Tidak |
| Menyetujui akun dosen baru dan permintaan ganti sandi | Ya | Tidak |
| **Tambah jadwal** baru | Ya | Ya, hanya untuk fakultasnya sendiri |
| **Ubah jadwal** (dosen, dosen pengganti, kelas, hari, jam, ruang) | Semua jadwal | Hanya jadwal yang ia ampu atau tempat ia menjadi pengganti |
| Hapus jadwal | Ya | Tidak |
| Memasukkan / mengeluarkan mahasiswa dari kelas | Semua kelas | Hanya kelas yang ia ampu (atau jadi pengganti) |
| Rekap absensi (lihat dan unduh CSV) | Semua | Hanya kelas yang ia ampu |
| Penggantian kata sandi | Mereset sandi akun dosen | Mengajukan, menunggu persetujuan Admin |

## Fitur

- **Dua web terpisah**: Dashboard Admin/Dosen dan Web Absen Mahasiswa.
- **Login dan Sign Up** dengan foto gedung kampus; kata sandi disimpan ter-hash, ada perlindungan CSRF dan batas percobaan login.
- **Absen Manual**: isi NIM, nama terisi otomatis, waktu terisi otomatis (dicatat oleh server), status Hadir/Terlambat, daftar yang sudah presensi.
- **Menu Mata Kuliah**: memilih Fakultas lalu Program Studi dulu agar daftar tidak terlalu panjang (atau cari langsung lewat kotak cari).
- **Periode perkuliahan di Beranda**: otomatis menampilkan Semester Ganjil/Genap dan tahun akademik dari tanggal hari ini (Agustus–Januari = Ganjil, Februari–Juli = Genap; mis. Agustus 2025–Januari 2026 = Ganjil 2025/2026). Aturannya ada di `core/periode.py`.
- **Daftar mata kuliah semester 1–8 Fakultas Ilmu Komputer** (396 mata kuliah) disimpan di `data/matakuliah_ilkom.json` sebagai data referensi; belum dimuat ke aplikasi (lihat bagian kurikulum).
- **Jadwal kuliah contoh Semester Ganjil 2023/2024** (Fakultas Ilmu Komputer, sekitar sepertiga kelas), dengan penanda **T = Teori** dan **P = Praktikum**, bisa difilter menurut hari, program studi, dan jenis.
- **Input jadwal dengan dropdown berjenjang**: Fakultas, lalu Program Studi (hanya milik fakultas itu), lalu Dosen (hanya dari fakultas itu).
- **Edit jadwal**: ganti dosen (misalnya dosen pengganti), kelas, hari, jam, dan ruang. Jadwal yang bentrok ruang atau dosen ditolak dengan pesan jelas.
- **Tabel interaktif**: pencarian, pengurutan kolom, dan halaman.
- Notifikasi sukses/gagal, validasi form, animasi ringan, tampilan responsif (HP sampai desktop).
- **Rekap absensi** dengan filter jadwal dan tanggal, bisa diunduh sebagai CSV.

## Struktur folder

```
presensi-amikom/
├── run_all.py            # jalankan kedua web
├── run_dashboard.py      # web Dashboard (port 5000)
├── run_absen.py          # web Absen Mahasiswa (port 5001)
├── init_db.py            # buat / reset database
├── requirements.txt
├── data/data_awal.json   # DATA AWAL: fakultas, prodi, dosen, mahasiswa, mata kuliah, ruang, jam
├── data/jadwal_ganjil_2023_2024.json   # JADWAL CONTOH: dosen, mata kuliah, ruang, kelas, dan jadwal (T/P)
├── core/                 # kode bersama: database, skema, keamanan, pengaturan
├── dashboard/            # backend Dashboard (login, jadwal, kelas, rekap, area admin)
├── absen/                # backend Web Absen
├── templates/            # halaman HTML (Jinja2)
├── static/               # css, js, gambar
├── tests/                # tes otomatis (hak akses, jadwal, presensi)
└── docs/                 # panduan GitHub dan tangkapan layar
```

## Mengubah atau menambah data

- **Data awal** ada di `data/data_awal.json`, dan **jadwal kuliah** di `data/jadwal_ganjil_2023_2024.json`. Ubah file itu,
  lalu jalankan `python init_db.py --reset`. Setiap jadwal berbentuk
  `{"matakuliah": "DT008", "kelas": "23D3TI03-BahasaI(DT008)", "jenis": "T", "dosen": "ika.destina.puspita", "pengganti": null, "hari": "Rabu", "jam": "07:00", "ruang": "L 2.4.3"}`.
- **Mata kuliah** awal sengaja sedikit. Tambah lewat menu **Mata Kuliah** di Dashboard Admin (tanpa mengubah kode),
  atau tambahkan baris di bagian `matakuliah` pada `data_awal.json`.
- Mode absen: secara default mahasiswa boleh memilih jadwal mana pun (mudah untuk demo). Untuk mode ketat
  (hanya jadwal hari ini, mulai 15 menit sebelum kuliah), jalankan dengan `PRESENSI_KETAT=1`.

## Tentang data contoh (perlu diketahui)

Versi publik ini sengaja memakai data yang sudah disamarkan:

- **Mahasiswa**: nama dipertahankan, tetapi NIM diganti nomor urut `0001`-`0040`.
- **Dosen**: hanya dosen Fakultas Ilmu Komputer, tanpa NIDN. Username dosen berupa nama (`nama.belakang`).
- **Jadwal**: hanya sekitar sepertiga kelas Fakultas Ilmu Komputer. Nama dosen dan mata kuliah mengikuti aslinya, tetapi **hari, jam, dan ruang diacak** dan tidak bentrok.
- **SKS** belum diisi (tampil `–`) sampai Admin mengisinya di menu Mata Kuliah.
- **Semester kelas** dihitung dari angkatan pada kode kelas (misalnya `23S1...` = semester 1 pada Ganjil 2023/2024).
- **Keanggotaan kelas**: mahasiswa otomatis masuk ke kelas dengan program studi dan semester yang sama
  (penyederhanaan untuk demo). Dosen/Admin dapat mengubahnya di menu **Mahasiswa di Kelas**.

## Tentang kurikulum

`data/matakuliah_ilkom.json` berisi mata kuliah semester 1-8 Fakultas Ilmu Komputer dari buku kurikulum (SKS, Teori/Praktikum, sifat).
Keterangan: 1T = 1 SKS Teori, 1P = 1 SKS Praktikum. Data ini **belum dimuat** karena belum diverifikasi. Setelah dicek, ubah
`TERAPKAN_SKS_KURIKULUM = True` di `core/config.py` lalu jalankan `python init_db.py --reset`. Kurikulum hanya melengkapi SKS dan
sifat; nama, semester, dan jadwal tidak diubah.

## Menjalankan tes

```bash
python -m unittest discover -s tests -t .
```

## Keterbatasan yang perlu diketahui

- Web Absen tidak memakai login (sesuai rancangan), jadi secara teknis mahasiswa bisa mengisi NIM temannya.
  Untuk penggunaan sungguhan, tambahkan kode presensi dari dosen.
- Server bawaan Flask (`debug=True`) hanya untuk belajar dan uji lokal, bukan untuk produksi.
