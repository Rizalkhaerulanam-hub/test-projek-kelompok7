from pathlib import Path
from datetime import date, timedelta
import html
import psycopg

import streamlit as st

import database
import akses
from models.anggota import Anggota
from models.buku import Buku
from models.peminjaman import Peminjaman
from models.petugas import Petugas

KATEGORI = ["Umum", "Pemrograman", "Basis Data", "Jaringan", "Fiksi", "Sains"]

st.set_page_config(page_title="Perpustakaan", page_icon="📚", layout="wide")

WARNA_KATEGORI = {"Pemrograman": "#0F766E", "Basis Data": "#2F5D9B", "Jaringan": "#6D4C9F",
                  "Fiksi": "#B4532A", "Sains": "#4D7C0F", "Umum": "#64748B"}

st.markdown((Path(__file__).parent / "assets" / "tema.css").read_text(encoding="utf-8"),
            unsafe_allow_html=True)


def buat_petugas():
    return Petugas("koleksi", "Data perpustakaan", 0)


def init_data():
    """Petugas (penampung seluruh data) beserta data contoh."""
    petugas = buat_petugas()
    petugas.tambah_buku(Buku("B001", "Pemrograman Python", "Andi", 3, "Pemrograman"))
    petugas.tambah_buku(Buku("B002", "Basis Data", "Siti", 2, "Basis Data"))
    petugas.tambah_buku(Buku("B003", "Struktur Data", "Budi", 1, "Pemrograman"))
    petugas.tambah_anggota(Anggota("A001", "Nabil", 81234567890))
    petugas.tambah_anggota(Anggota("A002", "Zaki", 81234567891))
    petugas.tambah_anggota(Anggota("A003", "Rizal", 81234567892))
    return petugas


db = database.Database(database.lokasi_database())
if not db.lokasi:
    st.error("Isi DATABASE_URL di Secrets Streamlit untuk menyambungkan aplikasi ke Neon.")
    st.stop()
