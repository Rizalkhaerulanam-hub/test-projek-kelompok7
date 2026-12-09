"""Penyimpanan internal perpustakaan dalam satu berkas SQLite."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path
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
    lokasi = os.environ.get("PERPUSTAKAAN_DB_PATH")
    return Path(lokasi) if lokasi else Path(__file__).resolve().parent / "data" / "perpustakaan.sqlite3"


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
        self.lokasi = Path(lokasi)
        self.revisi = None

    def sambung(self):
        self.lokasi.parent.mkdir(parents=True, exist_ok=True)
        return sqlite3.connect(self.lokasi, timeout=5)

    def siapkan(self, petugas_contoh):
        with closing(self.sambung()) as koneksi, koneksi:
            koneksi.execute("BEGIN IMMEDIATE")
            for ddl in SKEMA:
                koneksi.execute(ddl)
            if koneksi.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='akun'").fetchone():
                koneksi.execute("""CREATE TRIGGER IF NOT EXISTS jaga_akun_anggota BEFORE DELETE ON anggota
                    WHEN EXISTS (SELECT 1 FROM akun WHERE peran='anggota' AND id_lokal=OLD.id)
                    BEGIN SELECT RAISE(ABORT, 'anggota_masih_punya_akun'); END""")
            koneksi.execute("CREATE TABLE IF NOT EXISTS versi (id INTEGER PRIMARY KEY, revisi INTEGER NOT NULL)")
            baru = koneksi.execute("INSERT OR IGNORE INTO versi VALUES (1, 0)").rowcount
            if baru:
                self._tulis(koneksi.cursor(), petugas_contoh)

    def muat(self, petugas):
        with closing(self.sambung()) as koneksi, koneksi:
            koneksi.execute("BEGIN")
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
            dipakai = koneksi.execute("UPDATE versi SET revisi=revisi+1 WHERE id=1 AND revisi=?",
                                      (self.revisi,)).rowcount
            if not dipakai:
                raise KonflikData()
            self._tulis(koneksi.cursor(), petugas)
        self.revisi += 1

    def _tulis(self, cur, petugas):
        for b in petugas.get_daftar_buku():
            cur.execute(
                """INSERT INTO buku (id, judul, penulis, stok, kategori) VALUES (?,?,?,?,?)
                   ON CONFLICT (id) DO UPDATE SET judul=EXCLUDED.judul, penulis=EXCLUDED.penulis,
                   stok=EXCLUDED.stok, kategori=EXCLUDED.kategori""",
                (b.get_id(), b.get_judul(), b.get_penulis(), b.get_stok(), b.get_kategori()))
        for a in petugas.get_daftar_anggota():
            cur.execute(
                """INSERT INTO anggota (id, nama, no_telepon) VALUES (?,?,?)
                   ON CONFLICT (id) DO UPDATE SET nama=EXCLUDED.nama, no_telepon=EXCLUDED.no_telepon""",
                (a.get_id(), a.get_nama(), a.get_no_telepon()))
        for p in petugas.get_daftar_peminjaman():
            cur.execute(
                """INSERT INTO peminjaman (id, id_anggota, id_buku, tanggal_pinjam, tanggal_kembali,
                   status, jumlah_perpanjang) VALUES (?,?,?,?,?,?,?)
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
                    cur.execute(f"DELETE FROM {tabel} WHERE id = ?", (i,))
