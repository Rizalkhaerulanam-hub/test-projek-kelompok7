import io
import unittest
from contextlib import redirect_stdout

from models.pengguna import Pengguna


class TestPengguna(unittest.TestCase):
    def setUp(self):
        self.pengguna = Pengguna("U001", "Andi", 81234567890)

    def test_buat_pengguna(self):
        self.assertEqual(self.pengguna.get_id(), "U001")
        self.assertEqual(self.pengguna.get_nama(), "Andi")
        self.assertEqual(self.pengguna.get_no_telepon(), 81234567890)

    def test_atribut_private(self):
        # encapsulation: atribut tidak bisa diakses langsung dari luar
        self.assertFalse(hasattr(self.pengguna, "nama"))
        self.assertFalse(hasattr(self.pengguna, "__nama"))

    def test_tampilkan_data(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.pengguna.tampilkan_data()
        teks = out.getvalue()
        self.assertIn("U001", teks)
        self.assertIn("Andi", teks)


if __name__ == "__main__":
    unittest.main()