petugas = buat_petugas()
try:
    akses.siapkan(db)
    db.siapkan(init_data())
    akses.pasang_akun_awal(db)
    akun = akses.sesi(db, st.session_state.get("kunci_login"))
    if akun is None:
        with st.container(key="login_shell"):
            foto, formulir = st.columns([1.12, 1], gap="large", vertical_alignment="center")
            with db.sambung() as koneksi:
                jumlah_buku, jumlah_anggota, dipinjam = koneksi.execute(
                    "SELECT (SELECT COUNT(*) FROM buku), (SELECT COUNT(*) FROM anggota), "
                    "(SELECT COUNT(*) FROM peminjaman WHERE status='Dipinjam')"
                ).fetchone()
            foto.markdown(
                '<section class="portal-cover"><div class="isi-cover">'
                '<div class="brand-lock"><i class="book-mark" aria-hidden="true"></i>'
                '<div>Perpustakaan Digital<small>Ilmu Hari Ini, Masa Depan Esok</small></div></div>'
                '<div class="cover-text"><h1>Satu Langkah<br>Menuju <em>Dunia Ilmu</em></h1>'
                '<p>Jelajahi koleksi buku, kelola pinjaman, dan perpanjang masa baca Anda.</p></div>'
                f'<div class="cover-stats"><div><strong>{jumlah_buku}</strong><span>Judul buku</span></div>'
                f'<div><strong>{jumlah_anggota}</strong><span>Anggota</span></div>'
                f'<div><strong>{dipinjam}</strong><span>Sedang dipinjam</span></div></div></div>'
                '<div class="meja-baca" aria-hidden="true"></div></section>', unsafe_allow_html=True)
            with formulir:
                with st.container(key="kartu_akses"):
                    mendaftar = st.session_state.get("buka_pendaftaran", False)
                    st.markdown('<div class="ikon-masuk"><i class="book-mark" aria-hidden="true"></i></div>',
                                unsafe_allow_html=True)
                    st.header("Buat akun anggota" if mendaftar else "Selamat datang kembali")
                    st.caption("Daftarkan diri untuk mulai meminjam buku." if mendaftar
                               else "Masuk untuk mengakses sistem perpustakaan.")
                    if mendaftar:
                        with st.form("daftar_lokal"):
                            identitas, kontak = st.columns([1.1, 1])
                            nama = identitas.text_input("Nama lengkap", max_chars=100, placeholder="Nama Anda")
                            telepon = kontak.text_input("Nomor telepon", max_chars=15, placeholder="08…")
                            username = st.text_input("Username", max_chars=80)
                            sandi = st.text_input("Password", type="password", max_chars=256,
                                                 placeholder="Minimal 12 karakter", help="Gunakan sekurangnya 12 karakter.")
                            konfirmasi = st.text_input("Ulangi password", type="password", max_chars=256)
                            if st.form_submit_button("Daftar sebagai anggota", type="primary", use_container_width=True):
                                if sandi != konfirmasi:
                                    st.error("Kedua password belum sama.")
                                else:
                                    try:
                                        st.session_state.kunci_login = akses.daftar_anggota(db, nama, telepon, username, sandi)
                                        st.rerun()
                                    except ValueError as e:
                                        st.error(str(e))
                    else:
                        peran_masuk = st.segmented_control("Masuk sebagai", ["Petugas", "Anggota"], default="Petugas",
                                                          key="jenis_login", width="stretch", label_visibility="collapsed")
                        with st.form("login_lokal", clear_on_submit=True):
                            username = st.text_input("Username", max_chars=80, placeholder="Masukkan username")
                            password = st.text_input("Password", type="password", max_chars=256,
                                                     placeholder="Masukkan password")
                            if st.form_submit_button("Masuk", type="primary", use_container_width=True):
                                kunci = akses.masuk(db, username, password)
                                pemilik = akses.sesi(db, kunci) if kunci else None
                                if pemilik and peran_masuk and pemilik.peran == peran_masuk.lower():
                                    st.session_state.kunci_login = kunci
                                    st.rerun()
                                st.error("Login gagal. Periksa pilihan peran, username, dan password, atau coba lagi sebentar.")
                    st.divider()
                    if st.button("Kembali ke login" if mendaftar else "Buat akun anggota",
                                 use_container_width=True):
                        st.session_state.buka_pendaftaran = not mendaftar
                        st.rerun()
        st.stop()
    st.session_state.no_transaksi = db.muat(petugas)
except (OSError, psycopg.Error):
    st.error("Database Neon belum dapat diakses. Hubungi pengelola.")
    st.stop()


def simpan():
    try:
        db.simpan(petugas)
    except database.KonflikData:
        st.warning("Sesi lain telah memperbarui data. Muat ulang halaman dan ulangi tindakan Anda.")
        st.stop()
    except psycopg.IntegrityError as e:
        if e.diag.constraint_name == "fk_akun_anggota":
            st.error("Cabut login anggota sebelum menghapus data anggotanya.")
        else:
            st.error("Perubahan gagal disimpan karena konflik data.")
        st.stop()
    except (OSError, psycopg.Error):
        st.error("Perubahan gagal disimpan. Muat ulang halaman sebelum mencoba lagi.")
        st.stop()


def esc(teks):
    return html.escape(str(teks))


