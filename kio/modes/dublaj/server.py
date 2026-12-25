"""Dublaj modu: /dublaj/ altında alt uygulama (gartic.io tarzı odalar).

Odalar (odalar.py): /dublaj/ giriş ekranında "Oda kur" ya da "Koda katıl"; oda
/dublaj/o/<KOD>/ adresinde. Sayfanın bütün adresleri (ws, upload, take, foto,
ses) sayfanın yoluna göreli, yani odaya göre kendiliğinden ayrılır. Bağlı
kimse kalmayan oda birkaç dakika sonra kapanır.

Şarkı sırası (sira.py): link kutusu sıraya ekler (kişi başına 3, 👍 ile öne
geçer); oda boşsa ilk eklenen hemen açılır, sonrası İndirme'de herkes
"⏭ Sıradaki şarkı" deyince.

Miks ve final (final.py): video başına odanın miks tarifi (müzik, orijinal
vokal, kayıtlar, kişi başına kayıt; herkes değiştirir) ve "Finali oluştur" ile
sunucuda mp3. Telefon Hype ve İndirme'de aynı tarifle çalar; kişi ve "Kayıtlar" düzeyi her aşamada.

YouTube videosu her telefonda YouTube'un kendi oynatıcısıyla (iframe) gömülü
oynar; video indirilmez, sesine de erişilmez. Çekim'de herkes videoyu kendi cihazında
oynatır / sarar (kimse kimseyi beklemez); Hype ve İndirme'de oda birlikte izler (biri
oynatır, durdurur ya da sararsa herkeste olur). Herkes ortak zaman çizelgesinde kendi
bölümünü işaretler ve videoya bakarak seslendirir. İzlerken seslendirilmiş
bölümlerde videonun sesi kısılır, kayıt üstüne çalar.

Ayrı ses (ses.py): video için vokal + müzik hazırsa telefonda video sessiz
oynar, ikisi Web Audio ile çalar. Vokal varsayılan kapalı (karaoke); "Orijinal
vokal" açıkken yalnız seslendirilen bölümlerde kapanır.
Hazırlayan ev işçisi tools/ses_iscisi.py; işçi yoksa bugünkü gibi video sesi.

Zamanlama: video zamanı ana saattir. Kayıt telefonda başladığı anın video
zamanını (X-Offset) yollar; kayıt dosyasının 0. saniyesi o video anına denk
gelir. Kalan cihaz gecikmesi elle kaydırılır (± ms); sesin aslı elimizde
olmadığından otomatik hizalama yok.

Durum diskte (KIO_DUBLAJ_DIR ya da <şarkı klasörünün üstü>/_dublaj): video
başına bölümler, kayıtlar, puanlar. Sunucu yeniden başlarsa kaybolmaz.
"""
from __future__ import annotations

import asyncio
import copy
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from urllib.parse import quote

import aiohttp
from aiohttp import WSMsgType, web

from ...party.server import EXT, now_ms
from . import altyazi as A, atma, dinleme, final, oylama, sarki, sira
from .odalar import Odalar, gecerli, goster, istek_ip, norm
from .ses import Ses
from .sinyal import WS_EN_COK, Sinyal
from .turn import Turn

ID = "dublaj"
TITLE = "Dublaj"
DESC = "YouTube linki yapıştır, birlikte izle, bölümleri seslendir, dublajı birlikte izle."
ISCI_BEKLE = 25          # işçinin uzun sorgusu (sn)
STATIC = Path(__file__).parent / "static"
COLORS = ["#FF4FA3", "#33D1FF", "#FFD60A", "#7CFF4F", "#B18CFF", "#FF9F40"]   # kio/singers.py PALETTE
VID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
REACT_POINTS = 10        # bölüm sahibine, başkasından gelen her tepki için
TEPKI_ARA = 2.0          # sn: aynı kişinin puan veren iki tepkisi arası (art arda dokunuş puan şişirmesin; emoji yine uçar)
EMOJI_EN_COK = 24        # kişi başına yüklenebilen özel tepki emojisi (resim; yalnız yükleyen görür)
EMOJI_BOYUT = 48 * 1024  # telefonda 64 px PNG'ye küçültülür
EMOJI_RE = re.compile(r"^[0-9a-f]{10}$")
PNG_BAS = b"\x89PNG\r\n\x1a\n"
MAX_SECTIONS = 300
ASAMA = ("Çekim", "Hype", "İndirme")   # odanın bölümleri (sırayla)
AD_EN_COK = 40           # bölüm adı (kutucuğun üstünde yazar)
AYARLAR = {   # oda ayarı → (değer → sohbete duyuru)
    "kayit_duy": {True: "herkes başkalarının kayıtlarını duyar.", False: "herkes yalnız kendi kaydını duyar."},
    "tasima": {True: "bölümler sürüklenerek başka kişiye taşınabilir.", False: "bölümler başka kişiye taşınamaz."},
    "kaydirma": {True: "başkasının bölümü zamanda kaydırılıp uzatılabilir.",
                 False: "başkasının bölümü zamanda kaydırılamaz, uzatılıp kısaltılamaz (kendi bölümün serbest)."},
    "silme": {True: "başkasının bölümü ve kaydı silinebilir.", False: "başkasının bölümü ve kaydı silinemez (kendi bölümün serbest)."},
    "olusturma": {True: "başkasının şeridine bölüm açılabilir.",
                  False: "başkasının şeridine bölüm açılamaz: çizme, yapıştırma, bölme (kendi şeridin serbest)."},
}
# İzinler (2026-10-23): Hayır iken yalnız BAŞKASININ bölümünde o iş yapılamaz; herkes kendi şeridinde serbest.
# Kişiye taşıma Hayır iken hiçbir bölüm başka şeride geçmez. Kayıtta ⏹ Durdur ve Ctrl+Z / Ctrl+Y her zaman çalışır.
KAYIT_UZAT = 15          # ⏹ Durdur: kayıt bölümün sonundan en çok bu kadar (sn) uzar (sayfadaki KAYIT_UZAT)
IZIN_AD = {"kaydirma": "zamanda kaydırma", "silme": "silme", "olusturma": "bölüm açma"}
GERI_EN_COK = 40         # oyuncu başına geri alınabilir adım (Ctrl+Z)
DEGISMIS = "Bu bölüm bu arada başkasınca değiştirilmiş, geri alınmadı."
MAX_CHAT = 60
FOTO_EN_COK = 200 * 1024    # profil fotoğrafı: telefonda 128 px JPEG'e küçültülür (~10 KB)
PID_RE = re.compile(r"^[0-9a-f]{32}$")
LOG_GUN = 365            # erişim günlüğü saklama (gün); hukukçu belirleyene dek varsayılan, KIO_LOG_GUN ile değişir
EN_COK_OYUNCU = 12      # odada aynı anda bağlı
# sn; bu süredir sayfaya dokunmayan bağlı oyuncu /durum'da "etkin" sayılmaz (bulut işçisi ısıtmayı buna göre
# yapar; oda kapanmaz, kimse atılmaz; Emircan 2026-10-27: "Odayı kapatma, yalnız ısıtmayı durdur", 20 dk)
ETKIN_SURE = float(os.environ.get("KIO_ETKIN_SURE", 1200))
FINAL_TUT = 3           # video başına saklanan final sayısı
FINAL_RE = re.compile(r"^final-\d+\.mp3$")
MIKS_AD = {"muzik": "müzik", "vokal": "orijinal vokal", "kayit": "kayıtlar"}


def json_yaz(d) -> str:
    """Yayın ve state.json metni. NaN / sonsuz geçerli JSON değil (tarayıcıda JSON.parse her iletide patlar): böyle bir
    değer bir yoldan sızarsa null yazılır, yayın kesilmez. Olağan yolda çıktı eskisiyle aynı."""
    try:
        return json.dumps(d, ensure_ascii=False, allow_nan=False)
    except ValueError:
        return json.dumps(_sonlu(d), ensure_ascii=False, allow_nan=False)


