"""Final dinleme ve Hype: modlardan bağımsız çekirdek (aiohttp'siz, saf mantık).

Bir finalin "defteri": kabul edilen Hype'ların günlüğü (kalıcı) ve ondan türeyen
toplamlar. Tablo her zaman günlükten yeniden kurulabilir (yeniden başlatma, sınama).
Saat sunucudadır: Hype'ın düştüğü an sunucunun çalma saatinden; istemcinin
bildirdiği an (çıkış gecikmesi düşülmüş) yalnız SAAT_PAY içindeyse kullanılır.

Kurallar (Güven, 2026-10-20): kişi başına bölüm başına 3 Hype, basışlar arasında
bekleme yok, puan yüksek (+100), düette her sahibe tam puan. Emoji de Hype olarak
atılabilir (aynı hak ve puan, yalnız görünüşü farklı). İzleyici rolü için yer
açık: izleyicinin Hype'ı günlüğe ve bölüm sayısına girer, oyuncuya puan vermez.
Ayrıntı: 06 Kararlar/KIO Final Dinleme ve Hype Planı.md.
"""
from __future__ import annotations

import math
import time

HYPE_PUAN = 100       # kabul edilen her Hype: bölüm sahibine (düette her sahibe tam)
BOLUM_SINIR = 3       # kişi başına, bölüm başına, final başına en çok Hype
GEC_PAY = 0.8         # bölüm bittikten sonra bu kadar içinde basılan Hype o bölüme
SAAT_PAY = 1.5        # istemci anı sunucu anından en çok bu kadar sapabilir (sn)
DALGA_SURE = 3.0      # bu süre içinde (sunucu duvar saati) ...
DALGA_KISI = 3        # ... bu kadar farklı kişi aynı bölüme → Hype dalgası
DALGA_EK = 50         # dalgayı tamamlayan Hype'a ek puan
TABLO_BOLUM = 10      # tabloda gösterilen bölüm sayısı
EMOJI = ("🔥", "😍", "👏", "🤩", "😂", "💯")   # Hype olarak atılabilenler; ilki varsayılan
OYUNCU, IZLEYICI = "oyuncu", "izleyici"
KURAL = {"puan": HYPE_PUAN, "sinir": BOLUM_SINIR, "gec": GEC_PAY, "dalga_ek": DALGA_EK, "emoji": list(EMOJI)}


def now_ms() -> float:
    return time.time() * 1000          # kio.party.server.now_ms ile aynı (istemci saat eşitlemesi)


def bolum_bul(bolumler: list[dict], ft: float) -> dict | None:
    """ft anında çalan bölüm (iç içeyse kısa olan); yoksa GEC_PAY içinde biten son bölüm."""
    icinde = [b for b in bolumler if b["s"] <= ft <= b["e"]]
    if icinde:
        return min(icinde, key=lambda b: b["e"] - b["s"])
    gec = [b for b in bolumler if 0 < ft - b["e"] <= GEC_PAY]
    return max(gec, key=lambda b: b["e"]) if gec else None


class Calma:
    """Ortak çalma saati, final zamanında (sn). at: sunucu ms (Dublaj playback ile aynı biçim)."""

    def __init__(self, sure: float):
        self.sure, self.playing, self.ft, self.at = float(sure), False, 0.0, now_ms()

    def an(self) -> float:
        t = self.ft + ((now_ms() - self.at) / 1000 if self.playing else 0.0)
        return min(t, self.sure)

    def ayarla(self, playing: bool, ft: float) -> None:
        self.playing, self.ft, self.at = playing, max(0.0, min(float(ft), self.sure)), now_ms()

    def caliyor(self) -> bool:
        return self.playing and self.an() < self.sure

    def view(self) -> dict:
        return {"playing": self.caliyor(), "ft": round(self.ft, 3), "at": self.at, "sure": self.sure}


