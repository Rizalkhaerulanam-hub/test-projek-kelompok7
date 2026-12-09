# Project Besar PBO

**Tema Aplikasi:** Sistem Peminjaman Buku di Perpustakaan

## Kelompok 7

1. Akhmad Nabil Khabibillah (60225003)
2. Irsyad Zaki Azhar (60225009)
3. Rizal Khaerul Anam (60225028)

---
# 📚 Sistem Perpustakaan Digital

https://perpustakaan-kelompok7.streamlit.app/

## UML Class Diagram

![UML Class Diagram](docs/uml/class-diagram.png)

## Mengaktifkan login anggota dan petugas

Jalankan perintah berikut dari folder proyek pada komputer atau server aplikasi.

1. Pasang dependensi dengan `python -m pip install -r requirements.txt`.
2. Buat akun petugas pertama dengan `python akses.py rina P001`. Ganti rina dan P001 sesuai identitas petugas. Ketik password minimal 12 karakter saat diminta, lalu ulangi. Untuk petugas tambahan, gunakan username dan ID lain.
3. Jalankan `python -m streamlit run app.py`, lalu masuk dengan username dan password tadi.
4. Di tab **Anggota**, tambahkan data anggota jika perlu. Buka **Kelola login anggota**, pilih anggota, isi username dan password, lalu klik **Buat akun anggota**. Bagikan kredensial secara pribadi. Untuk mengganti kredensial anggota, cabut login lama dan buat akun kembali untuk ID anggota yang sama.

Jika memperbarui instalasi lama, gunakan kembali berkas database perpustakaan yang sama. Jalankan perintah pembuatan akun dan aplikasi dengan lokasi database yang sama. Akun login lokal perlu dibuat untuk setiap pengguna lama. Username tidak membedakan huruf besar/kecil. Lima percobaan gagal mengunci login akun selama satu menit. Gunakan HTTPS jika aplikasi diakses lewat jaringan publik.

## Penyimpanan internal

Buku, anggota, dan transaksi tersimpan di `data/perpustakaan.sqlite3` pada komputer atau server yang menjalankan aplikasi. Folder dan database dibuat otomatis pada penggunaan pertama setelah login. Database baru diisi dengan data contoh. Seluruh sesi pada instalasi yang sama menggunakan berkas yang sama.

Gunakan direktori yang dapat ditulis dan tetap tersedia setelah restart atau deployment. Jika memakai container, pasang volume lokal persisten pada direktori data. Untuk memilih berkas lain, atur variabel lingkungan `PERPUSTAKAAN_DB_PATH` ke lokasi absolut berkas SQLite sebelum menjalankan aplikasi. Untuk mencadangkan, hentikan aplikasi lalu salin direktori data. Akun login disimpan di berkas SQLite yang sama. Data pada layanan lama memerlukan migrasi terpisah jika ingin digunakan kembali.
