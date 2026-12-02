from datetime import date, timedelta

class Peminjaman:
    LAMA_PINJAM = 7      
    DENDA_PER_HARI = 1000 
    BATAS_PERPANJANG = 1   # maksimal perpanjangan per peminjaman
    LAMA_PERPANJANG = 7    # tambahan hari tiap perpanjangan

    STATUS_DIPINJAM = "Dipinjam"
    STATUS_DIKEMBALIKAN = "Dikembalikan"

    def __init__(self, id_peminjaman, anggota, buku, tanggal_pinjam):
        self.__id_peminjaman = id_peminjaman
        self.__anggota = anggota
        self.__buku = buku
        self.__tanggal_pinjam = tanggal_pinjam
        self.__tanggal_kembali = None
        self.__status = "Belum diproses"
        self.__jumlah_perpanjang = 0

    def pulihkan(self, status, tanggal_kembali, jumlah_perpanjang):
        """Pulihkan keadaan dari database (stok buku TIDAK diubah)."""
        self.__status = status
        self.__tanggal_kembali = tanggal_kembali
        self.__jumlah_perpanjang = jumlah_perpanjang

    def get_id(self):
        return self.__id_peminjaman

    def get_anggota(self):
        return self.__anggota

    def get_buku(self):
        return self.__buku

    def get_status(self):
        return self.__status

    def get_tanggal_pinjam(self):
        return self.__tanggal_pinjam

    def get_tanggal_kembali(self):
        return self.__tanggal_kembali

    def get_jumlah_perpanjang(self):
        return self.__jumlah_perpanjang

    def get_jatuh_tempo(self):
        """Tanggal pinjam + lama pinjam + total perpanjangan."""
        tambahan = self.__jumlah_perpanjang * self.LAMA_PERPANJANG
        return self.__tanggal_pinjam + timedelta(days=self.LAMA_PINJAM + tambahan)

    def sisa_hari(self, hari_ini=None):
        """Sisa hari sampai jatuh tempo (negatif = sudah terlambat)."""
        return (self.get_jatuh_tempo() - (hari_ini or date.today())).days

    def terlambat(self, hari_ini=None):
        return self.__status == self.STATUS_DIPINJAM and self.sisa_hari(hari_ini) < 0

    def bisa_diperpanjang(self, hari_ini=None):
        return (self.__status == self.STATUS_DIPINJAM
                and self.__jumlah_perpanjang < self.BATAS_PERPANJANG
                and not self.terlambat(hari_ini))

    def perpanjang(self, hari_ini=None):
        """Perpanjang masa pinjam; kembalikan jatuh tempo baru."""
        if self.__status != self.STATUS_DIPINJAM:
            raise ValueError("Hanya buku yang sedang dipinjam yang bisa diperpanjang")
        if self.terlambat(hari_ini):
            raise ValueError("Peminjaman sudah terlambat, kembalikan buku terlebih dahulu")
        if self.__jumlah_perpanjang >= self.BATAS_PERPANJANG:
            raise ValueError(f"Perpanjangan maksimal {self.BATAS_PERPANJANG} kali")
        self.__jumlah_perpanjang += 1
        return self.get_jatuh_tempo()

    def denda_berjalan(self, hari_ini=None):
        """Estimasi denda jika buku dikembalikan hari ini."""
        if self.__status != self.STATUS_DIPINJAM:
            return self.hitung_denda()
        return max(0, -self.sisa_hari(hari_ini)) * self.DENDA_PER_HARI

    def proses_pinjam(self):
        """Kurangi stok buku dan tandai transaksi sebagai Dipinjam."""
        self.__buku.kurangi_stok()
        self.__status = self.STATUS_DIPINJAM

    def proses_pengembalian(self, tanggal_kembali):
        """Tambah stok, tandai Dikembalikan, kembalikan nilai denda."""
        if self.__status != self.STATUS_DIPINJAM:
            raise ValueError("Buku ini tidak sedang dipinjam")
        self.__tanggal_kembali = tanggal_kembali
        self.__buku.tambah_stok()
        self.__status = self.STATUS_DIKEMBALIKAN
        return self.hitung_denda()

    def hitung_denda(self):
        """Denda = hari terlambat x DENDA_PER_HARI."""
        if self.__tanggal_kembali is None:
            return 0
        hari_terlambat = (self.__tanggal_kembali - self.get_jatuh_tempo()).days
        return max(0, hari_terlambat) * self.DENDA_PER_HARI

    def tampilkan_detail(self):
        print(f"ID Peminjaman : {self.__id_peminjaman}")
        print(f"Anggota       : {self.__anggota.get_nama()}")
        print(f"Buku          : {self.__buku.get_judul()}")
        print(f"Tgl Pinjam    : {self.__tanggal_pinjam}")
        print(f"Tgl Kembali   : {self.__tanggal_kembali or '-'}")
        print(f"Jatuh Tempo   : {self.get_jatuh_tempo()}")
        print(f"Status        : {self.__status}")
