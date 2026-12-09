"""Penyimpanan perpustakaan pada PostgreSQL (Neon)."""
import os
import psycopg
from contextlib import closing
from datetime import date

from models.anggota import Anggota
from models.buku import Buku
from models.peminjaman import Peminjaman
from models.petugas import Petugas

SKEMA = [
    """CREATE TABLE IF NOT EXISTS buku (
        id TEXT PRIMARY KEY, judul TEXT NOT NULL, penulis TEXT NOT NULL,
        stok INTEGER NOT NULL, kategori TEXT NOT NULL DEFAULT 'Umum')""",
    """CREATE TABLE IF NOT EXISTS anggota (
        id TEXT PRIMARY KEY, nama TEXT NOT NULL, no_telepon BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS peminjaman (
        id TEXT PRIMARY KEY, id_anggota TEXT NOT NULL, id_buku TEXT NOT NULL,
        tanggal_pinjam DATE NOT NULL, tanggal_kembali DATE,
        status TEXT NOT NULL, jumlah_perpanjang INTEGER NOT NULL DEFAULT 0)""",
]


def lokasi_database():
    url = os.environ.get("DATABASE_URL")
    if not url:
        import streamlit as st
        try:
            url = st.secrets.get("DATABASE_URL")
        except FileNotFoundError:
            pass
    return url


class KonflikData(Exception):
    """Sesi lain telah menyimpan versi data yang lebih baru."""


def _tgl(nilai):
    if nilai is None or isinstance(nilai, date):
        return nilai
    return date.fromisoformat(str(nilai))


def _iso(nilai):
    return nilai.isoformat() if nilai else None


class Database:
    def __init__(self, lokasi):
        self.lokasi = lokasi
        self.revisi = None

    def sambung(self):
        return psycopg.connect(self.lokasi, connect_timeout=10, prepare_threshold=None)

    def siapkan(self, petugas_contoh):
        with closing(self.sambung()) as koneksi, koneksi:
            koneksi.execute("SELECT pg_advisory_xact_lock(7482001)")
            for ddl in SKEMA:
                koneksi.execute(ddl)
            koneksi.execute("CREATE TABLE IF NOT EXISTS versi (id INTEGER PRIMARY KEY, revisi INTEGER NOT NULL)")
            baru = koneksi.execute("INSERT INTO versi VALUES (1, 0) ON CONFLICT (id) DO NOTHING").rowcount
            if baru and not koneksi.execute(
                    "SELECT EXISTS (SELECT FROM buku UNION ALL SELECT FROM anggota UNION ALL SELECT FROM peminjaman)"
            ).fetchone()[0]:
                self._tulis(koneksi.cursor(), petugas_contoh)

    def muat(self, petugas):
        with closing(self.sambung()) as koneksi, koneksi:
            koneksi.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            self.revisi = koneksi.execute("SELECT revisi FROM versi WHERE id=1").fetchone()[0]
            return self._baca(koneksi.cursor(), petugas)

    def _baca(self, cur, petugas):
        cur.execute("SELECT id, judul, penulis, stok, kategori FROM buku ORDER BY id")
        buku = {r[0]: Buku(r[0], r[1], r[2], r[3], r[4]) for r in cur.fetchall()}
        cur.execute("SELECT id, nama, no_telepon FROM anggota ORDER BY id")
        anggota = {r[0]: Anggota(r[0], r[1], r[2]) for r in cur.fetchall()}
        for b in buku.values():
            petugas.tambah_buku(b)
        for a in anggota.values():
            petugas.tambah_anggota(a)
        cur.execute("""SELECT id, id_anggota, id_buku, tanggal_pinjam, tanggal_kembali,
                       status, jumlah_perpanjang FROM peminjaman ORDER BY id""")
        baris = cur.fetchall()
        for r in baris:
            if r[1] not in anggota or r[2] not in buku:
                continue  # riwayat milik anggota/buku yang sudah dihapus
            p = Peminjaman(r[0], anggota[r[1]], buku[r[2]], _tgl(r[3]))
            p.pulihkan(r[5], _tgl(r[4]), r[6])
            petugas.catat_transaksi(p)
            if r[5] == Peminjaman.STATUS_DIPINJAM:
                anggota[r[1]].pulihkan_pinjaman(p)
        return len(baris)

    def simpan(self, petugas):
        with closing(self.sambung()) as koneksi, koneksi:
            dipakai = koneksi.execute("UPDATE versi SET revisi=revisi+1 WHERE id=1 AND revisi=%s",
                                      (self.revisi,)).rowcount
            if not dipakai:
                raise KonflikData()
            self._tulis(koneksi.cursor(), petugas)
        self.revisi += 1

    def _tulis(self, cur, petugas):
        for b in petugas.get_daftar_buku():
            cur.execute(
                """INSERT INTO buku (id, judul, penulis, stok, kategori) VALUES (%s,%s,%s,%s,%s)
                   ON CONFLICT (id) DO UPDATE SET judul=EXCLUDED.judul, penulis=EXCLUDED.penulis,
                   stok=EXCLUDED.stok, kategori=EXCLUDED.kategori""",
                (b.get_id(), b.get_judul(), b.get_penulis(), b.get_stok(), b.get_kategori()))
        for a in petugas.get_daftar_anggota():
            cur.execute(
                """INSERT INTO anggota (id, nama, no_telepon) VALUES (%s,%s,%s)
                   ON CONFLICT (id) DO UPDATE SET nama=EXCLUDED.nama, no_telepon=EXCLUDED.no_telepon""",
                (a.get_id(), a.get_nama(), a.get_no_telepon()))
        for p in petugas.get_daftar_peminjaman():
            cur.execute(
                """INSERT INTO peminjaman (id, id_anggota, id_buku, tanggal_pinjam, tanggal_kembali,
                   status, jumlah_perpanjang) VALUES (%s,%s,%s,%s,%s,%s,%s)
                   ON CONFLICT (id) DO UPDATE SET tanggal_kembali=EXCLUDED.tanggal_kembali,
                   status=EXCLUDED.status, jumlah_perpanjang=EXCLUDED.jumlah_perpanjang""",
                (p.get_id(), p.get_anggota().get_id(), p.get_buku().get_id(),
                 p.get_tanggal_pinjam().isoformat(), _iso(p.get_tanggal_kembali()), p.get_status(),
                 p.get_jumlah_perpanjang()))
        # hapus baris yang sudah dihapus petugas (riwayat peminjaman tidak pernah dihapus)
        for tabel, ids in (("buku", [b.get_id() for b in petugas.get_daftar_buku()]),
                           ("anggota", [a.get_id() for a in petugas.get_daftar_anggota()])):
            cur.execute(f"SELECT id FROM {tabel}")
            for (i,) in cur.fetchall():
                if i not in ids:
                    cur.execute(f"DELETE FROM {tabel} WHERE id = %s", (i,))
