import sqlite3
import unittest

from database import Database
from models.anggota import Anggota
from models.buku import Buku
from models.petugas import Petugas


class _Kursor:
    """Adaptasi placeholder %s -> ? agar logika SQL bisa diuji dengan SQLite (tanpa Neon)."""
    def __init__(self, kursor):
        self.k = kursor

    def execute(self, sql, params=()):
        self.k.execute(sql.replace("%s", "?"), params)

    def fetchone(self):
        return self.k.fetchone()

    def fetchall(self):
        return self.k.fetchall()


class _Koneksi:
    def __init__(self):
        self.c = sqlite3.connect(":memory:")

    def cursor(self):
        return _Kursor(self.c.cursor())

    def commit(self):
        self.c.commit()

    def rollback(self):
        self.c.rollback()


def petugas_baru():
    return Petugas("P001", "Rina", 8, "admin", "x")


class TestDatabase(unittest.TestCase):
    def setUp(self):
        contoh = petugas_baru()
        contoh.tambah_buku(Buku("B001", "Python", "Andi", 3, "Pemrograman"))
        contoh.tambah_anggota(Anggota("A001", "Budi", 81234567890))
        self.db = Database(_Koneksi())
        self.db.siapkan(contoh)

    def muat(self):
        p = petugas_baru()
        n = self.db.muat(p)
        return p, n

    def test_data_contoh_tersimpan_sekali(self):
        self.db.siapkan(petugas_baru())  # tidak menimpa data yang ada
        p, _ = self.muat()
        self.assertEqual(len(p.get_daftar_buku()), 1)
        self.assertEqual(p.cari_buku("B001").get_kategori(), "Pemrograman")

    def test_pinjam_perpanjang_dan_pulihkan(self):
        p, _ = self.muat()
        a, b = p.cari_anggota("A001"), p.cari_buku("B001")
        t = a.pinjam_buku(b, "T001")
        p.catat_transaksi(t)
        a.perpanjang_buku(t)
        self.db.simpan(p)

        p2, n = self.muat()
        self.assertEqual(n, 1)
        a2, t2 = p2.cari_anggota("A001"), p2.cari_peminjaman("T001")
        self.assertEqual(p2.cari_buku("B001").get_stok(), 2)
        self.assertEqual(a2.get_jumlah_pinjam(), 1)
        self.assertEqual(t2.get_jumlah_perpanjang(), 1)
        self.assertEqual(t2.get_jatuh_tempo(), t.get_jatuh_tempo())
        self.assertEqual(a2.get_pinjaman_aktif(), [t2])

    def test_kembali_lalu_hapus(self):
        p, _ = self.muat()
        a, b = p.cari_anggota("A001"), p.cari_buku("B001")
        t = a.pinjam_buku(b, "T001")
        p.catat_transaksi(t)
        a.kembalikan_buku(t)
        self.assertTrue(p.hapus_buku("B001"))
        self.db.simpan(p)

        p2, _ = self.muat()
        self.assertEqual(p2.get_daftar_buku(), [])
        self.assertEqual(p2.get_daftar_peminjaman(), [])  # riwayat milik buku terhapus dilewati
        self.assertEqual(p2.cari_anggota("A001").get_jumlah_pinjam(), 0)


if __name__ == "__main__":
    unittest.main()
