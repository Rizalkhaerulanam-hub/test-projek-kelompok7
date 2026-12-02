import streamlit as st

from models.anggota import Anggota
from models.buku import Buku
from models.peminjaman import Peminjaman
from models.petugas import Petugas

KATEGORI = ["Umum", "Pemrograman", "Basis Data", "Jaringan", "Fiksi", "Sains"]

st.set_page_config(page_title="Perpustakaan Digital", page_icon="📚", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1100px;}
.hero {background: linear-gradient(135deg, #1f4e79, #2e86ab); color: #fff;
       padding: 1.4rem 1.6rem; border-radius: 16px; margin-bottom: 1.2rem;}
.hero h1 {margin: 0; font-size: 1.8rem; color: #fff;}
.hero p {margin: .2rem 0 0; opacity: .9;}
.badge {display: inline-block; padding: 2px 10px; border-radius: 999px;
        font-size: .75rem; font-weight: 600; color: #fff;}
.ok {background: #2e9e5b;} .warn {background: #e08a00;} .bad {background: #d64545;}
.muted {color: #6b7280; font-size: .85rem;}
.judul {font-weight: 700; font-size: 1.05rem; margin: .3rem 0 0;}
</style>
""", unsafe_allow_html=True)


def init_data():
    """Buat satu Petugas (penampung seluruh data) beserta data contoh."""
    petugas = Petugas("P001", "Rina Petugas", 82233445566, "admin", "admin123")
    petugas.tambah_buku(Buku("B001", "Pemrograman Python", "Andi", 3, "Pemrograman"))
    petugas.tambah_buku(Buku("B002", "Basis Data", "Siti", 2, "Basis Data"))
    petugas.tambah_buku(Buku("B003", "Struktur Data", "Budi", 1, "Pemrograman"))
    petugas.tambah_anggota(Anggota("A001", "Akhmad", 81234567890))
    petugas.tambah_anggota(Anggota("A002", "Irsyad", 81234567891))
    petugas.tambah_anggota(Anggota("A003", "Rizal", 81234567892))
    return petugas


if "petugas" not in st.session_state:
    st.session_state.petugas = init_data()
    st.session_state.login = False
    st.session_state.no_transaksi = 0

petugas = st.session_state.petugas


def lencana(teks, kelas):
    return f'<span class="badge {kelas}">{teks}</span>'


def lencana_stok(buku):
    if not buku.tersedia():
        return lencana("Habis", "bad")
    return lencana(f"Tersedia · {buku.get_stok()}", "warn" if buku.get_stok() == 1 else "ok")


def lencana_tempo(p):
    sisa = p.sisa_hari()
    if sisa < 0:
        return lencana(f"Terlambat {-sisa} hari", "bad")
    if sisa <= 2:
        return lencana(f"Sisa {sisa} hari", "warn")
    return lencana(f"Sisa {sisa} hari", "ok")


def kartu_buku(daftar, kolom=3):
    if not daftar:
        st.info("Buku tidak ditemukan.")
        return
    grid = st.columns(kolom)
    for i, b in enumerate(daftar):
        with grid[i % kolom].container(border=True):
            st.markdown(f"{lencana_stok(b)}", unsafe_allow_html=True)
            st.markdown(f'<div class="judul">{b.get_judul()}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="muted">{b.get_penulis()} · {b.get_kategori()} · {b.get_id()}</div>',
                        unsafe_allow_html=True)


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


st.markdown('<div class="hero"><h1>📚 Perpustakaan Digital</h1>'
            '<p>Pinjam, perpanjang, dan kembalikan buku dalam satu tempat.</p></div>',
            unsafe_allow_html=True)

st.sidebar.header("Menu")
peran = st.sidebar.radio("Masuk sebagai", ["Anggota", "Petugas"])
st.sidebar.caption(f"Aturan: maks {Anggota.BATAS_PINJAM} buku · {Peminjaman.LAMA_PINJAM} hari · "
                   f"perpanjang {Peminjaman.BATAS_PERPANJANG}x · denda Rp{Peminjaman.DENDA_PER_HARI:,}/hari")

if peran == "Petugas":
    if not st.session_state.login:
        _, tengah, _ = st.columns([1, 2, 1])
        with tengah.form("form_login", border=True):
            st.subheader("🔐 Login Petugas")
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            st.caption("Contoh akun: admin / admin123")
            if st.form_submit_button("Masuk", type="primary", use_container_width=True):
                if petugas.login(username, password):
                    st.session_state.login = True
                    st.rerun()
                else:
                    st.error("Username atau password salah.")
    else:
        if st.sidebar.button("Logout", use_container_width=True):
            st.session_state.login = False
            st.rerun()

        semua = petugas.get_daftar_peminjaman()
        m = st.columns(4)
        m[0].metric("Judul buku", len(petugas.get_daftar_buku()))
        m[1].metric("Anggota", len(petugas.get_daftar_anggota()))
        m[2].metric("Sedang dipinjam", sum(p.get_status() == "Dipinjam" for p in semua))
        m[3].metric("Terlambat", sum(p.terlambat() for p in semua))

        menu = st.tabs(["📖 Buku", "👥 Anggota", "🧾 Transaksi"])

        with menu[0]:
            kartu_buku(petugas.get_daftar_buku())
            with st.expander("➕ Tambah buku"):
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
                            st.toast("Buku berhasil ditambahkan.", icon="✅")
                            st.rerun()
                        else:
                            st.error("ID buku sudah terdaftar.")

            daftar = petugas.get_daftar_buku()
            if daftar:
                with st.expander("✏️ Ubah / hapus buku"):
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
                            st.toast("Data buku diubah.", icon="✅")
                            st.rerun()
                        else:
                            st.error("Gagal mengubah buku.")
                    if kanan.button("Hapus Buku", use_container_width=True):
                        if petugas.hapus_buku(pilih):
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
            with st.expander("➕ Tambah anggota"):
                with st.form("form_tambah_anggota", clear_on_submit=True):
                    id_a = st.text_input("ID Anggota")
                    nama = st.text_input("Nama")
                    telp = st.number_input("No Telepon", min_value=0, step=1)
                    if st.form_submit_button("Tambah Anggota", type="primary"):
                        if not (id_a.strip() and nama.strip()):
                            st.warning("ID dan nama tidak boleh kosong.")
                        elif petugas.tambah_anggota(Anggota(id_a.strip(), nama.strip(), int(telp))):
                            st.toast("Anggota berhasil ditambahkan.", icon="✅")
                            st.rerun()
                        else:
                            st.error("ID anggota sudah terdaftar.")
            daftar_a = petugas.get_daftar_anggota()
            if daftar_a:
                with st.expander("🗑️ Hapus anggota"):
                    hapus_id = st.selectbox("Pilih anggota", [a.get_id() for a in daftar_a], key="ha_pilih",
                                            format_func=lambda i: f"{i} - {petugas.cari_anggota(i).get_nama()}")
                    if st.button("Hapus Anggota"):
                        if petugas.hapus_anggota(hapus_id):
                            st.toast("Anggota dihapus.", icon="🗑️")
                            st.rerun()
                        else:
                            st.error("Anggota tidak bisa dihapus (masih punya pinjaman aktif).")

        with menu[2]:
            tabel_transaksi(petugas.get_daftar_peminjaman())

else:
    daftar_a = petugas.get_daftar_anggota()
    if not daftar_a:
        st.info("Belum ada anggota terdaftar. Minta petugas menambahkannya.")
    else:
        id_anggota = st.sidebar.selectbox(
            "Anggota", [a.get_id() for a in daftar_a],
            format_func=lambda i: f"{i} - {petugas.cari_anggota(i).get_nama()}")
        anggota = petugas.cari_anggota(id_anggota)
        aktif = anggota.get_pinjaman_aktif()

        st.subheader(f"Halo, {anggota.get_nama()} 👋")
        m = st.columns(3)
        m[0].metric("Sedang dipinjam", f"{anggota.get_jumlah_pinjam()}/{Anggota.BATAS_PINJAM}")
        m[1].metric("Sisa kuota", Anggota.BATAS_PINJAM - anggota.get_jumlah_pinjam())
        m[2].metric("Estimasi denda", f"Rp{sum(p.denda_berjalan() for p in aktif):,}")
        if anggota.punya_keterlambatan():
            st.warning("Ada buku yang terlambat. Kembalikan dulu sebelum meminjam lagi.")

        tab = st.tabs(["🔎 Katalog", "📚 Pinjaman Saya", "🕘 Riwayat"])

        with tab[0]:
            f1, f2 = st.columns([2, 1])
            kata = f1.text_input("Cari judul / penulis", placeholder="mis. python")
            kat = f2.selectbox("Kategori", ["Semua"] + sorted({b.get_kategori() for b in petugas.get_daftar_buku()}))
            hasil = [b for b in anggota.cari_buku(petugas.get_daftar_buku(), kata)
                     if kat == "Semua" or b.get_kategori() == kat]
            kartu_buku(hasil)

            tersedia = [b for b in hasil if b.tersedia()]
            if tersedia:
                with st.container(border=True):
                    st.markdown("**Pinjam buku**")
                    id_buku = st.selectbox(
                        "Pilih buku", [b.get_id() for b in tersedia],
                        format_func=lambda i: petugas.cari_buku(i).get_judul())
                    if st.button("Pinjam Buku", type="primary"):
                        st.session_state.no_transaksi += 1
                        id_p = f"T{st.session_state.no_transaksi:03d}"
                        try:
                            p = anggota.pinjam_buku(petugas.cari_buku(id_buku), id_p)
                            petugas.catat_transaksi(p)
                            st.toast(f"Berhasil! Jatuh tempo {p.get_jatuh_tempo()}", icon="✅")
                            st.rerun()
                        except ValueError as e:
                            st.session_state.no_transaksi -= 1
                            st.error(str(e))

        with tab[1]:
            if not aktif:
                st.info("Tidak ada buku yang sedang dipinjam.")
            for p in aktif:
                with st.container(border=True):
                    kiri, tengah, kanan = st.columns([3, 2, 2])
                    kiri.markdown(f'<div class="judul">{p.get_buku().get_judul()}</div>'
                                  f'<div class="muted">{p.get_id()} · pinjam {p.get_tanggal_pinjam()}</div>',
                                  unsafe_allow_html=True)
                    tengah.markdown(f"{lencana_tempo(p)}<div class='muted'>Jatuh tempo {p.get_jatuh_tempo()}"
                                    f" · diperpanjang {p.get_jumlah_perpanjang()}x</div>",
                                    unsafe_allow_html=True)
                    with kanan:
                        if st.button("Perpanjang", key=f"pj_{p.get_id()}", disabled=not p.bisa_diperpanjang(),
                                     use_container_width=True):
                            try:
                                baru = anggota.perpanjang_buku(p)
                                st.toast(f"Diperpanjang sampai {baru}", icon="🔁")
                                st.rerun()
                            except ValueError as e:
                                st.error(str(e))
                        if st.button("Kembalikan", key=f"kb_{p.get_id()}", type="primary",
                                     use_container_width=True):
                            denda = anggota.kembalikan_buku(p)
                            st.session_state.pesan = (f"Denda keterlambatan: Rp{denda:,}" if denda
                                                      else "Buku dikembalikan tepat waktu. Terima kasih!")
                            st.rerun()
            if st.session_state.get("pesan"):
                st.success(st.session_state.pop("pesan"))

        with tab[2]:
            tabel_transaksi([p for p in petugas.get_daftar_peminjaman() if p.get_anggota() is anggota])
