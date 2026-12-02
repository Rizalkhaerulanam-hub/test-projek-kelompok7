from models.pengguna import Pengguna

class Petugas(Pengguna):
    """Mengelola data buku, anggota, dan transaksi.

    Relasi agregasi: Petugas menampung Buku, Anggota, dan Peminjaman
    (objek dibuat di luar lalu dimasukkan ke daftar milik Petugas).
    """

    def __init__(self, id_pengguna, nama, no_telepon, username, password):
        super().__init__(id_pengguna, nama, no_telepon)
        self.__username = username
        self.__password = password
        self.__daftar_buku = []
        self.__daftar_anggota = []
        self.__daftar_peminjaman = []

    def login(self, username, password):
        return username == self.__username and password == self.__password

    def get_daftar_buku(self):
        return list(self.__daftar_buku)

    def cari_buku(self, id_buku):
        for buku in self.__daftar_buku:
            if buku.get_id() == id_buku:
                return buku
        return None

    def tambah_buku(self, buku):
        """False jika id_buku sudah terdaftar."""
        if self.cari_buku(buku.get_id()) is not None:
            return False
        self.__daftar_buku.append(buku)
        return True

    def ubah_buku(self, id_buku, judul, penulis, stok):
        buku = self.cari_buku(id_buku)
        if buku is None:
            return False
        try:
            buku.ubah_data(judul, penulis, stok)
        except ValueError:
            return False
        return True

    def hapus_buku(self, id_buku):
        """False jika buku tidak ada atau masih dipinjam."""
        buku = self.cari_buku(id_buku)
        if buku is None:
            return False
        if any(p.get_buku() is buku and p.get_status() == "Dipinjam"
               for p in self.__daftar_peminjaman):
            return False
        self.__daftar_buku.remove(buku)
        return True

    def cari_anggota(self, id_anggota):
        for anggota in self.__daftar_anggota:
            if anggota.get_id() == id_anggota:
                return anggota
        return None

    def get_daftar_anggota(self):
        return list(self.__daftar_anggota)

    def tambah_anggota(self, anggota):
        """False jika id anggota sudah terdaftar."""
        if self.cari_anggota(anggota.get_id()) is not None:
            return False
        self.__daftar_anggota.append(anggota)
        return True

    def hapus_anggota(self, id_anggota):
        """False jika anggota tidak ada atau masih punya pinjaman aktif."""
        anggota = self.cari_anggota(id_anggota)
        if anggota is None or anggota.get_jumlah_pinjam() > 0:
            return False
        self.__daftar_anggota.remove(anggota)
        return True

    def catat_transaksi(self, peminjaman):
        self.__daftar_peminjaman.append(peminjaman)

    def cari_peminjaman(self, id_peminjaman):
        for p in self.__daftar_peminjaman:
            if p.get_id() == id_peminjaman:
                return p
        return None

    def get_daftar_peminjaman(self):
        return list(self.__daftar_peminjaman)

    def lihat_transaksi(self):
        if not self.__daftar_peminjaman:
            print("Belum ada transaksi.")
            return
        for p in self.__daftar_peminjaman:
            p.tampilkan_detail()
            print("-" * 30)

    def tampilkan_data(self):  
        super().tampilkan_data()
        print("Peran        : Petugas")
        print(f"Username     : {self.__username}")
        print(f"Kelola       : {len(self.__daftar_buku)} buku, "
              f"{len(self.__daftar_anggota)} anggota, "
              f"{len(self.__daftar_peminjaman)} transaksi")
