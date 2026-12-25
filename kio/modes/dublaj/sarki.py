"""P2P şarkılar: sıra, dağıtım ve hazırlık (masaüstü uygulaması Aşama 2.4; KIO Oda ve P2P Tasarımı D5, D7, D8).
Yalnız KIO_P2P=1 iken (server.py yönlendirir; bayrak yokken bu iletiler yok sayılır).

Sıraya YouTube linki yerine şarkının değişmez manifesti girer: süre, iki parçanın (müzik, vokal) boyutu ve SHA-256'sı.
Şarkı videoysa manifestte ayrıca "video" vardır: odada gösterilen sessiz kopyanın boyutu ve SHA-256'sı. Görüntü hazırlığa
girmez: şarkı onu beklemeden açılır, gelince görünür. Ses ve görüntü sunucuya gelmez; oyuncular arasında WebRTC ile gider
(static/p2p.js). Sunucu yalnız kimin neyi aldığını izler ve şarkıyı herkes hazır olunca açar.

    istemci → sunucu   {t: "sarki_ekle", man: {sure, parcalar: {muzik: {boyut, sha256}, vokal: {...}}, video?}, ad, soz, istek}
    sunucu  → ekleyen  {t: "sarki_eklendi", istek, id}          (ekleyen parçaları bu kimlikle sunar: ag.sun)
    istemci → sunucu   {t: "hazirlik", id, durum}                (durum: SIRA'dan biri ya da "hata")
    sunucu  → istemci  {t: "hazirlik_ret", id, durum}            (geçiş reddedildi; durum sunucudaki)
    istemci → sunucu   {t: "p2p_merhaba", sayfa, mobil}          (her bağlanışta; sayfa: sayfa yüklenişinin rasgele kimliği)
    istemci → sunucu   {t: "sunabilir", id, evet}                (canServe: iki parça doğrulanmış ve bellekte, 2.6)
    sunucu  → herkes   {t: "p2p_birak", pid}                     (oyuncu gitti ya da atıldı: onunla P2P kapatılır, 2.7)
    durum yayınında    p2p: {sarkilar, dagit, hazirlik, acilis, sinir, saat}   (view)

- Kimlik (D8): sıra satırının kendi kimliği "p2p-<12 hex>". Video kimliğinin yerini tutar (room.current,
  takes/<kimlik>/); YouTube kimliğiyle (11 karakter) karışmaz. Aynı dosya iki kez eklenebilir, ikisi ayrı şarkıdır.
- Sıra kuralları sira.py'deki gibi (kişi başına 3, 👍, yalnız ekleyen çıkarır, oylama; Değişmez #32).
- Kaynak (D1, 2.6): şarkıyı verebilen (sunar: ekleyen ve "sunabilir" diyen) oyunculardan biri; önce ekleyen, o yoksa
  seçili olan (sık değişmesin), o da yoksa en önce verebilir olan masaüstü; telefon (istemci bildirir) yalnız son çare;
  kimse bağlı değilse dönüş süresindeki (P2P'si hâlâ açık olabilir). Bir aktarım tek kaynaktan; kaynak değişince
  alıcı kaldığı bloktan yenisinden sürer (p2p.js kaynakDegis). Verebileni kalmayan sıradaki / açılan şarkı düşer.
- Kopma (D6, 2.7): WS kopunca kaynaklık hemen düşmez; DONUS sn içinde dönmezse oyuncu "gitti" sayılır
  (verebildikleri düşer, herkese p2p_birak). Sayfa yenilenince (yeni `sayfa`) bellekteki parçaları gitmiştir:
  hazırlığı ve verebildikleri sıfırlanır. Atılan (atma.py; sahip ya da yönetim) için ayrildi(atildi=True).
- Hazırlık (D5), şarkı × oyuncu: bekliyor → iniyor → indi → cozuldu → hazir. Basamak atlanmaz (sahte "hazır"
  reddedilir); her aşamadan "hata"ya, her aşamadan "bekliyor"a (yeniden deneme, yenilenen sayfa) dönülür.
  Çözme (cozuldu, hazir) yalnız açılan ya da çalan şarkıda (D4: yalnız çalan şarkı çözülür).
- Açılış: sıradan açılacak P2P şarkı önce "açılış"ta bekler; çevrimiçi herkes hazırsa ya da HAZIR_SURE dolunca
  hazır olanlarla açılır (tek oyuncu odayı kilitleyemez). Hazır olmayan, hazır olunca o andan katılır (D6).
- Dağıtım (D7): yalnız açılan (yoksa çalan) şarkı ve sıranın başındaki; ötekilerin manifesti yayına girmez.
- Hazırlık bellekte durur (sayfa yenilenince sıfırlanır, D6); bekleyen açılış state.json'a girer. Bayrak kapatılıp
  sunucu yeniden başlarsa P2P satırlar, açılış ve çalan P2P şarkı yüklenirken atılır (server.py Room._load).
- Hız (inceleme, 2026-12-03): MESAJLAR oyuncu başına ayrı bir kovadan geçer (sinyal.Sinyal.izin_sarki); taşan sessizce
  düşer. Değişiklik getirmeyen ileti yayın tetiklemez.
- Oda kapanınca bekleyen zamanlayıcılar (kopma, açılış) iptal edilir (kapandi): silinmiş klasöre yazılmaz.
- KIO_P2P_SINAMA=1 iken durumda p2p.sinama: sayfa sınama kancalarını (kioSarkiEkle, kioSinama) yalnız o zaman kurar.
"""
from __future__ import annotations

