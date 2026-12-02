import io
import unittest
from contextlib import redirect_stdout

from models.anggota import Anggota
from models.buku import Buku
from models.pengguna import Pengguna
from models.petugas import Petugas


class TestPetugas(unittest.TestCase):
    def setUp(self):
        self.petugas = Petugas("P001", "Rina", 82233445566, "admin", "rahasia")
        self.buku = Buku("B001", "Pemrograman Python", "Andi", 3)
        self.anggota = Anggota("A001", "Budi", 81234567890)

    def test_petugas_turunan_pengguna(self):
        self.assertIsInstance(self.petugas, Pengguna)
        self.assertEqual(self.petugas.get_nama(), "Rina")

    def test_login_benar(self):
        self.assertTrue(self.petugas.login("admin", "rahasia"))

    def test_login_salah(self):
        self.assertFalse(self.petugas.login("admin", "salah"))
        self.assertFalse(self.petugas.login("bukan", "rahasia"))

    def test_tambah_dan_cari_buku(self):
        self.assertTrue(self.petugas.tambah_buku(self.buku))
        self.assertIs(self.petugas.cari_buku("B001"), self.buku)
        self.assertEqual(len(self.petugas.get_daftar_buku()), 1)

    def test_tambah_buku_id_duplikat_ditolak(self):
        self.petugas.tambah_buku(self.buku)
        duplikat = Buku("B001", "Lain", "Z", 1)
        self.assertFalse(self.petugas.tambah_buku(duplikat))
        self.assertEqual(len(self.petugas.get_daftar_buku()), 1)

    def test_cari_buku_tidak_ada(self):
        self.assertIsNone(self.petugas.cari_buku("XXX"))

    def test_ubah_buku(self):
        self.petugas.tambah_buku(self.buku)
        self.assertTrue(self.petugas.ubah_buku("B001", "Python Lanjut", "Budi", 9))
        self.assertEqual(self.buku.get_judul(), "Python Lanjut")
        self.assertEqual(self.buku.get_stok(), 9)

    def test_ubah_buku_tidak_ada_atau_stok_negatif(self):
        self.assertFalse(self.petugas.ubah_buku("XXX", "a", "b", 1))
        self.petugas.tambah_buku(self.buku)
        self.assertFalse(self.petugas.ubah_buku("B001", "a", "b", -5))
        self.assertEqual(self.buku.get_stok(), 3)

    def test_hapus_buku(self):
        self.petugas.tambah_buku(self.buku)
        self.assertTrue(self.petugas.hapus_buku("B001"))
        self.assertEqual(self.petugas.get_daftar_buku(), [])
        self.assertFalse(self.petugas.hapus_buku("B001"))

    def test_hapus_buku_yang_sedang_dipinjam_ditolak(self):
        self.petugas.tambah_buku(self.buku)
        self.petugas.catat_transaksi(self.anggota.pinjam_buku(self.buku, "T001"))
        self.assertFalse(self.petugas.hapus_buku("B001"))

    def test_get_daftar_buku_mengembalikan_salinan(self):
        self.petugas.tambah_buku(self.buku)
        self.petugas.get_daftar_buku().clear() 
        self.assertEqual(len(self.petugas.get_daftar_buku()), 1)

    def test_tambah_dan_cari_anggota(self):
        self.assertTrue(self.petugas.tambah_anggota(self.anggota))
        self.assertIs(self.petugas.cari_anggota("A001"), self.anggota)

    def test_tambah_anggota_id_duplikat_ditolak(self):
        self.petugas.tambah_anggota(self.anggota)
        self.assertFalse(self.petugas.tambah_anggota(Anggota("A001", "Kembar", 1)))

    def test_hapus_anggota(self):
        self.petugas.tambah_anggota(self.anggota)
        self.assertTrue(self.petugas.hapus_anggota("A001"))
        self.assertIsNone(self.petugas.cari_anggota("A001"))
        self.assertFalse(self.petugas.hapus_anggota("A001"))

    def test_hapus_anggota_masih_meminjam_ditolak(self):
        self.petugas.tambah_anggota(self.anggota)
        self.anggota.pinjam_buku(self.buku, "T001")
        self.assertFalse(self.petugas.hapus_anggota("A001"))

    def test_catat_dan_cari_peminjaman(self):
        p = self.anggota.pinjam_buku(self.buku, "T001")
        self.petugas.catat_transaksi(p)
        self.assertIs(self.petugas.cari_peminjaman("T001"), p)
        self.assertIsNone(self.petugas.cari_peminjaman("T999"))

    def test_lihat_transaksi_kosong_dan_berisi(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.petugas.lihat_transaksi()
        self.assertIn("Belum ada transaksi", out.getvalue())

        self.petugas.catat_transaksi(self.anggota.pinjam_buku(self.buku, "T001"))
        out = io.StringIO()
        with redirect_stdout(out):
            self.petugas.lihat_transaksi()
        self.assertIn("T001", out.getvalue())

    def test_tampilkan_data_override(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.petugas.tampilkan_data()
        teks = out.getvalue()
        self.assertIn("Rina", teks)
        self.assertIn("Petugas", teks)
        self.assertIn("admin", teks)
        self.assertNotIn("rahasia", teks)  

if __name__ == "__main__":
    unittest.main()