def kartu_buku(daftar, aksi=None, kolom=3):
    """Tampilkan katalog dengan ilustrasi sampul. aksi(buku) menggambar tombol di kartu."""
    if not daftar:
        st.info("Tidak ada buku yang cocok. Coba kata kunci lain atau pilih kategori Semua.")
        return
    for i, b in enumerate(daftar):
        if i % kolom == 0:
            grid = st.columns(kolom)
        with grid[i % kolom].container(border=True):
            warna = WARNA_KATEGORI.get(b.get_kategori(), WARNA_KATEGORI["Umum"])
            stok = b.get_stok()
            kelas = "habis" if stok == 0 else "tipis" if stok == 1 else ""
            pola = ("lingkar", "garis", "kotak")[sum(map(ord, b.get_id())) % 3]
            inisial = "".join(kata[0] for kata in b.get_judul().split()[:2]).upper()
            teks = "Stok habis" if stok == 0 else f"{stok} tersedia"
            st.markdown(
                f'<div class="sampul" style="--spine:{warna}">'
                f'<div class="sampul-art {pola}" aria-hidden="true"><span>{esc(inisial)}</span></div>'
                f'<div><div class="j">{esc(b.get_judul())}</div>'
                f'<div class="p">{esc(b.get_penulis())}</div>'
                f'<div class="k">{esc(b.get_kategori())}</div></div></div>'
                f'<div class="stok {kelas}">{teks}</div>', unsafe_allow_html=True)
            if aksi:
                aksi(b)


def status_tempo(p):
    sisa = p.sisa_hari()
    if sisa < 0:
        return "lewat", f"Terlambat {-sisa} hari"
    if sisa == 0:
        return "dekat", "Jatuh tempo hari ini"
    return ("dekat" if sisa <= 2 else "aman"), f"Sisa {sisa} hari"


def progres_pinjam(p):
    total = Peminjaman.LAMA_PINJAM + p.get_jumlah_perpanjang() * Peminjaman.LAMA_PERPANJANG
    persen = max(0, min(100, round((total - p.sisa_hari()) / total * 100)))
    kelas, teks = status_tempo(p)
    warna = {"aman": "#0F766E", "dekat": "#B45309", "lewat": "#B91C1C"}[kelas]
    return (f'<div class="tempo {kelas}">{teks}</div>'
            f'<div class="bar"><div style="width:{persen}%;background:{warna}"></div></div>'
            f'<div class="ket">Jatuh tempo {p.get_jatuh_tempo():%d %b %Y}</div>')


def pinjam(anggota, buku):
    st.session_state.no_transaksi += 1
    id_p = f"T{st.session_state.no_transaksi:03d}"
    try:
        p = anggota.pinjam_buku(buku, id_p)
        petugas.catat_transaksi(p)
        simpan()
        st.toast(f"Dipinjam. Kembalikan sebelum {p.get_jatuh_tempo():%d %b %Y}.", icon="✅")
        st.rerun()
    except ValueError as e:
        st.session_state.no_transaksi -= 1
        st.error(str(e))


def tabel_transaksi(daftar):
    if not daftar:
        st.info("Belum ada transaksi.")
        return
    st.dataframe([
        {"ID": p.get_id(), "Anggota": p.get_anggota().get_nama(), "Buku": p.get_buku().get_judul(),
         "Tgl Pinjam": str(p.get_tanggal_pinjam()), "Jatuh Tempo": str(p.get_jatuh_tempo()),
         "Tgl Kembali": str(p.get_tanggal_kembali() or "-"), "Perpanjang": p.get_jumlah_perpanjang(),
         "Status": "Terlambat" if p.terlambat() else p.get_status()}
        for p in daftar
    ], use_container_width=True, hide_index=True)


profil = petugas.cari_anggota(akun.id_lokal) if akun.peran == "anggota" else None
identitas = profil.get_nama() if profil else akun.id_lokal
st.sidebar.markdown("## :material/menu_book: Perpustakaan")
st.sidebar.caption(f"{akun.peran.capitalize()} · {identitas}")
if akun.peran == "petugas":
    halaman = st.sidebar.radio("Menu utama", ["Dashboard", "Data Buku", "Peminjaman", "Pengembalian", "Anggota", "Riwayat"],
                               key="halaman", label_visibility="collapsed")
else:
    halaman = "Ruang anggota"
st.markdown(f'<div class="portal-top"><strong>Perpustakaan Digital</strong><span>{esc(akun.peran.capitalize())} · {esc(identitas)}</span></div>'
            f'<h1 class="portal-title">{esc(halaman)}</h1>', unsafe_allow_html=True)
