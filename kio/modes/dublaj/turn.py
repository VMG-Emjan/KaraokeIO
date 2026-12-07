"""TURN kimliği (Cloudflare Realtime TURN; Aşama 2.2, KIO Oda ve P2P Tasarımı §3). Yalnız KIO_P2P=1 iken.

Doğrudan P2P bağlantı kurulamazsa (simetrik NAT, kurumsal ağ) ya da oyuncu "IP'mi gizle" derse ses
Cloudflare'in TURN sunucusundan geçer. Kimliği sunucu üretir, kısa ömürlü (TTL), oyuncu başına:

    POST {taban}/{KEY_ID}/credentials/generate-ice-servers   Authorization: Bearer {API_TOKEN}   {"ttl": 3600}
      → 201 {"iceServers": [{urls: [stun...]}, {urls: [turn...], username, credential}]}
    POST {taban}/{KEY_ID}/credentials/{username}/revoke   → 204

Gizli değerler dosyada: KIO_TURN_GIZLI dizininde `anahtar_kimligi` ve `belirtec` (sunucuda /opt/karaokeio/turn-gizli/).
İçerikleri günlüğe, yanıta, hata iletisine girmez. Taban adres KIO_TURN_URL (sınamada taklit sunucu).
Gizli dosya yoksa ya da Cloudflare hata verirse yalnız STUN listesi döner: site bozulmaz, yalnız TURN yok.

Üretim kotası (Cloudflare'de her kimlik ücretli trafik açar): sunucu genelinde saatte URETIM_SAATTE, IP başına
URETIM_IP_SAATTE, oda başına URETIM_ODA_SAATTE. Önbellekten verilen sayılmaz. Aşılınca hata değil STUN listesi döner
(bağlantı çoğu ağda yine kurulur). Tek kişinin her yeni oyuncu kimliğiyle genel kotayı tüketmesini IP sınırı keser.

Kimlik oyuncu odadan kesin çıkınca iptal edilir: bağlantısı DONUS sn içinde geri gelmezse (geçici kopma iptal
etmez; tasarım D6), oda kapanınca ya da ileride atılınca (`birak`).
"""
from __future__ import annotations

import asyncio
import os
import re
import time
from pathlib import Path
from urllib.parse import quote

import aiohttp

TABAN = "https://rtc.live.cloudflare.com/v1/turn/keys"
TTL = 3600                      # sn: kimliğin ömrü
TAZE = 600                      # sn: önbellekteki kimliğin en az bu kadar ömrü kaldıysa yeniden verilir
STUN = [{"urls": ["stun:stun.cloudflare.com:3478"]}]
DONUS = float(os.environ.get("KIO_P2P_DONUS") or 60)   # sn: kopan oyuncunun dönüş süresi (sınama kısaltır)
UC_DAKIKADA = 10                # oyuncu başına /turn isteği
URETIM_SAATTE = 300             # sunucu genelinde saatte en çok kimlik üretimi (kota)
# IP başına: bir evden 8 kişi × saatlik yenileme + yeniden girişler; oda başına: 8 oyuncu, gelip gidenlerle (sınama kısaltır)
URETIM_IP_SAATTE = int(os.environ.get("KIO_TURN_IP_SAATTE") or 30)
URETIM_ODA_SAATTE = int(os.environ.get("KIO_TURN_ODA_SAATTE") or 40)
ZAMAN_ASIMI = aiohttp.ClientTimeout(total=5)
KIMLIK_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


