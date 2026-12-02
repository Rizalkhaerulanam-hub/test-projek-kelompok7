import unittest
from datetime import date, timedelta

from models.anggota import Anggota
from models.buku import Buku


class TestPerpanjangan(unittest.TestCase):
    def setUp(self):
        self.anggota = Anggota("A001", "Budi", 81234567890)
        self.buku = Buku("B001", "Python", "Andi", 3, "Pemrograman")
        self.p = self.anggota.pinjam_buku(self.buku, "T001")

    def test_kategori(self):
        self.assertEqual(self.buku.get_kategori(), "Pemrograman")
        self.assertEqual(Buku("B2", "X", "Y", 1).get_kategori(), "Umum")

    def test_jatuh_tempo_awal(self):
        self.assertEqual(self.p.get_jatuh_tempo(), date.today() + timedelta(days=7))

    def test_perpanjang_menambah_tujuh_hari(self):
        baru = self.anggota.perpanjang_buku(self.p)
        self.assertEqual(baru, date.today() + timedelta(days=14))

    def test_perpanjang_maksimal_sekali(self):
        self.anggota.perpanjang_buku(self.p)
        with self.assertRaises(ValueError):
            self.anggota.perpanjang_buku(self.p)

    def test_denda_memakai_jatuh_tempo_baru(self):
        self.anggota.perpanjang_buku(self.p)
        denda = self.anggota.kembalikan_buku(self.p, date.today() + timedelta(days=16))
        self.assertEqual(denda, 2000)

    def test_terlambat_memblokir_peminjaman_baru(self):
        lama = date.today() + timedelta(days=10)
        self.assertTrue(self.p.terlambat(lama))
        self.assertTrue(self.anggota.punya_keterlambatan(lama))
        with self.assertRaises(ValueError):
            self.p.perpanjang(lama)


if __name__ == "__main__":
    unittest.main()
