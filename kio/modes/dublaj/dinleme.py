"""Dublaj'da final dinleme ve Hype (kio/dinleme.py çekirdeğinin oda bağlantısı).

Oda başına tek açık dinleme oturumu (bellekte; Room'a dokunmadan WeakKeyDictionary).
Dinleme sayfası odanın WS'ini kullanır: kimlik ve hello aynı, oda dinlerken
kapanmaz, sohbet duyurusu odanın sayfasına da düşer. Odanın sayfası bilmediği
dinle* / hype iletilerini yok sayar.

Günlük _dublaj/odalar/<KOD>/hype/<video>-<n>.json; tablo ondan kurulur, sunucu
yeniden başlarsa puanlar yerinde kalır. Kabul edilen her Hype'ın puanı odanın genel
puanına da (players.score) eklenir; günlük, state.json ve odanın "Puan" listesi
(state yayını) 1 sn gecikmeli yazılır, her basışta değil. Final kaydında
"bolumler" yoksa (eski final, T1 öncesi) harita bugünkü bölümlerden çıkarılır,
sayfa uyarır (yedek). Ayrıntı: 06 Kararlar/KIO Final Dinleme ve Hype Planı.md.
"""
from __future__ import annotations

import asyncio
import json
import weakref

from aiohttp import web

from ...dinleme import KURAL, Calma, Defter

MESAJLAR = {"dinle_ac", "dinle_iste", "dinle_oynat", "dinle_durdur", "hype"}
_oturum: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()   # Room → Oturum


def harita(v: dict) -> list[dict]:
    """Yedek yol: bugünkü kayıtlı bölümler (final sonrası değişmiş olabilir)."""
    return [{"id": sec["id"], "s": sec["s"], "e": sec["e"], "kim": [tk.get("pid") or sec["p"]], "ad": sec.get("ad", "")}
            for sec in v["sections"] if (tk := v["takes"].get(str(sec["id"])))]


def temizle(room, vid: str) -> None:
    """Silinmiş finallerin (son 3 kuralı) Hype günlükleri de gider."""
    tut = {f"{vid}-{f['n']}.json" for f in room.videos.get(vid, {}).get("finaller", [])}
    for f in (room.root / "hype").glob(f"{vid}-*.json"):
        if f.name not in tut:
            f.unlink(missing_ok=True)


class Oturum:
    def __init__(self, room, vid: str, f: dict):
        self.vid, self.n, self.url = vid, f["n"], f["url"]
        self.yedek = "bolumler" not in f
        self.calma = Calma(f["saniye"])
        self.dosya = room.root / "hype" / f"{vid}-{f['n']}.json"
        try:
            kayit = json.loads(self.dosya.read_text(encoding="utf-8")) if self.dosya.exists() else []
        except (OSError, ValueError):
            kayit = []
        self.defter = Defter(f.get("bolumler") or harita(room.videos[vid]), kayit)
        self._yaz: asyncio.TimerHandle | None = None

    def kaydet_sonra(self, room) -> None:
        if self._yaz is None:
            self._yaz = asyncio.get_running_loop().call_later(1.0, self.kaydet, room)

    def kaydet(self, room) -> None:
        if self._yaz is not None:
            self._yaz.cancel()
        self._yaz = None
        self.dosya.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.dosya.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.defter.kayit, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.dosya)
        room.save()                                   # genel puan
        asyncio.ensure_future(room.broadcast())       # odanın "Puan" listesi

    def goruntu(self, room, pid: str | None) -> dict:
        return {"t": "dinle", "vid": self.vid, "n": self.n, "url": self.url, "yedek": self.yedek,
                "calma": self.calma.view(), "bolumler": self.defter.bolumler, "tablo": self.defter.tablo(),
                "izler": [k["ft"] for k in self.defter.kayit][-300:],           # şeritteki 🔥 izleri
                "genel": {p: room.players[p].get("score", 0) for p in self.defter._sira if p in room.players},
                "benim": self.defter.benim(pid) if pid else {}, "kural": KURAL}


async def yayinla(room, o: Oturum) -> None:
    for ws, pid in list(room.sockets.items()):
        if not ws.closed:
            await ws.send_json(o.goruntu(room, pid))


def _sayi(x) -> float | None:
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


async def handle(room, ws: web.WebSocketResponse, m: dict, pid: str) -> None:
    t, o = m["t"], _oturum.get(room)
    if t == "dinle_ac":
        v = room.vid
        try:
            n = int(m.get("n", 0))
        except (TypeError, ValueError):
            n = 0
        f = next((x for x in (v or {}).get("finaller", []) if x["n"] == n), None)
        if not f:
            await ws.send_json({"t": "error", "text": "Bu final bulunamadı (son 3 final saklanır)."})
            return
        if o and o.vid == room.current and o.n == f["n"]:      # zaten açık: yalnız katıl
            await ws.send_json(o.goruntu(room, pid))
            return
        if o and o._yaz:
            o.kaydet(room)
        temizle(room, room.current)
        _oturum[room] = o = Oturum(room, room.current, f)
        await room.say(f"🎧 {room.name(pid)} Final #{f['n']}'i birlikte dinlemeye açtı.")
        await yayinla(room, o)
    elif t == "dinle_iste":
        await ws.send_json(o.goruntu(room, pid) if o else {"t": "dinle", "yok": True})
    elif not o:
        await ws.send_json({"t": "hype_red", "neden": "calmiyor"} if t == "hype" else
                           {"t": "error", "text": "Açık dinleme yok."})
    elif t in ("dinle_oynat", "dinle_durdur"):
        ft = _sayi(m.get("ft"))
        o.calma.ayarla(t == "dinle_oynat", o.calma.an() if ft is None else ft)
        await room.send_all({"t": "dinle_calma", "calma": o.calma.view(), "by": room.name(pid)})
    elif t == "hype":
        if not o.calma.caliyor():
            await ws.send_json({"t": "hype_red", "neden": "calmiyor"})
            return
        r = o.defter.hype(pid, o.calma.an(), _sayi(m.get("ft")), e=m.get("e"))
        if not r["ok"]:
            await ws.send_json({"t": "hype_red", **{k: x for k, x in r.items() if k != "ok"}})
            return
        genel = {}
        for to in r["k"]["to"]:                   # odanın genel puanı da (karar); sayfa sayaç gibi gösterir
            if to in room.players:
                room.players[to]["score"] = genel[to] = room.players[to].get("score", 0) + r["k"]["p"]
        await room.send_all({"t": "hype", "seq": len(o.defter.kayit), **r["k"], "tablo": o.defter.tablo(),
                             "genel": genel})
        o.kaydet_sonra(room)