def _sonlu(x):
    if isinstance(x, float):
        return x if math.isfinite(x) else None
    if isinstance(x, dict):
        return {k: _sonlu(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_sonlu(v) for v in x]
    return x


def video_id(url: str) -> str | None:
    """youtu.be/ID, watch?v=ID, /shorts/ID, /embed/ID, /live/ID ya da çıplak ID."""
    url = (url or "").strip()
    if VID_RE.match(url):
        return url
    m = re.search(r"(?:v=|youtu\.be/|/shorts/|/embed/|/live/|/v/)([A-Za-z0-9_-]{11})", url)
    return m.group(1) if m else None


class Room:
    def __init__(self, root: Path, ses: Ses, kod: str = "", p2p: bool = False):
        self.root = root
        self.kod = kod
        self.p2p = p2p                           # KIO_P2P: sıraya P2P şarkı, hazırlık (sarki.py)
        self.acilis: dict | None = None          # P2P: açılmayı bekleyen şarkı {x: sıra satırı, son: ms} (sarki.py)
        self.hazirlik: dict[str, dict[str, str]] = {}   # P2P: şarkı → oyuncu → hazırlık durumu, bellekte
        self.sunar: dict[str, dict[str, int]] = {}      # P2P: şarkı → verebilen oyuncu → o anki ms (canServe, D1), bellekte
        self.kaynaklar: dict[str, str] = {}             # P2P: şarkı → seçili kaynak (değişmesin diye; sarki.kaynak)
        self.p2p_oy: dict[str, dict] = {}               # P2P: oyuncu → {sayfa, mobil, kopus (ms)}, bellekte
        # atma ve davet (atma.py): engelli kimlikler ve IP özetleri, davet özetleri → bitiş; state.json'da, oda ömrü boyunca
        self.atilan: set[str] = set()
        self.atilan_ip: set[str] = set()
        self.davetler: dict[str, float] = {}
        self.sahip: str | None = None             # oda sahibi: ilk giren (atar, davet üretir)
        self.ip_h: dict[str, str] = {}            # oyuncu → IP özeti (yalnız bellekte; atılırsa engele girer)
        self.p2p_gorev: set[asyncio.Task] = set()       # P2P: kopma / açılış zamanlayıcıları, oda kapanınca iptal (sarki.kapandi)
        self.root.mkdir(parents=True, exist_ok=True)
        self.players: dict[str, dict] = {}          # pid → name, av, c, score, ws
        self.sockets: dict[web.WebSocketResponse, str | None] = {}
        self.videos: dict[str, dict] = {}           # id → title, sections, takes
        self.current: str | None = None
        self.playback = {"playing": False, "vt": 0.0, "at": now_ms()}
        self.chat: list[dict] = []
        self.nid = 1
        self.ayarlar: dict = {"kayit_duy": True, "tasima": True, "kaydirma": True, "silme": True, "olusturma": True}   # oda ayarları (çark)
        self.emojiler: list[dict] = []           # özel tepki emojileri [{id, kim}] (emoji/<id>.png)
        self.altyazi_kim: dict[str, str] = {}    # video → odaya altyazı dosyasını yükleyen (rapor hedefi; K7, 2026-11-23)
        self.geri: dict[tuple[str, str], list[dict]] = {}   # (oyuncu, video) → düzenlemelerin tersi, bellekte
        self.ileri: dict[tuple[str, str], list[dict]] = {}  # (oyuncu, video) → geri alınanlar (Ctrl+Y), yeni düzenlemede silinir
        self.ses = ses                         # ayrı ses deposu: bütün odalarda ortak (videoya göre)
        self.son_isci: str | None = None       # odaya en son bildirilen aktif işçi
        self.final_durum: dict[str, str] = {}  # video → "sırada" / "hazırlanıyor" (bellekte)
        self.final_istek: dict[str, dict] = {}  # P2P şarkı: video → oda sahibinden istenen final {n, kim, kayitlar} (bellekte)
        # Bölümler: 0 Çekim → 1 Hype → 2 İndirme. Bir sonraki bölüm, o an en ileri açık bölümdeki çevrimiçi
        # herkes "Hazır / Devam" deyince açılır; açıldıktan sonra isteyen beklemeden geçer, dönen yalnız
        # kendisi döner. En ileri bölümde kimse kalmazsa o bölüm kapanır. Bellekte, kayda girmez.
        self.ekran: dict[str, int] = {}          # pid → bulunduğu bölüm (yoksa 0)
        self.istek: set[str] = set()            # sıradaki bölümün açılmasını bekleyenler
        self.acik = 0                           # açılmış en ileri bölüm
        self.son_tepki: dict[str, float] = {}   # oyuncu → puan veren son tepkisinin anı (time.monotonic)
        self.masa = oylama.Masa()                # raporlama ve oylama: cezalar kalıcı, süren oylama bellekte (oylama.py)
        self.sira: list[dict] = []               # şarkı sırası [{id, vid, title, kim, at, oy: [pid]}] (sira.py)
        self.calan_kim: str | None = None        # açık videoyu sıraya ekleyen (hakkı çalarken de sayılır)
        self.gecen: set[str] = set()             # İndirme'de "⏭ Sıradaki şarkı" diyenler, bellekte
        self._load()
        if self.current and not sarki.p2p_mi(self.current):
            self.ses.iste(self.current)        # açık videonun sesi yoksa sıraya

    # --- kalıcılık -------------------------------------------------------------
    @property
    def state_file(self) -> Path:
        return self.root / "state.json"

    def _load(self) -> None:
        if self.state_file.exists():
            d = json.loads(self.state_file.read_text(encoding="utf-8"))
            self.videos, self.current, self.nid = d.get("videos", {}), d.get("current"), d.get("nid", 1)
            self.ayarlar |= d.get("ayarlar", {})
            self.emojiler = d.get("emojiler", [])
            self.altyazi_kim = d.get("altyazi_kim", {})
            self.masa = oylama.Masa(d.get("cezalar"))
            self.sira, self.calan_kim = d.get("sira", []), d.get("calan_kim")
            if d.get("acilis"):                 # yeniden başlama: bekleme süresi baştan (bakımda sarki.sure_bak)
                self.acilis = {"x": d["acilis"], "son": now_ms() + int(sarki.HAZIR_SURE * 1000)}
            for pid, p in d.get("players", {}).items():
                self.players[pid] = p | {"ws": None}
            atma.yukle(self, d)
            if not self.p2p:
                self._p2p_at()

    def _p2p_at(self) -> None:
        """Bayrak (KIO_P2P) kapatılıp yeniden başlandı: kalıcı P2P veri odayı kilitlemesin. Açılış, sıradaki P2P satırlar ve
        çalan P2P şarkı düşer (sesi kimsede yok, oynatıcısı yok); bölümleri ve kayıtları videos'ta kalır. YouTube yolu açılır."""
        sira_eski = len(self.sira)
        self.sira = [x for x in self.sira if not (x.get("p2p") or sarki.p2p_mi(x.get("vid")))]
        calan = sarki.p2p_mi(self.current)
        if calan:
            self.current = None
        if self.acilis or calan:                # açılış calan_kim'i ekleyene geçirmişti: hak kimsede kalmasın
            self.calan_kim = None
        if self.acilis or calan or len(self.sira) != sira_eski:
            self.acilis = None
            self.save()
        # geri alma yığını bellekte: yeniden başlayınca silinmiş bölümlerin bekleyen kayıtları sahipsiz kalır
        for vd in (self.root / "takes").glob("*"):
            kullanilan = {tk["file"] for tk in self.videos.get(vd.name, {}).get("takes", {}).values()}
            for f in vd.glob("*.mp3"):
                if f.name not in kullanilan:
                    f.unlink(missing_ok=True)

    def save(self) -> None:
        d = {"videos": self.videos, "current": self.current, "nid": self.nid, "ayarlar": self.ayarlar, "emojiler": self.emojiler,
             "altyazi_kim": self.altyazi_kim, "cezalar": self.masa.cezalar.dict(), "sira": self.sira, "calan_kim": self.calan_kim,
             "players": {pid: {k: v for k, v in p.items() if k != "ws"} for pid, p in self.players.items()}, **atma.kayit(self)}
        if self.acilis:
            d["acilis"] = self.acilis["x"]
        tmp = self.state_file.with_suffix(".tmp")
        tmp.write_text(json_yaz(d), encoding="utf-8")
        tmp.replace(self.state_file)

    # --- yardımcılar -----------------------------------------------------------
    @property
    def vid(self) -> dict | None:
        return self.videos.get(self.current) if self.current else None

    def room_vt(self) -> float:
        p = self.playback
        return p["vt"] + ((now_ms() - p["at"]) / 1000 if p["playing"] else 0.0)

    def oda_altyazi_yolu(self, vid: str) -> Path:
        """Odadan yüklenen .srt / .vtt (Hukuki Uyum K9, 2026-11-05): yalnız bu odada geçerli, oda klasöründe durur,
        oda kapanınca klasörle birlikte silinir. Ayrı ses deposundaki işçi altyazısına dokunmaz."""
        return self.root / "altyazi" / f"{vid}.json"

    def oda_altyazi_v(self) -> int | None:
        """Şu anki videonun oda altyazısı varsa sürümü (dosyanın değişme anı, ms), yoksa None."""
        if not self.current:
            return None
        p = self.oda_altyazi_yolu(self.current)
        return p.stat().st_mtime_ns // 1_000_000 if p.exists() else None

    def take_dir(self, vid: str) -> Path:
        d = self.root / "takes" / vid
        d.mkdir(parents=True, exist_ok=True)
        return d

    def state(self) -> dict:
        v = self.vid
        p2p_calan = bool(v and v.get("p2p"))       # çalan P2P şarkı: sunucuda sesi yok (ses None), video yerine kapak
        d = {"t": "state", "oda": goster(self.kod) if self.kod else None, "sahip": self.sahip,
             "video": ({"id": self.current, "title": v["title"], "sozler": v.get("sozler"),
                        **({"p2p": True, "kim": v["p2p"]["kim"]} if p2p_calan else {})} if v else None),
                "sections": v["sections"] if v else [],
                "takes": v["takes"] if v else {},
                "playback": self.playback,
                "ayarlar": self.ayarlar, "emojiler": self.emojiler,
                "miks": final.tarif(v.get("miks")) if v else None,
                "finaller": v.get("finaller", []) if v else [],
                "final": self.final_durum.get(self.current) if self.current else None,
                "final_istek": self.final_istek.get(self.current) if self.current else None,
                "ekran": {q: n for q, n in self.ekran.items() if n}, "istek": sorted(self.istek), "acik": self.acik,
                "ses": None if p2p_calan else self.ses.durum(self.current),
                "oda_altyazi": self.oda_altyazi_v(),
                "oda_altyazi_kim": self.altyazi_kim.get(self.current) if self.current else None,
                "ceza": oylama.ceza_view(self),
                "sira": sira.view(self),
                "players": [{"pid": pid, "name": self.name(pid), "av": p["av"], "c": p["c"],
                             "foto": None if self.masa.cezalar.var("foto", pid) else p.get("foto"),
                             "score": p.get("score", 0), "online": p["ws"] is not None}
                            for pid, p in self.players.items()]}
        if self.p2p:
            d["p2p"] = sarki.view(self)
        return d

    def asama_bak(self) -> str | None:
        """Çevrimdışıların isteğini düşürür (bölümleri kalır: bağlantısı kopup gelen Hype'tan Çekim'e düşmesin);
        en ileri açık bölümdeki çevrimiçi herkes istiyorsa sıradakini açar, en ileride çevrimiçi kimse kalmadıysa
        geri kapatır (herkes koptuysa dokunmaz) → duyuru."""
        cev = {q for q, p in self.players.items() if p["ws"] is not None}
        self.istek &= cev
        self.ekran = {q: n for q, n in self.ekran.items() if q in self.players and n}
        if (cev and self.vid and self.acik < len(ASAMA) - 1 and self.istek >= cev
                and all(self.ekran.get(q, 0) == self.acik for q in cev)):
            self.acik += 1
            self.ekran.update({q: self.acik for q in cev})   # çevrimdışı olanın bölümü kalır
            self.istek.clear()
            if self.acik == 1:                  # Hype: ortak oynatma baştan, duruk (Çekim'de herkes kendi cihazında oynatıyordu)
                self.playback = {"playing": False, "vt": 0.0, "at": now_ms()}
            return f"Herkes hazır: {ASAMA[self.acik]} bölümüne geçildi."
        if cev:
            self.acik = min(self.acik, max((self.ekran.get(q, 0) for q in cev), default=0))
            self.ekran = {q: m for q, n in self.ekran.items() if (m := min(n, self.acik))}
        return None

    async def send_all(self, msg: dict) -> None:
        data = json_yaz(msg)
        for ws in list(self.sockets):
            if not ws.closed:
                await ws.send_str(data)

    async def broadcast(self) -> None:
        await self.send_all(self.state())

    async def isci_bak(self) -> None:
        """Aktif işçi değiştiyse (devralma, kapanma) odaya bildir."""
        ad = self.ses.aktif_ad()
        if ad != self.son_isci:
            once, self.son_isci = self.son_isci, ad
            if ad:
                await self.say(f"Sesi artık {ad} hazırlıyor." if once else f"Ses işçisi bağlandı: {ad}.")
            else:
                await self.say("Ses işçisi kapandı; yeni ses gelene kadar video sesi.")
            await self.broadcast()

    async def say(self, text: str, pid: str | None = None) -> None:
        """Sohbete mesaj (pid yoksa oda duyurusu). id ve pid: mesaj raporlanabilsin, bildirimle kaldırılabilsin (K7)."""
        msg = {"t": "chat", "id": secrets.token_hex(4), "sys": pid is None, "text": text[:300], "at": now_ms()}
        if pid:
            p = self.players[pid]
            msg |= {"name": self.name(pid), "c": p["c"], "pid": pid}
        self.chat = (self.chat + [msg])[-MAX_CHAT:]
        await self.send_all(msg)

    def name(self, pid: str) -> str:
        return oylama.gorunen_ad(self, pid, self.players.get(pid, {}).get("name", "?"))   # "ad" cezası: Oyuncu N

    # --- işlemler --------------------------------------------------------------
    async def set_video(self, url: str, pid: str, title: str | None = None, duyuru: str | None = None) -> str | None:
        """Videoyu herkeste açar: oda boşken sıraya ilk eklenen ve sıradakine geçiş (sira.py)."""
        vid = video_id(url)
        if not vid:
            return "Bu bir YouTube linki değil gibi. Ör. https://youtu.be/… ya da youtube.com/watch?v=…"
        if vid not in self.videos:
            self.videos[vid] = {"title": title or vid, "sections": [], "takes": {}}
            if not title or title == vid:
                self.baslik_getir(vid)
        self.ac(vid)
        self.ses.iste(vid)
        self.save()
        await self.say(duyuru or f"{self.name(pid)} yeni video açtı.")
        await self.broadcast()
        return None

    def ac(self, vid: str) -> None:
        """Videoyu (ya da P2P şarkıyı, sarki.py) açık yapar: herkes Çekim'e, oynatma baştan ve duruk."""
        self.current = vid
        self.ekran.clear()
        self.istek.clear()
        self.gecen.clear()
        self.acik = 0
        self.playback = {"playing": False, "vt": 0.0, "at": now_ms()}

    def baslik_getir(self, vid: str) -> None:
        asyncio.ensure_future(self._fetch_title(vid))

    async def _fetch_title(self, vid: str) -> None:
        """Başlık YouTube oEmbed'den (video indirilmez); açılmış videoya ve sıradakilere. Olmazsa kimlik kalır."""
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=6)) as s:
                async with s.get("https://www.youtube.com/oembed",
                                 params={"url": f"https://www.youtube.com/watch?v={vid}", "format": "json"}) as r:
                    if r.status == 200:
                        title = (await r.json()).get("title", vid)[:150]
                        if vid in self.videos:
                            self.videos[vid]["title"] = title
                        for x in self.sira:
                            if x["vid"] == vid:
                                x["title"] = title
                        self.save()
                        await self.broadcast()
        except Exception:
            pass

    def section(self, sid: int) -> dict | None:
        v = self.vid
        return next((s for s in v["sections"] if s["id"] == sid), None) if v else None

    def pop_take(self, sid: int) -> dict | None:
        """Kaydı bölümden ayırır, dosyasını silmez (geri alınabilsin)."""
        v = self.vid
        return v["takes"].pop(str(sid), None) if v else None

    def kayit_kaldir(self, sid: int) -> bool:
        """Bildirim üzerine (yönetim, K7): bölümün kaydı ve dosyası kalkar. Aynı dosyayı paylaşan bölünmüş parça ve
        o dosyayı tutan geri / ileri adımları da düşer (Ctrl+Z ile geri gelmesin). Hangi videoda olduğuna bakılmaz."""
        for vid, v in self.videos.items():
            tk = v["takes"].get(str(sid))
            if not tk:
                continue
            f = tk["file"]
            for k in [k for k, x in v["takes"].items() if x.get("file") == f]:
                v["takes"].pop(k)
            for yiginlar in (self.geri, self.ileri):
                for (_, vv), yigin in yiginlar.items():
                    if vv == vid:
                        yigin[:] = [a for a in yigin if f not in self._dosyalar(a)]
            (self.take_dir(vid) / f).unlink(missing_ok=True)
            return True
        return False

    def dogrula(self, pid: str, anahtar: str) -> bool:
        """Oyuncunun gizli anahtarı (C-11, 2026-10-23): kimlik (pid) herkese görünür, işlem için anahtar gerekir.
        Sunucuda yalnız özeti durur; durum yayınına girmez."""
        p = self.players.get(pid) or {}
        h = hashlib.sha256(str(anahtar or "").encode()).hexdigest()
        return bool(p.get("anahtar_h")) and hmac.compare_digest(p["anahtar_h"], h)

    def izinli(self, k: str, pid: str, sahip: str | None) -> bool:
        """Oda izni (çark → İzinler): kapalıysa yalnız başkasının bölümünde yasak."""
        return self.ayarlar.get(k, True) is not False or sahip == pid

    def izinli_sec(self, k: str, pid: str, sec: dict | None) -> bool:
        """Bölümde izin: sahibi de kaydı yapan da kendisiyse serbest (başkasından taşınan kayıtlı bölüm korunur)."""
        if self.ayarlar.get(k, True) is not False or not sec:
            return True
        tk = (self.vid or {}).get("takes", {}).get(str(sec["id"])) or {}
        return sec["p"] == pid and tk.get("pid", pid) == pid

    def geri_ekle(self, pid: str, adim: dict, yeni: bool = True) -> None:
        yigin = self.geri.setdefault((pid, self.current), [])
        yigin.append(adim)
        while len(yigin) > GERI_EN_COK:
            self._birak(self.current, yigin.pop(0))
        if yeni:                                 # yeni düzenleme: ileri alınacaklar düşer
            for a in self.ileri.pop((pid, self.current), []):
                self._birak(self.current, a)

    @staticmethod
    def _dosyalar(adim: dict) -> set[str]:
        """Adımın tuttuğu kayıt dosyaları (silme adımı, toplu silme, ileri / geri anlık görüntüsü)."""
        tks = [adim.get("take")] + [x.get("take") for x in adim.get("secler", [])]
        for k in ("hedef", "beklenen"):
            tks += [d.get("take") for d in adim.get(k, {}).values()]
        return {tk["file"] for tk in tks if tk}

    def _kullanilan(self, vid: str) -> set[str]:
        """Videoda kullanılan ya da geri / ileri alınabilecek adımlarda bekleyen kayıt dosyaları."""
        k = {x.get("file") for x in self.videos.get(vid, {}).get("takes", {}).values()}
        for yiginlar in (self.geri, self.ileri):
            for (_, vv), yigin in yiginlar.items():
                if vv == vid:
                    for a in yigin:
                        k |= self._dosyalar(a)
        return k

    def _birak(self, vid: str, adim: dict) -> None:
        """Artık geri gelmeyecek adımın bekleyen kaydının dosyası silinir (başka yerde kullanılmıyorsa)."""
        for f in self._dosyalar(adim) - self._kullanilan(vid):
            (self.take_dir(vid) / f).unlink(missing_ok=True)

    @staticmethod
    def _etkilenen(a: dict) -> list[str]:
        """Adımın dokunduğu bölüm kimlikleri (ileri alma için önce / sonra görüntüsü)."""
        t = a["tur"]
        if t == "sil":
            return [str(a["sec"]["id"])]
        if t == "sil_cok":
            return [str(x["sec"]["id"]) for x in a["secler"]]
        if t == "ekle_cok":
            return [str(i) for i in a["ids"]]
        if t == "degis_cok":
            return list(a["eski"])
        if t == "bol":
            return [str(a["id"]), str(a["yeni"])]
        if t == "durum":
            return list(a["hedef"])
        return [str(a["id"])]

    def _anlik(self, ids: list[str]) -> dict:
        v = self.vid
        anlik = {i: {"sec": copy.deepcopy(self.section(int(i))), "take": copy.deepcopy(v["takes"].get(i))} for i in ids}
        for d in anlik.values():               # boş ad = ad yok (adı geri almak "ad": "" bırakabilir)
            if d["sec"] is not None and not d["sec"].get("ad"):
                d["sec"].pop("ad", None)
        return anlik

    def _uygula(self, hedef: dict) -> None:
        """Anlık görüntüyü geri koyar: bölüm ve kaydı (yoksa kaldırır; dosya silinmez, adımda bekler)."""
        v = self.vid
        for i, d in hedef.items():
            sec = self.section(int(i))
            if d["sec"] is None:
                if sec:
                    v["sections"].remove(sec)
            elif sec:
                sec.clear()
                sec.update(copy.deepcopy(d["sec"]))
            else:
                v["sections"].append(copy.deepcopy(d["sec"]))
            if d["take"] is None:
                v["takes"].pop(i, None)
            else:
                v["takes"][i] = copy.deepcopy(d["take"])

    def _durum_duyuru(self, pid: str, once: dict, sonra: dict, ne: str) -> str | None:
        gelen = sum(1 for i in once if once[i]["sec"] is None and sonra[i]["sec"] is not None)
        giden = sum(1 for i in once if once[i]["sec"] is not None and sonra[i]["sec"] is None)
        if gelen:
            return f"{self.name(pid)} {ne}: {gelen} bölüm geri geldi."
        if giden:
            return f"{self.name(pid)} {ne}: {giden} bölüm yeniden silindi."
        return None

    def geri_al(self, pid: str) -> tuple[str | None, str | None]:
        """Oyuncunun bu videodaki son düzenlemesini geri alır → (hata, sohbete duyuru). Geri alınan Ctrl+Y ile gelir."""
        v, yigin = self.vid, self.geri.get((pid, self.current)) or []
        while v and yigin:
            a = yigin.pop()
            ids = self._etkilenen(a)
            once = self._anlik(ids)
            sonuc, yazi = self._geri_adim(pid, a)
            if sonuc == "atla":
                continue
            if sonuc == "hata":
                return yazi, None
            sonra = self._anlik(ids)
            if sonra != once:
                self.ileri.setdefault((pid, self.current), []).append({"tur": "durum", "hedef": once, "beklenen": sonra})
                if a["tur"] == "durum":
                    yazi = yazi or self._durum_duyuru(pid, once, sonra, "geri aldı")
            return None, yazi
        return "Geri alınacak bir şey yok.", None

    def ileri_al(self, pid: str) -> tuple[str | None, str | None]:
        """Ctrl+Y: son geri alınanı yeniden yapar (bu arada o bölümler değiştiyse yapmaz) → (hata, duyuru)."""
        yigin = self.ileri.get((pid, self.current)) or []
        if not (self.vid and yigin):
            return "İleri alınacak bir şey yok.", None
        a = yigin.pop()
        simdi = self._anlik(list(a["hedef"]))
        if simdi != a["beklenen"]:
            self._birak(self.current, a)
            return "Bu bölümler bu arada değişmiş, ileri alınamadı.", None
        self._uygula(a["hedef"])
        sonra = self._anlik(list(a["hedef"]))
        self.geri_ekle(pid, {"tur": "durum", "hedef": simdi, "beklenen": sonra}, yeni=False)
        return None, self._durum_duyuru(pid, simdi, sonra, "ileri aldı")

    def _geri_adim(self, pid: str, a: dict) -> tuple[str, str | None]:
        """Tek geri alma adımı → ("tamam", duyuru) / ("atla", None) / ("hata", ileti)."""
        v = self.vid
        if a["tur"] == "durum":              # ileri alınmış adım: o anki görüntüye döner
            if self._anlik(list(a["hedef"])) != a["beklenen"]:
                self._birak(self.current, a)
                return "hata", "Bu bölümler bu arada değişmiş, geri alınamadı."
            self._uygula(a["hedef"])
            return "tamam", None
        if a["tur"] == "sil":
            sec = dict(a["sec"])
            v["sections"].append(sec)
            if a.get("take"):
                v["takes"][str(sec["id"])] = a["take"]
            return "tamam", f"{self.name(pid)} sildiği {fmt(sec['s'])}–{fmt(sec['e'])} bölümünü geri getirdi."
        if a["tur"] == "sil_cok":        # toplu silme: hepsi birden geri gelir
            for x in a["secler"]:
                v["sections"].append(dict(x["sec"]))
                if x.get("take"):
                    v["takes"][str(x["sec"]["id"])] = x["take"]
            return "tamam", f"{self.name(pid)} sildiği {len(a['secler'])} bölümü geri getirdi."
        if a["tur"] == "ekle_cok":       # yapıştırma: kaydı olmayanlar birlikte kalkar
            secler = [x for i in a["ids"] if (x := self.section(i))]
            if not secler:
                return "atla", None
            kalan = [x for x in secler if str(x["id"]) in v["takes"]]
            for x in secler:
                if x not in kalan:
                    v["sections"].remove(x)
            if len(kalan) == len(secler):
                return "hata", "Yapıştırılan bölümlere kayıt yapılmış, geri alınmadı (istersen Sil)."
            return "tamam", f"{self.name(pid)} yapıştırdığı {len(secler) - len(kalan)} bölümü geri aldı."
        if a["tur"] == "degis_cok":      # toplu kaydırma: hâlâ duranlar eski yerine
            secler = [(x, eski) for i, eski in a["eski"].items() if (x := self.section(int(i)))]
            if not secler:
                return "atla", None
            if any({k: x[k] for k in a["sonra"][str(x["id"])]} != a["sonra"][str(x["id"])] for x, _ in secler if str(x["id"]) in a.get("sonra", {})):
                return "hata", DEGISMIS
            for x, eski in secler:
                x |= eski
                vt = a.get("vt0", {}).get(str(x["id"]))
                vt, dosya = vt if isinstance(vt, list) else (vt, None)
                if vt is not None and (tk := v["takes"].get(str(x["id"]))) and tk.get("file") == (dosya or tk.get("file")):
                    tk["vt0"] = vt
            return "tamam", None
        sec = self.section(a["id"])
        if not sec:                      # bu arada başkası silmiş
            self._birak(self.current, a)
            return "atla", None
        if a["tur"] == "ekle":
            if str(sec["id"]) in v["takes"]:
                return "hata", "Bu bölümde kayıt var, geri alınmadı (istersen Sil)."
            v["sections"].remove(sec)
            return "tamam", f"{self.name(pid)} eklediği {fmt(sec['s'])}–{fmt(sec['e'])} bölümünü geri aldı."
        if a["tur"] == "degis":
            if "sonra" in a and {k: sec.get(k, "") for k in a["sonra"]} != {k: v or "" if k == "ad" else v for k, v in a["sonra"].items()}:
                return "hata", DEGISMIS
            sec |= a["eski"]
            if not sec.get("ad"):
                sec.pop("ad", None)
            if "vt0" in a and (tk := v["takes"].get(str(sec["id"]))) and tk.get("file") == a.get("dosya", tk.get("file")):   # taşınınca kayıt da kaymıştı
                tk["vt0"] = a["vt0"]
            return "tamam", None
        if a["tur"] == "bol":                # Ctrl+T: ikinci parça kalkar, ilki eski boyuna döner
            ikinci = self.section(a["yeni"])
            if "at" in a and (sec["e"] != a["at"] or (ikinci and (ikinci != a["ikinci"]
                                                                   or v["takes"].get(str(ikinci["id"])) != a["ikinci_kayit"]))):
                return "hata", "Bölünen parçalar bu arada değişmiş (kaydırılmış, kaydedilmiş ya da başkasına geçmiş), birleştirilmedi."
            if ikinci:
                v["sections"].remove(ikinci)
                v["takes"].pop(str(ikinci["id"]), None)
            sec["e"] = a["e"]
            return "tamam", f"{self.name(pid)} böldüğü bölümü birleştirdi."
        if a["tur"] == "kayit_sil":
            if str(sec["id"]) in v["takes"]:   # bu arada yeniden kaydedilmiş
                self._birak(self.current, a)
                return "atla", None
            v["takes"][str(sec["id"])] = a["take"]
            return "tamam", f"{self.name(pid)} sildiği kaydı geri getirdi."
        if a["tur"] == "kaydir" and (tk := v["takes"].get(str(sec["id"]))):
            tk["nudge_ms"] = a["ms"]
            return "tamam", None
        return "atla", None

    def drop_take(self, sid: int) -> None:
        v = self.vid
        t = v["takes"].pop(str(sid), None) if v else None
        if t and t["file"] not in self._kullanilan(self.current):   # bölünmüş öteki parça ya da geri / ileri adımı kullanmıyorsa
            (self.take_dir(self.current) / t["file"]).unlink(missing_ok=True)

    async def add_take(self, sid: int, pid: str, raw: Path, offset: float) -> dict:
        """Kaydı mp3'e çevirir (her telefon çalabilsin); dosyanın 0. saniyesi = video anı offset."""
        name = f"{sid}_{uuid.uuid4().hex[:6]}.mp3"
        dst = self.take_dir(self.current) / name
        await asyncio.get_running_loop().run_in_executor(None, lambda: subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw), "-ac", "1",
             "-c:a", "libmp3lame", "-q:a", "3", str(dst)], check=True))
        raw.unlink(missing_ok=True)
        once = self._anlik([str(sid)])
        self.pop_take(sid)                     # eski kayıt silinmez: geri alma adımında bekler (Ctrl+Z ile döner)
        self.nid += 1
        take = {"pid": pid, "file": name, "url": f"take/{self.current}/{name}", "vt0": round(offset, 3),
                "nudge_ms": 0, "serial": self.nid}
        self.vid["takes"][str(sid)] = take
        self.geri_ekle(pid, {"tur": "durum", "hedef": once, "beklenen": self._anlik([str(sid)])})
        self.save()
        return take


