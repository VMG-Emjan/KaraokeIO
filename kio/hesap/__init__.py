"""Üyelik (hesap) sistemi: bütün modların ortak katmanı (karar 4.2 a, 2026-11-23).

Misafir yolu olduğu gibi kalır; hesap odanın içine girmez (oda kendi geçici anahtarını verir). Hesap verisi
kalıcıdır ve oda verisinden ayrı durur: SQLite, `_dublaj` dışında kendi klasöründe (Değişmez #33'ün dışında).

Bayrak: KIO_HESAP=1 değilse /hesap/ hiç bağlanmaz (404), yalnız misafir yolu vardır (karar 4.8 a). Yayında bayrak
ancak yasal ön koşullar dolunca açılır: `06 Kararlar/KIO Herkese Açılış Devri.md` §2 C2–C5.

Bölümler: sureler (saklama süreleri, tek yerde), db (şema ve işlemler), parola (argon2id), eposta (sürücüler ve
metinler), server (HTTP uçları, oturum çerezi, CSRF, sınırlar, bakım). Aşamalar: KIO Herkese Açılış Devri §4.2.
"""
from __future__ import annotations

import os
from pathlib import Path


def mount(app) -> None:
    """Site sunucusuna /hesap/ bölümünü bağlar (kio/party/server.py). Bayrak kapalıysa hiçbir şey bağlanmaz ve
    hesap kodu içe aktarılmaz: argon2-cffi kurulu olmayan ortam (eski kap, başka bilgisayar) bugünkü gibi çalışır."""
    if os.environ.get("KIO_HESAP") != "1":
        return
    from .server import make_app
    klasor = Path(os.environ.get("KIO_HESAP_DIR") or Path.home() / "KaraokeIO-hesap")
    app.add_subapp("/hesap/", make_app(klasor, site=os.environ.get("KIO_SITE")))
