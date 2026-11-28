# Panduan upload proyek ke GitHub (dari awal)

Proyek: folder `presensi-amikom`. Ikuti urutan ini. Contoh memakai username `USERNAME`; ganti dengan username GitHub Anda.

## A. Buat repository baru di GitHub

1. Masuk ke https://github.com, klik tanda **+** di kanan atas, pilih **New repository**.
2. Isi:
   - **Repository name**: `presensi-amikom`
   - **Description**: `Presensi Mahasiswa Pertukaran Universitas Amikom Yogyakarta (Flask), tugas Pemrograman Web`
   - Pilih **Public** (agar bisa dilihat sebagai portofolio).
   - **Jangan** centang *Add a README*, *.gitignore*, atau *license*. Semuanya sudah ada di proyek.
3. Klik **Create repository**. Biarkan halaman itu terbuka; alamat repository ada di sana:
   `https://github.com/USERNAME/presensi-amikom.git`

## B. Siapkan folder proyek di komputer

4. Pastikan di dalam folder proyek ada file `.gitignore` (sudah disediakan). File ini mencegah folder `venv`/`FlaskEnv`,
   `__pycache__`, dan database `instance/` ikut ter-upload.
   Jika folder `FlaskEnv` atau `venv` ada di dalam proyek, **tidak perlu dihapus**, cukup pastikan namanya tercantum di `.gitignore`.
5. Pasang Git jika belum ada (https://git-scm.com/downloads), lalu cek: `git --version`

## C. Upload dengan Git (terminal / CMD / PowerShell)

Buka terminal **di dalam folder proyek**:

```bash
cd presensi-amikom

# Sekali saja per komputer: perkenalkan diri ke Git
git config --global user.name "Nama Anda"
git config --global user.email "email-github-anda@contoh.com"

# 1. Jadikan folder ini repository Git
git init

# 2. Pilih semua file untuk dicatat (yang ada di .gitignore otomatis dilewati)
git add .

# 3. Cek dulu: pastikan TIDAK ada venv/, FlaskEnv/, instance/ di daftar
git status

# 4. Simpan sebagai commit pertama
git commit -m "Upload proyek presensi Pemrograman Web"

# 5. Beri nama cabang utama "main"
git branch -M main

# 6. Hubungkan ke repository di GitHub
git remote add origin https://github.com/USERNAME/presensi-amikom.git

# 7. Kirim ke GitHub
git push -u origin main
```

Saat `git push`, GitHub meminta login. Pilih **Sign in with your browser** pada jendela yang muncul. Jika diminta
kata sandi di terminal, pakai **Personal Access Token** (GitHub > Settings > Developer settings > Personal access tokens),
bukan kata sandi akun.

Selesai: muat ulang halaman repository di GitHub, semua file akan tampil dan `README.md` ditampilkan di bawahnya.

## D. Jika ada kendala

| Pesan / masalah | Penyebab dan solusi |
|---|---|
| `remote origin already exists` | Sudah pernah `remote add`. Jalankan `git remote set-url origin https://github.com/USERNAME/presensi-amikom.git` |
| `failed to push ... rejected` | Repository GitHub tidak kosong (mungkin tercentang README). Jalankan `git pull origin main --allow-unrelated-histories`, lalu `git push -u origin main` |
| `git status` menampilkan `venv/` atau `FlaskEnv/` | `.gitignore` belum terbaca. Jalankan `git rm -r --cached venv FlaskEnv`, lalu `git add .` dan `git commit` lagi |
| `nothing to commit` | Belum ada perubahan baru. Itu normal |

## E. Mengubah proyek di kemudian hari

```bash
git add .
git commit -m "Jelaskan perubahan Anda"
git push
```

## F. Catatan penting

- GitHub **hanya menyimpan kode**. Flask dan database tidak bisa dijalankan di GitHub atau GitHub Pages.
  Orang yang mengunduh proyek menjalankannya sendiri sesuai `README.md` (virtual environment, `pip install -r requirements.txt`, `python run_all.py`).
- Sebelum mengunggah, ganti kata sandi akun contoh (`admin123`, `dosen123`) di `data/data_awal.json` jika proyek akan dipakai sungguhan.
- Versi ini memakai **data contoh** (NIM diganti nomor urut, tanpa NIDN, jadwal sebagian dan diacak), jadi aman untuk repository **Public**. Jangan menambahkan data asli (NIM, NIDN, jadwal lengkap) ke repository publik.
- Jangan pernah meng-upload file `instance/secret.key` atau database; keduanya sudah masuk `.gitignore`.
