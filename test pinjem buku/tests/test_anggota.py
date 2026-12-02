import io
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta

from models.anggota import Anggota
from models.buku import Buku
from models.pengguna import Pengguna


class TestAnggota(unittest.TestCase):
    def setUp(self):
        self.anggota = Anggota("A001", "Budi", 81234567890)
        self.buku = Buku("B001", "Pemrograman Python", "Andi", 2)

    def test_buat_anggota(self):
        self.assertEqual(self.anggota.get_id(), "A001")
        self.assertEqual(self.anggota.get_nama(), "Budi")
        self.assertEqual(self.anggota.get_jumlah_pinjam(), 0)

    def test_anggota_turunan_pengguna(self):
        self.assertIsInstance(self.anggota, Pengguna)

    def test_batas_pinjam_konstanta(self):
        self.assertEqual(Anggota.BATAS_PINJAM, 3)

    def test_ubah_jumlah_pinjam(self):
        self.anggota.ubah_jumlah_pinjam(2)
        self.assertEqual(self.anggota.get_jumlah_pinjam(), 2)
        self.anggota.ubah_jumlah_pinjam(-1)
        self.assertEqual(self.anggota.get_jumlah_pinjam(), 1)

    def test_ubah_jumlah_pinjam_tidak_boleh_negatif(self):
        with self.assertRaises(ValueError):
            self.anggota.ubah_jumlah_pinjam(-1)

    def test_ubah_jumlah_pinjam_tidak_boleh_lebih_dari_batas(self):
        with self.assertRaises(ValueError):
            self.anggota.ubah_jumlah_pinjam(4)

    def test_bisa_meminjam_true_false(self):
        self.assertTrue(self.anggota.bisa_meminjam())
        self.anggota.ubah_jumlah_pinjam(3)
        self.assertFalse(self.anggota.bisa_meminjam())

    def test_cari_buku_berdasarkan_judul_dan_penulis(self):
        daftar = [self.buku, Buku("B002", "Basis Data", "Siti", 1)]
        self.assertEqual(self.anggota.cari_buku(daftar, "python"), [self.buku])
        self.assertEqual(len(self.anggota.cari_buku(daftar, "siti")), 1)

    def test_cari_buku_tidak_ditemukan(self):
        self.assertEqual(self.anggota.cari_buku([self.buku], "java"), [])

    def test_lihat_daftar_buku(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.anggota.lihat_daftar_buku([self.buku])
        self.assertIn("Pemrograman Python", out.getvalue())

    def test_pinjam_buku_berhasil(self):
        p = self.anggota.pinjam_buku(self.buku, "P001")
        self.assertEqual(p.get_id(), "P001")
        self.assertIs(p.get_anggota(), self.anggota)
        self.assertIs(p.get_buku(), self.buku)
        self.assertEqual(p.get_status(), "Dipinjam")
        self.assertEqual(self.buku.get_stok(), 1)
        self.assertEqual(self.anggota.get_jumlah_pinjam(), 1)

    def test_pinjam_buku_stok_habis(self):
        buku = Buku("B009", "Langka", "X", 0)
        with self.assertRaises(ValueError):
            self.anggota.pinjam_buku(buku, "P001")
        self.assertEqual(self.anggota.get_jumlah_pinjam(), 0)

    def test_pinjam_buku_melebihi_batas(self):
        buku = Buku("B010", "Banyak", "Y", 10)
        for i in range(3):
            self.anggota.pinjam_buku(buku, f"P{i}")
        with self.assertRaises(ValueError):
            self.anggota.pinjam_buku(buku, "P99")
        self.assertEqual(buku.get_stok(), 7)

    def test_kembalikan_buku_tepat_waktu_tanpa_denda(self):
        p = self.anggota.pinjam_buku(self.buku, "P001")
        denda = self.anggota.kembalikan_buku(p, date.today() + timedelta(days=7))
        self.assertEqual(denda, 0)
        self.assertEqual(p.get_status(), "Dikembalikan")
        self.assertEqual(self.buku.get_stok(), 2)
        self.assertEqual(self.anggota.get_jumlah_pinjam(), 0)

    def test_kembalikan_buku_terlambat_kena_denda(self):
        p = self.anggota.pinjam_buku(self.buku, "P001")
        denda = self.anggota.kembalikan_buku(p, date.today() + timedelta(days=10))
        self.assertEqual(denda, 3 * 1000)

    def test_kembalikan_buku_dua_kali_ditolak(self):
        p = self.anggota.pinjam_buku(self.buku, "P001")
        self.anggota.kembalikan_buku(p)
        with self.assertRaises(ValueError):
            self.anggota.kembalikan_buku(p)
        self.assertEqual(self.anggota.get_jumlah_pinjam(), 0)

    def test_kembalikan_buku_milik_anggota_lain_ditolak(self):
        lain = Anggota("A002", "Sari", 81111111111)
        p = lain.pinjam_buku(self.buku, "P001")
        with self.assertRaises(ValueError):
            self.anggota.kembalikan_buku(p)

    def test_tampilkan_data_override(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.anggota.tampilkan_data()
        teks = out.getvalue()
        self.assertIn("Budi", teks)
        self.assertIn("Anggota", teks)
        self.assertIn("0/3", teks)

if __name__ == "__main__":
    unittest.main()