class Defter:
    """Bir finalin Hype defteri. bolumler: [{id, s, e, kim: [pid], ad?}] final zamanında.
    Günlük kaydı: {b, to, from, ft, at, p, d, e} (+ izleyicide r: "izleyici", p 0, to boş)."""

    def __init__(self, bolumler: list[dict], kayit: list[dict] | None = None):
        self.bolumler = [dict(b, id=str(b["id"]), kim=list(b["kim"])) for b in bolumler]
        self._sira: dict[str, int] = {}               # pid → haritada ilk görünme (son eşitlik bozucu)
        for b in self.bolumler:
            for p in b["kim"]:
                self._sira.setdefault(p, len(self._sira))
        self.kayit: list[dict] = []
        self.kisi_p: dict[str, int] = {}
        self.kisi_n: dict[str, int] = {}
        self.kisi_at: dict[str, float] = {}           # o puana ulaştığı an (eşitlikte önce ulaşan üstte)
        self.bolum_p: dict[str, int] = {}
        self.bolum_n: dict[str, int] = {}
        self.bolum_kim: dict[str, set[str]] = {}
        self.bolum_iz: dict[str, int] = {}            # izleyici Hype'ları (puansız)
        self.verdi: dict[tuple[str, str], int] = {}   # (veren, bölüm) → sayı
        for k in kayit or []:
            self._isle(k)

    def _isle(self, k: dict) -> None:
        self.kayit.append(k)
        b = k["b"]
        self.verdi[(k["from"], b)] = self.verdi.get((k["from"], b), 0) + 1
        if k.get("r") == IZLEYICI:
            self.bolum_iz[b] = self.bolum_iz.get(b, 0) + 1
            return
        p = k["p"]
        self.bolum_p[b] = self.bolum_p.get(b, 0) + p
        self.bolum_n[b] = self.bolum_n.get(b, 0) + 1
        self.bolum_kim.setdefault(b, set()).add(k["from"])
        for to in k["to"]:
            self.kisi_p[to] = self.kisi_p.get(to, 0) + p
            self.kisi_n[to] = self.kisi_n.get(to, 0) + 1
            self.kisi_at[to] = k["at"]

    def hype(self, pid: str, ft_sunucu: float, ft_istemci: float | None = None, *,
             e: str | None = None, rol: str = OYUNCU, at: float | None = None) -> dict:
        """Basışı dener → {"ok": True, "k", "dalga", "kalan"} ya da {"ok": False, "neden", …}.
        Ret nedenleri: bos (kimse söylemiyor), kendi (kendi bölümü), sinir (3/3)."""
        at = now_ms() if at is None else at
        yakin = (isinstance(ft_istemci, (int, float)) and not isinstance(ft_istemci, bool)
                 and abs(ft_istemci - ft_sunucu) <= SAAT_PAY)
        ft = float(ft_istemci) if yakin else ft_sunucu
        b = bolum_bul(self.bolumler, ft)
        if b is None:
            return {"ok": False, "neden": "bos"}
        if pid in b["kim"]:
            return {"ok": False, "neden": "kendi", "b": b["id"]}
        n = self.verdi.get((pid, b["id"]), 0)
        if n >= BOLUM_SINIR:
            return {"ok": False, "neden": "sinir", "b": b["id"], "kalan": 0}
        e = e if e in EMOJI else EMOJI[0]
        if rol == IZLEYICI:
            k = {"b": b["id"], "to": [], "from": pid, "ft": round(ft, 2), "at": at, "p": 0, "d": False,
                 "e": e, "r": IZLEYICI}
            self._isle(k)
            return {"ok": True, "k": k, "dalga": False, "kalan": BOLUM_SINIR - n - 1}
        once = {k["from"] for k in self.kayit
                if k["b"] == b["id"] and k.get("r") != IZLEYICI and at - k["at"] <= DALGA_SURE * 1000}
        dalga = pid not in once and len(once) + 1 == DALGA_KISI
        k = {"b": b["id"], "to": list(b["kim"]), "from": pid, "ft": round(ft, 2), "at": at,
             "p": HYPE_PUAN + (DALGA_EK if dalga else 0), "d": dalga, "e": e}
        self._isle(k)
        return {"ok": True, "k": k, "dalga": dalga, "kalan": BOLUM_SINIR - n - 1}

    def tablo(self) -> dict:
        kisiler = sorted(self._sira, key=lambda p: (-self.kisi_p.get(p, 0), self.kisi_at.get(p, math.inf), self._sira[p]))
        bolumler = sorted((b for b in self.bolumler if b["id"] in self.bolum_p),
                          key=lambda b: (-self.bolum_p[b["id"]], -len(self.bolum_kim[b["id"]]), b["s"]))
        return {"kisi": [{"pid": p, "puan": self.kisi_p.get(p, 0), "n": self.kisi_n.get(p, 0)} for p in kisiler],
                "bolum": [{"id": b["id"], "puan": self.bolum_p[b["id"]], "n": self.bolum_n[b["id"]],
                           "kisi": len(self.bolum_kim[b["id"]]), "iz": self.bolum_iz.get(b["id"], 0)}
                          for b in bolumler[:TABLO_BOLUM]],
                "toplam": sum(self.bolum_n.values()), "izleyici": sum(self.bolum_iz.values())}

    def benim(self, pid: str) -> dict[str, int]:
        return {b: n for (f, b), n in self.verdi.items() if f == pid}

    def comert(self) -> list[tuple[str, int]]:
        """Bitiş rozeti: en çok Hype veren oyuncu (puan değil)."""
        say: dict[str, int] = {}
        for k in self.kayit:
            if k.get("r") != IZLEYICI:
                say[k["from"]] = say.get(k["from"], 0) + 1
        return sorted(say.items(), key=lambda x: -x[1])