def make_app(veri: Path) -> web.Application:
    root = Path(os.environ.get("KIO_DUBLAJ_DIR") or veri)   # sunucuda /songs/_dublaj (tools/party.py --veri)
    ses = Ses(root)
    # P2P (masaüstü uygulaması Aşama 2; KIO Oda ve P2P Tasarımı): sinyal (sinyal.py), TURN kimliği (turn.py), p2p.js,
    # sıraya P2P şarkı ve hazırlık (sarki.py), ses oynatıcı (ses-oynatici.js). Yalnız KIO_P2P=1 iken; kapalıyken uçlar
    # yok (404), rtc / sarki_ekle / hazirlik iletileri yok sayılır, WS sınırı aiohttp'nin öntanımlısı, durumda p2p yok.
    # Alternatif kaynak ve kopma (2.6 / 2.7) da sarki.py'de. Atma ve davet bayraktan bağımsız (atma.py; 2026-12-07).
    p2p = os.environ.get("KIO_P2P") == "1"
    odalar = Odalar(root, lambda d, kod: Room(d, ses, kod, p2p))
    sinyal = Sinyal() if p2p else None
    turn = Turn(Path(os.environ["KIO_TURN_GIZLI"]) if os.environ.get("KIO_TURN_GIZLI") else None,
                os.environ.get("KIO_TURN_URL")) if p2p else None
    # Erişim günlüğü (Hukuki Uyum K11; karar 2026-11-09, Güven: "Log tutulsun"; 2026-10-24'teki "IP dosyaya girmez"
    # kararının yerine geçer, raporlar yine IP'siz). 5651 trafik bilgisi: zaman (UTC), kaynak IP, yöntem, istenen yol
    # (sorgu dizesi yok), sonuç kodu. Gün başına bir dosya: <kök>/log/YYYY-MM-DD.log; LOG_GUN'den eskiler bakımda silinir.
    # Süreyi hukukçu belirler; o güne dek KIO_LOG_GUN ya da 365. Başlık, gövde, çerez, belirteç yazılmaz.
    log_dir = root / "log"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_gun = int(os.environ.get("KIO_LOG_GUN") or LOG_GUN)

    def gunluge_yaz(request: web.Request, durum: int) -> None:
        an = time.gmtime()
        satir = "\t".join((time.strftime("%Y-%m-%dT%H:%M:%SZ", an), istek_ip(request), request.method,
                           request.rel_url.path.replace("\t", " ").replace("\n", " ")[:300], str(durum)))
        with (log_dir / f"{time.strftime('%Y-%m-%d', an)}.log").open("a", encoding="utf-8") as g:
            g.write(satir + "\n")

    def gunluk_temizle() -> None:
        sinir = time.strftime("%Y-%m-%d", time.gmtime(time.time() - log_gun * 86400))
        for g in log_dir.glob("*.log"):
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", g.stem) and g.stem < sinir:
                g.unlink(missing_ok=True)

    @web.middleware
    async def erisim_gunlugu(request: web.Request, handler):
        durum = 500
        try:
            yanit = await handler(request)
            durum = yanit.status
            return yanit
        except web.HTTPException as e:
            durum = e.status
            raise
        finally:
            try:
                gunluge_yaz(request, durum)
            except OSError:
                pass

    app = web.Application(client_max_size=40 * 1024 * 1024, middlewares=[erisim_gunlugu])
    gunluk_son = [0.0]
    oylama.kurulum(root)                     # rapor klasörü (_dublaj/raporlar), 30 günden eskiler silinir
    atma.kurulum(root)                       # IP özetinin sunucu tuzu (_dublaj/atma_tuz)

    def oda(request: web.Request) -> Room:
        return odalar.bul(request.match_info["kod"], istek_ip(request))

    def ses_temizle() -> None:
        """Oda kapanınca videonun sesi ve altyazısı da gider (2026-11-09): açık odalarda geçmeyen videolar silinir."""
        kullanilan: set[str] = set()
        for r in odalar.acik.values():
            kullanilan |= set(r.videos) | {x["vid"] for x in r.sira}
            if r.current:
                kullanilan.add(r.current)
        ses.temizle(kullanilan)

    def video_odalari(vid: str) -> list[Room]:
        return [r for r in odalar.acik.values() if r.current == vid]

    async def isci_bak() -> None:
        for r in list(odalar.acik.values()):
            await r.isci_bak()

    async def bakim() -> None:
        """15 sn'de bir: boş kalan odaları kapat; işçi sessizce düştüyse (ISCI_CANLI) odalara bildir."""
        while True:
            await asyncio.sleep(15)
            try:
                acik = dict(odalar.acik)            # kapanan odanın nesnesi (P2P zamanlayıcıları)
                for kod in odalar.kapat():
                    await p2p_oda_kapandi(acik[kod])
                if p2p:
                    for r in list(odalar.acik.values()):
                        await sarki.sure_bak(r)
                ses_temizle()
                await isci_bak()
                if time.time() - oylama.RAPORLAR.temizlendi > 3600:
                    oylama.RAPORLAR.temizle()
                if time.time() - gunluk_son[0] > 3600:
                    gunluk_son[0] = time.time()
                    gunluk_temizle()
            except Exception:
                pass

    async def p2p_oda_kapandi(room: Room) -> None:
        if turn:
            sarki.kapandi(room)
            await turn.oda_kapandi(room.kod)
            sinyal.unut(room.kod)

    gorevler: list[asyncio.Task] = []

    async def basla(_: web.Application) -> None:
        gorevler.append(asyncio.ensure_future(bakim()))

    async def bitir(_: web.Application) -> None:
        for g in gorevler:
            g.cancel()
        if turn:
            await turn.kapat()

    app["kio_odalar"], app["kio_ses_temizle"], app["kio_gunluk_temizle"] = odalar, ses_temizle, gunluk_temizle   # sınama (test_saklama.py)
    app.on_startup.append(basla)
    app.on_cleanup.append(bitir)

    # --- yönetim (Hukuki Uyum K8, 2026-11-05): bildirim gelince içeriği kaldırmak için ----------------------
    # Belirteç: KIO_YONETIM_TOKEN ya da <kök>/yonetim_token (işçi belirteciyle aynı düzen). Yoksa uçlar kapalı (404).
    # Kullanım: tools/raporlar.py (sunucuda: docker compose exec karaokeio-oyun python tools/raporlar.py ...).
    yonetim_tok = os.environ.get("KIO_YONETIM_TOKEN") or ""
    if not yonetim_tok and (root / "yonetim_token").exists():
        yonetim_tok = (root / "yonetim_token").read_text(encoding="utf-8").strip()

    def yonetici(request: web.Request) -> None:
        if not yonetim_tok:
            raise web.HTTPNotFound()
        verilen = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        if not hmac.compare_digest(verilen.encode(), yonetim_tok.encode()):
            raise web.HTTPUnauthorized()

    def yonetim_oda(request: web.Request) -> Room:
        yonetici(request)
        room = odalar.acik.get(norm(request.match_info["kod"]))   # yanlış kod sayacına girmez
        if room is None:
            raise web.HTTPNotFound(text="Bu kodla açık bir oda yok.")
        return room

    async def yonetim_odalar(request: web.Request) -> web.Response:
        yonetici(request)
        return web.json_response([{"kod": r.kod, "oyuncu": sum(p["ws"] is not None for p in r.players.values()),
                                   "video": r.current, "oda_altyazi": r.oda_altyazi_v() is not None,
                                   "oyuncular": [{"pid": pid, "ad": r.name(pid), "foto": bool(p.get("foto"))} for pid, p in r.players.items()],
                                   "emojiler": r.emojiler,
                                   "mesajlar": [{"id": x["id"], "pid": x["pid"]} for x in r.chat if x.get("pid")],
                                   "kayitlar": [{"video": vid, "bolum": int(sid), "pid": tk.get("pid")}
                                                for vid, v in r.videos.items() for sid, tk in v["takes"].items()]}
                                  for r in odalar.acik.values()])

    async def yonetim_foto_sil(request: web.Request) -> web.Response:
        room, pid = yonetim_oda(request), request.match_info["pid"]
        if pid not in room.players:
            raise web.HTTPNotFound()
        foto_yolu(room, pid).unlink(missing_ok=True)
        room.players[pid].pop("foto", None)
        await room.say("Bir profil fotoğrafı bildirim üzerine kaldırıldı.")
        await room.broadcast()
        return web.json_response({"ok": True})

    async def yonetim_altyazi_sil(request: web.Request) -> web.Response:
        room = yonetim_oda(request)
        for f in (room.root / "altyazi").glob("*.json"):
            f.unlink(missing_ok=True)
        room.altyazi_kim.clear()
        room.save()
        await room.say("Yüklenen altyazı bildirim üzerine kaldırıldı.")
        await room.broadcast()
        return web.json_response({"ok": True})

    async def yonetim_kayit_sil(request: web.Request) -> web.Response:
        """Bir bölümün kaydını kaldırır (K7): dosya silinir, geri alınamaz."""
        room = yonetim_oda(request)
        try:
            ok = room.kayit_kaldir(int(request.match_info["sid"]))
        except ValueError:
            ok = False
        if not ok:
            raise web.HTTPNotFound(text="Bu bölümde kayıt yok.")
        room.save()
        await room.say("Bir kayıt bildirim üzerine kaldırıldı.")
        await room.broadcast()
        return web.json_response({"ok": True})

    async def yonetim_mesaj_sil(request: web.Request) -> web.Response:
        """Bir sohbet mesajını kaldırır (K7): bellekten düşer, açık sayfalardan silinir ({t: "chat_sil"})."""
        room, mid = yonetim_oda(request), request.match_info["mid"]
        if not any(x.get("id") == mid for x in room.chat):
            raise web.HTTPNotFound(text="Mesaj bulunamadı (yalnız son mesajlar bellekte durur).")
        room.chat = [x for x in room.chat if x.get("id") != mid]
        await room.send_all({"t": "chat_sil", "id": mid})
        await room.say("Bir sohbet mesajı bildirim üzerine kaldırıldı.")
        return web.json_response({"ok": True})

    async def yonetim_emoji_sil(request: web.Request) -> web.Response:
        """Bir özel emojiyi kaldırır (K7)."""
        room, eid = yonetim_oda(request), request.match_info["eid"]
        if not EMOJI_RE.match(eid) or not any(x["id"] == eid for x in room.emojiler):
            raise web.HTTPNotFound(text="Emoji bulunamadı.")
        room.emojiler = [x for x in room.emojiler if x["id"] != eid]
        (room.root / "emoji" / f"{eid}.png").unlink(missing_ok=True)
        room.save()
        await room.say("Bir emoji bildirim üzerine kaldırıldı.")
        await room.broadcast()
        return web.json_response({"ok": True})

    async def yonetim_kapat(request: web.Request) -> web.Response:
        """Odayı hemen kapatır: bağlantılar kopar, klasörü (kayıtlar, fotoğraflar, altyazı) silinir."""
        room = yonetim_oda(request)
        for ws in list(room.sockets):
            await ws.close(code=4001, message="oda kapatıldı".encode())
        odalar.acik.pop(room.kod, None)
        odalar.bos_since.pop(room.kod, None)
        if room.root.parent == odalar.root and gecerli(room.root.name):
            shutil.rmtree(room.root, ignore_errors=True)
        ses_temizle()
        await p2p_oda_kapandi(room)
        return web.json_response({"ok": True})

    async def oyuncu_at(room: Room, pid: str) -> None:
        """Atma (atma.py): kimlik + IP engeli, bağlantı kapanır. P2P'de ayrıca öteki oyuncular onunla P2P'yi kapatır,
        elinde olup başka kaynağı kalmayan şarkı düşer (sarki.ayrildi), TURN kimliği iptal."""
        await atma.at(room, pid)
        if p2p:
            await sarki.ayrildi(room, pid, atildi=True)
            await turn.birak(room.kod, pid)
        else:
            await room.broadcast()

    async def yonetim_at(request: web.Request) -> web.Response:
        """Oyuncuyu odadan atar (bayraktan bağımsız; oda sahibi aynısını WS {t: "at"} ile yapar)."""
        room, pid = yonetim_oda(request), request.match_info["pid"]
        if pid not in room.players:
            raise web.HTTPNotFound(text="Oyuncu bulunamadı.")
        await oyuncu_at(room, pid)
        return web.json_response({"ok": True})

    async def yonetim_davet(request: web.Request) -> web.Response:
        """Tek kullanımlık davet (atılan yalnız bununla girer) → {davet, son, yol}."""
        room = yonetim_oda(request)
        d = atma.davet_uret(room)
        if d is None:
            raise web.HTTPTooManyRequests(text="Bu odada çok geçerli davet var.")
        return web.json_response({"davet": d[0], "son": int(d[1]), "yol": f"o/{room.kod}/?davet={d[0]}"})

    async def giris(_: web.Request) -> web.FileResponse:
        return web.FileResponse(STATIC / "giris.html", headers={"Cache-Control": "no-store"})

    async def page(request: web.Request) -> web.FileResponse:
        ham = request.match_info["kod"]
        kod, taban = norm(ham), request.path[:request.path.rindex("/o/")]
        if ham != kod or not request.path.endswith("/"):        # k7q-f3m → /o/K7QF3M/ (davet ?davet=… korunur)
            davet = request.query.get("davet")
            raise web.HTTPFound(f"{taban}/o/{kod}/" + (f"?davet={quote(davet, safe='')}" if davet else ""))
        try:
            oda(request)
        except web.HTTPNotFound:
            raise web.HTTPFound(f"{taban}/?yok={kod}")
        return web.FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})

    async def dinle_sayfa(request: web.Request) -> web.FileResponse:
        """Final dinleme ve Hype sayfası (dinleme.py); oda yoksa giriş ekranına."""
        kod, taban = norm(request.match_info["kod"]), request.path[:request.path.rindex("/o/")]
        if not request.path.endswith("/"):
            raise web.HTTPFound(f"{taban}/o/{kod}/dinle/")
        try:
            oda(request)
        except web.HTTPNotFound:
            raise web.HTTPFound(f"{taban}/?yok={kod}")
        return web.FileResponse(STATIC / "dinle.html", headers={"Cache-Control": "no-store"})

    async def oda_kur(request: web.Request) -> web.Response:
        room = odalar.kur(istek_ip(request))
        return web.json_response({"kod": room.kod, "goster": goster(room.kod)})

    async def oda_bak(request: web.Request) -> web.Response:
        room = oda(request)
        return web.json_response({"kod": room.kod, "goster": goster(room.kod),
                                  "oyuncu": sum(p["ws"] is not None for p in room.players.values())})

    final_kilit = asyncio.Semaphore(1)       # küçük sunucu: bütün odalarda aynı anda tek birleştirme

    async def final_dosya(request: web.Request) -> web.FileResponse:
        room = oda(request)
        vid, name = request.match_info["vid"], request.match_info["name"]
        path = room.root / "final" / vid / name
        if not VID_RE.match(vid) or not FINAL_RE.match(name) or not path.exists():
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400",
                                               "Content-Type": "audio/mpeg"})

    async def final_yap(room: Room, vid: str, pid: str) -> None:
        v, kim = room.videos[vid], room.name(pid)
        room.final_durum[vid] = "sırada" if final_kilit.locked() else "hazırlanıyor"
        await room.broadcast()
        try:
            async with final_kilit:
                room.final_durum[vid] = "hazırlanıyor"
                await room.broadcast()
                kayitlar = [{"dosya": room.take_dir(vid) / tk["file"], "s": sec["s"], "e": sec["e"],
                             "bas": tk["vt0"] + tk.get("nudge_ms", 0) / 1000, "pid": tk.get("pid") or sec["p"]}
                            for sec in v["sections"] if (tk := v["takes"].get(str(sec["id"]))) and oylama.calar(room, sec, tk)]
                n = v.get("final_n", 0) + 1
                out = room.root / "final" / vid / f"final-{n}.mp3"
                tarif = final.tarif(v.get("miks"))
                rapor = await asyncio.get_running_loop().run_in_executor(None, lambda: final.olustur(
                    ses.klasor(vid) / "muzik.m4a", ses.klasor(vid) / "vokal.m4a", kayitlar, tarif, out))
                v["final_n"] = n
                v["finaller"] = (v.get("finaller", []) + [{"n": n, "url": f"final/{vid}/{out.name}", "kim": kim,
                                                          "at": now_ms(), **rapor}])[-FINAL_TUT:]
                tut = {f["url"].rsplit("/", 1)[1] for f in v["finaller"]}
                for f in (room.root / "final" / vid).glob("final-*.mp3"):
                    if f.name not in tut:
                        f.unlink(missing_ok=True)
                room.save()
                await room.say(f"Dublajın mp3'ü hazır (#{n}, {kim}, {fmt(rapor['saniye'])}).")
        except Exception as err:          # bozuk kayıt, eksik ses dosyası, ffmpeg
            await room.say(f"Final oluşturulamadı: {str(err)[:120]}")
        finally:
            room.final_durum.pop(vid, None)
            await room.broadcast()

    # ---- P2P şarkının finali: şarkının sesi sunucuda yok. Oda sahibinin tarayıcısı miksi yapıp tek mp3 üretir
    # (static/final-p2p.js, kurallar final.py ile aynı) ve P2P ile odaya dağıtır; sunucu yalnız isteği, "hazır"
    # kaydını (özet, boyut, süre) ve bölüm haritasını tutar. mp3 sunucudan geçmez, diske yazılmaz.
    FINAL_P2P_SURE = 240      # sn: oda sahibi bu sürede üretemezse istek düşer
    FINAL_P2P_EN_COK = 20 << 20   # bayt (p2p.js EN_COK_FINAL ile aynı)
    HEX64 = re.compile(r"^[0-9a-f]{64}$")

    async def final_p2p_bitir(room: Room, vid: str, duyuru: str | None = None) -> None:
        room.final_istek.pop(vid, None)
        room.final_durum.pop(vid, None)
        if duyuru:
            await room.say(duyuru)
        await room.broadcast()

    def final_uretici(room: Room) -> str | None:
        """P2P şarkının dublaj mp3'ünü hazırlayacak oyuncu: oda sahibi; o odada değilse odada en uzun süredir
        bağlı olan (bağlantı zamanı eşitse kimlik sırası)."""
        bagli = {q: p for q, p in room.players.items() if p["ws"] is not None}
        if room.sahip in bagli:
            return room.sahip
        return min(bagli, key=lambda q: (bagli[q].get("bagli_at", 0), q), default=None)

    async def final_p2p_iste(room: Room, ws: web.WebSocketResponse, pid: str) -> None:
        v, vid = room.vid, room.current
        uretici = final_uretici(room)
        kayitlar = [{"url": f"take/{vid}/{tk['file']}", "s": sec["s"], "e": sec["e"],
                     "bas": tk["vt0"] + tk.get("nudge_ms", 0) / 1000, "pid": tk.get("pid") or sec["p"]}
                    for sec in v["sections"] if (tk := v["takes"].get(str(sec["id"]))) and oylama.calar(room, sec, tk)]
        if not v["takes"]:
            await ws.send_json({"t": "error", "text": "Henüz seslendirilmiş bölüm yok."})
        elif vid in room.final_durum:
            await ws.send_json({"t": "error", "text": "Final zaten hazırlanıyor."})
        elif not uretici:
            await ws.send_json({"t": "error", "text": "Final oluşturulamadı: odada kimse yok."})
        else:
            n = v.get("final_n", 0) + 1
            room.final_durum[vid] = "hazırlanıyor"
            room.final_istek[vid] = {"n": n, "kim": room.name(pid), "uretici": uretici, "kayitlar": kayitlar}
            await room.say(f"{room.name(pid)} dublajın mp3'ünü istedi; "
                           + (f"oda sahibi {room.name(uretici)} hazırlıyor…" if uretici == room.sahip else
                              f"oda sahibi odada değil, {room.name(uretici)} hazırlıyor…"))
            await room.broadcast()
            ist = room.final_istek[vid]

            def zaman_asimi() -> None:
                if room.final_istek.get(vid) is ist:
                    asyncio.ensure_future(final_p2p_bitir(room, vid, "Final oluşturulamadı: hazırlayan oyuncu zamanında hazırlayamadı."))
            asyncio.get_running_loop().call_later(FINAL_P2P_SURE, zaman_asimi)

    async def final_p2p_kaydet(room: Room, ws: web.WebSocketResponse, pid: str, m: dict) -> None:
        v, vid = room.vid, room.current
        ist = room.final_istek.get(vid)
        if not ist or pid != ist["uretici"] or m.get("n") != ist["n"]:
            return                                              # istenmemiş ya da hazırlayan olmayan: yok sayılır
        man, kisma = m.get("man") or {}, m.get("kisma_db")
        parca = ((man.get("parcalar") or {}).get("final") or {}) if isinstance(man, dict) else {}
        saniye, boyut = m.get("saniye"), parca.get("boyut")
        gecerli = (man.get("id") == f"final:{vid}:{ist['n']}" and set(man.get("parcalar") or {}) == {"final"}
                   and isinstance(boyut, int) and not isinstance(boyut, bool) and 0 < boyut <= FINAL_P2P_EN_COK
                   and HEX64.match(str(parca.get("sha256") or "")) and isinstance(saniye, (int, float))
                   and not isinstance(saniye, bool) and 0 < saniye <= 3600
                   and (kisma is None or isinstance(kisma, (int, float)) and not isinstance(kisma, bool) and -60 <= kisma <= 0))
        if not gecerli:
            await final_p2p_bitir(room, vid, "Final oluşturulamadı: dosya bilgisi geçersiz.")
            return
        v["final_n"] = ist["n"]
        v["finaller"] = (v.get("finaller", []) + [{
            "n": ist["n"], "url": f"p2p:{ist['n']}", "kim": ist["kim"], "at": now_ms(), "p2p": True, "kaynak": pid,
            "man": {"id": man["id"], "sure": float(saniye), "parcalar": {"final": {"boyut": boyut, "sha256": parca["sha256"]}}},
            "saniye": round(float(saniye), 1), "kayit": int(m.get("kayit") or 0) if isinstance(m.get("kayit"), int) else 0,
            "kisma_db": float(kisma) if kisma is not None else 0.0, "tarif": final.tarif(v.get("miks")),
            "bolumler": dinleme.harita(v)}])[-FINAL_TUT:]
        room.save()
        await final_p2p_bitir(room, vid, f"Dublajın mp3'ü hazır (#{ist['n']}, {ist['kim']}, {fmt(saniye)}).")

    async def durum(_: web.Request) -> web.Response:
        """Gönderimden önce "oynayan var mı" denetimi: yalnız sayılar, kodlar verilmez. etkin: son ETKIN_SURE
        sn'de sayfaya dokunmuş bağlı oyuncu (bulut işçisinin Replicate ısıtması buna bakar)."""
        odalar_ = list(odalar.acik.values())
        bagli = [p for r in odalar_ for p in r.players.values() if p["ws"] is not None]
        simdi = time.time()
        return web.json_response({"oda": len(odalar_), "oyuncu": len(bagli),
                                  "etkin": sum(simdi - p.get("etkin", 0) < ETKIN_SURE for p in bagli),
                                  "isci": ses.aktif_ad()})

    async def indir(request: web.Request) -> web.Response:
        """Final ekranındaki İndir: bir bölümün kaydı (bölüm zamanına kırpılmış) ya da bir kişinin bütün
        bölümleri zaman sırasıyla arka arkaya (aralarında 0.5 sn) → mp3. Her istekte üretilir, kalmaz."""
        room, tur, ad = oda(request), request.match_info["tur"], request.match_info["ad"]
        v = room.vid
        if not v:
            raise web.HTTPNotFound()

        def parca(sec: dict) -> tuple | None:   # final.py ile aynı eşleme: kaydın 0. sn'si = vt0 + kaydırma
            tk = v["takes"].get(str(sec["id"]))
            if not tk or not oylama.calar(room, sec, tk):   # susturulan / çıkarılan bölüm inmez
                return None
            bas = tk["vt0"] + tk.get("nudge_ms", 0) / 1000
            return room.take_dir(room.current) / tk["file"], max(0.0, sec["s"] - bas), max(0.05, sec["e"] - bas), tk.get("pid") or sec["p"]

        if tur == "bolum" and ad.isdigit() and (sec := room.section(int(ad))) and (x := parca(sec)):
            parcalar, dosya_adi = [x], f"{room.name(x[3])}-{fmt(sec['s']).replace(':', '.')}-{fmt(sec['e']).replace(':', '.')}"
        elif tur == "kisi" and ad in room.players:
            parcalar = [x for sec in sorted(v["sections"], key=lambda q: q["s"]) if (x := parca(sec)) and x[3] == ad]
            dosya_adi = f"{room.name(ad)}-hepsi"
        else:
            raise web.HTTPNotFound()
        if not parcalar:
            raise web.HTTPNotFound()
        out = room.root / "indir" / f"{uuid.uuid4().hex}.mp3"
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            await asyncio.get_running_loop().run_in_executor(None, lambda: kirp_birlestir(parcalar, out))
            veri = out.read_bytes()
        except subprocess.CalledProcessError:
            raise web.HTTPInternalServerError(text="kayıt kırpılamadı")
        finally:
            out.unlink(missing_ok=True)
        return web.Response(body=veri, content_type="audio/mpeg", headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f"attachment; filename=\"dublaj.mp3\"; filename*=UTF-8''{quote(dosya_adi)}.mp3"})

    async def take(request: web.Request) -> web.FileResponse:
        room = oda(request)
        vid, name = request.match_info["vid"], request.match_info["name"]
        path = room.root / "takes" / vid / name
        if not (VID_RE.match(vid) or sarki.p2p_mi(vid)) or path.parent != room.root / "takes" / vid or not path.exists():
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400"})

    async def upload(request: web.Request) -> web.Response:
        room = oda(request)
        pid, sid = request.match_info["pid"], int(request.match_info["sid"])
        sec = room.section(sid)
        if pid not in room.players or sec is None:
            raise web.HTTPNotFound()
        if not room.dogrula(pid, request.headers.get("X-Anahtar")):
            raise web.HTTPForbidden(text="kimlik doğrulanamadı")
        if sec["p"] != pid:
            return web.json_response({"ok": False, "error": "Yalnız kendi bölümünü kaydedebilirsin."}, status=403)
        if room.masa.cezalar.var("cikar", oylama.bolum_anahtari(room.current, sid)):
            return web.json_response({"ok": False, "error": "Bu bölüm oylamayla finalden çıkarıldı; kayıt yapılamaz."}, status=403)
        if not room.izinli_sec("silme", pid, sec):   # başkasından taşınan kayıtlı bölüm: üstüne kaydetmek onu siler
            return web.json_response({"ok": False, "error": "Bu bölümdeki kayıt başkasının; silme izni kapalı (çark → İzinler)."}, status=403)
        ctype = request.content_type or "audio/webm"
        raw = room.take_dir(room.current) / f"ham_{sid}_{uuid.uuid4().hex[:6]}.{EXT.get(ctype, 'webm')}"
        with raw.open("wb") as f:
            async for chunk in request.content.iter_chunked(1 << 16):
                f.write(chunk)
        try:
            await room.add_take(sid, pid, raw, float(request.headers.get("X-Offset", "0") or 0))
        except subprocess.CalledProcessError:
            raw.unlink(missing_ok=True)
            return web.json_response({"ok": False, "error": "kayıt çözülemedi"}, status=400)
        await room.say(f"{room.name(pid)} {fmt(sec['s'])}–{fmt(sec['e'])} bölümünü seslendirdi.")
        await room.broadcast()
        return web.json_response({"ok": True})

    # --- profil fotoğrafı: telefonda kırpılıp küçültülmüş JPEG; adı oyuncu kimliği, sürümü içeriğin özeti ---
    def foto_yolu(room: Room, pid: str) -> Path:
        if not PID_RE.match(pid):
            raise web.HTTPNotFound()
        return room.root / "foto" / f"{pid}.jpg"

    async def foto(request: web.Request) -> web.FileResponse:
        path = foto_yolu(oda(request), request.match_info["pid"])
        if not path.exists():
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400",
                                               "Content-Type": "image/jpeg", "X-Content-Type-Options": "nosniff"})

    async def foto_yukle(request: web.Request) -> web.Response:
        room, pid = oda(request), request.match_info["pid"]
        path = foto_yolu(room, pid)
        if pid not in room.players:
            raise web.HTTPNotFound()
        if not room.dogrula(pid, request.headers.get("X-Anahtar")):
            raise web.HTTPForbidden(text="kimlik doğrulanamadı")
        if request.method == "DELETE":
            path.unlink(missing_ok=True)
            room.players[pid].pop("foto", None)
        elif room.masa.cezalar.var("foto", pid):    # oylamayla gizlendi: bu odada yeni fotoğraf yok
            return web.json_response({"ok": False, "error": "Bu odada fotoğraf yükleyemezsin (oylamayla gizlendi)."}, status=403)
        else:
            veri = await request.content.read(FOTO_EN_COK + 1)
            if len(veri) > FOTO_EN_COK or not veri.startswith(b"\xff\xd8\xff"):
                return web.json_response({"ok": False, "error": "fotoğraf JPEG olmalı, en çok 200 KB"}, status=400)
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(veri)
            tmp.replace(path)
            room.players[pid]["foto"] = hashlib.sha1(veri).hexdigest()[:10]
        room.save()
        await room.broadcast()
        return web.json_response({"ok": True, "foto": room.players[pid].get("foto")})

    # --- özel tepki emojileri: odaya resim yüklenir (telefonda 64 px PNG'ye küçültülür), herkesin tepkilerine gelir ---
    async def emoji(request: web.Request) -> web.FileResponse:
        room, eid = oda(request), request.match_info["eid"]
        path = room.root / "emoji" / f"{eid}.png"
        if not EMOJI_RE.match(eid) or not path.exists():
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400",
                                               "Content-Type": "image/png", "X-Content-Type-Options": "nosniff"})

    async def emoji_yukle(request: web.Request) -> web.Response:
        room, pid = oda(request), request.match_info["pid"]
        if pid not in room.players:
            raise web.HTTPNotFound()
        if not room.dogrula(pid, request.headers.get("X-Anahtar")):
            raise web.HTTPForbidden(text="kimlik doğrulanamadı")
        veri = await request.content.read(EMOJI_BOYUT + 1)
        if len(veri) > EMOJI_BOYUT or not veri.startswith(PNG_BAS):
            return web.json_response({"ok": False, "error": "emoji PNG olmalı, en çok 48 KB"}, status=400)
        eid = hashlib.sha1(veri).hexdigest()[:10]
        if not any(x["id"] == eid and x.get("kim") == pid for x in room.emojiler):   # kişiye özel: herkes kendininkini görür
            if sum(x.get("kim") == pid for x in room.emojiler) >= EMOJI_EN_COK:
                return web.json_response({"ok": False, "error": f"en çok {EMOJI_EN_COK} özel emoji eklenebilir"}, status=400)
            path = room.root / "emoji" / f"{eid}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(veri)
            room.emojiler.append({"id": eid, "kim": pid})
            room.save()
            await room.broadcast()
        return web.json_response({"ok": True, "id": eid})

    # RNNoise (kayıtta gürültü engelleme, tarayıcıda): @sapphi-red/web-noise-suppressor 0.4.1 (MIT) dosyaları, static/rnnoise/
    RNNOISE = {"workletProcessor.js": "text/javascript", "rnnoise.wasm": "application/wasm", "rnnoise_simd.wasm": "application/wasm"}

    async def rnnoise(request: web.Request) -> web.FileResponse:
        ad = request.match_info["dosya"]
        if ad not in RNNOISE:
            raise web.HTTPNotFound()
        return web.FileResponse(STATIC / "rnnoise" / ad, headers={"Cache-Control": "public, max-age=86400", "Content-Type": RNNOISE[ad]})

    # Yazı tipleri kendi sunucumuzdan (Hukuki Uyum K1, 2026-11-05): Google Fonts oyuncunun IP'sini yurt dışına
    # gönderiyordu. static/font/: Baloo 2, Lilita One, JetBrains Mono (SIL OFL 1.1, lisans metinleri yanında).
    FONT = {f.name: ("text/css; charset=utf-8" if f.suffix == ".css" else "font/woff2" if f.suffix == ".woff2" else "text/plain; charset=utf-8")
            for f in (STATIC / "font").iterdir() if f.suffix in (".css", ".woff2", ".txt")}

    async def font(request: web.Request) -> web.FileResponse:
        ad = request.match_info["dosya"]
        if ad not in FONT:
            raise web.HTTPNotFound()
        return web.FileResponse(STATIC / "font" / ad, headers={"Cache-Control": "public, max-age=604800", "Content-Type": FONT[ad]})

    async def hukuk_en(request: web.Request) -> web.FileResponse:
        """Gizlilik ve Koşullar'ın İngilizcesi (2026-11-23, karar 3.2 a): kolaylık çevirisi, bağlayıcı metin Türkçedir.
        Türkçe sayfa, bu cihazda İngilizce seçiliyse (kio-dil) buraya kendisi yönlendirir."""
        return web.FileResponse(STATIC / f"{request.match_info['sayfa']}.en.html", headers={"Cache-Control": "no-cache"})

    async def kosullar(_: web.Request) -> web.FileResponse:
        """Kullanım Koşulları taslağı (Ticari Hazırlık Devri §3.3 / H3)."""
        return web.FileResponse(STATIC / "kosullar.html", headers={"Cache-Control": "no-cache"})

    async def gizlilik(_: web.Request) -> web.FileResponse:
        """Gizlilik ve Aydınlatma (Hukuki Uyum K4): KVKK m.10 aydınlatma, saklama süreleri, bildirim yolu."""
        return web.FileResponse(STATIC / "gizlilik.html", headers={"Cache-Control": "no-cache"})

    def ses_vid(request: web.Request) -> str:
        """Ayrılmış ses ve altyazı yalnız oda koduyla verilir (Hukuki Uyum M1, 2026-11-23): video odanın
        listesinde ya da sırasında değilse 404. İşçi aynı dosyaları belirteçle /isci/ses/... altından alır."""
        if "kod" not in request.match_info:
            return isci_vid(request)
        room, vid = oda(request), request.match_info["vid"]
        if not VID_RE.match(vid) or (vid not in room.videos and all(x["vid"] != vid for x in room.sira)):
            raise web.HTTPNotFound()
        return vid

    async def ses_dosya(request: web.Request) -> web.FileResponse:
        vid, parca = ses_vid(request), request.match_info["parca"]
        path = ses.klasor(vid) / f"{parca}.m4a"
        if parca not in ("vokal", "muzik") or not path.exists():
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400",
                                               "Content-Type": "audio/mp4"})

    # --- işçi uçları (tools/ses_iscisi.py; belirteçli) ----------------------------
    def isci(request: web.Request) -> str:
        ses.yetkili(request)
        return ses.isci_gor(request)

    async def isci_is(request: web.Request) -> web.Response:
        iid = isci(request)
        await isci_bak()
        bekle = min(float(request.query.get("bekle", ISCI_BEKLE)), 50)
        is_ = await ses.is_bekle(iid, bekle)
        h = {"X-Isci-Durum": "aktif" if ses.aktif() == iid else "beklemede"}
        await isci_bak()
        if not is_:
            return web.Response(status=204, headers=h)
        vid, tur = is_
        for r in video_odalari(vid):
            await r.broadcast()
        tur, _, dil = tur.partition(":")           # "ceviri:tr"
        return web.json_response({"vid": vid, "is": tur, "url": f"https://www.youtube.com/watch?v={vid}", **({"dil": dil} if dil else {})},
                                 headers=h)

    async def isci_cikis(request: web.Request) -> web.Response:
        ses.cikis(isci(request))
        await isci_bak()
        return web.json_response({"ok": True})

    def isci_vid(request: web.Request) -> str:
        isci(request)
        vid = request.match_info["vid"]
        if not VID_RE.match(vid):
            raise web.HTTPNotFound()
        return vid

    async def isci_asama(request: web.Request) -> web.Response:
        vid = isci_vid(request)
        ses.asama(vid, (await request.json()).get("asama"))
        for r in video_odalari(vid):
            await r.broadcast()
        return web.json_response({"ok": True})

    async def isci_yukle(request: web.Request) -> web.Response:
        vid = isci_vid(request)
        await ses.parca_al(vid, request.match_info["parca"], request)
        return web.json_response({"ok": True})

    async def isci_altyazi(request: web.Request) -> web.Response:
        vid = isci_vid(request)
        if (request.content_length or 0) > 2 << 20:
            raise web.HTTPRequestEntityTooLarge(max_size=2 << 20, actual_size=request.content_length)
        try:
            if dil := request.query.get("dil"):    # çeviri
                ses.ceviri_al(vid, dil, await request.json())
            else:
                ses.altyazi_al(vid, await request.json())
        except (ValueError, KeyError, TypeError):
            raise web.HTTPBadRequest(text="altyazı bozuk")
        for r in video_odalari(vid):
            await r.broadcast()
        return web.json_response({"ok": True})

    def oda_altyazi_yaz(room, vid: str, pid: str, d: dict) -> None:
        yol = room.oda_altyazi_yolu(vid)
        yol.parent.mkdir(parents=True, exist_ok=True)
        tmp = yol.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        tmp.replace(yol)
        room.altyazi_kim[vid] = pid
        room.save()

    async def altyazi_yukle(request: web.Request) -> web.Response:
        """Odadan .srt / .vtt: bu odada o videonun altyazısı olur (YouTube'unkinin yerine). Hukuki Uyum K9 (2026-11-05):
        önceden ses deposuna yazılıp bütün odalara geçiyor ve süresiz kalıyordu; artık oda klasöründe, oda kapanınca silinir."""
        room, pid = oda(request), request.match_info["pid"]
        sid = request.query.get("sarki", "")          # uygulamadan eklenen şarkının kendi sözleri (JSON; yalnız ekleyen, 2026-12-25)
        x = sarki.satir(room, sid) if sid else None
        if pid not in room.players or not (x["kim"] == pid if x else room.current and not sid):
            raise web.HTTPNotFound()
        if not room.dogrula(pid, request.headers.get("X-Anahtar")):
            raise web.HTTPForbidden(text="kimlik doğrulanamadı")
        veri = await request.content.read((1 << 20) + 1)
        if len(veri) > 1 << 20:
            return web.json_response({"ok": False, "error": "altyazı dosyası en çok 1 MB"}, status=400)
        if sid:
            try:
                d = A.dogrula(json.loads(veri))
            except (ValueError, KeyError, TypeError, AttributeError) as err:
                return web.json_response({"ok": False, "error": f"altyazı okunamadı: {err}"}, status=400)
            if not sarki.satir(room, sid):            # okurken şarkı odadan çıktı
                raise web.HTTPNotFound()
            oda_altyazi_yaz(room, sid, pid, d)
            if room.current == sid:
                await room.broadcast()
            return web.json_response({"ok": True, "satir": len(d["satirlar"])})
        try:
            eski = json.loads(ses.altyazi_yolu(room.current).read_text(encoding="utf-8")) if ses.altyazi_yolu(room.current).exists() else {}
            d = A.dogrula(A.srt_vtt_cevir(veri.decode("utf-8-sig", errors="replace"), muzik=bool(eski.get("muzik"))))
        except (ValueError, KeyError, TypeError) as err:
            return web.json_response({"ok": False, "error": f"altyazı okunamadı: {err}"}, status=400)
        oda_altyazi_yaz(room, room.current, pid, d)
        await room.say(f"{room.name(request.match_info['pid'])} altyazı dosyası yükledi ({len(d['satirlar'])} satır; yalnız bu odada).")
        await room.broadcast()
        return web.json_response({"ok": True, "satir": len(d["satirlar"])})

    async def oda_altyazi(request: web.Request) -> web.FileResponse:
        """Bu odanın yüklenmiş altyazısı (K9). Kişisel içerik: paylaşılan önbelleğe girmez."""
        room, vid = oda(request), request.match_info["vid"]
        path = room.oda_altyazi_yolu(vid)
        if not (VID_RE.match(vid) or sarki.p2p_mi(vid)) or not path.exists():
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400",
                                               "Content-Type": "application/json; charset=utf-8"})

    async def oda_altyazi_sil(request: web.Request) -> web.Response:
        """Oda altyazısını kaldır: odada herkes yapabilir (yükleme de herkese açık); işçinin altyazısına dönülür."""
        room = oda(request)
        if not room.current or request.match_info["pid"] not in room.players:
            raise web.HTTPNotFound()
        if not room.dogrula(request.match_info["pid"], request.headers.get("X-Anahtar")):
            raise web.HTTPForbidden(text="kimlik doğrulanamadı")
        yol = room.oda_altyazi_yolu(room.current)
        if yol.exists():
            yol.unlink(missing_ok=True)
            room.altyazi_kim.pop(room.current, None)
            room.save()
            await room.say(f"{room.name(request.match_info['pid'])} yüklenen altyazıyı kaldırdı.")
            await room.broadcast()
        return web.json_response({"ok": True})

    async def altyazi_dosya(request: web.Request) -> web.FileResponse:
        vid, dil = ses_vid(request), request.match_info.get("dil")
        path = ses.ceviri_yolu(vid, dil) if dil else ses.altyazi_yolu(vid)
        if not path or not path.exists():
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": "private, max-age=86400",
                                               "Content-Type": "application/json; charset=utf-8"})

    async def isci_bitti(request: web.Request) -> web.Response:
        vid = isci_vid(request)
        m = await request.json()
        ses.bitir(vid, bool(m.get("ok")), str(m.get("hata", "")))
        d = ses.durum(vid)
        for room in video_odalari(vid):
            await room.say("Ayrı ses hazır: video sessiz, vokal ve müzik ayrı çalıyor." if d and d["durum"] == "hazir"
                           else f"Ses hazırlanamadı: {d['hata'] if d else '?'} Video sesiyle devam.")
            await room.broadcast()
        return web.json_response({"ok": True})

    async def ws_handler(request: web.Request) -> web.WebSocketResponse:
        room = oda(request)
        ws = web.WebSocketResponse(heartbeat=15, **({"max_msg_size": WS_EN_COK} if p2p else {}))
        await ws.prepare(request)
        room.sockets[ws] = None
        oylama.IP[ws] = istek_ip(request)
        pid = None
        try:
            await ws.send_str(json_yaz(room.state()))
            async for msg in ws:
                if msg.type != WSMsgType.TEXT:
                    continue
                if sinyal and sinyal.on_ele(msg.data):     # büyük rtc iletisi ayrıştırılmadan düşer
                    continue
                try:
                    m = json.loads(msg.data)
                    if sinyal and isinstance(m, dict) and m.get("t") == "rtc":
                        if pid:
                            await sinyal.ilet(room, m, pid, msg.data)
                        continue
                    await handle(room, ws, m, pid)
                    if m.get("t") == "hello":
                        pid = room.sockets[ws]
                except (KeyError, ValueError, TypeError):
                    continue              # bozuk mesaj bağlantıyı düşürmesin
        finally:
            room.sockets.pop(ws, None)
            if pid in room.players and room.players[pid]["ws"] is ws:
                room.players[pid]["ws"] = None
                if p2p:                            # P2P hemen kapanmaz; dönüş süresinde gelmezse kaynaklığı düşer (D6)
                    sarki.koptu(room, pid)         # yayından önce: kaynak seçimi kopuşu bilsin
                await oylama.cikti(room, pid)          # kopan seçmenin oyu düşer
                for vid_, ist_ in list(room.final_istek.items()):   # mp3'ü hazırlayan koptu: istek 240 sn takılı kalmasın
                    if ist_["uretici"] == pid:
                        await final_p2p_bitir(room, vid_, "Final oluşturulamadı: hazırlayan oyuncu odadan çıktı.")
                if duyuru := room.asama_bak():     # hazır olmayan çıkınca kalanların hepsi hazır olabilir
                    await room.say(duyuru)
                await sira.gecis_bak(room)         # "⏭" demeyen çıkınca sıradaki açılabilir
                if not (p2p and await sarki.acilis_bak(room)):   # hazır olmayan çıkınca kalanlar hazır olabilir
                    await room.broadcast()
                if turn:                           # dönüş süresinde gelmezse TURN kimliği iptal (geçici kopmada değil)
                    turn.koptu(room.kod, pid, lambda: (room.players.get(pid) or {}).get("ws") is not None)
        return ws

    async def turn_ucu(request: web.Request) -> web.Response:
        """TURN kimliği (P2P): yalnız odaya hello + anahtarla bağlı oyuncuya (X-Pid, X-Anahtar). Önbelleğe girmez."""
        room, pid = oda(request), request.headers.get("X-Pid", "")
        yok = {"Cache-Control": "no-store"}
        if (room.players.get(pid) or {}).get("ws") is None or not room.dogrula(pid, request.headers.get("X-Anahtar")):
            raise web.HTTPForbidden(text="kimlik doğrulanamadı", headers=yok)
        if not turn.sinir(room.kod, pid):
            raise web.HTTPTooManyRequests(text="çok sık", headers=yok)
        return web.json_response(await turn.kimlik(room.kod, pid, istek_ip(request)), headers=yok)

    async def p2p_js(request: web.Request) -> web.FileResponse:
        """P2P istemci kütüphaneleri (yalnız bayrakla): p2p.js (aktarım), ses-oynatici.js (Web Audio oynatıcı),
        final-p2p.js (oda sahibinin tarayıcısında dublaj mp3'ü) ve lame.min.js (lamejs 1.2.1, LGPL-3.0, değiştirilmemiş)."""
        return web.FileResponse(STATIC / request.match_info["dosya"], headers={"Cache-Control": "no-cache", "Content-Type": "text/javascript; charset=utf-8"})

    async def handle(room: Room, ws: web.WebSocketResponse, m: dict, pid: str | None) -> None:
        t = m.get("t")
        if t == "ping":
            await ws.send_json({"t": "pong", "c": m["c"], "s": now_ms()})
            return
        if t == "hello":
            # kimlik cihazda kalır, odadan odaya aynı (fotoğraf ve kayıt sesi ayarı onunla eşleşir)
            pid = m.get("pid") if PID_RE.match(str(m.get("pid") or "")) else uuid.uuid4().hex
            if (room.players.get(pid) or {}).get("anahtar_h") and not room.dogrula(pid, m.get("anahtar")):
                pid = uuid.uuid4().hex             # anahtarı tutmayan (başkasının kimliği ya da silinmiş anahtar): yeni kimlik
            # atılan (atma.py) yalnız geçerli tek kullanımlık davetle girer; davet yalnız burada harcanır
            ip_h = atma.ip_ozet(room.kod, oylama.IP.get(ws, "?"))
            if atma.engelli(room, pid, ip_h) and not atma.davetle_gir(room, pid, ip_h, m.get("davet")):
                await ws.send_json({"t": "error", "text": atma.ENGEL_YAZI, "atildi": True})
                await ws.close(code=atma.ATILDI, message=b"atildi")
                return
            bagli =sum(p["ws"] is not None for q, p in room.players.items() if q != pid)
            if bagli >= EN_COK_OYUNCU:
                await ws.send_json({"t": "error", "text": f"Oda dolu (en çok {EN_COK_OYUNCU} kişi). Yer açılınca girersin.", "dolu": True})
                return
            p = room.players.get(pid) or {"score": 0, "c": COLORS[len(room.players) % len(COLORS)]}
            p |= {"name": (str(m.get("name") or "Oyuncu").strip() or "Oyuncu")[:10],
                  "av": int(m.get("av") or 0) % 6, "ws": ws, "etkin": time.time(), "bagli_at": time.time()}
            anahtar = None
            if not p.get("anahtar_h"):              # ilk giriş (ya da anahtardan önceki kayıt): yalnız bu cihaza
                anahtar = secrets.token_hex(32)
                p["anahtar_h"] = hashlib.sha256(anahtar.encode()).hexdigest()
            room.players[pid] = p
            room.sockets[ws] = pid
            atma.girdi(room, pid, ip_h)
            room.save()
            await ws.send_json({"t": "welcome", "pid": pid, "chat": room.chat, **({"anahtar": anahtar} if anahtar else {})})
            await room.broadcast()
            await oylama.gonder(room, ws, pid)
            return
        if not pid:
            return
        if t == "etkin":                          # sayfaya dokunuldu (sayfa en çok dakikada bir yollar; ping sayılmaz)
            room.players[pid]["etkin"] = time.time()
            return
        if t in dinleme.MESAJLAR:                 # final dinleme ve Hype (dinleme.py)
            return await dinleme.handle(room, ws, m, pid)
        if t in oylama.MESAJLAR:                  # raporlama ve oylama (oylama.py)
            return await oylama.handle(room, ws, m, pid)
        if t in sira.MESAJLAR:                    # şarkı sırası: link kutusu, 👍, ⏭ Sıradaki şarkı (sira.py)
            return await sira.handle(room, ws, m, pid)
        if p2p and t in sarki.MESAJLAR:           # P2P şarkı: sıraya ekleme, hazırlık durumu (sarki.py); kendi kovası
            if sinyal.izin_sarki(room.kod, pid):
                await sarki.handle(room, ws, m, pid)
            return
        v = room.vid
        if t in ("play", "pause", "seek") and v and room.ekran.get(pid, 0) >= 1:
            # ortak oynatma yalnız Hype / İndirme'de; Çekim'de herkes kendi cihazında oynatır (sunucuya gelmez).
            # P2P şarkıda oynatma BASLA_ILERI ms ileriye planlanır: herkes aynı anda başlasın (D3)
            vt = max(0.0, float(m["vt"]))
            playing = {"play": True, "pause": False}.get(t, room.playback["playing"])
            ileri = sarki.BASLA_ILERI if playing and v.get("p2p") else 0
            room.playback = {"playing": playing, "vt": vt, "at": now_ms() + ileri}
            await room.send_all({"t": "playback", "playback": room.playback, "by": room.name(pid)})
        elif t == "sec_add" and v and len(v["sections"]) < MAX_SECTIONS:
            s, e = sorted((max(0.0, float(m["s"])), max(0.0, float(m["e"]))))
            owner = m.get("p") if m.get("p") in room.players else pid
            if not room.izinli("olusturma", pid, owner):
                return await izin_yok(ws, "olusturma")
            room.nid += 1
            v["sections"].append({"id": room.nid, "s": round(s, 2), "e": round(max(e, s + 0.3), 2), "p": owner})
            room.geri_ekle(pid, {"tur": "ekle", "id": room.nid})
            room.save()
            who = "kendine aldı" if owner == pid else f"{yonelme(room.name(owner))} verdi"
            await room.say(f"{room.name(pid)} {fmt(s)}–{fmt(e)} bölümünü {who}.")
            await room.broadcast()
        elif t == "sec_set" and v and (sec := room.section(int(m["id"]))):
            s, e = sorted((max(0.0, float(m.get("s", sec["s"]))), max(0.0, float(m.get("e", sec["e"])))))
            s, e = round(s, 2), round(max(e, s + 0.3), 2)
            eski = {k: sec[k] for k in ("s", "e", "p")}
            # kayıt bitince ⏹ Durdur'un yolladığı yeni son izinden bağımsız: yalnız kendi bölümünde, başı aynı, sonu sınırda
            durdur = m.get("kayit") and sec["p"] == pid and s == sec["s"] and e <= sec["e"] + KAYIT_UZAT + 0.5
            if (s, e) != (sec["s"], sec["e"]) and not durdur and not room.izinli_sec("kaydirma", pid, sec):
                s, e = sec["s"], sec["e"]
                await izin_yok(ws, "kaydirma")
            kayma = kaydi_kaydir(v, sec, s, e)
            sec |= {"s": s, "e": e}
            yeni_p = m.get("p") if m.get("p") in room.players and m.get("p") != sec["p"] else None
            if yeni_p and room.ayarlar.get("tasima") is False:
                yeni_p = None
                await ws.send_json({"t": "error", "text": "Bu odada bölüm taşıma kapalı (çark → Bölüm taşıma)."})
            if yeni_p:
                sec["p"] = yeni_p
                await room.say(f"{room.name(pid)} {fmt(sec['s'])}–{fmt(sec['e'])} bölümünü {yonelme(room.name(yeni_p))} taşıdı.")
            if eski != {k: sec[k] for k in ("s", "e", "p")}:
                dosya = (v["takes"].get(str(sec["id"])) or {}).get("file")
                room.geri_ekle(pid, {"tur": "degis", "id": sec["id"], "eski": eski, "sonra": {k: sec[k] for k in ("s", "e", "p")},
                                     **({"vt0": kayma, "dosya": dosya} if kayma is not None else {})})
            room.save()
            await room.broadcast()
        elif t == "sec_del" and v:
            # tek bölüm (id) ya da toplu seçim (ids): toplu silme tek Ctrl+Z ile geri gelir
            ids = m["ids"][:MAX_SECTIONS] if isinstance(m.get("ids"), list) else [m["id"]]
            secler = list({id(x): x for i in ids if (x := room.section(int(i)))}.values())
            if any(not room.izinli_sec("silme", pid, x) for x in secler):
                secler = [x for x in secler if room.izinli_sec("silme", pid, x)]
                await izin_yok(ws, "silme")
            if not secler:
                return await room.broadcast()
            adimlar = [{"sec": dict(x), "take": room.pop_take(x["id"])} for x in secler]
            for x in secler:
                v["sections"].remove(x)
            room.geri_ekle(pid, {"tur": "sil", **adimlar[0]} if len(adimlar) == 1 else {"tur": "sil_cok", "secler": adimlar})
            room.save()
            sec = secler[0]
            await room.say(f"{room.name(pid)} {fmt(sec['s'])}–{fmt(sec['e'])} bölümünü sildi." if len(secler) == 1
                           else f"{room.name(pid)} {len(secler)} bölümü sildi.")
            await room.broadcast()
        elif t == "sec_add_cok" and v and isinstance(m.get("list"), list):
            # Ctrl+V: kopyalanan bölümler (zaman, sahip, ad; kayıt değil); tek geri alma adımı
            ids, yasak = [], 0
            for x in m["list"][:max(0, MAX_SECTIONS - len(v["sections"]))]:
                s, e = sorted((max(0.0, float(x["s"])), max(0.0, float(x["e"]))))
                sahip = x.get("p") if x.get("p") in room.players else pid
                if not room.izinli("olusturma", pid, sahip):
                    yasak += 1
                    continue
                room.nid += 1
                sec = {"id": room.nid, "s": round(s, 2), "e": round(max(e, s + 0.3), 2), "p": sahip}
                if ad := str(x.get("ad") or "").strip()[:AD_EN_COK]:
                    sec["ad"] = ad
                v["sections"].append(sec)
                ids.append(room.nid)
            if yasak:
                await izin_yok(ws, "olusturma", f"{yasak} bölüm yapıştırılmadı: ")
            if ids:
                room.geri_ekle(pid, {"tur": "ekle_cok", "ids": ids})
                room.save()
                await room.say(f"{room.name(pid)} {len(ids)} bölüm yapıştırdı ({fmt(min(room.section(i)['s'] for i in ids))}).")
                await room.broadcast()
        elif t == "sec_ad" and v and (sec := room.section(int(m["id"]))):
            ad = str(m.get("ad") or "").strip()[:AD_EN_COK]
            if ad != sec.get("ad", ""):
                room.geri_ekle(pid, {"tur": "degis", "id": sec["id"], "eski": {"ad": sec.get("ad", "")}, "sonra": {"ad": ad}})
                sec["ad"] = ad
                if not ad:
                    sec.pop("ad")
                room.save()
                await room.broadcast()
        elif t == "sec_bol" and v and (sec := room.section(int(m["id"]))) and len(v["sections"]) < MAX_SECTIONS:
            # Ctrl+T: bölümü `at` anında ikiye böl; kaydı varsa iki parça aynı kayıt dosyasını paylaşır
            at = round(float(m["at"]), 2)
            if not room.izinli_sec("olusturma", pid, sec):
                return await izin_yok(ws, "olusturma")
            if not (sec["s"] + 0.3 <= at <= sec["e"] - 0.3):
                await ws.send_json({"t": "error", "text": "Bölmek için bölümün içinde bir yer seç (kenarlardan 0.3 sn içeride)."})
                return
            room.nid += 1
            ikinci = {"id": room.nid, "s": at, "e": sec["e"], "p": sec["p"], **({"ad": sec["ad"]} if sec.get("ad") else {})}
            adim = {"tur": "bol", "id": sec["id"], "yeni": room.nid, "e": sec["e"], "at": at}
            sec["e"] = at
            v["sections"].append(ikinci)
            if tk := v["takes"].get(str(sec["id"])):
                v["takes"][str(room.nid)] = dict(tk)
            room.geri_ekle(pid, adim | {"ikinci": copy.deepcopy(ikinci), "ikinci_kayit": copy.deepcopy(v["takes"].get(str(room.nid)))})
            room.save()
            await room.say(f"{room.name(pid)} {fmt(sec['s'])}–{fmt(ikinci['e'])} bölümünü {fmt(at)}'da ikiye böldü.")
            await room.broadcast()
        elif t == "sec_set_cok" and v and isinstance(m.get("list"), list):
            # toplu seçimi zamanda birlikte kaydırma (sahip değişmez), tek geri alma adımı
            eski, vt0, yasak = {}, {}, False
            for x in m["list"][:MAX_SECTIONS]:
                if not (sec := room.section(int(x["id"]))):
                    continue
                if not room.izinli_sec("kaydirma", pid, sec):
                    yasak = True
                    continue
                s, e = sorted((max(0.0, float(x["s"])), max(0.0, float(x["e"]))))
                eski.setdefault(str(sec["id"]), {"s": sec["s"], "e": sec["e"]})
                if (kayma := kaydi_kaydir(v, sec, round(s, 2), round(max(e, s + 0.3), 2))) is not None:
                    vt0.setdefault(str(sec["id"]), [kayma, v["takes"][str(sec["id"])]["file"]])
                sec |= {"s": round(s, 2), "e": round(max(e, s + 0.3), 2)}
            if yasak:
                await izin_yok(ws, "kaydirma")
            if eski:
                sonra = {i: {k: x[k] for k in ("s", "e")} for i in eski if (x := room.section(int(i)))}
                room.geri_ekle(pid, {"tur": "degis_cok", "eski": eski, "vt0": vt0, "sonra": sonra})
                room.save()
            if eski or yasak:
                await room.broadcast()
        elif t == "profil" and pid in room.players:
            room.players[pid]["av"] = int(m.get("av") or 0) % 6     # çizgi avatar (foto ayrı uçtan)
            room.save()
            await room.broadcast()
        elif t == "nudge" and v and (tk := v["takes"].get(str(int(m["id"])))):
            if not room.izinli_sec("kaydirma", pid, room.section(int(m["id"]))):
                return await izin_yok(ws, "kaydirma")
            room.geri_ekle(pid, {"tur": "kaydir", "id": int(m["id"]), "ms": tk["nudge_ms"]})
            tk["nudge_ms"] = max(-1500, min(1500, int(m["ms"])))
            room.save()
            await room.broadcast()
        elif t == "take_del" and v and str(int(m["id"])) in v["takes"]:
            if not room.izinli_sec("silme", pid, room.section(int(m["id"]))):
                return await izin_yok(ws, "silme")
            room.geri_ekle(pid, {"tur": "kayit_sil", "id": int(m["id"]), "take": room.pop_take(int(m["id"]))})
            room.save()
            await room.broadcast()
        elif t in ("geri_al", "ileri_al") and v:
            hata, duyuru = room.geri_al(pid) if t == "geri_al" else room.ileri_al(pid)
            if hata:
                await ws.send_json({"t": "error", "text": hata})
            else:
                room.save()
                if duyuru:
                    await room.say(duyuru)
                await room.broadcast()
        elif t in ("at", "davet") and not atma.sahip_mi(room, pid):
            await ws.send_json({"t": "error", "text": "Bunu yalnız oda sahibi yapabilir."})
        elif t == "at":                            # oda sahibi oyuncu menüsünden (atma.py); kendini atamaz
            if m.get("pid") in room.players and m["pid"] != pid and m["pid"] not in room.atilan:
                await oyuncu_at(room, m["pid"])
        elif t == "davet":
            d = atma.davet_uret(room)
            await ws.send_json({"t": "davet", "davet": d[0], "son": int(d[1])} if d else
                               {"t": "error", "text": "Bu odada çok geçerli davet var; biraz sonra dene."})
        elif t == "ayar" and m.get("k") in AYARLAR and isinstance(m.get("v"), bool):
            k, deger = m["k"], m["v"]
            room.ayarlar[k] = deger
            room.save()
            await room.say(f"{room.name(pid)}: {AYARLAR[k][deger]}")
            await room.broadcast()
        elif t == "sozler" and v:
            # Sol "Şarkı sözleri" paneli oda için: None = otomatik (müzik kapıları), True / False = elle
            goster = m.get("goster")
            v["sozler"] = goster if goster in (True, False) else None
            room.save()
            await room.say(f"{room.name(pid)} şarkı sözlerini {'gösterdi' if goster else 'gizledi'}."
                           if goster in (True, False) else f"{room.name(pid)} şarkı sözlerini otomatiğe aldı.")
            await room.broadcast()
        elif t == "miks" and v:
            # odanın miks tarifi (herkes değiştirir); telefon sürgüyü bırakınca yollar
            tr, k = final.tarif(v.get("miks")), m.get("k")
            if k in MIKS_AD:
                tr[k] = final.seviye(m.get("v"), tr[k])
                duyuru = f"{MIKS_AD[k]} %{round(tr[k] * 100)}"
            elif k == "kisi" and m.get("p") in room.players:
                tr["kisi"][m["p"]] = final.seviye(m.get("v"))
                duyuru = f"{room.name(m['p'])} kayıtları %{round(tr['kisi'][m['p']] * 100)}"
            elif k == "bolum_vokal" and isinstance(m.get("v"), bool):
                tr["bolum_vokal"] = m["v"]
                duyuru = "kayıtlı bölümlerde orijinal vokal " + ("kapalı" if m["v"] else "açık")
            else:
                return
            v["miks"] = tr
            room.save()
            if not m.get("ara"):
                await room.say(f"🎚️ {room.name(pid)}: {duyuru}.")
            await room.broadcast()
        elif t == "final" and v:
            d = room.ses.durum(room.current)
            if v.get("p2p"):                       # sunucuda şarkının sesi yok: oda sahibinin tarayıcısı üretir, P2P ile dağıtır
                await final_p2p_iste(room, ws, pid)
            elif not d or d.get("durum") != "hazir":
                await ws.send_json({"t": "error", "text": "Final için videonun ayrı sesi (müzik + vokal) hazır olmalı."})
            elif not v["takes"]:
                await ws.send_json({"t": "error", "text": "Henüz seslendirilmiş bölüm yok."})
            elif room.current in room.final_durum:
                await ws.send_json({"t": "error", "text": "Final zaten hazırlanıyor."})
            else:
                await room.say(f"{room.name(pid)} dublajın mp3'ünü hazırlıyor…")
                asyncio.ensure_future(final_yap(room, room.current, pid))
        elif t == "final_p2p" and v and v.get("p2p"):         # oda sahibi finali üretti (dosya P2P'de, sunucuda yok)
            await final_p2p_kaydet(room, ws, pid, m)
        elif t == "final_hata" and v and v.get("p2p"):        # oda sahibi üretemedi
            ist = room.final_istek.get(room.current)
            if ist and pid == ist["uretici"]:
                await final_p2p_bitir(room, room.current, f"Final oluşturulamadı: {str(m.get('text') or '')[:120]}")
        elif t == "ses_tekrar" and v and not v.get("p2p"):
            if room.ses.iste(room.current, tekrar=True):
                await room.broadcast()
        elif t == "altyazi_dil" and v and not v.get("p2p"):   # altyazı dili (seçim bu cihazın; çeviri videoya saklanır)
            if room.ses.ceviri_iste(room.current, str(m.get("dil", ""))):
                await room.broadcast()
        elif t == "asama" and v and m.get("yon") in ("ileri", "vazgec", "geri"):
            # Hazır / Devam (sıradaki bölüm), Vazgeç, Geri dön (yalnız kendisi)
            n = room.ekran.get(pid, 0)
            if m["yon"] == "ileri" and n < room.acik:
                room.ekran[pid] = n + 1
                await room.say(f"{room.name(pid)} {ASAMA[n + 1]} bölümüne geçti.")
            elif m["yon"] == "ileri":
                room.istek.add(pid)
            elif m["yon"] == "vazgec":
                room.istek.discard(pid)
            elif n > 0:
                room.istek.discard(pid)
                room.ekran[pid] = n - 1
                await room.say(f"{room.name(pid)} {ASAMA[n - 1]} bölümüne döndü.")
            if duyuru := room.asama_bak():
                await room.say(duyuru)
            await sira.gecis_bak(room)            # İndirme'den dönenin "⏭" basışı düşer
            await room.broadcast()
        elif t == "chat":
            text = str(m.get("text", "")).strip()
            if text and room.masa.cezalar.var("sustur", pid):
                await ws.send_json({"t": "error", "text": "Bu odada susturuldun: sohbete yazamazsın."})
            elif text:
                await room.say(text, pid)
        elif t == "react" and v:
            emoji = str(m.get("e", ""))[:4]
            ozel = m.get("ozel") if any(x["id"] == m.get("ozel") for x in room.emojiler) else None
            if not emoji and not ozel:
                return
            vt = room.room_vt()
            sec = next((s for s in v["sections"] if s["s"] <= vt <= s["e"] and str(s["id"]) in v["takes"]
                        and oylama.calar(room, s)), None)   # susturulanın / çıkarılan bölüme puan yok
            to = sec["p"] if sec else None
            simdi = time.monotonic()
            if room.ekran.get(pid, 0) != 1 or simdi - room.son_tepki.get(pid, 0) < TEPKI_ARA:
                to = None                          # puan yalnız Hype'ta, kişi başına 2 sn'de bir; öteki tepkiler yalnız uçar
            elif to and to != pid:
                room.son_tepki[pid] = simdi
            if to and to != pid and to in room.players:
                room.players[to]["score"] = room.players[to].get("score", 0) + REACT_POINTS
                room.save()
            await room.send_all({"t": "react", "e": emoji, "ozel": ozel, "from": pid, "to": to})
            if to and to != pid:
                await room.broadcast()

    app.router.add_get("/", giris)
    app.router.add_post("/oda", oda_kur)
    app.router.add_get("/oda/{kod}", oda_bak)
    app.router.add_get("/durum", durum)
    app.router.add_get("/gizlilik", gizlilik)
    app.router.add_get("/kosullar", kosullar)
    app.router.add_get("/{sayfa:gizlilik|kosullar}.en", hukuk_en)
    app.router.add_get("/font/{dosya}", font)
    app.router.add_get("/o/{kod}", page)
    app.router.add_get("/o/{kod}/", page)
    app.router.add_get("/o/{kod}/take/{vid}/{name}", take)
    app.router.add_get("/o/{kod}/indir/{tur}/{ad}", indir)
    app.router.add_post("/o/{kod}/upload/{sid}/{pid}", upload)
    app.router.add_get("/o/{kod}/ws", ws_handler)
    app.router.add_get("/o/{kod}/dinle", dinle_sayfa)
    app.router.add_get("/o/{kod}/dinle/", dinle_sayfa)
    app.router.add_get("/o/{kod}/foto/{pid}.jpg", foto)
    app.router.add_post("/o/{kod}/foto/{pid}", foto_yukle)
    app.router.add_get("/o/{kod}/emoji/{eid}.png", emoji)
    app.router.add_post("/o/{kod}/emoji/{pid}", emoji_yukle)
    app.router.add_post("/o/{kod}/altyazi/{pid}", altyazi_yukle)
    app.router.add_delete("/o/{kod}/altyazi/{pid}", oda_altyazi_sil)
    app.router.add_get("/o/{kod}/oda-altyazi/{vid}.json", oda_altyazi)
    app.router.add_get("/o/{kod}/rnnoise/{dosya}", rnnoise)
    app.router.add_delete("/o/{kod}/foto/{pid}", foto_yukle)
    app.router.add_get("/o/{kod}/final/{vid}/{name}", final_dosya)
    # ayrı ses ve altyazı: oyuncuya yalnız oda koduyla ve odanın videosuysa (M1); işçiye belirteçle. Kök /ses/... yok
    app.router.add_get("/o/{kod}/ses/{vid}/{parca}.m4a", ses_dosya)
    app.router.add_get("/o/{kod}/ses/{vid}/altyazi.json", altyazi_dosya)
    app.router.add_get("/o/{kod}/ses/{vid}/altyazi.{dil:[a-z]{2}}.json", altyazi_dosya)
    app.router.add_get("/isci/ses/{vid}/{parca}.m4a", ses_dosya)
    app.router.add_get("/isci/ses/{vid}/altyazi.json", altyazi_dosya)
    app.router.add_post("/isci/altyazi/{vid}", isci_altyazi)
    app.router.add_get("/isci/is", isci_is)
    app.router.add_post("/isci/asama/{vid}", isci_asama)
    app.router.add_post("/isci/cikis", isci_cikis)
    app.router.add_post("/isci/yukle/{vid}/{parca}", isci_yukle)
    app.router.add_post("/isci/bitti/{vid}", isci_bitti)
    app.router.add_get("/yonetim/odalar", yonetim_odalar)
    app.router.add_post("/yonetim/oda/{kod}/foto/{pid}/sil", yonetim_foto_sil)
    app.router.add_post("/yonetim/oda/{kod}/altyazi/sil", yonetim_altyazi_sil)
    app.router.add_post("/yonetim/oda/{kod}/kayit/{sid}/sil", yonetim_kayit_sil)
    app.router.add_post("/yonetim/oda/{kod}/mesaj/{mid}/sil", yonetim_mesaj_sil)
    app.router.add_post("/yonetim/oda/{kod}/emoji/{eid}/sil", yonetim_emoji_sil)
    app.router.add_post("/yonetim/oda/{kod}/kapat", yonetim_kapat)
    app.router.add_post("/yonetim/oda/{kod}/at/{pid}", yonetim_at)
    app.router.add_post("/yonetim/oda/{kod}/davet", yonetim_davet)
    if p2p:                                  # sinyal WS'te (ws_handler); şarkı sesi sunucudan geçmez
        app.router.add_get("/o/{kod}/turn", turn_ucu)
        app.router.add_get("/o/{kod}/{dosya:p2p\\.js|ses-oynatici\\.js|final-p2p\\.js|lame\\.min\\.js}", p2p_js)
    return app


