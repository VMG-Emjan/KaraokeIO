"""Dublaj'da raporlama ve oylama (kio/oylama.py çekirdeğinin oda bağlantısı).

Odanın masası (cezalar) Room.masa'da, state.json'a "cezalar" diye girer; süren
oylama bellekte. Cezaların Dublaj'daki anlamı (Güven, 2026-10-24):
- sustur: kişinin kayıtları kimsede çalmaz, finale / indirmeye girmez, Hype
  tepkisi o bölüme puan yazmaz; sohbete yazamaz. Kayıt yüklemek serbest.
- cikar ("<video>:<bölüm>"): bölüm çalmaz, finale girmez, ona kayıt yapılamaz.
- foto: fotoğraf yayından düşer, dosyası silinir, bu odada yenisi yüklenemez.
- ad: ad bu odada "Oyuncu N" görünür.
- sira (şarkı kimliği): şarkı sıradan çıkar (sira.py); ceza kalmaz, aynı video yeniden eklenebilir.
Çalmama kuralı tek yerde: calar(); istemci aynısını state.ceza'dan yapar.
Raporlar oda dışında (_dublaj/raporlar, kio/rapor.py): profil (foto, ad), sohbet mesajı,
kayıt, yüklenen altyazı, özel emoji (_rapor). Kimin ne oy verdiği
yayına girmez; her soket kendi görüntüsünü alır ({t: "oylama", o}).
Ayrıntı: 06 Kararlar/KIO Raporlama ve Oylama Planı.md.
"""
from __future__ import annotations

import asyncio
import weakref
from pathlib import Path

from ...oylama import HATA, SURE, Masa
from ...rapor import HATA as RAPOR_HATA, Raporlar

__all__ = ["Masa", "MESAJLAR", "kurulum", "calar", "gorunen_ad", "ceza_view", "gonder", "cikti", "handle"]

MESAJLAR = {"oy_ac", "oy", "rapor"}
RAPOR_TUR = ("foto", "ad", "sohbet", "kayit", "altyazi", "emoji")
RAPORLAR: Raporlar | None = None
IP: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()        # ws → istek IP'si (rapor sınırı)
_saat: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()     # Room → süre dolunca bakan TimerHandle


def kurulum(root: Path) -> None:
    """make_app'ten: rapor klasörü ve 30 günden eskilerin temizliği."""
    global RAPORLAR
    RAPORLAR = Raporlar(Path(root) / "raporlar")
    RAPORLAR.temizle()


