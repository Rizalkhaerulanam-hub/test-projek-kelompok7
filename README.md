# Project Besar PBO

**Tema Aplikasi:** Sistem Peminjaman Buku di Perpustakaan

## Kelompok 7

1. Akhmad Nabil Khabibillah (60225003)
2. Irsyad Zaki Azhar (60225009)
3. Rizal Khaerul Anam (60225028)

---
# 📚 Sistem Perpustakaan Digital

## UML Class Diagram

![UML Class Diagram](docs/uml/class-diagram.png)

## Menyiapkan Neon dan akun petugas

1. Dari panel **Connect** proyek Neon, salin connection string PostgreSQL untuk database dan role aplikasi. Gunakan role yang dapat membuat tabel di skema aplikasi. Gunakan database khusus proyek ini. Pertahankan parameter TLS pada URL dari Neon.
2. Di komputer Anda, buka folder yang berisi app.py. Salin `.streamlit/secrets.toml.example` menjadi `.streamlit/secrets.toml`, lalu ganti contoh DATABASE_URL dengan URL asli. Sebagai alternatif, atur variabel lingkungan DATABASE_URL. Variabel lingkungan diprioritaskan.
3. Pasang dependensi dengan `python -m pip install -r requirements.txt`, lalu jalankan `python -m streamlit run app.py` untuk uji lokal. Saat aplikasi pertama kali tersambung, tabel dan akun awal dibuat otomatis. Langkah yang sama berjalan pada deployment Streamlit Cloud.

### Akun awal

Username admin memperoleh akses petugas. Username nabil, zaki, dan rizal memperoleh akses anggota untuk A001, A002, dan A003. Password awal diberikan bersama paket. Sebelum menggunakan data sungguhan, masuk ke masing-masing akun dan pilih **Ganti password** di sidebar. Pemasangan berjalan sekali per database. Akun yang dicabut atau password yang diganti tidak dipulihkan saat aplikasi dimulai ulang. Pada database yang sudah digunakan, akun dan profil yang berbenturan dipertahankan. Petugas dapat mengatur akses anggota melalui tab **Anggota**.

## Deploy di Streamlit Community Cloud

1. Unggah isi proyek ke GitHub dengan app.py, requirements.txt, models/, tests/ dan .streamlit/config.toml pada posisi seperti dalam paket. Simpan hanya contoh konfigurasi rahasia di GitHub. File secrets.toml asli dan database lokal harus tetap di luar repositori.
2. Di Streamlit Community Cloud, pilih **Create app**, repositori, branch yang dipakai, dan **Main file path** `app.py`.
3. Di **Advanced settings → Secrets**, masukkan DATABASE_URL dengan format yang sama seperti pada contoh. Gunakan URL untuk database perpustakaan. Pilih Python 3.12 lalu klik **Deploy**.
4. Setelah aplikasi terbuka, masuk sebagai petugas. Untuk memperbarui deployment lama, arahkan ke branch dan file yang benar lalu perbarui Secrets.

Data buku, anggota, akun login, dan transaksi tersimpan di Neon. Login memakai username/password aplikasi. Data SQLite dari versi sebelumnya memerlukan migrasi terpisah sebelum dapat digunakan di Neon.

## Pengujian

Jalankan `python -m unittest discover -q`. Untuk menjalankan juga tes akses dan penyimpanan, tetapkan TEST_DATABASE_URL ke koneksi PostgreSQL langsung khusus pengujian. Tes membuat dan menghapus skema sementara pada database itu.

Foto rak buku pada portal dan dasbor bersumber dari [Unsplash](https://images.unsplash.com/photo-1507842217343-583bb7270b66). Foto disertakan dalam folder static.

### Pendaftaran mandiri

Pilih **Buat akun anggota** di halaman masuk. Isi nama, nomor telepon, username, dan password minimal 12 karakter. Setelah pendaftaran berhasil, aplikasi membuka ruang anggota. ID anggota dibuat otomatis. Akun petugas dikelola secara terpisah.

Foto pada halaman akses: [koleksi buku, Unsplash](https://images.unsplash.com/photo-1521587760476-6c12a4b040da).

Pada halaman masuk, pilih **Petugas** untuk username admin atau **Anggota** untuk akun anggota, kemudian isi username dan password.
