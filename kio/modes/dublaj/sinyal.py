"""WebRTC sinyali (masaüstü uygulaması Aşama 2.2; KIO Oda ve P2P Tasarımı §3). Yalnız KIO_P2P=1 iken.

Oyuncular şarkı parçalarını birbirine P2P (veri kanalı) yollar; sunucu sesi görmez, yalnız bağlantı
kurulsun diye offer / answer / ICE adayını odadaki öteki oyuncuya iletir:

    istemci → sunucu   {t: "rtc", to: <pid>, d: {type, sdp | candidate, bag, hedef}}
    sunucu  → alıcı    {t: "rtc", from: <pid>, d: {...süzülmüş...}}

- `from`'u sunucu yazar (istemcinin yolladığı yok sayılır); `to` aynı odada, bağlı ve kendisi değil.
- `d` yeniden kurulur: yalnız bilinen alanlar, türleri denetlenmiş. `bag` gönderenin bağlantı kimliği,
  `hedef` alıcının bilinen bağlantı kimliği (eski bağlantının iletisi istemcide düşer; p2p.js).
- Boyut `json.loads`'tan ÖNCE ölçülür (RTC_EN_COK); WS'in kendi sınırı WS_EN_COK (aşan bağlantıyı aiohttp kapatır).
- Oyuncu başına kova (KOVA iletisi, saniyede DOLUM). Her ihlal sessizce düşer, bağlantı kopmaz.
- Hedefin bağlantısı yollarken kapanırsa (ConnectionResetError / RuntimeError) ileti düşer; gönderenin WS'i kopmaz.
- P2P şarkı iletileri (sarki.MESAJLAR: sarki_ekle, hazirlik, sunabilir, p2p_merhaba) ayrı kovadan (KOVA_SARKI,
  DOLUM_SARKI; izin_sarki): her biri odaya yayın tetikleyebilir. Sayfa düşen iletiyi yeniden yollamaz, sınır geniş tutuldu.
"""
from __future__ import annotations

import json
import re
import time

RTC_EN_COK = 16 * 1024          # bayt: tek rtc iletisi (SDP birkaç KB, aday ~300 B)
WS_EN_COK = 256 * 1024          # bayt: P2P açıkken WS iletisi (en büyük oyun iletisi 300 bölümlük yapıştırma, ~30 KB)
KOVA, DOLUM = 120, 30.0         # oyuncu başına: anlık en çok 120 ileti, saniyede 30 dolar (7 eş × ~15 ileti açılışta)
KOVA_SARKI, DOLUM_SARKI = 60, 10.0   # oyuncu başına P2P şarkı iletisi (sayfa bir eşlemede en çok ~12 yollar)
TURLER = ("offer", "answer", "candidate")
BAG_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
ADAY_EN_COK = 1024              # karakter: tek ICE aday satırı


def rtc_gibi(ham: str) -> bool:
    """Ayrıştırmadan önce: iletinin başı rtc mi (istemci JSON.stringify ile `t`'yi başa yazar)."""
    return ham[:24].replace(" ", "").startswith('{"t":"rtc"')


def _bag(x) -> str | None:
    return x if isinstance(x, str) and BAG_RE.match(x) else None


def temiz(d) -> dict | None:
    """İstemcinin `d`'sinden iletilecek olanı kurar; uymayan → None (düşer)."""
    if not isinstance(d, dict) or d.get("type") not in TURLER:
        return None
    out = {"type": d["type"], "bag": _bag(d.get("bag")), "hedef": _bag(d.get("hedef"))}
    if out["bag"] is None:
        return None
    if d["type"] in ("offer", "answer"):
        if not isinstance(d.get("sdp"), str) or not d["sdp"].startswith("v=0"):
            return None
        return out | {"sdp": d["sdp"]}
    c = d.get("candidate")
    if c is None:                                   # aday toplama bitti
        return out | {"candidate": None}
    if not isinstance(c, dict) or not isinstance(c.get("candidate"), str) or len(c["candidate"]) > ADAY_EN_COK:
        return None
    mid, idx, uf = c.get("sdpMid"), c.get("sdpMLineIndex"), c.get("usernameFragment")
    if (mid is not None and (not isinstance(mid, str) or len(mid) > 32)) \
            or (idx is not None and (not isinstance(idx, int) or isinstance(idx, bool) or not 0 <= idx < 64)) \
            or (uf is not None and (not isinstance(uf, str) or len(uf) > 256)):
        return None
    return out | {"candidate": {"candidate": c["candidate"], "sdpMid": mid, "sdpMLineIndex": idx, "usernameFragment": uf}}


class Sinyal:
    def __init__(self) -> None:
        self.kova: dict[tuple[str, str], list[float]] = {}   # (oda, oyuncu) → [kalan, son an]
        self.kova_sarki: dict[tuple[str, str], list[float]] = {}
        self.iletilen = 0                                     # bayt (sınama: sunucudan ses geçmiyor)
        self.dusen = 0

    @staticmethod
    def _kova(kovalar: dict, kod: str, pid: str, boy: int, dolum: float) -> bool:
        now = time.monotonic()
        k = kovalar.setdefault((kod, pid), [float(boy), now])
        k[0], k[1] = min(boy, k[0] + (now - k[1]) * dolum), now
        if k[0] < 1:
            return False
        k[0] -= 1
        return True

    def _izin(self, kod: str, pid: str) -> bool:
        return self._kova(self.kova, kod, pid, KOVA, DOLUM)

    def izin_sarki(self, kod: str, pid: str) -> bool:
        """P2P şarkı iletisi geçebilir mi (ayrı kova); geçemeyen sessizce düşer."""
        if self._kova(self.kova_sarki, kod, pid, KOVA_SARKI, DOLUM_SARKI):
            return True
        self.dusen += 1
        return False

    def on_ele(self, ham: str) -> bool:
        """json.loads'tan önce: büyük rtc iletisi ayrıştırılmadan düşer → True."""
        if len(ham) > RTC_EN_COK and rtc_gibi(ham):
            self.dusen += 1
            return True
        return False

    async def ilet(self, room, m: dict, pid: str, ham: str) -> None:
        """Ayrıştırılmış rtc iletisini odadaki alıcıya yollar; uymayan sessizce düşer."""
        if not self._izin(room.kod, pid) or len(ham.encode("utf-8")) > RTC_EN_COK:   # kova önce: bozuk ileti seli de sayılır
            self.dusen += 1
            return
        to = m.get("to")
        hedef = room.players.get(to) if isinstance(to, str) and to != pid else None
        d = temiz(m.get("d"))
        if not hedef or hedef.get("ws") is None or hedef["ws"].closed or d is None:
            self.dusen += 1
            return
        veri = json.dumps({"t": "rtc", "from": pid, "d": d}, ensure_ascii=False)
        try:
            await hedef["ws"].send_str(veri)
        except (ConnectionError, RuntimeError):     # hedef bu arada kapandı: ileti düşer, gönderen etkilenmez
            self.dusen += 1
            return
        self.iletilen += len(veri)

    def unut(self, kod: str) -> None:
        """Oda kapandı: kovaları bırak."""
        self.kova = {k: v for k, v in self.kova.items() if k[0] != kod}
        self.kova_sarki = {k: v for k, v in self.kova_sarki.items() if k[0] != kod}