import asyncio
import math
import os
import re
import secrets

from ...party.server import now_ms
from . import sira
from .turn import DONUS

SARKI_RE = re.compile(r"^p2p-[0-9a-f]{12}$")
HEX_RE = re.compile(r"^[0-9a-f]{64}$")
EN_UZUN = 600                       # sn: tek şarkı en çok 10 dk
PARCA_EN_COK = 20 * 1024 * 1024     # bayt: tek parça (müzik ya da vokal)
PARCALAR = ("muzik", "vokal")
AD_EN_COK = 150
HAZIR_SURE = float(os.environ.get("KIO_HAZIR_SURE") or 20)   # sn: açılışta en çok bu kadar beklenir (sınama kısaltır)
BASLA_ILERI = 1500                  # ms: P2P şarkıda ortak oynatma bu kadar ileriye planlanır (D3)
MESAJLAR = {"sarki_ekle", "hazirlik", "sunabilir", "p2p_merhaba"}
SIRA = ("bekliyor", "iniyor", "indi", "cozuldu", "hazir")
COZME = {"cozuldu", "hazir"}
ELDE = {"indi", "cozuldu", "hazir"}  # bu durumdaki oyuncu "sunabilir" diyebilir (ekleyen her zaman)
SINAMA = os.environ.get("KIO_P2P_SINAMA") == "1"   # sınama kancaları sayfada (tools/test_sinyal.py Sunucu açar)


def p2p_mi(vid) -> bool:
    return isinstance(vid, str) and bool(SARKI_RE.match(vid))


def _sayi(x) -> bool:
    """Sonlu sayı: json.loads NaN / Infinity'yi kabul eder, durumda yayınlanırsa tarayıcıda JSON.parse patlar."""
    return isinstance(x, (int, float)) and not isinstance(x, bool) and (isinstance(x, int) or math.isfinite(x))


