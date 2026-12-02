import io
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta

from models.anggota import Anggota
from models.buku import Buku
from models.peminjaman import Peminjaman


class TestPeminjaman(unittest.TestCase):
    def setUp(self):
        self.anggota = Anggota("A001", "Budi", 81234567890)
        self.buku = Buku("B001", "Pemrograman Python", "Andi", 2)
        self.tgl = date(2026, 1, 1)
        self.p = Peminjaman("T001", self.anggota, self.buku, self.tgl)

    def test_konstanta(self):
        self.assertEqual(Peminjaman.LAMA_PINJAM, 7)
        self.assertEqual(Peminjaman.DENDA_PER_HARI, 1000)

    def test_buat_peminjaman(self):
        self.assertEqual(self.p.get_id(), "T001")
        self.assertIs(self.p.get_anggota(), self.anggota)
        self.assertIs(self.p.get_buku(), self.buku)
        self.assertEqual(self.p.get_tanggal_pinjam(), self.tgl)

    def test_proses_pinjam(self):
        self.p.proses_pinjam()
        self.assertEqual(self.p.get_status(), "Dipinjam")
        self.assertEqual(self.buku.get_stok(), 1)

    def test_proses_pinjam_stok_habis(self):
        buku = Buku("B009", "Habis", "Z", 0)
        p = Peminjaman("T002", self.anggota, buku, self.tgl)
        with self.assertRaises(ValueError):
            p.proses_pinjam()

    def test_denda_nol_jika_belum_dikembalikan(self):
        self.assertEqual(self.p.hitung_denda(), 0)

    def test_denda_tepat_batas_waktu(self):
        self.p.proses_pinjam()
        denda = self.p.proses_pengembalian(self.tgl + timedelta(days=7))
        self.assertEqual(denda, 0)

    def test_denda_terlambat(self):
        self.p.proses_pinjam()
        denda = self.p.proses_pengembalian(self.tgl + timedelta(days=12))
        self.assertEqual(denda, 5 * 1000)
        self.assertEqual(self.p.hitung_denda(), 5000)

    def test_pengembalian_memulihkan_stok_dan_status(self):
        self.p.proses_pinjam()
        self.p.proses_pengembalian(self.tgl + timedelta(days=1))
        self.assertEqual(self.p.get_status(), "Dikembalikan")
        self.assertEqual(self.buku.get_stok(), 2)
        self.assertEqual(self.p.get_tanggal_kembali(), self.tgl + timedelta(days=1))

    def test_pengembalian_sebelum_dipinjam_ditolak(self):
        with self.assertRaises(ValueError):
            self.p.proses_pengembalian(self.tgl)

    def test_pengembalian_dua_kali_ditolak(self):
        self.p.proses_pinjam()
        self.p.proses_pengembalian(self.tgl)
        with self.assertRaises(ValueError):
            self.p.proses_pengembalian(self.tgl)
        self.assertEqual(self.buku.get_stok(), 2) 

    def test_tampilkan_detail(self):
        self.p.proses_pinjam()
        out = io.StringIO()
        with redirect_stdout(out):
            self.p.tampilkan_detail()
        teks = out.getvalue()
        self.assertIn("T001", teks)
        self.assertIn("Budi", teks)
        self.assertIn("Pemrograman Python", teks)
        self.assertIn("Dipinjam", teks)


if __name__ == "__main__":
    unittest.main()
