import io
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta

from models.anggota import Anggota
from models.buku import Buku
from models.pengguna import Pengguna
from models.petugas import Petugas


class TestAlurPeminjaman(unittest.TestCase):
    def setUp(self):
        self.petugas = Petugas("P001", "Rina", 82233445566, "admin", "rahasia")
        self.buku = Buku("B001", "Pemrograman Python", "Andi", 1)
        self.anggota = Anggota("A001", "Budi", 81234567890)
        self.petugas.tambah_buku(self.buku)
        self.petugas.tambah_anggota(self.anggota)

    def test_alur_pinjam_lalu_kembali_dengan_denda(self):
        # pinjam
        p = self.anggota.pinjam_buku(self.buku, "T001")
        self.petugas.catat_transaksi(p)
        self.assertEqual(self.buku.get_stok(), 0)
        self.assertFalse(self.buku.tersedia())

        lain = Anggota("A002", "Sari", 81111111111)
        with self.assertRaises(ValueError):
            lain.pinjam_buku(self.buku, "T002")

        transaksi = self.petugas.cari_peminjaman("T001")
        denda = self.anggota.kembalikan_buku(transaksi, date.today() + timedelta(days=9))
        self.assertEqual(denda, 2000)
        self.assertEqual(self.buku.get_stok(), 1)
        self.assertEqual(self.anggota.get_jumlah_pinjam(), 0)
        self.assertEqual(transaksi.get_status(), "Dikembalikan")

    def test_setelah_dikembalikan_buku_dan_anggota_bisa_dihapus(self):
        p = self.anggota.pinjam_buku(self.buku, "T001")
        self.petugas.catat_transaksi(p)
        self.assertFalse(self.petugas.hapus_buku("B001"))
        self.assertFalse(self.petugas.hapus_anggota("A001"))
        self.anggota.kembalikan_buku(p)
        self.assertTrue(self.petugas.hapus_buku("B001"))
        self.assertTrue(self.petugas.hapus_anggota("A001"))

    def test_anggota_mencari_buku_dari_daftar_petugas(self):
        hasil = self.anggota.cari_buku(self.petugas.get_daftar_buku(), "python")
        self.assertEqual(hasil, [self.buku])

    def test_polymorphism_tampilkan_data_pada_objek_pengguna(self):
        for pengguna, ciri in ((self.anggota, "Anggota"), (self.petugas, "Petugas")):
            self.assertIsInstance(pengguna, Pengguna)
            out = io.StringIO()
            with redirect_stdout(out):
                pengguna.tampilkan_data()  
            self.assertIn(ciri, out.getvalue())


if __name__ == "__main__":
    unittest.main()