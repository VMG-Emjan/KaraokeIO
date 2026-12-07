"""Parola özeti: argon2id (argon2-cffi). Düz parola hiçbir yere yazılmaz, günlüğe girmez.

Sunucu küçük ve başka hizmetlerle ortak: özet 64 MB bellek ister, bu yüzden aynı anda en çok iki özet hesaplanır
(server.py'deki kilit). Kurulum: yalnız `pip install argon2-cffi` (düz `pip install -r requirements.txt` yapılmaz).
"""
from __future__ import annotations

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

EN_AZ, EN_COK = 8, 200
_h = PasswordHasher()                       # argon2id, t=3, m=64 MB, p=4 (kütüphanenin varsayılanı)
_SAHTE = _h.hash("kayıtlı olmayan e-posta için sahte özet")   # bilinmeyen e-postada da aynı süre harcansın


def uygun(parola) -> bool:
    return isinstance(parola, str) and EN_AZ <= len(parola) <= EN_COK


def ozet(parola: str) -> str:
    return _h.hash(parola)


def dogru(ozet_: str | None, parola: str) -> bool:
    """Özet yoksa (hesap yok) sahte özetle karşılaştırır: yanıt süresi hesabın var olup olmadığını ele vermez."""
    try:
        _h.verify(ozet_ or _SAHTE, parola)
        return bool(ozet_)
    except (VerificationError, InvalidHashError):
        return False


def eskimis(ozet_: str) -> bool:
    """Kütüphanenin ayarları güçlendiyse girişte özet yenilenir."""
    try:
        return _h.check_needs_rehash(ozet_)
    except InvalidHashError:
        return False