def manifest(m) -> tuple[dict | None, str | None]:
    """İstemcinin manifestini denetleyip yeniden kurar → (manifest, hata)."""
    if not isinstance(m, dict) or not isinstance(m.get("parcalar"), dict) or not _sayi(m.get("sure")) or m["sure"] <= 0:
        return None, "Şarkı bilgisi bozuk."
    if m["sure"] > EN_UZUN:                      # karşılaştırma float'a çevirmeden önce (çok büyük tamsayı taşmasın)
        return None, f"Şarkı en çok {EN_UZUN // 60} dakika olabilir."
    sure = round(float(m["sure"]), 3)
    if not 0 < sure <= EN_UZUN:                  # yuvarlanınca 0 olan da
        return None, "Şarkı bilgisi bozuk."
    p = {}
    for ad in PARCALAR:
        x = m["parcalar"].get(ad)
        if not isinstance(x, dict) or not isinstance(x.get("boyut"), int) or isinstance(x["boyut"], bool) or x["boyut"] <= 0 \
                or not isinstance(x.get("sha256"), str) or not HEX_RE.match(x["sha256"]):
            return None, "Şarkı bilgisi bozuk."
        if x["boyut"] > PARCA_EN_COK:
            return None, f"Şarkının bir parçası en çok {PARCA_EN_COK >> 20} MB olabilir."
        p[ad] = {"boyut": x["boyut"], "sha256": x["sha256"]}
    out = {"sure": sure, "parcalar": p}
    if (v := m.get("video")) is not None:        # isteğe bağlı: görüntünün sessiz kopyası
        if not isinstance(v, dict) or not isinstance(v.get("boyut"), int) or isinstance(v["boyut"], bool) \
                or not 0 < v["boyut"] <= PARCA_EN_COK or not isinstance(v.get("sha256"), str) or not HEX_RE.match(v["sha256"]):
            return None, "Şarkı bilgisi bozuk."
        out["video"] = {"boyut": v["boyut"], "sha256": v["sha256"]}
    return out, None


def gecis_gecerli(once: str | None, sonra: str) -> bool:
    """Hazırlık geçişi: bir basamak ileri; "hata" ve "bekliyor"a her yerden."""
    if sonra in ("bekliyor", "hata"):
        return True
    once = once if once in SIRA else "bekliyor"
    return sonra in SIRA and SIRA.index(sonra) == SIRA.index(once) + 1


def cozulecek(room) -> str | None:
    """Çözülmesine izin verilen tek şarkı (D4): açılan, yoksa çalan P2P şarkı."""
    if room.acilis:
        return room.acilis["x"]["vid"]
    return room.current if p2p_mi(room.current) else None


def dagitim(room) -> list[str]:
    """Dağıtılan şarkılar (D7): açılan ya da çalan + sıranın başındaki (P2P ise)."""
    out = [c] if (c := cozulecek(room)) else []
    L = sira.sirali(room)
    if L and L[0].get("p2p") and L[0]["vid"] not in out:
        out.append(L[0]["vid"])
    return out


def satir(room, sid: str) -> dict | None:
    """Şarkının ad / ekleyen / manifest bilgisi: açılan, çalan ya da sıradaki."""
    if room.acilis and room.acilis["x"]["vid"] == sid:
        return room.acilis["x"]
    v = room.videos.get(sid)
    if v and v.get("p2p"):
        return {"vid": sid, "title": v["title"], "kim": v["p2p"]["kim"], "p2p": v["p2p"]}
    return next((x for x in room.sira if x["vid"] == sid and x.get("p2p")), None)


def _cevrimici(room, pid) -> bool:
    return (room.players.get(pid) or {}).get("ws") is not None and pid not in room.atilan


def _donuste(room, pid) -> bool:
    """WS'i kopmuş ama dönüş süresi (DONUS) dolmamış: P2P bağlantısı hâlâ açık olabilir (D6)."""
    t = (room.p2p_oy.get(pid) or {}).get("kopus")
    return pid not in room.atilan and t is not None and now_ms() - t < DONUS * 1000


def _mobil(room, pid) -> bool:
    return bool((room.p2p_oy.get(pid) or {}).get("mobil"))


def kaynak(room, sid: str) -> str | None:
    """Şarkının kaynağı (D1), öncelik sırasıyla: bağlı ekleyen; bağlı masaüstü (önce seçili olan, sonra en önce
    verebilir olan); WS'i kısa kopmuş seçili olan (P2P'si açık olabilir, D6); bağlı telefon (son çare); dönüş
    süresindeki herhangi biri. Verebilen yoksa None."""
    x, S = satir(room, sid), room.sunar.get(sid) or {}
    if not x or not S:
        return None
    ek, eski = x["kim"], room.kaynaklar.get(sid)
    if ek in S and _cevrimici(room, ek):
        return ek
    sirali = ([eski] if eski in S else []) + sorted(S, key=S.get)
    for uygun in (lambda q: _cevrimici(room, q) and not _mobil(room, q),
                  lambda q: q == eski and _donuste(room, q),
                  lambda q: _cevrimici(room, q),
                  lambda q: _donuste(room, q)):
        if q := next((q for q in sirali if uygun(q)), None):
            return q
    return None


