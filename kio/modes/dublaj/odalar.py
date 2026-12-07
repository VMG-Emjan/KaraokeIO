"""Dublaj odaları: oda kur, bağlantı kodunu paylaş, kodla katıl.

Hesap yok: kurulan her odanın 6 karakterlik kodu odanın tek anahtarıdır. Kodu
bilen girer; bilmeyen odanın var olup olmadığını öğrenemez (her yanlışa aynı
404). Düzen UnshapedX D&D'nin davet kodundan (karışan harfler yok, gösterim
K7Q-F3M); farkı yanlış kod sınırının hesap değil IP başına olması.

Oda geçicidir: içinde bağlı kimse kalmayınca BOS_KAPAT sonra kapanır, klasörü
(bölümler, kayıtlar, fotoğraflar) silinir (Güven, 2026-10-20: "odada aktif
oyuncu yoksa oda kapanır"). Bekleme süresi ekranı kilitlenen ya da sayfayı
yenileyen telefon odayı kaybetmesin diye.

Her oda kendi klasöründe: <_dublaj>/odalar/<KOD>/ (state.json, takes/, foto/);
sunucu yeniden başlarsa açık odalar geri gelir. Ayrı ses deposu (ses.py)
videoya göredir, odalar ortak kullanır.
"""
from __future__ import annotations

import os
import re
import secrets
import shutil
import time
from pathlib import Path

from aiohttp import web

KOD_ABECE = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"   # I, L, O, 0, 1 yok: okunurken karışmasın
KOD_UZUNLUK = 6
BOS_KAPAT = float(os.environ.get("KIO_ODA_BOS") or 5 * 60)   # bağlı kimse kalmayan oda bu kadar sonra kapanır (sn; sınama kısaltır)
KURMA_SAATTE = 5           # IP başına saatte kurulabilecek oda
YANLIS_SINIR = 10          # 15 dk'da bu kadar yanlış kod → 15 dk kilit (IP başına)
YANLIS_PENCERE = 15 * 60
EN_COK_ODA = 30            # aynı anda açık oda (küçük sunucu: öteki projelerle ortak)


def norm(kod: str) -> str:
    """Kullanıcının yazdığını kanonik koda çevirir: büyük harf, harf/rakam dışı atılır."""
    return re.sub(r"[^A-Z0-9]", "", str(kod or "").upper())


def gecerli(kod: str) -> bool:
    return len(kod) == KOD_UZUNLUK and all(c in KOD_ABECE for c in kod)


def goster(kod: str) -> str:
    return f"{kod[:3]}-{kod[3:]}"


def istek_ip(request: web.Request) -> str:
    """İstek sunucunun ortak Caddy'sinden gelir (konteyner yalnız `expose`): Caddy'nin
    eklediği son X-Forwarded-For değeri istemcinin IP'sidir. Yerelde doğrudan bağlantı."""
    xff = request.headers.get("X-Forwarded-For", "")
    return xff.split(",")[-1].strip() if xff else (request.remote or "?")


class Odalar:
    def __init__(self, root: Path, yeni_oda):
        """root: _dublaj klasörü. yeni_oda(klasör, kod) → Room."""
        self.root = root / "odalar"
        self.root.mkdir(parents=True, exist_ok=True)
        self.yeni_oda = yeni_oda
        self.acik: dict[str, object] = {}
        self.bos_since: dict[str, float] = {}     # kod → bağlı kimsenin kalmadığı an
        self.yanlis: dict[str, list[float]] = {}
        self.kilit: dict[str, float] = {}
        self.kurma: dict[str, list[float]] = {}
        now = time.time()
        for d in self.root.iterdir():             # yeniden başlama: açık odalar geri gelir, bekleme süresi baştan
            if d.is_dir() and gecerli(d.name):
                self.acik[d.name] = self.yeni_oda(d, d.name)
                self.bos_since[d.name] = now

    # --- sınırlar --------------------------------------------------------------
    def _kilitli(self, ip: str) -> None:
        if self.kilit.get(ip, 0) > time.time():
            raise web.HTTPTooManyRequests(text="Çok fazla yanlış kod denendi. 15 dakika sonra tekrar dene.")

    def _yanlis(self, ip: str) -> None:
        now = time.time()
        L = [t for t in self.yanlis.get(ip, []) if t > now - YANLIS_PENCERE] + [now]
        self.yanlis[ip] = L
        if len(L) >= YANLIS_SINIR:
            self.kilit[ip], self.yanlis[ip] = now + YANLIS_PENCERE, []

    # --- işlemler --------------------------------------------------------------
    def kur(self, ip: str):
        """Yeni oda ve kodu → Room. Kuran henüz bağlanmadığı için bekleme süresi şimdi başlar."""
        now = time.time()
        L = [t for t in self.kurma.get(ip, []) if t > now - 3600]
        if len(L) >= KURMA_SAATTE:
            raise web.HTTPTooManyRequests(text="Bu saatte çok oda kuruldu. Biraz sonra tekrar dene.")
        if len(self.acik) >= EN_COK_ODA:
            raise web.HTTPServiceUnavailable(text="Şu an çok oda açık; biraz sonra tekrar dene.")
        while True:
            kod = "".join(secrets.choice(KOD_ABECE) for _ in range(KOD_UZUNLUK))
            if kod not in self.acik and not (self.root / kod).exists():
                break
        self.kurma[ip] = L + [now]
        self.acik[kod] = self.yeni_oda(self.root / kod, kod)
        self.bos_since[kod] = now
        return self.acik[kod]

    def bul(self, kod: str, ip: str):
        """Açık oda; yoksa 404 ve yanlış sayılır (IP başına sınır)."""
        self._kilitli(ip)
        oda = self.acik.get(norm(kod))
        if oda is None:
            self._yanlis(ip)
            raise web.HTTPNotFound(text="Bu kodla açık bir oda yok.")
        return oda

    def kapat(self) -> list[str]:
        """Bağlı kimsenin kalmadığı odayı BOS_KAPAT sonra kapatır, klasörünü siler → kapanan kodlar."""
        now, kapanan = time.time(), []
        for kod, oda in list(self.acik.items()):
            if oda.sockets:
                self.bos_since.pop(kod, None)
                continue
            if now - self.bos_since.setdefault(kod, now) < BOS_KAPAT:
                continue
            del self.acik[kod]
            self.bos_since.pop(kod, None)
            d = self.root / kod
            if d.parent == self.root and gecerli(d.name):
                shutil.rmtree(d, ignore_errors=True)
            kapanan.append(kod)
        return kapanan
