import html
import sqlite3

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

st.markdown("""
<style>
[data-testid="stMainBlockContainer"] {max-width: 1120px; padding-top: 4rem;}
.judul-situs {font: 700 clamp(1.7rem, 4vw, 2.55rem)/1.1 Georgia, serif; color: #183c36; margin: 0;}
.sub-situs {color: #445952; margin: .4rem 0 .7rem;}
[data-testid="stMetric"] {background: #fff; border: 1px solid #dce4dc; border-radius: 10px; padding: .5rem .8rem;}
.sampul {display: grid; grid-template-columns: 5.25rem minmax(0, 1fr); align-items: center; gap: .9rem;}
.sampul-art {background-color: var(--spine); width: 5.25rem; height: 7rem; border-radius: 2px 6px 6px 2px;
    box-shadow: inset 4px 0 #0003, inset 6px 0 #ffffff55, 2px 3px 0 #d7d8cc;
    background-image: repeating-radial-gradient(circle at 100% 100%, transparent 0 8px, #ffffff44 9px 10px, transparent 11px 17px);}
.sampul-art.garis {background-image: repeating-linear-gradient(135deg, transparent 0 12px, #ffffff55 13px 15px, transparent 16px 24px);}
.sampul-art.kotak {background-image: linear-gradient(90deg, #ffffff44 1px, transparent 1px), linear-gradient(#ffffff44 1px, transparent 1px);background-size: 15px 15px;}
.sampul-art span {display: block; margin: .8rem .65rem; color: white; font: 700 1.25rem/1.1 Georgia, serif;}
.sampul .j {font: 700 1.15rem/1.25 Georgia, serif; color: #203a35; overflow-wrap: anywhere;}
.sampul .p {color: #42534f; overflow-wrap: anywhere;}
.sampul .k {color: #4c5e58; font-size: .8rem; margin-top: .4rem;}
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] {padding: 3.75rem 1rem 2rem;}
  [data-testid="stHorizontalBlock"]:has(.sampul) {flex-direction: column;}
  [data-testid="stHorizontalBlock"]:has(.sampul) > [data-testid="stColumn"] {width: 100%; flex: 1 1 auto; min-width: 0;}
  .stTabs [role="tablist"] {gap: .25rem;}
  .stTabs [role="tab"] {padding-inline: .45rem; min-height: 44px;}
  [data-testid="stButton"] button {min-height: 44px;}
  .sampul {grid-template-columns: 4.5rem minmax(0,1fr);}
  .sampul-art {width: 4.5rem; height: 6rem;}
}
.buku {border-left: 6px solid var(--spine); padding: .15rem 0 .15rem .8rem; min-height: 5.2rem;}
.buku .j {font-family: 'Fraunces', serif; font-weight: 600; font-size: 1.08rem; line-height: 1.25; color: #1B2A41;}
.buku .p {color: #5B6B82; font-size: .86rem; margin-top: .15rem;}
.buku .k {color: var(--spine); font-size: .82rem; font-weight: 600; margin-top: .1rem;}
.stok {font-size: .84rem; margin: .35rem 0 .1rem; color: #1B2A41;}
.stok .titik {letter-spacing: 2px; color: #0F766E;}
.stok.habis, .stok.habis .titik {color: #B91C1C;}
.stok.tipis .titik {color: #B45309;}
.bar {height: 8px; background: #E3E7ED; border-radius: 99px; overflow: hidden; margin: .5rem 0 .3rem;}
.bar > div {height: 100%; border-radius: 99px;}
.tempo {font-size: .88rem; font-weight: 600;}
.ket {color: #5B6B82; font-size: .82rem;}
.aman {color: #0F766E;} .dekat {color: #B45309;} .lewat {color: #B91C1C;}
.stButton > button {border-radius: 8px; font-weight: 600;}
.stTabs [data-baseweb="tab"] {font-weight: 600;}
</style>
""", unsafe_allow_html=True)


def buat_petugas():
    return Petugas("koleksi", "Data perpustakaan", 0)


def init_data():
    """Petugas (penampung seluruh data) beserta data contoh."""
    petugas = buat_petugas()
    petugas.tambah_buku(Buku("B001", "Pemrograman Python", "Andi", 3, "Pemrograman"))
    petugas.tambah_buku(Buku("B002", "Basis Data", "Siti", 2, "Basis Data"))
    petugas.tambah_buku(Buku("B003", "Struktur Data", "Budi", 1, "Pemrograman"))
    petugas.tambah_anggota(Anggota("A001", "Akhmad", 81234567890))
    petugas.tambah_anggota(Anggota("A002", "Irsyad", 81234567891))
    petugas.tambah_anggota(Anggota("A003", "Rizal", 81234567892))
    return petugas