def view(room) -> dict:
    """Durum yayınındaki p2p alanı (yalnız bayrak açıkken). Seçilen kaynak room.kaynaklar'da kalır (sık değişmesin).
    saat: sunucu saati (ms); geç katılan, saat farkı ölçülene dek bununla başlar (D6 anlık görüntü)."""
    d = [sid for sid in dagitim(room) if satir(room, sid)]
    sarkilar = {}
    for sid in d:
        x = satir(room, sid)
        if k := kaynak(room, sid):
            room.kaynaklar[sid] = k
        sarkilar[sid] = {"man": {"id": sid, **x["p2p"]["man"]}, "ad": x["title"], "kim": x["kim"],
                         "kaynak": k, "soz": bool(x["p2p"].get("soz"))}
    a = room.acilis
    return {"sarkilar": sarkilar, "dagit": d, "hazirlik": {sid: dict(room.hazirlik.get(sid, {})) for sid in d},
            "acilis": {"id": a["x"]["vid"], "son": a["son"]} if a else None,
            "sinir": {"sure": EN_UZUN, "parca": PARCA_EN_COK}, "saat": now_ms(), **({"sinama": True} if SINAMA else {})}


def temizle(room) -> None:
    """Dağıtımdan çıkan şarkıların hazırlığı, odadan (sıra, açılış, çalan) çıkanların kaynak bilgisi düşer."""
    tut = set(dagitim(room))
    room.hazirlik = {k: v for k, v in room.hazirlik.items() if k in tut}
    canli = {x["vid"] for x in room.sira} | {room.current} | ({room.acilis["x"]["vid"]} if room.acilis else set())
    room.sunar = {k: v for k, v in room.sunar.items() if k in canli}
    room.kaynaklar = {k: v for k, v in room.kaynaklar.items() if k in canli}


async def handle(room, ws, m: dict, pid: str) -> None:
    t = m.get("t")
    if t == "sarki_ekle":
        return await _ekle(room, ws, m, pid)
    if t == "sunabilir":
        return await _sunabilir(room, m, pid)
    if t == "p2p_merhaba":
        return await _merhaba(room, m, pid)
    await _hazirlik(room, ws, m, pid)


async def _sunabilir(room, m: dict, pid: str) -> None:
    """canServe (D1): iki parçayı doğrulayıp bellekte tutan "evet", bıraktığında "hayır" der. Sahte "evet" (parçayı
    almadığı görülen) yok sayılır: ekleyen dışında yalnız dağıtımdaki şarkıda ve hazırlığı indi / cozuldu / hazir iken."""
    sid = m.get("id")
    x = satir(room, sid) if isinstance(sid, str) else None
    if not x:
        return
    once = kaynak(room, sid)
    S = room.sunar.setdefault(sid, {})
    if m.get("evet") is not True:
        if S.pop(pid, None) is None:
            return
        await kaynaksiz_dusur(room)
    else:
        if pid in S or (pid != x["kim"] and (sid not in dagitim(room) or room.hazirlik.get(sid, {}).get(pid) not in ELDE)):
            return
        S[pid] = now_ms()
    if kaynak(room, sid) != once:
        await room.broadcast()


