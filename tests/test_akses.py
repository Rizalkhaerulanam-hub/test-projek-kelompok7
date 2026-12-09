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

    def masuk(self, username, sandi):
        self.at.text_input[0].input(username)
        self.at.text_input[1].input(sandi)
        self.klik("Masuk")
        return [t.label for t in self.at.tabs]

    def test_petugas_dan_logout(self):
        self.assertEqual(self.masuk("Rina", self.sandi), ["Ringkasan", "Buku", "Anggota", "Transaksi"])
        self.klik("Keluar")
        self.assertEqual(len(self.at.tabs), 0)

    def test_password_salah(self):
        self.assertEqual(self.masuk("rina", "salah"), [])
        self.assertTrue(self.at.error)

    def test_pembuatan_akun_dan_pemisahan_anggota(self):
        self.masuk("rina", self.sandi)
        akses.cabut_anggota(self.db, "A001")
        akses.cabut_anggota(self.db, "A002")
        next(w for w in self.at.text_input if w.label == "Username anggota").input("anggota1")
        next(w for w in self.at.text_input if w.label == "Password anggota").input(self.sandi)
        self.klik("Buat akun anggota")
        akses.buat(self.db, "anggota", "A002", "anggota2", self.sandi)
        self.klik("Keluar")
        self.assertEqual(self.masuk("anggota1", self.sandi), ["Katalog", "Pinjaman saya", "Riwayat"])
        self.at.button(key="pinjam_B001").click().run()
        self.assertIn("Kembalikan", [b.label for b in self.at.button])
        self.klik("Keluar")
        self.masuk("anggota2", self.sandi)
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