with st.sidebar.expander("Ganti password"):
    with st.form("ganti_sandi", clear_on_submit=True):
        lama = st.text_input("Password saat ini", type="password", max_chars=256)
        baru = st.text_input("Password baru", type="password", max_chars=256)
        if st.form_submit_button("Simpan password"):
            try:
                st.session_state.kunci_login = akses.ganti_password(db, st.session_state.kunci_login, lama, baru)
                st.success("Password berhasil diganti.")
            except ValueError as e:
                st.error(str(e))
if st.sidebar.button("Keluar"):
    st.session_state.clear()
    st.rerun()
with st.sidebar.expander("Aturan peminjaman"):
    st.write(f"- Maksimal {Anggota.BATAS_PINJAM} buku sekaligus\n"
             f"- Lama pinjam {Peminjaman.LAMA_PINJAM} hari\n"
             f"- Perpanjang {Peminjaman.BATAS_PERPANJANG} kali (+{Peminjaman.LAMA_PERPANJANG} hari)\n"
             f"- Denda Rp{Peminjaman.DENDA_PER_HARI:,} per hari terlambat")

if akun.peran == "petugas":
    semua = petugas.get_daftar_peminjaman()
    aktif = sorted((p for p in semua if p.get_status() == "Dipinjam"), key=lambda p: p.get_jatuh_tempo())
    buku_semua = petugas.get_daftar_buku()
    anggota_semua = petugas.get_daftar_anggota()
    if halaman in ("Dashboard", "Peminjaman"):
        ringkasan = [
            ("Total judul buku", len(buku_semua), "▤", "biru"),
            ("Total anggota", len(anggota_semua), "♟", "hijau"),
            ("Sedang dipinjam", len(aktif), "→", "jingga"),
            ("Terlambat", sum(p.terlambat() for p in aktif), "◷", "ungu"),
        ]
        kartu = "".join(f'<div class="angka"><span aria-hidden="true" class="simbol {warna}">{ikon}</span>'
                        f'<div><strong>{jumlah}</strong><small>{label}</small></div></div>'
                        for label, jumlah, ikon, warna in ringkasan)
        st.markdown(f'<section class="ringkasan">{kartu}</section>', unsafe_allow_html=True)
        utama, samping = st.columns([2, 1])
        with utama:
            if halaman == "Peminjaman":
                with st.container(border=True, key="form_pinjam_panel"):
                    st.subheader("Form peminjaman buku")
                    pilihan = [b for b in buku_semua if b.tersedia()]
                    if anggota_semua and pilihan:
                        with st.form("sirkulasi"):
                            pilih_anggota, pilih_buku = st.columns(2)
                            a = pilih_anggota.selectbox("Pilih anggota", anggota_semua,
                                             format_func=lambda a: f"{a.get_nama()} · {a.get_id()}")
                            b = pilih_buku.selectbox("Pilih buku", pilihan,
                                             format_func=lambda b: f"{b.get_judul()} · {b.get_id()}")
                            tempo = date.today() + timedelta(days=Peminjaman.LAMA_PINJAM)
                            st.caption(f"Tanggal pinjam {date.today():%d/%m/%Y} · Jatuh tempo {tempo:%d/%m/%Y}")
                            if st.form_submit_button("Simpan peminjaman", type="primary"):
                                pinjam(a, b)
                    else:
                        st.info("Tambahkan anggota dan buku yang tersedia untuk memulai peminjaman.")
            with st.container(border=True, key="panel_daftar"):
                st.subheader("Daftar peminjaman aktif")
                kata = st.text_input("Cari pinjaman", placeholder="Kode, nama anggota, atau judul buku").strip().casefold()
                hasil = [p for p in aktif if kata in " ".join((p.get_id(), p.get_anggota().get_nama(),
                                                                p.get_buku().get_judul())).casefold()]
                if hasil:
                    tabel_transaksi(hasil)
                else:
                    st.caption("Tidak ada pinjaman yang cocok." if kata else "Belum ada peminjaman aktif.")
        with samping:
            with st.container(border=True, key="panel_aktivitas"):
                st.subheader("Aktivitas terbaru")
                urutan = sorted(semua, key=lambda p: (p.get_tanggal_kembali() or p.get_tanggal_pinjam(), p.get_id()), reverse=True)
                for p in urutan[:5]:
                    kembali = p.get_tanggal_kembali()
                    aksi = "mengembalikan" if kembali else "meminjam"
                    st.markdown(f'<div class="aktivitas"><b>{esc(p.get_anggota().get_nama())}</b> {aksi} '
                                f'{esc(p.get_buku().get_judul())}<small>{kembali or p.get_tanggal_pinjam():%d/%m/%Y}</small></div>',
                                unsafe_allow_html=True)
                if not urutan:
                    st.caption("Aktivitas akan muncul setelah transaksi pertama.")
            with st.container(border=True, key="panel_aturan"):
                st.subheader("Informasi peminjaman")
                st.write(f"Kuota · {Anggota.BATAS_PINJAM} buku per anggota")
                st.write(f"Durasi · {Peminjaman.LAMA_PINJAM} hari")
                st.write(f"Perpanjangan · {Peminjaman.BATAS_PERPANJANG} kali, {Peminjaman.LAMA_PERPANJANG} hari")
                st.write(f"Denda · Rp{Peminjaman.DENDA_PER_HARI:,} per hari".replace(",", "."))
    elif halaman == "Pengembalian":
        with st.container(border=True):
            st.subheader("Catat pengembalian")
            if aktif:
                with st.form("form_kembali"):
                    p = st.selectbox("Pinjaman aktif", aktif, format_func=lambda x:
                                     f"{x.get_id()} · {x.get_anggota().get_nama()} · {x.get_buku().get_judul()}")
                    if st.form_submit_button("Simpan pengembalian", type="primary"):
                        denda = p.get_anggota().kembalikan_buku(p)
                        simpan()
                        st.session_state.konfirmasi_kembali = f"{p.get_id()} dikembalikan. Denda Rp{denda:,}."
                        st.rerun()
            else:
                st.caption("Belum ada buku yang perlu dikembalikan.")
            if st.session_state.get("konfirmasi_kembali"):
                st.success(st.session_state.pop("konfirmasi_kembali"))
    elif halaman == "Data Buku":
        with st.expander("Tambah buku"):
            with st.form("form_tambah_buku", clear_on_submit=True):
                c1, c2 = st.columns(2)
                id_b = c1.text_input("ID Buku")
                judul = c2.text_input("Judul")
                penulis = c1.text_input("Penulis")
                kategori = c2.selectbox("Kategori", KATEGORI)
                stok = st.number_input("Stok", min_value=0, step=1)
                if st.form_submit_button("Tambah Buku", type="primary"):
                    if not (id_b.strip() and judul.strip() and penulis.strip()):
                        st.warning("ID, judul, dan penulis tidak boleh kosong.")
                    elif petugas.tambah_buku(Buku(id_b.strip(), judul.strip(), penulis.strip(),
                                                  int(stok), kategori)):
                        simpan()
                        st.toast("Buku berhasil ditambahkan.", icon="✅")
                        st.rerun()
                    else:
                        st.error("ID buku sudah terdaftar.")

        cari = st.text_input("Cari buku", placeholder="ID, judul buku, atau penulis").casefold().strip()
        daftar = [b for b in buku_semua if cari in " ".join((b.get_id(), b.get_judul(), b.get_penulis())).casefold()]
        st.caption(f"{len(daftar)} judul")
        if daftar:
            st.dataframe([{"ID Buku": b.get_id(), "Judul buku": b.get_judul(), "Penulis": b.get_penulis(),
                           "Kategori": b.get_kategori(), "Stok tersedia": b.get_stok()} for b in daftar],
                         hide_index=True, use_container_width=True)
        else:
            st.info("Tidak ada buku yang cocok.")
        if daftar:
            with st.expander("Ubah atau hapus buku"):
                pilih = st.selectbox("Pilih buku", [b.get_id() for b in daftar], key="ub_pilih",
                                     format_func=lambda i: f"{i} - {petugas.cari_buku(i).get_judul()}")
                buku = petugas.cari_buku(pilih)
                judul_u = st.text_input("Judul", buku.get_judul(), key=f"ub_judul_{pilih}")
                penulis_u = st.text_input("Penulis", buku.get_penulis(), key=f"ub_penulis_{pilih}")
                stok_u = st.number_input("Stok", min_value=0, step=1, value=buku.get_stok(),
                                         key=f"ub_stok_{pilih}")
                kiri, kanan = st.columns(2)
                if kiri.button("Simpan Perubahan", type="primary", use_container_width=True):
                    if petugas.ubah_buku(pilih, judul_u.strip(), penulis_u.strip(), int(stok_u)):
                        simpan()
                        st.toast("Data buku diubah.", icon="✅")
                        st.rerun()
                    else:
                        st.error("Gagal mengubah buku.")
                if kanan.button("Hapus Buku", use_container_width=True):
                    if petugas.hapus_buku(pilih):
                        simpan()
                        st.toast("Buku dihapus.", icon="🗑️")
                        st.rerun()
                    else:
                        st.error("Buku tidak bisa dihapus (masih dipinjam).")

    elif halaman == "Anggota":
        st.subheader("Daftar anggota")
        st.dataframe([
            {"ID": a.get_id(), "Nama": a.get_nama(), "No Telepon": a.get_no_telepon(),
             "Sedang Dipinjam": f"{a.get_jumlah_pinjam()}/{Anggota.BATAS_PINJAM}",
             "Status": "Ada keterlambatan" if a.punya_keterlambatan() else "Baik"}
            for a in petugas.get_daftar_anggota()
        ], use_container_width=True, hide_index=True)
        with st.expander("Tambah anggota"):
            with st.form("form_tambah_anggota", clear_on_submit=True):
                id_a = st.text_input("ID Anggota")
                nama = st.text_input("Nama")
                telp = st.number_input("No Telepon", min_value=0, step=1)
                if st.form_submit_button("Tambah Anggota", type="primary"):
                    if not (id_a.strip() and nama.strip()):
                        st.warning("ID dan nama tidak boleh kosong.")
                    elif petugas.tambah_anggota(Anggota(id_a.strip(), nama.strip(), int(telp))):
                        simpan()
                        st.toast("Anggota berhasil ditambahkan.", icon="✅")
                        st.rerun()
                    else:
                        st.error("ID anggota sudah terdaftar.")
        daftar_a = petugas.get_daftar_anggota()
        if daftar_a:
            with st.expander("Kelola login anggota"):
                with st.form("login_anggota", clear_on_submit=True):
                    sasaran = st.selectbox("Akun untuk anggota", [a.get_id() for a in daftar_a],
                                           format_func=lambda i: f"{i} - {petugas.cari_anggota(i).get_nama()}")
                    nama_login = st.text_input("Username anggota", max_chars=80)
                    sandi_baru = st.text_input("Password anggota", type="password", max_chars=256)
                    if st.form_submit_button("Buat akun anggota"):
                        try:
                            akses.buat(db, "anggota", sasaran, nama_login, sandi_baru)
                            st.success("Akun anggota berhasil dibuat.")
                        except ValueError as e:
                            st.error(str(e))
                    if st.form_submit_button("Cabut login anggota"):
                        if akses.cabut_anggota(db, sasaran):
                            st.success("Login anggota telah dicabut.")
                        else:
                            st.info("Anggota ini belum memiliki akun.")
            with st.expander("Hapus anggota"):
                hapus_id = st.selectbox("Pilih anggota", [a.get_id() for a in daftar_a], key="ha_pilih",
                                        format_func=lambda i: f"{i} - {petugas.cari_anggota(i).get_nama()}")
                if st.button("Hapus Anggota"):
                    if petugas.hapus_anggota(hapus_id):
                        simpan()
                        st.toast("Anggota dihapus.", icon="🗑️")
                        st.rerun()
                    else:
                        st.error("Anggota tidak bisa dihapus (masih punya pinjaman aktif).")

    elif halaman == "Riwayat":
        tabel_transaksi(petugas.get_daftar_peminjaman())