async def _merhaba(room, m: dict, pid: str) -> None:
    """Her bağlanışta (P2P ağı kurulunca): sayfa kimliği değiştiyse sayfa yenilenmiştir; bellekteki parçalar gitti (D6).
    Hiçbir şey değişmediyse (aynı sayfa, aynı cihaz türü, kopuş yok) yayın yok."""
    sayfa = str(m.get("sayfa") or "")[:40]
    o = room.p2p_oy.setdefault(pid, {})
    yenilendi = bool(o.get("sayfa")) and o["sayfa"] != sayfa
    mobil = m.get("mobil") is True
    dondu = o.pop("kopus", None) is not None
    degisti = yenilendi or dondu or bool(o.get("mobil")) != mobil
    o.update(sayfa=sayfa, mobil=mobil)
    if not degisti:
        return
    if yenilendi:
        _unut(room, pid)
        await kaynaksiz_dusur(room)
    if not await acilis_bak(room):
        await room.broadcast()


def _unut(room, pid: str) -> None:
    """Oyuncunun elindeki parçalar gitti: verebildikleri ve hazırlığı sıfırlanır."""
    for S in room.sunar.values():
        S.pop(pid, None)
    for hz in room.hazirlik.values():
        hz.pop(pid, None)


async def kaynaksiz_dusur(room) -> bool:
    """Verebileni kalmayan sıradaki ve açılmayı bekleyen P2P şarkı düşer, sohbete bir satır (D1). Çalan şarkı kalır
    (elinde olan çalar). → düşen var mı."""
    dusen = [x for x in room.sira if x.get("p2p") and kaynak(room, x["vid"]) is None]
    for x in dusen:
        room.sira.remove(x)
        await sira._oylama_dusur(room, x["id"])
        await room.say(f"♪ \"{x['title']}\" sıradan düştü: şarkıyı verebilecek kimse kalmadı.")
    a = room.acilis
    if a and kaynak(room, a["x"]["vid"]) is None:
        room.acilis = None
        dusen.append(a["x"])
        await room.say(f"♪ \"{a['x']['title']}\" açılamadı: şarkıyı verebilecek kimse kalmadı.")
    if dusen:
        temizle(room)
        room.save()
    return bool(dusen)


def koptu(room, pid: str) -> None:
    """ws_handler'dan: WS koptu. P2P hemen kapanmaz; DONUS sn içinde dönmezse (p2p_merhaba) oyuncu gitti sayılır."""
    if pid in room.atilan:
        return
    t = now_ms()
    room.p2p_oy.setdefault(pid, {})["kopus"] = t

    async def bekle() -> None:
        await asyncio.sleep(DONUS)
        if (room.p2p_oy.get(pid) or {}).get("kopus") == t and not _cevrimici(room, pid):
            await ayrildi(room, pid)
    _arka(room, bekle())


def _arka(room, coro) -> None:
    """Odanın zamanlayıcısı: oda kapanınca iptal edilir (kapandi)."""
    g = asyncio.ensure_future(coro)
    room.p2p_gorev.add(g)
    g.add_done_callback(room.p2p_gorev.discard)


def kapandi(room) -> None:
    """Oda kapandı (klasörü silindi): bekleyen kopma ve açılış zamanlayıcıları dursun, silinmiş klasöre save yazmasın."""
    for g in list(room.p2p_gorev):
        g.cancel()
    room.p2p_gorev.clear()


async def ayrildi(room, pid: str, atildi: bool = False) -> None:
    """Oyuncu kesin gitti (dönüş süresi doldu ya da atıldı): elindekiler düşer, herkes onunla P2P'yi kapatır.
    Atılan için atildi: sayfalar onunla bağlantıyı o dönse de kurmaz (index.html P2P.atilan)."""
    _unut(room, pid)
    (room.p2p_oy.get(pid) or {}).pop("kopus", None)
    await room.send_all({"t": "p2p_birak", "pid": pid, **({"atildi": True} if atildi else {})})
    await kaynaksiz_dusur(room)
    if not await acilis_bak(room):
        await room.broadcast()