def _dk(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def bolum_anahtari(vid: str, sid) -> str:
    return f"{vid}:{int(sid)}"


def calar(room, sec: dict, tk: dict | None = None) -> bool:
    """Bölümün kaydı çalar / finale girer mi: bölüm çıkarılmamış ve kaydı yapan susturulmamış."""
    c = room.masa.cezalar
    tk = tk if tk is not None else (room.vid or {}).get("takes", {}).get(str(sec["id"])) or {}
    return not c.var("cikar", bolum_anahtari(room.current, sec["id"])) and not c.var("sustur", tk.get("pid") or sec["p"])


def gorunen_ad(room, pid: str, ad: str) -> str:
    if room.masa.cezalar.var("ad", pid):
        return f"Oyuncu {list(room.players).index(pid) + 1}" if pid in room.players else "Oyuncu"
    return ad


def ceza_view(room) -> dict:
    """state yayınına: kişi cezaları ve açık videonun çıkarılan bölümleri (id)."""
    d = room.masa.cezalar.dict()
    on = f"{room.current}:"
    return {"sustur": d.get("sustur", []), "foto": d.get("foto", []), "ad": d.get("ad", []),
            "cikar": [int(k[len(on):]) for k in d.get("cikar", []) if k.startswith(on)]}


async def gonder(room, ws, pid: str | None) -> None:
    if not ws.closed:
        o = room.masa.view(pid)
        if o:
            o["soru"] = room.masa.aktif.soru       # "Ali susturulsun mu?" (açanın adı yok)
        await ws.send_json({"t": "oylama", "o": o})


async def yayinla(room) -> None:
    for ws, q in list(room.sockets.items()):
        await gonder(room, ws, q)


def _soru(room, tur: str, hedef: str, kaldir: bool) -> tuple[str, str]:
    """→ (soru, geçerse duyuru). Ad, ceza uygulanmadan önceki haliyle."""
    if tur == "sira":
        x = next((y for y in room.sira if str(y["id"]) == hedef), None) or {"title": "?"}
        return f"\"{x['title']}\" sıradan çıkarılsın mı?", f"\"{x['title']}\" sıradan çıkarıldı."
    if tur == "cikar":
        sid = int(hedef.rsplit(":", 1)[1])
        sec = room.section(sid) or {"s": 0, "e": 0, "p": ""}
        b = f"{_dk(sec['s'])}–{_dk(sec['e'])} bölümü ({room.name(sec['p'])})"
        return ((f"{b} finale geri dönsün mü?", f"{b} finale geri döndü.") if kaldir else
                (f"{b} finalden çıkarılsın mı?", f"{b} finalden çıkarıldı."))
    ad = room.name(hedef)
    return {
        ("sustur", False): (f"{ad} susturulsun mu?", f"{ad} susturuldu: kayıtları çalmaz, sohbete yazamaz."),
        ("sustur", True): (f"{ad} için susturma kalksın mı?", f"{ad} için susturma kalktı."),
        ("foto", False): (f"{ad} adlı oyuncunun fotoğrafı gizlensin mi?", f"{ad} adlı oyuncunun fotoğrafı gizlendi."),
        ("foto", True): (f"{ad} yeniden fotoğraf yükleyebilsin mi?", f"{ad} yeniden fotoğraf yükleyebilir."),
        ("ad", False): (f"\"{ad}\" adı gizlensin mi?", f"\"{ad}\" adı gizlendi."),
        ("ad", True): (f"{ad} kendi adını geri alsın mı?", f"{ad} adını geri aldı."),
    }[(tur, kaldir)]


async def _bitti(room, sonuc: str) -> None:
    o = room.masa.son
    if (h := _saat.pop(room, None)) is not None:
        h.cancel()
    if sonuc == "gecti":
        if o.tur == "foto" and not o.kaldir and o.hedef in room.players:
            (room.root / "foto" / f"{o.hedef}.jpg").unlink(missing_ok=True)
            room.players[o.hedef].pop("foto", None)
        if o.tur == "sira":
            room.sira = [x for x in room.sira if str(x["id"]) != o.hedef]
            room.masa.cezalar.uygula("sira", o.hedef, kaldir=True)
        await room.say(f"🗳️ Oylama geçti ({o.evet()} Evet): {o.duyuru}")
    else:
        await room.say(f"🗳️ Oylama düştü ({o.evet()} Evet, {o.hayir()} Hayır): {o.soru}")
    if getattr(o, "rapor", None) and RAPORLAR:
        RAPORLAR.sonuc_yaz(o.rapor, sonuc)
    room.save()
    await room.broadcast()
    await yayinla(room)


def _zamanla(room) -> None:
    async def bak() -> None:
        _saat.pop(room, None)
        if s := room.masa.bak():
            await _bitti(room, s)
    _saat[room] = asyncio.get_running_loop().call_later(SURE + 0.2, lambda: asyncio.ensure_future(bak()))


async def cikti(room, pid: str) -> None:
    """ws_handler'dan: bağlantısı kopan seçmenin oyu düşer."""
    if s := room.masa.cikti(pid):
        await _bitti(room, s)
    elif room.masa.aktif:
        await yayinla(room)


async def _ac(room, ws, pid: str, tur: str, hedef_ham, kaldir: bool, rapor: str | None = None) -> str | None:
    """Oylama açar; hata metni (açılamadıysa) döner."""
    if tur == "cikar":
        try:
            sec = room.section(int(hedef_ham))
        except (TypeError, ValueError):
            sec = None
        if not sec:
            return "Bölüm bulunamadı."
        tk = (room.vid or {}).get("takes", {}).get(str(sec["id"])) or {}
        hedef, kisiler = bolum_anahtari(room.current, sec["id"]), {sec["p"], tk.get("pid") or sec["p"]}
    elif tur == "sira":
        x = next((y for y in room.sira if str(y["id"]) == str(hedef_ham)), None)
        if not x:
            return "Şarkı artık sırada değil."
        hedef, kisiler = str(x["id"]), {x["kim"]}
    else:
        hedef = str(hedef_ham or "")
        if hedef not in room.players:
            return "Oyuncu bulunamadı."
        if tur == "foto" and not kaldir and not room.players[hedef].get("foto"):
            return "Bu oyuncunun fotoğrafı yok."
        kisiler = {hedef}
    soru, duyuru = _soru(room, tur, hedef, kaldir)
    bagli = {q for q, p in room.players.items() if p["ws"] is not None}
    o, hata = room.masa.ac(tur, hedef, pid, bagli, kisiler=kisiler, kaldir=kaldir)
    if hata:
        return HATA[hata]
    o.soru, o.duyuru, o.rapor = soru, duyuru, rapor
    if s := room.masa.bak():               # 3 kişide açanla birlikte eşik hemen dolmaz; yine de bak
        await _bitti(room, s)
        return None
    _zamanla(room)
    await room.say(f"🗳️ Oylama açıldı: {soru} ({int(SURE)} sn)")
    await yayinla(room)
    return None


async def handle(room, ws, m: dict, pid: str) -> None:
    t = m.get("t")
    if t == "oy_ac":
        tur = m.get("tur")
        if tur not in ("sustur", "cikar", "foto", "ad", "sira"):
            return
        hata = await _ac(room, ws, pid, tur, m.get("sid") if tur == "cikar" else m.get("hedef"), bool(m.get("kaldir")))
        if hata:
            await ws.send_json({"t": "error", "text": hata})
    elif t == "oy" and room.masa.aktif:
        sayildi, s = room.masa.oy(pid, bool(m.get("evet")))
        if s:
            await _bitti(room, s)
        elif sayildi:
            await yayinla(room)
    elif t == "rapor" and m.get("tur") in RAPOR_TUR and RAPORLAR:
        await _rapor(room, ws, m, pid)


async def _rapor(room, ws, m: dict, pid: str) -> None:
    """Rapor (Hukuki Uyum K7, 2026-11-23): profil (foto, ad), sohbet mesajı, kayıt, yüklenen altyazı, özel emoji.
    İçeriğin kopyası rapora girer (oda kapanınca aslı silinir). foto ve ad raporu gizleme oylamasını, kayıt raporu
    "bölüm finalden çıkarılsın mı" oylamasını açar; ötekilerde oylama yok (raporlayanın ekranında gizlenir, istemci)."""
    tur = m["tur"]
    hedef, oge, foto, dosya, icerik, oy, donen = "", None, None, None, None, None, None

    async def yok(metin: str) -> None:
        await ws.send_json({"t": "error", "text": metin})

    if tur in ("foto", "ad"):
        hedef = str(m.get("hedef") or "")
        if hedef not in room.players:
            return
        if tur == "foto":
            foto = room.root / "foto" / f"{hedef}.jpg"
            if not (room.players[hedef].get("foto") and foto.exists()):
                return await yok("Bu oyuncunun fotoğrafı yok.")
        oy = (tur, hedef, hedef)                                   # (oylama türü, hedefin ham hali, ceza anahtarı)
    elif tur == "sohbet":
        msg = next((x for x in room.chat if x.get("pid") and x.get("id") == m.get("mid")), None)
        if not msg:
            return await yok("Mesaj bulunamadı.")
        hedef, oge, icerik, donen = msg["pid"], msg["id"], msg["text"], msg["id"]
    elif tur == "kayit":
        try:
            sec = room.section(int(m.get("sid")))
        except (TypeError, ValueError):
            sec = None
        tk = (room.vid or {}).get("takes", {}).get(str(sec["id"])) if sec else None
        if not tk:
            return await yok("Bu bölümde kayıt yok.")
        hedef, oge, donen = tk.get("pid") or sec["p"], f"{room.current}:{sec['id']}:{tk['file']}", sec["id"]
        dosya = room.root / "takes" / room.current / tk["file"]
        oy = ("cikar", sec["id"], bolum_anahtari(room.current, sec["id"]))
    elif tur == "altyazi":
        dosya = room.oda_altyazi_yolu(room.current) if room.current else None
        if not dosya or not dosya.exists():
            return await yok("Bu odada yüklenmiş altyazı yok.")
        donen = room.oda_altyazi_v()
        hedef, oge = room.altyazi_kim.get(room.current, ""), f"{room.current}:{donen}"
    elif tur == "emoji":
        x = next((y for y in room.emojiler if y["id"] == m.get("eid")), None)
        if not x:
            return await yok("Emoji bulunamadı.")
        hedef, oge, donen, dosya = x.get("kim", ""), x["id"], x["id"], room.root / "emoji" / f"{x['id']}.png"
    if hedef == pid:
        return
    ad = room.players[hedef].get("name", "") if hedef in room.players else ""
    rid, hata = RAPORLAR.yaz(tur, room.kod, {"pid": hedef, "ad": ad}, {"pid": pid, "ad": room.players[pid].get("name", "")},
                             ip=IP.get(ws, ""), foto=foto, dosya=dosya, icerik=icerik, oge=oge)
    if hata:
        return await yok(RAPOR_HATA[hata])
    await ws.send_json({"t": "rapor_ok", "tur": tur, "hedef": hedef, "oge": donen})
    if not oy or room.masa.cezalar.var(oy[0], oy[2]):
        return
    if hata := await _ac(room, ws, pid, oy[0], oy[1], False, rapor=rid):
        await yok(f"Rapor alındı. Oylama açılmadı: {hata}")