def kaydi_kaydir(v: dict, sec: dict, s: float, e: float) -> float | None:
    """Bölüm boyu aynı kalıp zamanda kayınca kaydı da onunla kayar (ses bölümle gider) → kaydın eski vt0'ı."""
    tk = v["takes"].get(str(sec["id"]))
    fark = round(s - sec["s"], 3)
    if not tk or not fark or abs((e - s) - (sec["e"] - sec["s"])) > 0.02:
        return None
    eski = tk["vt0"]
    tk["vt0"] = round(eski + fark, 3)
    return eski


async def izin_yok(ws: web.WebSocketResponse, k: str, bas: str = "") -> None:
    await ws.send_json({"t": "error", "text": f"{bas}Bu odada başkasının bölümünde {IZIN_AD[k]} kapalı (çark → İzinler)."})


def kirp_birlestir(parcalar: list[tuple], out: Path, ara: float = 0.5) -> None:
    """(dosya, baş, son, …) parçalarını kırpar, aralarına `ara` sn sessizlik koyup tek mono mp3 yapar."""
    giris, suz, sira = [], [], []
    for i, (dosya, a, b, *_) in enumerate(parcalar):
        giris += ["-i", str(dosya)]
        suz.append(f"[{i}:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,aresample=44100,aformat=channel_layouts=mono[p{i}]")
        if i:
            suz.append(f"aevalsrc=0:d={ara}:s=44100:c=mono[s{i}]")
            sira.append(f"[s{i}]")
        sira.append(f"[p{i}]")
    suz.append(f"{''.join(sira)}concat=n={len(sira)}:v=0:a=1[o]")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *giris, "-filter_complex", ";".join(suz),
                    "-map", "[o]", "-c:a", "libmp3lame", "-q:a", "3", str(out)], check=True)


def yonelme(ad: str) -> str:
    """Ada yönelme eki: Ali'ye, Ayşe'ye, Güven'e, Can'a (son ünlüye göre; ünlüyle bitiyorsa -y-)."""
    unluler = [c for c in ad.lower() if c in "aıoueiöü"]
    ek = "a" if unluler and unluler[-1] in "aıou" else "e"
    return f"{ad}'{'y' if ad[-1:].lower() in 'aıoueiöü' else ''}{ek}"


def fmt(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"
