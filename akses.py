"""Akun lokal dan perintah untuk membuat akun petugas dari terminal server."""
import argparse
import getpass
import hashlib
import hmac
import secrets
import sqlite3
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
        con.execute("""CREATE TABLE IF NOT EXISTS akun (
            kunci TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL,
            peran TEXT NOT NULL CHECK(peran IN ('anggota','petugas')), id_lokal TEXT NOT NULL,
            garam BLOB NOT NULL, sandi BLOB NOT NULL, gagal INTEGER NOT NULL DEFAULT 0,
            coba_lagi INTEGER NOT NULL DEFAULT 0, UNIQUE(peran, id_lokal))""")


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
        con.execute("BEGIN IMMEDIATE")
        if peran == "anggota" and not con.execute("SELECT 1 FROM anggota WHERE id=?", (id_lokal,)).fetchone():
            raise ValueError("ID anggota tidak ditemukan.")
        try:
            con.execute("INSERT INTO akun(kunci,username,peran,id_lokal,garam,sandi) VALUES (?,?,?,?,?,?)",
                        (secrets.token_hex(32), username, peran, id_lokal, garam, sandi))
        except sqlite3.IntegrityError as exc:
            raise ValueError("Username atau identitas ini sudah memiliki akun.") from exc


def masuk(db, username, password):
    if len(password) > 256:
        return None
    with closing(db.sambung()) as con, con:
        row = con.execute("SELECT kunci,garam,sandi,coba_lagi FROM akun WHERE username=?",
                          (username.strip().casefold(),)).fetchone()
        now = int(time.time())
        if row and row[3] > now:
            return None
        hasil = hashlib.pbkdf2_hmac("sha256", password.encode(), row[1] if row else bytes(16), 600000)
        if not row:
            return None
        if not hmac.compare_digest(hasil, row[2]):
            con.execute("""UPDATE akun SET gagal=(gagal+1)%5,
                        coba_lagi=CASE WHEN gagal>=4 THEN ? ELSE coba_lagi END
                        WHERE kunci=? AND coba_lagi<=?""", (now + 60, row[0], now))
            return None
        ok = con.execute("UPDATE akun SET gagal=0,coba_lagi=0 WHERE kunci=? AND coba_lagi<=?",
                         (row[0], now)).rowcount
        return row[0] if ok else None


def sesi(db, kunci):
    with closing(db.sambung()) as con:
        row = con.execute("SELECT peran,id_lokal FROM akun WHERE kunci=?", (kunci,)).fetchone()
    return Akun(*row) if row else None


def cabut_anggota(db, identitas):
    with closing(db.sambung()) as con, con:
        return con.execute("DELETE FROM akun WHERE peran='anggota' AND id_lokal=?", (identitas,)).rowcount


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Buat akun petugas internal.")
    parser.add_argument("username")
    parser.add_argument("id_petugas")
    args = parser.parse_args()
    db = database.Database(database.lokasi_database())
    siapkan(db)
    pertama = getpass.getpass("Password petugas (minimal 12 karakter): ")
    if pertama != getpass.getpass("Ulangi password: "):
        parser.exit(1, "Kedua password berbeda.\n")
    try:
        buat(db, "petugas", args.id_petugas, args.username, pertama)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    print("Akun petugas siap digunakan.")
