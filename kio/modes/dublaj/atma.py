"""Dublaj'da odadan atma ve davet (2026-12-07, Emircan: "Kicklenen kişi invite ile girebilsin sadece").

Atma P2P bayrağından bağımsız bir oda özelliğidir. Atan: oda sahibi (WS {t: "at", pid}) ya da yönetim
(POST /yonetim/oda/<kod>/at/<pid>). Atılınca o oda için kimlik (pid) ve IP engellenir; engel oda ömrü
boyunca sürer, state.json'a yazılır, oda kapanınca klasörle birlikte silinir (#33).

- Oda sahibi: odaya ilk giren (oda kurulunca kuran hemen girer). Eski kayıtta sahip yoksa oyuncu listesindeki ilk kişi.
  Sahip atılırsa sahiplik bağlı ve engelsiz en eski oyuncuya geçer; kimse yoksa sıradaki giren sahip olur.
- IP diske düz yazılmaz (#34): yalnız sunucu tuzuyla HMAC-SHA256 özeti (oda koduyla; odalar arası eşleşmez).
  Tuz KIO_ATMA_TUZ ya da <_dublaj>/atma_tuz (yoksa üretilir); oda klasöründe durmaz.
- IP engeli yalnız odaya yeni giren kimliğe uygulanır: aynı evden (aynı IP) daha önce girmiş, atılmamış oyuncu
  yeniden bağlanabilir. Atılan aynı kimlikle hiç, yeni kimlikle aynı IP'den giremez.
- Davet: sahip ({t: "davet"}) ya da yönetim (POST /yonetim/oda/<kod>/davet) üretir; bağlantı /o/<KOD>/?davet=<belirteç>.
  Tek kullanımlık, DAVET_SURE (24 saat) geçerli; diskte yalnız belirtecin SHA-256 özeti. Yalnız engelli girişte
  harcanır; davetle giren kişinin kimlik ve IP engeli kalkar. Engelsiz kişi odaya kodla girer (davet harcanmaz).
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time
from pathlib import Path

ATILDI = 4003                       # WS kapanış kodu: oyuncu odadan atıldı (sayfa yeniden bağlanmaz)
DAVET_SURE = float(os.environ.get("KIO_DAVET_SURE") or 24 * 3600)   # sn (sınama kısaltır)
DAVET_EN_COK = 20                   # odada aynı anda geçerli davet
ENGEL_YAZI = "Bu odadan çıkarıldın; yalnız davetle girebilirsin."
_TUZ: bytes = b""


def kurulum(root: Path) -> None:
    """make_app'ten: sunucu tuzu (ortamdan ya da dosyadan; yoksa üretilir)."""
    global _TUZ
    if t := os.environ.get("KIO_ATMA_TUZ"):
        _TUZ = t.encode()
        return
    f = Path(root) / "atma_tuz"
    if not f.exists():
        f.write_text(secrets.token_hex(32), encoding="utf-8")
    _TUZ = f.read_text(encoding="utf-8").strip().encode()


def ip_ozet(kod: str, ip: str) -> str:
    return hmac.new(_TUZ or b"-", f"{kod}|{ip}".encode(), hashlib.sha256).hexdigest()[:32]


def _belirtec_ozet(tok: str) -> str:
    return hashlib.sha256(str(tok).encode()).hexdigest()


# --- kalıcılık (Room._load / save) -------------------------------------------
def yukle(room, d: dict) -> None:
    e = d.get("engel") or {}
    room.atilan = set(e.get("pid", []))
    room.atilan_ip = set(e.get("ip", []))
    room.davetler = {k: float(v) for k, v in (e.get("davet") or {}).items()}
    room.sahip = d.get("sahip") or next(iter(room.players), None)


def kayit(room) -> dict:
    d = {"sahip": room.sahip}
    if room.atilan or room.atilan_ip or room.davetler:
        d["engel"] = {"pid": sorted(room.atilan), "ip": sorted(room.atilan_ip), "davet": room.davetler}
    return d


# --- giriş ---------------------------------------------------------------------
def sahip_mi(room, pid: str | None) -> bool:
    return bool(pid) and room.sahip == pid


def engelli(room, pid: str, ip_h: str) -> bool:
    """Atılan kimlik; ya da odaya ilk kez giren kimlik atılmış bir IP'den geliyor."""
    return pid in room.atilan or (pid not in room.players and ip_h in room.atilan_ip)


def _davet_temizle(room) -> None:
    simdi = time.time()
    room.davetler = {k: v for k, v in room.davetler.items() if v > simdi}


def davet_kullan(room, tok) -> bool:
    """Geçerli davetse harcar → True. Süresi dolmuş, harcanmış ya da bilinmeyen → False."""
    if not isinstance(tok, str) or not tok or len(tok) > 100:
        return False
    _davet_temizle(room)
    return room.davetler.pop(_belirtec_ozet(tok), None) is not None


def davetle_gir(room, pid: str, ip_h: str, tok) -> bool:
    """Engelli giriş: davet geçerliyse harcanır, kimlik ve IP engeli kalkar → True."""
    if not davet_kullan(room, tok):
        return False
    room.atilan.discard(pid)
    room.atilan_ip.discard(ip_h)
    room.save()
    return True


def girdi(room, pid: str, ip_h: str) -> None:
    """hello kabul edildi: IP özeti bellekte (atılırsa engellensin); sahipsiz odada ilk giren sahip olur."""
    room.ip_h[pid] = ip_h
    if room.sahip is None or room.sahip in room.atilan:
        room.sahip = pid


def davet_uret(room) -> tuple[str, float] | None:
    """Yeni davet → (belirteç, bitiş anı, epoch sn). Çok geçerli davet varsa None."""
    _davet_temizle(room)
    if len(room.davetler) >= DAVET_EN_COK:
        return None
    tok = secrets.token_urlsafe(18)
    son = time.time() + DAVET_SURE
    room.davetler[_belirtec_ozet(tok)] = son
    room.save()
    return tok, son


# --- atma ----------------------------------------------------------------------
async def at(room, pid: str) -> None:
    """Kimlik ve bilinen IP özeti engellenir, sohbete satır, bağlantı ATILDI koduyla kapanır. Sahip atıldıysa
    sahiplik bağlı en eski oyuncuya geçer. P2P temizliği (sarki.ayrildi, turn.birak) çağıranda."""
    room.atilan.add(pid)
    if ip_h := room.ip_h.get(pid):
        room.atilan_ip.add(ip_h)
    if room.sahip == pid:
        room.sahip = next((q for q, p in room.players.items() if q not in room.atilan and p.get("ws") is not None), None)
    room.save()
    await room.say(f"{room.name(pid)} odadan çıkarıldı.")
    for ws in [w for w, q in room.sockets.items() if q == pid]:   # aynı kimlikle açık her sekme
        if not ws.closed:
            await ws.close(code=ATILDI, message=b"atildi")
