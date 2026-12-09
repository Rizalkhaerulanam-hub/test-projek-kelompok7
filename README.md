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

Aplikasi memakai OpenID Connect (OIDC). Setiap orang masuk dengan akun penyedia identitasnya. Pengelola menetapkan peran di konfigurasi server. Untuk anggota, ID lokal harus sama persis dengan ID pada daftar anggota perpustakaan.

1. Daftarkan aplikasi web pada penyedia OIDC. Daftarkan callback `http://localhost:8501/oauth2callback` untuk lokal, atau URL HTTPS aplikasi diikuti `/oauth2callback` untuk deployment.
2. Tambahkan konfigurasi berikut ke `.streamlit/secrets.toml` atau panel Secrets Streamlit. Ganti seluruh nilai contoh dengan nilai milik instalasi Anda. Buat cookie_secret acak, misalnya dengan `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
3. Ambil issuer dan subjek akun dari penyedia identitas. Issuer harus sama persis dengan klaim `iss`, dan kunci setiap entri akun harus berupa nilai `sub` untuk aplikasi ini. Berikan satu ID per orang. Akses anggota baru aktif setelah data anggotanya tersedia. Untuk mencabut akses, hapus entri akun dan muat ulang konfigurasi. Cabut pemetaan lama sebelum menghapus anggota atau memakai kembali ID.
4. Jalankan `python -m pip install -r requirements.txt`, lalu `python -m streamlit run app.py`. Gunakan tombol **Masuk**. Konfigurasi sebenarnya harus tetap privat.

```toml
[auth]
redirect_uri = "http://localhost:8501/oauth2callback"
cookie_secret = "GANTI_DENGAN_NILAI_ACAK"
client_id = "CLIENT_ID"
client_secret = "CLIENT_SECRET"
server_metadata_url = "https://id.example.org/.well-known/openid-configuration"

[akses]
issuer = "https://id.example.org"

[akses.akun."SUBJEK_ANGGOTA"]
peran = "anggota"
id = "A001"

[akses.akun."SUBJEK_PETUGAS"]
peran = "petugas"
id = "P001"
```


## Penyimpanan internal

Buku, anggota, dan transaksi tersimpan di `data/perpustakaan.sqlite3` pada komputer atau server yang menjalankan aplikasi. Folder dan database dibuat otomatis pada penggunaan pertama setelah login. Database baru diisi dengan data contoh. Seluruh sesi pada instalasi yang sama menggunakan berkas yang sama.

Gunakan direktori yang dapat ditulis dan tetap tersedia setelah restart atau deployment. Jika memakai container, pasang volume lokal persisten pada direktori data. Untuk memilih berkas lain, atur variabel lingkungan `PERPUSTAKAAN_DB_PATH` ke lokasi absolut berkas SQLite sebelum menjalankan aplikasi. Untuk mencadangkan, hentikan aplikasi lalu salin direktori data. Konfigurasi OIDC tetap digunakan untuk login. Data pada layanan lama memerlukan migrasi terpisah jika ingin digunakan kembali.
