"""Dublaj'da şarkı sırası: oyuncular sıraya YouTube videosu ekler.

Kurallar (Güven, 2026-11-02; taslak rehberde denendi, onaylandı):
- Kişi başına en çok HAK şarkı: sıradakiler ve çalan sayılır. Çalanın hakkı
  sıradakine geçilince, sıradakinin hakkı ekleyen çıkarınca döner.
- Sıra 👍 sayısına göre; eşitse önce eklenen önde. Kendi şarkına oy yok, oy geri alınır.
- Link kutusu sıraya ekler; odada video yoksa ilk eklenen hemen açılır.
- İndirme'de çevrimiçi herkes "⏭ Sıradaki şarkı" deyince en öndeki açılır (oda Çekim'e döner;
  önceki videonun bölümleri ve kayıtları yerinde kalır). Sıra boşken düğme yok.
- Şarkıyı yalnız ekleyen çıkarır; uygunsuzsa ötekiler "sira" oylaması açar (oylama.py).
- Sıradaki ya da çalan video yeniden eklenemez; önceden çalmış olan eklenebilir.
- Eklenen videonun ayrı sesi hemen istenir (ses.iste), sırası gelince hazır olur.
Sıra ve çalanı ekleyen state.json'a girer ("sira", "calan_kim"); "⏭" basanlar bellekte.
Ayrıntı: 06 Kararlar/KIO Şarkı Sırası Planı.md.
P2P şarkı (KIO_P2P=1, sarki.py): satırda "p2p" (manifest) var, "vid" sıra satırının kendi kimliği; kurallar aynı.
Sırası gelince hemen açılmaz, önce herkes hazırlanır (sarki.acilis_baslat); açılış sürerken ⏭ ve ilk-şarkı yolu beklenir.
"""
from __future__ import annotations

from ...party.server import now_ms
from . import oylama

HAK = 3
MESAJLAR = {"video", "sira_ekle", "sira_cikar", "sira_oy", "sira_gec"}   # "video": eski sayfanın "Aç"ı da sıraya ekler


def sirali(room) -> list[dict]:
    return sorted(room.sira, key=lambda x: (-len(x["oy"]), x["at"]))


def hak(room, pid: str) -> int:
    return sum(x["kim"] == pid for x in room.sira) + (room.calan_kim == pid)


def bul(room, sid) -> dict | None:
    return next((x for x in room.sira if str(x["id"]) == str(sid)), None)


def view(room) -> dict:
    return {"liste": [{k: x[k] for k in ("id", "vid", "title", "kim", "oy")} | ({"p2p": True} if x.get("p2p") else {})
                      for x in sirali(room)],
            "calan_kim": room.calan_kim, "gecen": sorted(room.gecen), "hak": HAK}


async def _oylama_dusur(room, sid) -> None:
    """Sıradan çıkan şarkı için süren oylama sonuçsuz kapanır."""
    o = room.masa.aktif
    if o and o.tur == "sira" and o.hedef == str(sid):
        room.masa.dusur()
        await room.say("🗳️ Oylama kapandı: şarkı artık sırada değil.")
        await oylama.yayinla(room)


async def _ac(room, x: dict) -> None:
    room.sira.remove(x)
    await _oylama_dusur(room, x["id"])
    room.calan_kim, room.gecen = x["kim"], set()
    if x.get("p2p"):                               # P2P şarkı: önce herkes hazırlanır (sarki.py)
        from . import sarki
        return await sarki.acilis_baslat(room, x)
    d = room.ses.durum(x["vid"])
    if d and d.get("durum") == "hata":             # eklenirken sınıra takılmış olabilir: sırası gelince bir kez daha
        room.ses.iste(x["vid"], tekrar=True)
    await room.set_video(x["vid"], x["kim"], title=x["title"],
                         duyuru=f"⏭ Sıradaki şarkı açıldı: {x['title']} ({room.name(x['kim'])} ekledi).")


async def gecis_bak(room) -> bool:
    """İndirme'deki çevrimiçi herkes "⏭" dediyse sıradakini açar. Çıkanın ve İndirme'den dönenin basışı düşer."""
    cev = {q for q, p in room.players.items() if p["ws"] is not None}
    room.gecen &= {q for q in cev if room.ekran.get(q, 0) == 2}
    if room.sira and cev and room.gecen >= cev and not getattr(room, "acilis", None):
        await _ac(room, sirali(room)[0])
        return True
    return False


async def handle(room, ws, m: dict, pid: str) -> None:
    from .server import video_id                   # server bu modülü içe aktarıyor (döngü olmasın)
    t = m.get("t")
    if t in ("video", "sira_ekle"):
        url = str(m.get("url", ""))
        vid = video_id(url)
        if not vid or not (room.current or room.acilis):   # bozuk link (set_video uyarır) ya da oda boş: ilk şarkı hemen açılır
            if vid:
                room.calan_kim = pid
            if err := await room.set_video(url, pid):
                await ws.send_json({"t": "error", "text": err})
            return
        if vid == room.current:                    # eskiden yeniden açmak eksik sesi / altyazıyı isterdi: o kalır
            if room.ses.iste(vid):
                await room.broadcast()
            return await ws.send_json({"t": "error", "text": "Bu video şu an açık."})
        if ayni := next((x for x in room.sira if x["vid"] == vid), None):
            return await ws.send_json({"t": "error", "text": f"Bu video zaten sırada ({room.name(ayni['kim'])} ekledi)."})
        if hak(room, pid) >= HAK:
            return await ws.send_json({"t": "error", "text": f"En çok {HAK} şarkı: birini çıkar ya da çalmasını bekle."})
        room.nid += 1
        bilinen = room.videos.get(vid, {}).get("title")
        room.sira.append({"id": room.nid, "vid": vid, "title": bilinen or vid, "kim": pid, "at": now_ms(), "oy": []})
        if not bilinen:
            room.baslik_getir(vid)
        room.ses.iste(vid)
        room.save()
        await room.say(f"{room.name(pid)} sıraya bir şarkı ekledi.")
        await room.broadcast()
    elif t == "sira_cikar" and (x := bul(room, m.get("id"))):
        if x["kim"] != pid:
            return await ws.send_json({"t": "error", "text": "Şarkıyı yalnız ekleyen çıkarır; uygunsuzsa oylama aç."})
        room.sira.remove(x)
        await _oylama_dusur(room, x["id"])
        room.save()
        await room.say(f"{room.name(pid)} sıradan bir şarkı çıkardı.")
        await room.broadcast()
    elif t == "sira_oy" and (x := bul(room, m.get("id"))) and x["kim"] != pid:
        if m.get("evet") and pid not in x["oy"]:
            x["oy"].append(pid)
        elif not m.get("evet") and pid in x["oy"]:
            x["oy"].remove(pid)
        else:
            return
        room.save()
        await room.broadcast()
    elif t == "sira_gec" and room.sira and room.ekran.get(pid, 0) == 2:
        (room.gecen.add if m.get("evet") else room.gecen.discard)(pid)
        if not await gecis_bak(room):              # açıldıysa set_video yayınladı
            await room.broadcast()