db = database.Database(database.lokasi_database())
petugas = buat_petugas()
try:
    akses.siapkan(db)
    akun = akses.sesi(db, st.session_state.get("kunci_login"))
    if akun is None:
        st.title("Perpustakaan")
        with st.form("login_lokal", clear_on_submit=True):
            username = st.text_input("Username", max_chars=80)
            password = st.text_input("Password", type="password", max_chars=256)
            if st.form_submit_button("Masuk", type="primary"):
                kunci = akses.masuk(db, username, password)
                if kunci:
                    st.session_state.kunci_login = kunci
                    st.rerun()
                st.error("Login gagal. Periksa username dan password, atau coba lagi sebentar.")
        st.stop()
    if st.sidebar.button("Keluar"):
        st.session_state.clear()
        st.rerun()
    db.siapkan(init_data())
    st.session_state.no_transaksi = db.muat(petugas)
except (OSError, sqlite3.Error):
    st.error("Penyimpanan internal tidak dapat dibuka. Hubungi pengelola.")
    st.stop()


def simpan():
    try:
        db.simpan(petugas)
    except database.KonflikData:
        st.warning("Sesi lain telah memperbarui data. Muat ulang halaman dan ulangi tindakan Anda.")
        st.stop()
    except sqlite3.IntegrityError as e:
        if str(e) == "anggota_masih_punya_akun":
            st.error("Cabut login anggota sebelum menghapus data anggotanya.")
        else:
            st.error("Perubahan gagal disimpan karena konflik data.")
        st.stop()
    except (OSError, sqlite3.Error):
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


st.markdown('<h1 class="judul-situs">Perpustakaan</h1>'
            f'<p class="sub-situs">{esc(akun.peran.capitalize())} · {esc(akun.id_lokal)}</p>',
            unsafe_allow_html=True)

st.sidebar.text(f"{akun.peran.capitalize()} · {akun.id_lokal}")
with st.sidebar.expander("Aturan peminjaman"):
    st.write(f"- Maksimal {Anggota.BATAS_PINJAM} buku sekaligus\n"
             f"- Lama pinjam {Peminjaman.LAMA_PINJAM} hari\n"
             f"- Perpanjang {Peminjaman.BATAS_PERPANJANG} kali (+{Peminjaman.LAMA_PERPANJANG} hari)\n"
             f"- Denda Rp{Peminjaman.DENDA_PER_HARI:,} per hari terlambat")

if akun.peran == "petugas":
    semua = petugas.get_daftar_peminjaman()
    m = st.columns(4)
    m[0].metric("Judul buku", len(petugas.get_daftar_buku()))
    m[1].metric("Anggota", len(petugas.get_daftar_anggota()))
    m[2].metric("Sedang dipinjam", sum(p.get_status() == "Dipinjam" for p in semua))
    m[3].metric("Terlambat", sum(p.terlambat() for p in semua))

    menu = st.tabs(["Buku", "Anggota", "Transaksi"])

    with menu[0]:
        kartu_buku(petugas.get_daftar_buku())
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

        daftar = petugas.get_daftar_buku()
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

    with menu[1]:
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

    with menu[2]:
        tabel_transaksi(petugas.get_daftar_peminjaman())

else:
    anggota = petugas.cari_anggota(akun.id_lokal)
    if anggota is None:
        st.error("Data anggota untuk akun ini belum tersedia. Hubungi petugas.")
        st.stop()
    aktif = anggota.get_pinjaman_aktif()

    tab = st.tabs(["Katalog", "Pinjaman saya", "Riwayat"])

    with tab[0]:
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
        m = st.columns(3)
        m[0].metric("Sedang dipinjam", f"{anggota.get_jumlah_pinjam()}/{Anggota.BATAS_PINJAM}")
        m[1].metric("Sisa kuota", Anggota.BATAS_PINJAM - anggota.get_jumlah_pinjam())
        m[2].metric("Estimasi denda", f"Rp{sum(p.denda_berjalan() for p in aktif):,}")
        if anggota.punya_keterlambatan():
            st.warning("Ada buku yang terlambat. Kembalikan dulu sebelum meminjam lagi.")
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