async def _ekle(room, ws, m: dict, pid: str) -> None:
    istek = str(m.get("istek") or "")[:40]
    man, hata = manifest(m.get("man"))
    if not hata and sira.hak(room, pid) >= sira.HAK:
        hata = f"En çok {sira.HAK} şarkı: birini çıkar ya da çalmasını bekle."
    if hata:
        return await ws.send_json({"t": "error", "text": hata, "istek": istek})
    sid = f"p2p-{secrets.token_hex(6)}"
    room.nid += 1
    x = {"id": room.nid, "vid": sid, "title": (str(m.get("ad") or "").strip() or "Şarkı")[:AD_EN_COK], "kim": pid,
         "at": now_ms(), "oy": [], "p2p": {"man": man, "soz": m.get("soz") is True}}
    room.sunar[sid] = {pid: now_ms()}             # ekleyen parçaları bellekte tutuyor (D1)
    await ws.send_json({"t": "sarki_eklendi", "istek": istek, "id": sid})   # önce: ekleyen sunabilsin (ag.sun)
    if room.current or room.acilis:
        room.sira.append(x)
        room.save()
        await room.say(f"{room.name(pid)} sıraya bir şarkı ekledi.")
        await room.broadcast()
    else:                                      # oda boş: ilk şarkı sıraya girmeden açılışa
        room.calan_kim = pid
        await acilis_baslat(room, x)


async def _hazirlik(room, ws, m: dict, pid: str) -> None:
    sid, durum = m.get("id"), m.get("durum")
    if sid not in dagitim(room) or (durum not in SIRA and durum != "hata"):
        return
    hz = room.hazirlik.setdefault(sid, {})
    once = hz.get(pid)
    if durum == (once or "bekliyor"):
        return
    if not gecis_gecerli(once, durum) or (durum in COZME and sid != cozulecek(room)):
        return await ws.send_json({"t": "hazirlik_ret", "id": sid, "durum": once or "bekliyor"})
    hz[pid] = durum
    if not await acilis_bak(room):               # açıldıysa yayınladı
        await room.broadcast()


async def acilis_baslat(room, x: dict) -> None:
    """Sıradan açılacak P2P şarkı: önce herkes hazırlanır (en çok HAZIR_SURE). Satır sıradan çıkmış olmalı."""
    room.acilis = {"x": x, "son": now_ms() + int(HAZIR_SURE * 1000)}
    temizle(room)
    room.save()
    await room.say(f"⏳ Şarkı hazırlanıyor: {x['title']} ({room.name(x['kim'])} ekledi). "
                   f"Herkes hazır olunca başlar (en çok {HAZIR_SURE:g} sn).")
    await room.broadcast()
    _arka(room, _sure_dolunca(room, x))


async def _sure_dolunca(room, x: dict) -> None:
    await asyncio.sleep(HAZIR_SURE)
    if room.acilis and room.acilis["x"] is x:
        await acilis_bak(room, zorla=True)


async def sure_bak(room) -> None:
    """Bakımda (15 sn): yeniden başlamadan sonra süresi dolan açılış (zamanlayıcısı bellekteydi)."""
    if room.acilis and now_ms() >= room.acilis["son"]:
        await acilis_bak(room, zorla=True)


async def acilis_bak(room, zorla: bool = False) -> bool:
    """Çevrimiçi herkes hazırsa (ya da süre dolduysa) bekleyen şarkıyı açar → açıldı mı."""
    a = room.acilis
    if not a:
        return False
    hz = room.hazirlik.get(a["x"]["vid"], {})
    cev = [q for q, p in room.players.items() if p["ws"] is not None]
    eksik = sum(hz.get(q) != "hazir" for q in cev)
    if not zorla and (not cev or eksik):
        return False
    await _ac(room, a["x"], eksik)
    return True


async def _ac(room, x: dict, eksik: int) -> None:
    room.acilis = None
    sid = x["vid"]
    room.videos.setdefault(sid, {"title": x["title"], "sections": [], "takes": {}, "p2p": {**x["p2p"], "kim": x["kim"]}})
    room.ac(sid)
    temizle(room)
    room.save()
    await room.say(f"▶ Şarkı açıldı: {x['title']} ({room.name(x['kim'])} ekledi)."
                   + (f" {eksik} kişi hazır değildi, hazır olunca katılır." if eksik else ""))
    await room.broadcast()
