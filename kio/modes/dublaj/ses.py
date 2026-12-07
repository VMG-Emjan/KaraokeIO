"""Dublaj modunun ayrı sesi: video başına vokal + müzik ve onları hazırlayan iş kuyruğu.

Görüntü YouTube'da sessiz oynar; ses ayrı gelir (06 Kararlar/KIO YouTube Ses
Tasarımı.md). Sunucu YouTube'a dokunmaz (veri merkezi IP'si engelleniyor):
ev internetindeki bir işçi (tools/ses_iscisi.py) işi alır, yalnız sesi indirir,
demucs ile ayırır, iki parçayı buraya yükler.

İşçi uçları belirteç ister: KIO_ISCI_TOKEN ya da <kök>/isci_token dosyası.
İkisi de yoksa uçlar kapalıdır (404), oda bugünkü gibi video sesiyle çalışır.

Devralma: birden çok işçi bağlanabilir (her PC'de bir tane); iş yalnız aktif
işçiye verilir. Aktif = çevrimiçi işçilerden EN SON başlayan. Yeni başlatılan
işçi devralır, öteki beklemeye düşer; aktif kapanırsa (çıkış ya da ISCI_CANLI
sn sessizlik) beklemedeki devralır. --yedek ile başlayan işçi devralmaz.

Diskte: <kök>/ses/<video>/{vokal,muzik}.m4a, altyazi.json; <kök>/ses/isler.json, altyazilar.json.

Saklama (2026-11-09, Güven ve Emircan; Değişmez "oda kapanınca veri kalmaz"): bir videonun sesi, altyazısı ve
çevirileri yalnız o videoyu kullanan açık bir oda varken durur. Hiçbir açık odada (videoları, çalanı, sırası)
geçmeyen video temizle() ile silinir; üzerinde çalışılan (işleniyor) video iş bitince silinir. Bedel: aynı şarkı
her yeni odada yeniden hazırlanır (~1.5–2 dk).

Altyazı (altyazi.py): işçi sesi indirirken videonun YouTube altyazısını da çeker
ve sesten önce yükler. Sesi önceden hazır olup altyazı durumu bilinmeyen video
için hafif "altyazi" işi sıraya girer (ses yeniden ayrılmaz). Durum ayrı tutulur
(var / yok / istendi / isleniyor), sesin durumunu ezmez.
"""
from __future__ import annotations

import asyncio
import hmac
import json
import os
import re
import shutil
import subprocess
import time
import urllib.parse
import uuid
from pathlib import Path

from aiohttp import web

from . import altyazi as A

PARCALAR = ("vokal", "muzik")
VIDEO_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
ASAMALAR = ("indiriliyor", "ayriliyor", "yukleniyor")
KIRA = 15 * 60            # işçi bu kadar ses vermezse iş başkasına verilir
ALT_KIRA = 120            # yalnız altyazı işi bu kadar sürede bitmezse yeniden verilir
ISCI_CANLI = 90           # son bu kadar saniyede ses veren işçi "çevrimiçi" sayılır
EN_COK_SIRA = 10          # bekleyen iş sınırı
SAATTE_EN_COK = 30        # yeni iş sınırı (site şifresiz)
EN_COK_BAYT = 40 << 20    # parça başına yükleme sınırı
# Altyazı çevirisi (2026-11-04, Emircan): bir oyuncu dil seçince işçi çevirir, video + dil için saklanır
CEVIRI_DILLER = ("tr", "en", "de", "fr", "es", "it", "pt", "nl", "pl", "ru", "uk", "ar", "fa", "az", "ja", "ko", "zh", "hi")
CEVIRI_KIRA = 300         # çeviri işi bu kadar sürede bitmezse yeniden verilir
CEVIRI_SAATTE = 60        # yeni çeviri sınırı (site şifresiz, para gidiyor)
CEVIRI_TEKRAR = 600       # çevrilemeyen dil bu kadar sn sonra yeniden istenebilir


