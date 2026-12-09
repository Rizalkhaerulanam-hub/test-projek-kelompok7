import unittest
from tempfile import TemporaryDirectory
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

from akses import Akun, cari_akses

APP = Path(__file__).resolve().parents[1] / "app.py"
ATURAN = {"issuer": "test-issuer", "akun": {
    "s1": {"peran": "anggota", "id": "A001"},
    "s2": {"peran": "anggota", "id": "A002"},
    "s3": {"peran": "petugas", "id": "P001"},
}}


def klaim(subjek):
    return {"iss": "test-issuer", "sub": subjek,
            "exp": (datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()}


class TestAkses(unittest.TestCase):
    def test_identitas_dan_pencabutan(self):
        self.assertEqual(cari_akses(klaim("s1"), ATURAN), Akun("anggota", "A001"))
        for perubahan in ({"iss": "lain"}, {"sub": "lain"}, {"exp": 0}, {"exp": None}):
            self.assertIsNone(cari_akses(klaim("s1") | perubahan, ATURAN))
        self.assertIsNone(cari_akses(klaim("s1"), {"issuer": "test-issuer", "akun": {}}))

    def setUp(self):
        self.at = AppTest.from_file(str(APP))
        self.at.secrets["auth"] = {"client_id": "contoh"}
        self.at.secrets["akses"] = ATURAN
        self.user = self.enterContext(patch.object(st, "user"))
        self.user.is_logged_in = True
        lokasi = Path(self.enterContext(TemporaryDirectory())) / "uji.sqlite3"
        self.enterContext(patch("database.lokasi_database", return_value=lokasi))

    def buka(self, subjek):
        self.user.to_dict.return_value = klaim(subjek)
        self.at.run()
        self.assertFalse(self.at.exception)
        return [t.label for t in self.at.tabs]

    def test_tamu_dan_akun_tanpa_izin(self):
        self.user.is_logged_in = False
        self.assertEqual(self.buka("s1"), [])
        self.assertIn("Masuk", [b.label for b in self.at.button])
        self.user.is_logged_in = True
        self.assertEqual(self.buka("asing"), [])
        self.assertTrue(self.at.error)

    def test_anggota_hanya_mengakses_pinjaman_sendiri(self):
        self.assertEqual(self.buka("s1"), ["Katalog", "Pinjaman saya", "Riwayat"])
        self.at.button(key="pinjam_B001").click().run()
        self.assertFalse(self.at.exception)
        self.assertIn("Kembalikan", [b.label for b in self.at.button])
        self.buka("s2")
        self.assertNotIn("Kembalikan", [b.label for b in self.at.button])
        self.assertNotIn("Perpanjang", [b.label for b in self.at.button])
        self.assertEqual(len(self.at.dataframe), 0)
        self.assertNotIn("Tambah Buku", [b.label for b in self.at.button])

    def test_petugas(self):
        self.assertEqual(self.buka("s3"), ["Buku", "Anggota", "Transaksi"])
        self.assertIn("Tambah Buku", [b.label for b in self.at.button])
