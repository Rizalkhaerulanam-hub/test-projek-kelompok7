import unittest
from pathlib import Path
from tests.postgres import database_uji
from unittest.mock import patch
from contextlib import closing

from streamlit.testing.v1 import AppTest
import akses
import database

APP = Path(__file__).resolve().parents[1] / "app.py"


class TestAkses(unittest.TestCase):
    def setUp(self):
        lokasi = database_uji(self)
        self.enterContext(patch("database.lokasi_database", return_value=lokasi))
        self.db = database.Database(lokasi)
        akses.siapkan(self.db)
        self.sandi = "password-untuk-pengujian"
        akses.buat(self.db, "petugas", "P001", "rina", self.sandi)
        self.at = AppTest.from_file(str(APP)).run()

    def klik(self, label):
        next(b for b in self.at.button if b.label == label).click().run()
        self.assertFalse(self.at.exception)

    def masuk(self, username, sandi, peran="Petugas"):
        self.at.segmented_control(key="jenis_login").set_value(peran).run()
        self.at.text_input[0].input(username)
        self.at.text_input[1].input(sandi)
        self.klik("Masuk")
        return self.at.radio(key="halaman").options if self.at.radio else [t.label for t in self.at.tabs]

    def test_petugas_dan_logout(self):
        self.assertEqual(self.masuk("Rina", self.sandi), ["Dashboard", "Data Buku", "Peminjaman", "Pengembalian", "Anggota", "Riwayat"])
        self.klik("Keluar")
        self.assertEqual(len(self.at.tabs), 0)

    def test_daftar_duplikat_tidak_menambah_profil(self):
        kunci = akses.daftar_anggota(self.db, "Ayu", "081234567890", "ayu", self.sandi)
        akun = akses.sesi(self.db, kunci)
        self.assertEqual(akun.peran, "anggota")
        with self.assertRaises(ValueError):
            akses.daftar_anggota(self.db, "Ayu", "081234567890", "AYU", self.sandi)
        with self.db.sambung() as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM anggota WHERE nama='Ayu'").fetchone()[0], 1)
        self.assertEqual(akses.masuk(self.db, "ayu", self.sandi), kunci)

    def test_petugas_salah_peran(self):
        self.assertEqual(self.masuk("rina", self.sandi, "Anggota"), [])
        self.assertTrue(self.at.error)

    def test_password_salah(self):
        self.assertEqual(self.masuk("rina", "salah"), [])
        self.assertTrue(self.at.error)

    def test_pembuatan_akun_dan_pemisahan_anggota(self):
        self.masuk("rina", self.sandi)
        self.at.radio(key="halaman").set_value("Anggota").run()
        akses.cabut_anggota(self.db, "A001")
        akses.cabut_anggota(self.db, "A002")
        next(w for w in self.at.text_input if w.label == "Username anggota").input("anggota1")
        next(w for w in self.at.text_input if w.label == "Password anggota").input(self.sandi)
        self.klik("Buat akun anggota")
        akses.buat(self.db, "anggota", "A002", "anggota2", self.sandi)
        self.klik("Keluar")
        self.assertEqual(self.masuk("anggota1", self.sandi, "Anggota"), ["Katalog", "Pinjaman saya", "Riwayat"])
        self.at.button(key="pinjam_B001").click().run()
        self.assertIn("Kembalikan", [b.label for b in self.at.button])
        self.klik("Keluar")
        self.masuk("anggota2", self.sandi, "Anggota")
        self.assertNotIn("Kembalikan", [b.label for b in self.at.button])
        self.assertEqual(len(self.at.dataframe), 0)
        akses.cabut_anggota(self.db, "A002")
        self.at.run()
        self.assertEqual(len(self.at.tabs), 0)

    def test_penyimpanan_dan_pembatasan_login(self):
        with closing(self.db.sambung()) as con:
            garam, sandi = con.execute("SELECT garam,sandi FROM akun").fetchone()
            self.assertEqual(len(garam), 16)
            self.assertNotEqual(sandi, self.sandi.encode())
        for _ in range(5):
            self.assertIsNone(akses.masuk(self.db, "rina", "salah"))
        self.assertIsNone(akses.masuk(self.db, "rina", self.sandi))