else:
    anggota = petugas.cari_anggota(akun.id_lokal)
    if anggota is None:
        st.error("Data anggota untuk akun ini belum tersedia. Hubungi petugas.")
        st.stop()
    aktif = anggota.get_pinjaman_aktif()

    m = st.columns(3)
    m[0].metric("Sedang dipinjam", f"{anggota.get_jumlah_pinjam()}/{Anggota.BATAS_PINJAM}")
    m[1].metric("Sisa kuota", Anggota.BATAS_PINJAM - anggota.get_jumlah_pinjam())
    m[2].metric("Estimasi denda", f"Rp{sum(p.denda_berjalan() for p in aktif):,}")
    if anggota.punya_keterlambatan():
        st.warning("Ada buku yang terlambat. Kembalikan dulu sebelum meminjam lagi.")

    tab = st.tabs(["Katalog", "Pinjaman saya", "Riwayat"])

    with tab[0]:
        st.subheader("Jelajahi koleksi")
        f1, f2 = st.columns([2, 1])
        kata = f1.text_input("Cari buku", placeholder="Judul atau nama penulis")
        kat = f2.selectbox("Kategori", ["Semua"] + sorted({b.get_kategori() for b in petugas.get_daftar_buku()}))
        hasil = [b for b in anggota.cari_buku(petugas.get_daftar_buku(), kata)
                 if kat == "Semua" or b.get_kategori() == kat]

        st.caption(f"{len(hasil)} judul ditemukan")

        def tombol_pinjam(b):
            if st.button("Pinjam", key=f"pinjam_{b.get_id()}", type="primary",
                         disabled=not b.tersedia(), use_container_width=True):
                pinjam(anggota, b)

        kartu_buku(hasil, tombol_pinjam)

    with tab[1]:
        if not aktif:
            st.info("Belum ada buku yang Anda pinjam. Buka Katalog untuk memilih buku.")
        for p in aktif:
            with st.container(border=True):
                kiri, tengah, kanan = st.columns([3, 3, 2])
                warna = WARNA_KATEGORI.get(p.get_buku().get_kategori(), WARNA_KATEGORI["Umum"])
                kiri.markdown(f'<div class="buku" style="--spine:{warna}"><div class="j">'
                              f'{esc(p.get_buku().get_judul())}</div><div class="p">'
                              f'{esc(p.get_buku().get_penulis())}</div><div class="k">'
                              f'Transaksi {p.get_id()}</div></div>', unsafe_allow_html=True)
                tengah.markdown(progres_pinjam(p), unsafe_allow_html=True)
                with kanan:
                    if st.button("Perpanjang", key=f"pj_{p.get_id()}", disabled=not p.bisa_diperpanjang(),
                                 use_container_width=True):
                        try:
                            baru = anggota.perpanjang_buku(p)
                            simpan()
                            st.toast(f"Diperpanjang sampai {baru:%d %b %Y}.", icon="🔁")
                            st.rerun()
                        except ValueError as e:
                            st.error(str(e))
                    if st.button("Kembalikan", key=f"kb_{p.get_id()}", type="primary",
                                 use_container_width=True):
                        denda = anggota.kembalikan_buku(p)
                        simpan()
                        st.session_state.pesan = (f"Dikembalikan. Denda keterlambatan Rp{denda:,}." if denda
                                                  else "Dikembalikan tepat waktu. Terima kasih!")
                        st.rerun()
        if st.session_state.get("pesan"):
            st.success(st.session_state.pop("pesan"))

    with tab[2]:
        tabel_transaksi([p for p in petugas.get_daftar_peminjaman() if p.get_anggota() is anggota])