class Ses:
    def __init__(self, root: Path):
        self.root = root / "ses"
        self.root.mkdir(parents=True, exist_ok=True)
        self.isler: dict[str, dict] = {}       # video → durum, asama, hata, kira, v
        self.son_isteler: list[float] = []
        self.isciler: dict[str, dict] = {}     # işçi kimliği → ad, ilk (başlama), son, yedek
        self.yeni_is = asyncio.Event()
        tok = os.environ.get("KIO_ISCI_TOKEN") or ""
        f = root / "isci_token"
        if not tok and f.exists():
            tok = f.read_text(encoding="utf-8").strip()
        self.token = tok
        if self.dosya.exists():
            self.isler = json.loads(self.dosya.read_text(encoding="utf-8"))
        for d in self.isler.values():          # yeniden başlarken yarım kalan iş sıraya döner
            if d["durum"] == "isleniyor":
                d |= {"durum": "bekliyor", "asama": None}
        self.alt: dict[str, dict] = {}         # video → altyazı durumu (var/yok/istendi/isleniyor), v, neden
        if self.alt_dosya.exists():
            self.alt = json.loads(self.alt_dosya.read_text(encoding="utf-8"))
        self.ceviri: dict[str, dict] = {}      # "video|dil" → durum (istendi/isleniyor/var/yok), v, kira
        self.ceviri_saat: list[float] = []
        if self.cev_dosya.exists():
            self.ceviri = json.loads(self.cev_dosya.read_text(encoding="utf-8"))

    @property
    def dosya(self) -> Path:
        return self.root / "isler.json"

    @property
    def alt_dosya(self) -> Path:
        return self.root / "altyazilar.json"

    @property
    def cev_dosya(self) -> Path:
        return self.root / "ceviriler.json"

    def kaydet(self) -> None:
        for f, d in ((self.dosya, self.isler), (self.alt_dosya, self.alt), (self.cev_dosya, self.ceviri)):
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            tmp.replace(f)

    def altyazi_yolu(self, vid: str) -> Path:
        return self.klasor(vid) / "altyazi.json"

    def temizle(self, kullanilan: set[str]) -> list[str]:
        """Hiçbir açık odada kullanılmayan videoların sesi, altyazısı, çevirileri ve iş kayıtları silinir → silinenler.
        İşlenen (ses, altyazı ya da çeviri) video beklenir: işçi yüklerken klasör silinmesin; iş bitince sonraki turda gider."""
        mesgul = ({v for v, d in self.isler.items() if d.get("durum") == "isleniyor"}
                  | {v for v, d in self.alt.items() if d.get("durum") == "isleniyor"}
                  | {k.split("|", 1)[0] for k, d in self.ceviri.items() if d.get("durum") == "isleniyor"})
        adaylar = ({d.name for d in self.root.iterdir() if d.is_dir() and VIDEO_RE.match(d.name)}
                   | set(self.isler) | set(self.alt) | {k.split("|", 1)[0] for k in self.ceviri})
        silinen = sorted(adaylar - set(kullanilan) - mesgul)
        for vid in silinen:
            d = self.klasor(vid)
            if d.parent == self.root and VIDEO_RE.match(vid):
                shutil.rmtree(d, ignore_errors=True)
            self.isler.pop(vid, None)
            self.alt.pop(vid, None)
            for k in [k for k in self.ceviri if k.startswith(vid + "|")]:
                del self.ceviri[k]
        if silinen:
            self.kaydet()
        return silinen

    def alt_durum(self, vid: str) -> str | None:
        if self.altyazi_yolu(vid).exists():
            return "var"
        return self.alt.get(vid, {}).get("durum")

    def klasor(self, vid: str) -> Path:
        return self.root / vid

    def hazir(self, vid: str) -> bool:
        return all((self.klasor(vid) / f"{p}.m4a").exists() for p in PARCALAR)

    def durum(self, vid: str | None) -> dict | None:
        """Odaya giden özet; işçi uçları kapalıysa None (istemci video sesiyle çalışır)."""
        if not vid or not self.token:
            return None
        d = self.isler.get(vid) or {"durum": "hazir" if self.hazir(vid) else "yok"}
        return {"durum": d["durum"], "asama": d.get("asama"), "hata": d.get("hata"), "v": d.get("v", 0),
                "isci": self.aktif_ad(), "hazirlayan": d.get("isci") if d["durum"] == "isleniyor" else None,
                "altyazi": self.alt_durum(vid), "av": self.alt.get(vid, {}).get("v", 0),
                "ceviri": {k.split("|", 1)[1]: {"durum": x["durum"], "v": x.get("v", 0)}
                           for k, x in self.ceviri.items() if k.startswith(vid + "|")}}

    # --- oda tarafı -----------------------------------------------------------------
    def iste(self, vid: str, tekrar: bool = False) -> bool:
        """Video için ses hazırlansın. Değişiklik olduysa True."""
        if not self.token:
            return False
        d = self.isler.get(vid)
        if self.hazir(vid) and self.alt_durum(vid) is None:     # ses var, altyazı hiç sorulmamış
            self.alt[vid] = {"durum": "istendi", "istendi": time.time()}
            self.yeni_is.set()
            self.kaydet()
        if self.hazir(vid) and not tekrar:
            if not d or d["durum"] != "hazir":
                self.isler[vid] = {"durum": "hazir", "v": int(time.time())}
                self.kaydet()
                return True
            return False
        if d and d["durum"] in ("bekliyor", "isleniyor"):
            return False
        if d and d["durum"] == "hata" and not tekrar:
            return False
        simdi = time.time()
        self.son_isteler = [t for t in self.son_isteler if simdi - t < 3600]
        sirada = sum(1 for x in self.isler.values() if x["durum"] == "bekliyor")
        if len(self.son_isteler) >= SAATTE_EN_COK or sirada >= EN_COK_SIRA:
            self.isler[vid] = {"durum": "hata", "hata": "Şu an çok fazla istek var, biraz sonra 'Tekrar dene'."}
        else:
            self.son_isteler.append(simdi)
            self.isler[vid] = {"durum": "bekliyor", "istendi": simdi}
            self.yeni_is.set()
        self.kaydet()
        return True

    # --- işçi tarafı ----------------------------------------------------------------
    def yetkili(self, request: web.Request) -> None:
        if not self.token:
            raise web.HTTPNotFound()
        verilen = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        if not hmac.compare_digest(verilen.encode(), self.token.encode()):
            raise web.HTTPUnauthorized()

    def isci_gor(self, request: web.Request) -> str:
        """İşçiyi başlıklarından tanır (X-Isci-Id, X-Isci-Ad, X-Isci-Yedek), son görülmeyi günceller."""
        iid = request.headers.get("X-Isci-Id", "")[:40] or "adsiz"
        simdi = time.time()
        w = self.isciler.get(iid)
        if not w:
            ad = urllib.parse.unquote(request.headers.get("X-Isci-Ad", ""))[:30].strip() or "isimsiz"
            w = self.isciler[iid] = {"ad": ad, "ilk": simdi, "yedek": request.headers.get("X-Isci-Yedek") == "1",
                                     "ceviri": request.headers.get("X-Isci-Ceviri") == "1"}
            self.yeni_is.set()                 # beklemedekiler aktifliği yeniden tartsın
        w["son"] = simdi
        return iid

    def cikis(self, iid: str) -> None:
        if self.isciler.pop(iid, None):
            self.yeni_is.set()

    def aktif(self) -> str | None:
        simdi = time.time()
        for iid in [i for i, w in self.isciler.items() if simdi - w["son"] > ISCI_CANLI]:
            del self.isciler[iid]
        if not self.isciler:
            return None
        return max(self.isciler, key=lambda i: (not self.isciler[i]["yedek"], self.isciler[i]["ilk"]))

    def aktif_ad(self) -> str | None:
        iid = self.aktif()
        return self.isciler[iid]["ad"] if iid else None

    def is_ver(self, iid: str) -> tuple[str, str] | None:
        """En eski bekleyen işi kiralar: (video, "tam" | "altyazi"). Önce ses işleri, sonra
        yalnız altyazı işleri. Kirası dolan iş yeniden verilir."""
        simdi = time.time()
        for vid, d in self.isler.items():
            if d["durum"] == "isleniyor" and simdi - d.get("kira", 0) > KIRA:
                d |= {"durum": "bekliyor", "asama": None}
        bekleyen = sorted((d.get("istendi", 0), vid) for vid, d in self.isler.items() if d["durum"] == "bekliyor")
        if bekleyen:
            vid = bekleyen[0][1]
            self.isler[vid] |= {"durum": "isleniyor", "asama": None, "kira": simdi, "isci": self.isciler[iid]["ad"]}
            self.kaydet()
            return vid, "tam"
        alt = sorted((d.get("istendi", 0), vid) for vid, d in self.alt.items()
                     if d["durum"] == "istendi" or (d["durum"] == "isleniyor" and simdi - d.get("kira", 0) > ALT_KIRA))
        if not alt:
            return None
        vid = alt[0][1]
        self.alt[vid] |= {"durum": "isleniyor", "kira": simdi}
        self.kaydet()
        return vid, "altyazi"

    # --- altyazı çevirisi -------------------------------------------------------------
    def ceviri_yolu(self, vid: str, dil: str) -> Path:
        return self.klasor(vid) / f"altyazi.{dil}.json"

    def ceviri_iste(self, vid: str, dil: str) -> bool:
        """Oyuncu dil seçti: çeviri yoksa sıraya. Değişiklik olduysa True. Hazırsa para gitmez, oyuncu doğrudan alır."""
        if not self.token or dil not in CEVIRI_DILLER or not self.altyazi_yolu(vid).exists():
            return False
        k, simdi = f"{vid}|{dil}", time.time()
        d = self.ceviri.get(k)
        if d and (d["durum"] in ("istendi", "isleniyor", "var")) and (d["durum"] != "var" or self.ceviri_yolu(vid, dil).exists()):
            return False
        if d and d["durum"] == "yok" and simdi - d.get("t", 0) < CEVIRI_TEKRAR:
            return False
        self.ceviri_saat = [t for t in self.ceviri_saat if simdi - t < 3600]
        if len(self.ceviri_saat) >= CEVIRI_SAATTE:
            self.ceviri[k] = {"durum": "yok", "t": simdi}
        else:
            self.ceviri_saat.append(simdi)
            self.ceviri[k] = {"durum": "istendi", "istendi": simdi}
            self.yeni_is.set()
        self.kaydet()
        return True

    def ceviri_ver(self, iid: str) -> tuple[str, str] | None:
        """Çeviri anahtarı olan her işçiye (beklemedeki de: ev işçisinde anahtar olmayabilir) en eski çeviri işi."""
        if not self.isciler.get(iid, {}).get("ceviri"):
            return None
        simdi = time.time()
        L = sorted((d.get("istendi", 0), k) for k, d in self.ceviri.items()
                   if d["durum"] == "istendi" or (d["durum"] == "isleniyor" and simdi - d.get("kira", 0) > CEVIRI_KIRA))
        if not L:
            return None
        k = L[0][1]
        self.ceviri[k] |= {"durum": "isleniyor", "kira": simdi}
        self.kaydet()
        vid, dil = k.split("|", 1)
        return vid, f"ceviri:{dil}"

    def ceviri_al(self, vid: str, dil: str, govde: dict) -> None:
        """İşçiden çeviri ya da "yok". Bozuk gövde ValueError."""
        if dil not in CEVIRI_DILLER:
            raise ValueError("dil")
        k = f"{vid}|{dil}"
        if govde.get("yok"):
            self.ceviri[k] = {"durum": "yok", "t": time.time()}
        else:
            d = A.dogrula(govde)
            self.klasor(vid).mkdir(parents=True, exist_ok=True)
            yol = self.ceviri_yolu(vid, dil)
            tmp = yol.with_suffix(".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            tmp.replace(yol)
            self.ceviri[k] = {"durum": "var", "v": int(time.time())}
        self.kaydet()

    def altyazi_al(self, vid: str, govde: dict) -> None:
        """İşçiden altyazı ya da "yok" bildirimi. Bozuk gövde ValueError."""
        if govde.get("yok"):
            if not self.altyazi_yolu(vid).exists():
                self.alt[vid] = {"durum": "yok", "neden": str(govde.get("neden", ""))[:120]}
                self.kaydet()
            return
        d = A.dogrula(govde)
        self.klasor(vid).mkdir(parents=True, exist_ok=True)
        tmp = self.altyazi_yolu(vid).with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.altyazi_yolu(vid))
        self.alt[vid] = {"durum": "var", "v": int(time.time()), "satir": len(d["satirlar"])}
        for k in [k for k in self.ceviri if k.startswith(vid + "|")]:   # kaynak değişti: çeviriler eskidi
            del self.ceviri[k]
        for f in self.klasor(vid).glob("altyazi.*.json"):
            f.unlink(missing_ok=True)
        self.kaydet()

    def asama(self, vid: str, asama: str | None) -> None:
        """Aşama bildirimi; asama None ise yalnız nabız (kirayı uzatır)."""
        d = self.isler.get(vid)
        if d and d["durum"] == "isleniyor" and (asama is None or asama in ASAMALAR):
            d["kira"] = time.time()
            if asama:
                d["asama"] = asama
                self.kaydet()

    async def parca_al(self, vid: str, parca: str, request: web.Request) -> None:
        """Yüklenen sesi diske akıtır, ffprobe/ffmpeg ile doğrulayıp m4a (AAC) yapar."""
        if parca not in PARCALAR:
            raise web.HTTPNotFound()
        d = self.klasor(vid)
        d.mkdir(parents=True, exist_ok=True)
        ham = d / f"ham_{parca}_{uuid.uuid4().hex[:6]}"
        boy = 0
        try:
            with ham.open("wb") as f:
                async for chunk in request.content.iter_chunked(1 << 16):
                    boy += len(chunk)
                    if boy > EN_COK_BAYT:
                        raise web.HTTPRequestEntityTooLarge(max_size=EN_COK_BAYT, actual_size=boy)
                    f.write(chunk)
            hedef = d / f"{parca}.m4a"
            gecici = d / f"{parca}.yeni.m4a"
            await asyncio.get_running_loop().run_in_executor(None, lambda: m4a(ham, gecici))
            gecici.replace(hedef)
            if self.isler.get(vid, {}).get("durum") == "isleniyor":
                self.isler[vid]["kira"] = time.time()
        except subprocess.CalledProcessError:
            raise web.HTTPBadRequest(text="ses çözülemedi")
        finally:
            ham.unlink(missing_ok=True)

    def bitir(self, vid: str, ok: bool, hata: str = "") -> None:
        if ok and self.hazir(vid):
            self.isler[vid] = {"durum": "hazir", "v": int(time.time())}
        else:
            self.isler[vid] = {"durum": "hata", "hata": (hata or "parçalar eksik")[:200]}
        self.kaydet()

    async def is_bekle(self, iid: str, sure: float) -> tuple[str, str] | None:
        """Uzun sorgu: aktif işçiye iş varsa hemen, yoksa `sure` saniyeye kadar bekler.
        Beklemedeki işçiye iş verilmez; aktif çıkarsa bekleyen döngüde devralır."""
        bitis = time.monotonic() + sure
        while True:
            if iid in self.isciler:
                self.isciler[iid]["son"] = time.time()
            is_ = (self.is_ver(iid) if self.aktif() == iid else None) or self.ceviri_ver(iid)
            kalan = bitis - time.monotonic()
            if is_ or kalan <= 0:
                return is_
            self.yeni_is.clear()
            try:
                await asyncio.wait_for(self.yeni_is.wait(), timeout=min(kalan, 10))
            except asyncio.TimeoutError:
                pass


def m4a(src: Path, dst: Path) -> None:
    """AAC ise yeniden kodlamadan kopyalar, değilse AAC 160k'ya çevirir. Ses değilse hata."""
    codec = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name",
                            "-of", "csv=p=0", str(src)], capture_output=True, text=True, check=True).stdout.strip()
    if not codec:
        raise subprocess.CalledProcessError(1, "ffprobe", "ses akışı yok")
    kod = ["-c:a", "copy"] if codec == "aac" else ["-c:a", "aac", "-b:a", "160k"]
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vn", "-map", "0:a:0",
                    *kod, "-movflags", "+faststart", "-f", "mp4", str(dst)], check=True)
