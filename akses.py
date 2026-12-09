"""Pemetaan identitas OIDC terverifikasi ke izin aplikasi."""
from collections.abc import Mapping
from dataclasses import dataclass
from time import time


@dataclass(frozen=True)
class Akun:
    peran: str
    id_lokal: str


def cari_akses(klaim, aturan):
    subjek = klaim.get("sub")
    penerbit = klaim.get("iss")
    kedaluwarsa = klaim.get("exp")
    if not isinstance(kedaluwarsa, (float, int)) or not kedaluwarsa > time():
        return None
    if not isinstance(subjek, str) or not subjek or not penerbit or penerbit != aturan.get("issuer"):
        return None
    daftar = aturan.get("akun", {})
    if not isinstance(daftar, Mapping):
        return None
    entri = daftar.get(subjek)
    if not isinstance(entri, Mapping) or entri.get("peran") not in ("anggota", "petugas"):
        return None
    identitas = entri.get("id")
    if not isinstance(identitas, str) or not identitas.strip():
        return None
    return Akun(entri["peran"], identitas)
