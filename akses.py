"""Akun lokal dan perintah untuk membuat akun petugas dari terminal server."""
import argparse
import getpass
import hashlib
import hmac
import secrets
import psycopg
import time
from contextlib import closing
from dataclasses import dataclass

import database


@dataclass(frozen=True)
class Akun:
    peran: str
    id_lokal: str


def siapkan(db):
    with closing(db.sambung()) as con, con:
        con.execute("SELECT pg_advisory_xact_lock(7482001)")
        con.execute(database.SKEMA[1])
        con.execute("""CREATE TABLE IF NOT EXISTS akun (
            kunci TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL,
            peran TEXT NOT NULL CHECK(peran IN ('anggota','petugas')), id_lokal TEXT NOT NULL,
            anggota_id TEXT GENERATED ALWAYS AS (CASE WHEN peran='anggota' THEN id_lokal END) STORED
                CONSTRAINT fk_akun_anggota REFERENCES anggota(id),
            garam BYTEA NOT NULL, sandi BYTEA NOT NULL, gagal INTEGER NOT NULL DEFAULT 0,
            coba_lagi INTEGER NOT NULL DEFAULT 0, UNIQUE(peran, id_lokal))""")


# Verifikator akun awal. Password yang telah diganti tidak diatur ulang.
AKUN_AWAL = (
    ("admin", "P-ADMIN", "20c5d85972790cae4bc07da1185a4934",
     "9b52de72ed2ebd6abe8ad4667566cae5de72703ac6ea565756fb87cd17123379"),
    ("nabil", "A001", "9f3557b003d558c869207ad69b488315",
     "072831f18d009146a2f4fd4994b7563aa42428581833dd132a5084b8612d4233"),
    ("zaki", "A002", "7940f888149ba0811860b583cdc3d16e",
     "c60834cc8af73b8e6858f4efe1359a6ee6aff68454ee8e4dce62b84ce924edad"),
    ("rizal", "A003", "a5383b51313bb7a2eaf67b8a60695817",
     "37823df0b675e13fda434dbd27a76c754875608fb2775cd73a4605c4a6715c26"),
)
NAMA_ANGGOTA_AWAL = {"nabil": ("Nabil", "Akhmad"), "zaki": ("Zaki", "Irsyad"), "rizal": ("Rizal",)}