class Turn:
    def __init__(self, gizli: Path | None, taban: str | None = None):
        self.gizli = gizli
        self.taban = (taban or TABAN).rstrip("/")
        self.onbellek: dict[tuple[str, str], dict] = {}   # (oda, oyuncu) → {iceServers, kullanici, bitis}
        self.istek: dict[tuple[str, str], list[float]] = {}
        self.uretim: list[float] = []
        self.uretim_ip: dict[str, list[float]] = {}       # IP → üretim anları (son 1 saat)
        self.uretim_oda: dict[str, list[float]] = {}      # oda → üretim anları (son 1 saat)
        self.oturum: aiohttp.ClientSession | None = None
        self.gorevler: set[asyncio.Task] = set()

    async def kapat(self) -> None:
        for g in self.gorevler:
            g.cancel()
        if self.oturum:
            await self.oturum.close()

    def _http(self) -> aiohttp.ClientSession:
        if self.oturum is None or self.oturum.closed:
            self.oturum = aiohttp.ClientSession(timeout=ZAMAN_ASIMI)
        return self.oturum

    def _anahtar(self) -> tuple[str, str] | None:
        """(KEY_ID, API_TOKEN) ya da None. Her istekte okunur: dosyalar sunucu yeniden başlamadan konabilir."""
        if not self.gizli:
            return None
        try:
            kimlik = (self.gizli / "anahtar_kimligi").read_text(encoding="utf-8").strip()
            belirtec = (self.gizli / "belirtec").read_text(encoding="utf-8").strip()
        except OSError:
            return None
        return (kimlik, belirtec) if KIMLIK_RE.match(kimlik) and belirtec and "\n" not in belirtec else None

    def sinir(self, kod: str, pid: str) -> bool:
        """Oyuncu başına dakikada UC_DAKIKADA istek."""
        now = time.time()
        L = [t for t in self.istek.get((kod, pid), []) if t > now - 60]
        if len(L) >= UC_DAKIKADA:
            self.istek[(kod, pid)] = L
            return False
        self.istek[(kod, pid)] = L + [now]
        return True

    def _kota(self, kod: str, ip: str, now: float) -> bool:
        """Üretime yer var mı (genel, IP, oda; son 1 saat). Varsa üçüne de yazar."""
        saat = now - 3600
        self.uretim = [t for t in self.uretim if t > saat]
        self.uretim_ip = {k: L for k, v in self.uretim_ip.items() if (L := [t for t in v if t > saat])}
        oda = [t for t in self.uretim_oda.get(kod, []) if t > saat]
        ipl = self.uretim_ip.get(ip, [])
        if len(self.uretim) >= URETIM_SAATTE or len(ipl) >= URETIM_IP_SAATTE or len(oda) >= URETIM_ODA_SAATTE:
            self.uretim_oda[kod] = oda
            return False
        self.uretim.append(now)
        self.uretim_ip[ip] = ipl + [now]
        self.uretim_oda[kod] = oda + [now]
        return True

    async def kimlik(self, kod: str, pid: str, ip: str = "?") -> dict:
        """{iceServers, ttl, turn}: önbellekte tazesi varsa o, yoksa Cloudflare'den yenisi; anahtar yoksa, kota dolduysa
        ya da Cloudflare hata verirse STUN."""
        now = time.time()
        eski = self.onbellek.get((kod, pid))
        if eski and eski["bitis"] - now > TAZE:
            return {"iceServers": eski["iceServers"], "ttl": int(eski["bitis"] - now), "turn": True}
        anahtar = self._anahtar()
        if not anahtar or not self._kota(kod, ip, now):
            return {"iceServers": STUN, "ttl": TTL, "turn": False}
        sunucular = await self._uret(*anahtar)
        if not sunucular:
            return {"iceServers": STUN, "ttl": TTL, "turn": False}
        kullanici = next((s["username"] for s in sunucular if isinstance(s.get("username"), str)), None)
        if eski and eski["kullanici"] != kullanici:
            self._arka(self._iptal(eski["kullanici"]))       # süresi yaklaşan eski kimlik
        self.onbellek[(kod, pid)] = {"iceServers": sunucular, "kullanici": kullanici, "bitis": now + TTL}
        return {"iceServers": sunucular, "ttl": TTL, "turn": True}

    async def _uret(self, kimlik: str, belirtec: str) -> list[dict] | None:
        try:
            async with self._http().post(f"{self.taban}/{kimlik}/credentials/generate-ice-servers",
                                         headers={"Authorization": f"Bearer {belirtec}"}, json={"ttl": TTL}) as r:
                if r.status not in (200, 201):
                    return None
                d = await r.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            return None
        sunucular = d.get("iceServers") if isinstance(d, dict) else None
        if not isinstance(sunucular, list) or not all(isinstance(s, dict) and s.get("urls") for s in sunucular):
            return None
        return [{k: s[k] for k in ("urls", "username", "credential") if k in s} for s in sunucular]

    async def _iptal(self, kullanici: str | None) -> None:
        anahtar = self._anahtar()
        if not kullanici or not anahtar:
            return
        try:
            async with self._http().post(f"{self.taban}/{anahtar[0]}/credentials/{quote(kullanici, safe='')}/revoke",
                                         headers={"Authorization": f"Bearer {anahtar[1]}"}) as r:
                await r.read()
        except (aiohttp.ClientError, asyncio.TimeoutError):
            pass                                             # TTL dolunca kendiliğinden geçer

    def _arka(self, coro) -> None:
        g = asyncio.ensure_future(coro)
        self.gorevler.add(g)
        g.add_done_callback(self.gorevler.discard)

    async def birak(self, kod: str, pid: str) -> None:
        """Oyuncu kesin çıktı ya da atıldı: kimliği iptal et."""
        self.istek.pop((kod, pid), None)
        if eski := self.onbellek.pop((kod, pid), None):
            await self._iptal(eski["kullanici"])

    async def oda_kapandi(self, kod: str) -> None:
        for k in [k for k in self.onbellek if k[0] == kod]:
            await self.birak(*k)
        self.istek = {k: v for k, v in self.istek.items() if k[0] != kod}
        self.uretim_oda.pop(kod, None)

    def koptu(self, kod: str, pid: str, cevrimici) -> None:
        """Bağlantı koptu: DONUS sn içinde dönmezse (cevrimici() False) kimlik iptal edilir, istek kaydı silinir."""
        if (kod, pid) not in self.onbellek and (kod, pid) not in self.istek:
            return

        async def bekle() -> None:
            await asyncio.sleep(DONUS)
            if not cevrimici():
                await self.birak(kod, pid)
        self._arka(bekle())