def pasang_akun_awal(db):
    with db.sambung() as con:
        con.execute("SELECT pg_advisory_xact_lock(7482001)")
        con.execute("CREATE TABLE IF NOT EXISTS inisialisasi (nama TEXT PRIMARY KEY)")
        if not con.execute("INSERT INTO inisialisasi VALUES ('akun_awal_v1') ON CONFLICT DO NOTHING").rowcount:
            return
        for username, identitas, garam, sandi in AKUN_AWAL:
            peran = "petugas" if username == "admin" else "anggota"
            if peran == "anggota":
                profil = con.execute("SELECT nama FROM anggota WHERE id=%s", (identitas,)).fetchone()
                if not profil or profil[0] not in NAMA_ANGGOTA_AWAL[username]:
                    continue
            con.execute("""INSERT INTO akun (kunci, username, peran, id_lokal, garam, sandi)
                        VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                        (secrets.token_hex(32), username, peran, identitas,
                         bytes.fromhex(garam), bytes.fromhex(sandi)))


def ganti_password(db, kunci, password_lama, password_baru):
    if not 12 <= len(password_baru) <= 256:
        raise ValueError("Gunakan password baru sepanjang 12 sampai 256 karakter.")
    with db.sambung() as con:
        row = con.execute("SELECT garam,sandi FROM akun WHERE kunci=%s FOR UPDATE", (kunci,)).fetchone()
        if not row or not hmac.compare_digest(
                hashlib.pbkdf2_hmac("sha256", password_lama.encode(), row[0], 600000), row[1]):
            raise ValueError("Password saat ini tidak sesuai.")
        garam = secrets.token_bytes(16)
        sandi = hashlib.pbkdf2_hmac("sha256", password_baru.encode(), garam, 600000)
        baru = secrets.token_hex(32)
        con.execute("UPDATE akun SET garam=%s,sandi=%s,kunci=%s WHERE kunci=%s", (garam, sandi, baru, kunci))
        return baru


def buat(db, peran, id_lokal, username, password):
    username = username.strip().casefold()
    id_lokal = id_lokal.strip()
    if peran not in ("anggota", "petugas") or not id_lokal or not 1 <= len(username) <= 80:
        raise ValueError("ID dan username harus diisi. Panjang maksimum username 80 karakter.")
    if not 12 <= len(password) <= 256:
        raise ValueError("Gunakan password sepanjang 12 sampai 256 karakter.")
    garam = secrets.token_bytes(16)
    sandi = hashlib.pbkdf2_hmac("sha256", password.encode(), garam, 600000)
    with closing(db.sambung()) as con, con:
        if peran == "anggota" and not con.execute("SELECT 1 FROM anggota WHERE id=%s", (id_lokal,)).fetchone():
            raise ValueError("ID anggota tidak ditemukan.")
        try:
            con.execute("INSERT INTO akun(kunci,username,peran,id_lokal,garam,sandi) VALUES (%s,%s,%s,%s,%s,%s)",
                        (secrets.token_hex(32), username, peran, id_lokal, garam, sandi))
        except psycopg.errors.ForeignKeyViolation as exc:
            raise ValueError("ID anggota tidak ditemukan.") from exc
        except psycopg.errors.UniqueViolation as exc:
            raise ValueError("Username atau identitas ini sudah memiliki akun.") from exc


def daftar_anggota(db, nama, telepon, username, password):
    nama = nama.strip()
    username = username.strip().casefold()
    telepon = telepon.strip()
    if not 1 <= len(nama) <= 100 or not 1 <= len(username) <= 80:
        raise ValueError("Isi nama lengkap dan username.")
    if not (telepon.isascii() and telepon.isdigit() and 8 <= len(telepon) <= 15):
        raise ValueError("Isi nomor telepon dengan 8–15 angka.")
    if not 12 <= len(password) <= 256:
        raise ValueError("Gunakan password sepanjang 12 sampai 256 karakter.")
    identitas = "A-" + secrets.token_hex(8).upper()
    kunci = secrets.token_hex(32)
    garam = secrets.token_bytes(16)
    sandi = hashlib.pbkdf2_hmac("sha256", password.encode(), garam, 600000)
    try:
        with db.sambung() as con:
            # Selaraskan dengan penyimpanan koleksi oleh petugas.
            con.execute("UPDATE versi SET revisi=revisi+1 WHERE id=1")
            con.execute("INSERT INTO anggota (id,nama,no_telepon) VALUES (%s,%s,%s)",
                        (identitas, nama, int(telepon)))
            con.execute("""INSERT INTO akun(kunci,username,peran,id_lokal,garam,sandi)
                        VALUES (%s,%s,'anggota',%s,%s,%s)""",
                        (kunci, username, identitas, garam, sandi))
    except psycopg.errors.UniqueViolation as exc:
        raise ValueError("Pendaftaran gagal. Coba username lain.") from exc
    return kunci


def masuk(db, username, password):
    if len(password) > 256:
        return None
    with closing(db.sambung()) as con, con:
        row = con.execute("SELECT kunci,garam,sandi,coba_lagi FROM akun WHERE username=%s",
                          (username.strip().casefold(),)).fetchone()
        now = int(time.time())
        if row and row[3] > now:
            return None
        hasil = hashlib.pbkdf2_hmac("sha256", password.encode(), row[1] if row else bytes(16), 600000)
        if not row:
            return None
        if not hmac.compare_digest(hasil, row[2]):
            con.execute("""UPDATE akun SET gagal=(gagal+1)%%5,
                        coba_lagi=CASE WHEN gagal>=4 THEN %s ELSE coba_lagi END
                        WHERE kunci=%s AND coba_lagi<=%s""", (now + 60, row[0], now))
            return None
        ok = con.execute("UPDATE akun SET gagal=0,coba_lagi=0 WHERE kunci=%s AND coba_lagi<=%s",
                         (row[0], now)).rowcount
        return row[0] if ok else None


def sesi(db, kunci):
    with closing(db.sambung()) as con:
        row = con.execute("SELECT peran,id_lokal FROM akun WHERE kunci=%s", (kunci,)).fetchone()
    return Akun(*row) if row else None


def cabut_anggota(db, identitas):
    with closing(db.sambung()) as con, con:
        return con.execute("DELETE FROM akun WHERE peran='anggota' AND id_lokal=%s", (identitas,)).rowcount


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Buat akun petugas internal.")
    parser.add_argument("username")
    parser.add_argument("id_petugas")
    args = parser.parse_args()
    db = database.Database(database.lokasi_database())
    if not db.lokasi:
        parser.exit(1, "Atur DATABASE_URL terlebih dahulu.\n")
    siapkan(db)
    pertama = getpass.getpass("Password petugas (minimal 12 karakter): ")
    if pertama != getpass.getpass("Ulangi password: "):
        parser.exit(1, "Kedua password berbeda.\n")
    try:
        buat(db, "petugas", args.id_petugas, args.username, pertama)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    print("Akun petugas siap digunakan.")
