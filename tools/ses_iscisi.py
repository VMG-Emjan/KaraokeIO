#!/usr/bin/env python
"""Dublaj modunun ayrı ses işçisi: ev internetinde, GPU'lu PC'de çalışır.

Sunucudan iş alır (dışarı bağlanır, port açılmaz), YouTube'dan yalnız sesi
indirir (ev IP'si; sunucu veri merkezinde engelleniyor), demucs ile vokal +
müzik diye ayırır, ikisini AAC olarak sunucuya yükler. Videonun sözlerini /
altyazısını da çekip (kio/modes/dublaj/altyazi.py) sesten önce yükler: müzik
videosunda önce LRCLIB'in zamanlı sözleri, yoksa YouTube altyazısı. Sesi önceden
hazır videolar için yalnız altyazı işi gelir. Tasarım:
06 Kararlar/KIO YouTube Ses Tasarımı.md.

    python tools/ses_iscisi.py                          # karaoke.vmnotebook.cloud'dan iş bekler
    python tools/ses_iscisi.py --ad Emircan --yedek     # devralmaz, başka işçi yokken çalışır
    python tools/ses_iscisi.py --sunucu http://127.0.0.1:8443 --model htdemucs_ft
    python tools/ses_iscisi.py --yukle VIDEO_ID --vokal vocals.wav --muzik instrumental.wav

Devralma: en son başlatılan işçi aktif olur, öncekiler beklemeye düşer (iş
almazlar, yarım işlerini bitirirler). Aktif kapanınca (Ctrl+C) ya da 90 sn ses
vermezse beklemedeki devralır. --yedek: bu işçi devralmaz.

--yukle: hazır parçaları (ör. prepare.py'nin vocals.wav / instrumental.wav'ı)
doğrudan yükler; indirme ve ayırma yapılmaz, GPU gerekmez.

Ev PC'si kapalıyken (bulut, 2026-10-27; KIO Fikir İstasyonu → "Ses işçisi ev PC'si kapalıyken"):
    python tools/ses_iscisi.py --ad Bulut --yedek --ayirici replicate --proxy --proxy-portlar 10000-20000
  --proxy: YouTube veri merkezi adreslerini engelliyor ("bot değilim"); indirme ev tipi proxy'den. Her iş
    kendi sticky portunu alır (indirme linki IP'ye bağlı: dönen portta 403). Ölçüm: sticky 10/10, dönen 6/10.
  --ayirici replicate: ayırma Replicate'teki hazır Demucs'ta (sürüm sabit, htdemucs, vokal + geri kalanı);
    GPU gerekmez, iş başına ödenir.

Belirteç: KIO_ISCI_TOKEN ya da ~/.kio_isci_token (sunucuda <_dublaj>/isci_token).
Proxy: KIO_PROXY ya da ~/.kio_proxy ("kullanıcı:parola@host:port"). Replicate: REPLICATE_API_TOKEN ya da
~/.kio_replicate. Bunlar depoya, notlara ve ekrana yazılmaz.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import re
import os
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")   # demucs model önbelleği, Windows'ta gereksiz uyarı
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from kio.download import ytdlp            # noqa: E402  (JS motoru seçimi orada)
from kio.util import FFMPEG_QUIET, pick_device, run    # noqa: E402

# Altyazı çevirici, mod paketini (aiohttp sunucusu) yüklemeden doğrudan dosyadan
_spec = importlib.util.spec_from_file_location("altyazi", ROOT / "kio" / "modes" / "dublaj" / "altyazi.py")
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)

EN_UZUN = 600            # sn; daha uzun video işlenmez (sunucu da sınırlar)
BEKLE = 25
NABIZ = 20               # iş sürerken sunucuya "buradayım" aralığı (sn)
ISTEMCILER = ("", "mweb", "web_music")   # sırayla denenen YouTube istemcileri ("" = yt-dlp varsayılanı)
BILGI_SURE = 60          # sn; sticky proxy'de bilgi bundan uzun sürerse IP yavaş sayılır, başka port denenir
# Replicate: cjwbw/demucs (Demucs 22.04 / commit 5d2ccf2), sürüm sabit: kalite kendiliğinden değişmesin
REPLICATE = "https://api.replicate.com/v1"
REPLICATE_SURUM = "25a173108cff36ef9f80f854c162d01df9e6528be175794b81158fa03836d953"
REPLICATE_SURE = 900     # sn; ayırma bundan uzun sürerse iş hata olur
WHISPER_SURUM = "8099696689d249cf8b122d833c36ac3f75505c666a395ca40ef26f68e7d3d16e"   # openai/whisper, sürüm sabit
SESLI_EN_AZ = 3.0        # sn; vokalde bundan az ses varsa Whisper çalışmaz (enstrümantal: uydurur, para da gider)
CEVIRI_PARTI = 40        # DeepSeek'e tek seferde giden satır
CEVIRI_AD = {"tr": "Turkish", "en": "English", "de": "German", "fr": "French", "es": "Spanish", "it": "Italian", "pt": "Portuguese",
             "nl": "Dutch", "pl": "Polish", "ru": "Russian", "uk": "Ukrainian", "ar": "Arabic", "fa": "Persian", "az": "Azerbaijani",
             "ja": "Japanese", "ko": "Korean", "zh": "Chinese", "hi": "Hindi"}
CEVIRI_ISTEM = ("You translate video subtitles. Translate every line of \"satirlar\" into {dil}. Natural spoken language; keep names; "
                "the lines belong to one video, use the context but do not merge, split, add or drop lines. "
                "Reply only as JSON: {{\"satirlar\": [\"...\"]}} with exactly the same number of lines in the same order.")
# Cloudflare Python'un varsayılan User-Agent'ına 403 veriyor (error code 1010, 2026-10-27)
UA = {"User-Agent": "KaraokeIO-ses-iscisi"}

# İşin proxy'si: iş başında seçilir, o işin bütün yt-dlp çağrıları aynı IP'den çıkar (sticky)
PROXY_TABAN: str | None = None           # "http://kullanıcı:parola@host:port" (port, portlar verilirse değişir)
PROXY_PORTLAR: tuple[int, int] | None = None
PROXY: str | None = None
REPLICATE_TOKEN: str | None = None       # verildiyse ayırma Replicate'te (--ayirici replicate)
SON_REPLICATE = 0.0                      # Replicate'in son kullanıldığı an (iş ya da ısıtma)
ISIT_ARALIK = 120        # sn; oyuncu varken model bu kadar boşta kaldıysa ısıtılır (isitici); 240 sınırdaydı: 4 dk sonra bazen kapanmış (sıra 86 sn)


def gizli(ortam: str, dosya: str) -> str:
    """Gizli değer: önce ortam değişkeni, yoksa ev klasöründeki dosya (içerik ekrana yazılmaz)."""
    f = Path.home() / dosya
    return os.environ.get(ortam) or (f.read_text(encoding="utf-8").strip() if f.exists() else "")


def proxy_sec() -> str | None:
    """Yeni iş için proxy: portlar verildiyse aralıktan rastgele bir sticky port (her iş kendi IP'si)."""
    if not PROXY_TABAN:
        return None
    if not PROXY_PORTLAR:
        return PROXY_TABAN
    return re.sub(r":\d+$", f":{random.randint(*PROXY_PORTLAR)}", PROXY_TABAN)


def yt(*args) -> list[str]:
    """yt-dlp komutu. Proxy komut satırına girmez (parola günlüğe, ps'e, hata iletisine düşerdi): yt_ortam()."""
    return [*ytdlp(), *(str(a) for a in args)]


def yt_ortam() -> dict | None:
    """yt-dlp'nin ortamı: işin proxy'si HTTP(S)_PROXY'de (yt-dlp --proxy verilmezse ortamdakini kullanır).
    İşçinin kendi istekleri (sunucu, Replicate, LRCLIB) os.environ'a dokunulmadığı için proxy'siz kalır."""
    if not PROXY:
        return None
    return {**os.environ, **{k: PROXY for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy")}}


def yt_calistir(*args) -> None:
    print(f"  $ yt-dlp {' '.join(str(a) for a in args)[:160]}{' (proxy)' if PROXY else ''}", flush=True)
    subprocess.run(yt(*args), env=yt_ortam(), check=True)


def bilgi_dosyasi(info: dict, klasor: Path) -> Path:
    """bilgi()'nin çıkardığı video bilgisi dosyada: altyazı ve indirme --load-info-json ile onu kullanır.
    Her yt-dlp çağrısı sayfa + ~2 MB player + JS çözümünü baştan alıyordu; yavaş proxy IP'sinde çağrı başı
    ~100 sn (2026-10-27, 37 sn'lik video 483 sn). Biçim adresleri IP'ye bağlı: işin sticky portu aynı kalır."""
    f = klasor / "bilgi.json"
    if not f.exists():
        f.write_text(json.dumps(info), encoding="utf-8")
    return f


def yt_bilgiyle(info: dict, klasor: Path, url: str, *args) -> None:
    """yt-dlp'yi önce kayıtlı bilgiyle çalıştırır; olmazsa (ör. adres süresi doldu) videoyu baştan çıkararak."""
    try:
        yt_calistir(*args, "--load-info-json", bilgi_dosyasi(info, klasor))
    except subprocess.CalledProcessError:
        print("  bilgi dosyasıyla olmadı, video baştan çıkarılıyor", flush=True)
        yt_calistir(*args, url)


def yt_oku(*args, sure: float | None = None) -> str:
    return subprocess.run(yt(*args), env=yt_ortam(), check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          text=True, encoding="utf-8", errors="replace", timeout=sure).stdout.strip()


class Sunucu:
    def __init__(self, taban: str, token: str, ad: str = "", yedek: bool = False):
        self.taban = taban.rstrip("/") + "/dublaj/isci"
        self.token = token
        self.kimlik = {"X-Isci-Id": uuid.uuid4().hex[:12], "X-Isci-Ad": urllib.parse.quote(ad or "isimsiz"),
                       "X-Isci-Yedek": "1" if yedek else "0", "X-Isci-Ceviri": "1" if os.environ.get("DEEPSEEK_API_KEY") else "0"}
        self.durum = ""
        # yerel sınamada kendinden imzalı sertifika (tools/party.py)
        self.ctx = ssl._create_unverified_context() if "127.0.0.1" in taban or "localhost" in taban else None

    def istek(self, yol: str, veri: bytes | None = None, dosya: Path | None = None,
              tur: str = "application/json", sure: float = 60) -> tuple[int, bytes]:
        h = {"Authorization": f"Bearer {self.token}", **self.kimlik}
        govde = None
        if dosya is not None:
            govde = dosya.open("rb")
            h |= {"Content-Type": "application/octet-stream", "Content-Length": str(dosya.stat().st_size)}
        elif veri is not None:
            govde = veri
            h["Content-Type"] = tur
        req = urllib.request.Request(self.taban + yol, data=govde, headers=h,
                                     method="POST" if govde is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=sure, context=self.ctx) as r:
                durum = r.headers.get("X-Isci-Durum")
                if durum and durum != self.durum:
                    self.durum = durum
                    print("  aktif: işler bu PC'ye gelir" if durum == "aktif"
                          else "  beklemede: daha sonra başlatılan bir işçi devraldı (o kapanınca devralırım)", flush=True)
                return r.status, r.read()
        finally:
            if dosya is not None:
                govde.close()

    def json(self, yol: str, d: dict) -> None:
        self.istek(yol, json.dumps(d).encode())

    def is_al(self) -> dict | None:
        kod, govde = self.istek(f"/is?bekle={BEKLE}", sure=BEKLE + 20)
        return json.loads(govde) if kod == 200 else None

    def yukle(self, vid: str, vokal: Path, muzik: Path) -> None:
        for parca, f in (("vokal", vokal), ("muzik", muzik)):
            self.istek(f"/yukle/{vid}/{parca}", dosya=f, sure=300)
        self.json(f"/bitti/{vid}", {"ok": True})


def aac(src: Path, dst: Path) -> Path:
    run(["ffmpeg", "-y", *FFMPEG_QUIET, "-i", src, "-vn", "-ac", "2", "-c:a", "aac", "-b:a", "160k",
         "-movflags", "+faststart", dst])
    return dst


def bilgi(url: str) -> dict:
    """Videonun bilgisi tek istekte: süre, kategoriler, altyazı izleri. Sticky portlarda alınamazsa
    başka port (IP) denenir: işin ilk isteği, henüz hiçbir şey o IP'ye bağlı değil (2026-10-27: bir
    port bilgi alamadı, sonraki geçti; ara sıra bir IP bot doğrulamasına takılıyor). Çok yavaş IP de bırakılır:
    bilgi normalde 4–31 sn, yavaş bir IP'de 100 sn sürdü (2026-10-27) → proxy'de BILGI_SURE sn sınır."""
    global PROXY
    for deneme in range(3 if PROXY_PORTLAR else 1):
        if deneme:
            PROXY = proxy_sec()
            print("  bilgi alınamadı, başka proxy portu deneniyor", flush=True)
        try:
            return json.loads(yt_oku("--skip-download", "-J", url, sure=BILGI_SURE if PROXY_PORTLAR else None) or "{}")
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, ValueError):
            pass
    raise RuntimeError("Video bilgisi alınamadı (video kapalı ya da gizli olabilir).")


LRCLIB = "https://lrclib.net/api"
SUS = re.compile(r"\s*[\(\[][^)\]]*(official|video|audio|lyric|klip|4k|hd|remaster|mv)[^)\]]*[\)\]]", re.I)


def _lrclib(yol: str, **params) -> object:
    req = urllib.request.Request(f"{LRCLIB}/{yol}?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "KaraokeIO (kisisel aile oyunu)"})
    for bekle in (2, 5, None):           # LRCLIB yoğunken 503 / 429 dönüyor (kio/lyrics_fetch.py da böyle)
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or bekle is None:
                raise
            time.sleep(bekle)


LRC_EN_AZ_SATIR = 8      # LRCLIB'de bozuk / deneme kayıtları var (2026-10-27, dQw4w9WgXcQ: tek satır "probe")
LRC_EN_AZ_KAPSAMA = 0.4  # sözlü satırlar şarkının en az bu kadarına yayılmalı


def lrc_yeterli(lrc: str, sure: float) -> bool:
    """LRCLIB sonucu gerçek söz mü: en az LRC_EN_AZ_SATIR sözlü satır, ilkinden sonuncusuna
    şarkının en az LRC_EN_AZ_KAPSAMA'sı. Değilse YouTube altyazısına düşülür."""
    satirlar = A.lrc_cevir(lrc)["satirlar"]
    if len(satirlar) < LRC_EN_AZ_SATIR:
        return False
    return not sure or (satirlar[-1]["e"] - satirlar[0]["s"]) >= LRC_EN_AZ_KAPSAMA * sure


def sozler(info: dict) -> str | None:
    """Müzik videosunun LRCLIB'deki zamanlı sözleri (LRC metni) ya da None.
    Sanatçı / şarkı yt-dlp bilgisinden (YouTube Music parçalarında artist / track alanları var),
    yoksa başlıktan ("Sanatçı - Şarkı (Official Video)"); süre ±3 sn tutmalı, söz yeterli olmalı (lrc_yeterli)."""
    sure = float(info.get("duration") or 0)
    sanatci = (info.get("artist") or info.get("creator") or "").split(",")[0].strip()
    sarki = (info.get("track") or "").strip()
    if not (sanatci and sarki) and " - " in (info.get("title") or ""):
        sanatci, sarki = (x.strip() for x in info["title"].split(" - ", 1))
    sarki = re.split(r"\s+(?:ft\.?|feat\.?)\s+", SUS.sub("", sarki), flags=re.I)[0].strip()
    sanatci = sanatci or (info.get("uploader") or "").removesuffix(" - Topic").strip()
    if not (sanatci and sarki):
        return None
    try:
        d = _lrclib("get", artist_name=sanatci, track_name=sarki, duration=round(sure))
        if d.get("syncedLyrics") and abs(float(d.get("duration") or 0) - sure) <= 3 and lrc_yeterli(d["syncedLyrics"], sure):
            return d["syncedLyrics"]
    except urllib.error.HTTPError:
        pass
    adaylar = _lrclib("search", artist_name=sanatci, track_name=sarki) or []
    adaylar = [a for a in adaylar if a.get("syncedLyrics") and abs(float(a.get("duration") or 0) - sure) <= 3
               and lrc_yeterli(a["syncedLyrics"], sure)]
    return min(adaylar, key=lambda a: abs(float(a["duration"]) - sure))["syncedLyrics"] if adaylar else None


def latinle(d: dict) -> dict:
    """Latin dışı yazıyla gelen altyazıyı Latin harflerine çevirir (Değişmez #1): "t" Latin, "o" asıl yazı. Kütüphane
    yoksa ya da çeviri olmazsa asıl yazı kalır; işi bozmaz. Arapça yalnız tablo: kısa ünlüler yazılmadığı için kaba."""
    L = d.get("satirlar") or []
    dil = A.yazi_dili(" ".join(x["t"] for x in L))
    if not dil:
        return d
    try:
        from kio import romanize as R
        for x in L:
            kelime = {"text": x["t"], "start": x["s"], "end": x["e"]}
            sonuc = R._per_word([kelime], [x["t"].translate(R.PUNCT)], R._ar) if dil == "ar" else R.romanize_words([kelime], dil)
            latin = " ".join(y["text"] for y in sonuc).strip()
            if latin:
                x["o"], x["t"] = x["t"], latin
                x.pop("k", None)
        print(f"  Latin harfleri: {dil}, {sum('o' in x for x in L)}/{len(L)} satır")
    except Exception as e:
        print(f"  Latin harflerine çevrilemedi ({dil}): {type(e).__name__}: {str(e)[:100]}")
    return d


def ceviri_satirlar(satirlar: list[str], dil: str) -> list[str] | None:
    """Satırları DeepSeek'le çevirir (Değişmez #4: model yalnız metin; satır sayısı denetlenir, zaman bizden). Sayı tutmazsa
    (149 satırlık konuşmada oldu: model satır birleştiriyor) parça ikiye bölünüp yeniden denenir. Olmazsa None."""
    from kio import llm
    if not satirlar:
        return []
    if len(satirlar) > CEVIRI_PARTI:
        sonuc = []
        for i in range(0, len(satirlar), CEVIRI_PARTI):
            parca = ceviri_satirlar(satirlar[i:i + CEVIRI_PARTI], dil)
            if parca is None:
                return None
            sonuc += parca
        return sonuc
    y = llm._call(CEVIRI_ISTEM.format(dil=CEVIRI_AD[dil]), json.dumps({"satirlar": satirlar}, ensure_ascii=False), 4000)
    c = y.get("satirlar") if isinstance(y, dict) else None
    if isinstance(c, list) and len(c) == len(satirlar) and all(isinstance(x, str) for x in c):
        return [x.strip() or k for x, k in zip(c, satirlar)]
    if len(satirlar) == 1:
        return None if y is None else list(satirlar)   # model bu satırı çeviremedi: asıl metin kalır
    orta = len(satirlar) // 2
    a = ceviri_satirlar(satirlar[:orta], dil)
    b = None if a is None else ceviri_satirlar(satirlar[orta:], dil)
    return None if b is None else a + b


def ceviri_isi(s: "Sunucu", vid: str, dil: str) -> None:
    """Altyazıyı istenen dile çevirir, sunucuya yükler; zamanlar ve satırlar asıl altyazıdan. Olmazsa "yok" bildirir."""
    yol = f"/altyazi/{vid}?dil={dil}"
    t0 = time.time()
    try:
        kaynak = json.loads(s.istek(f"/ses/{vid}/altyazi.json", sure=30)[1])   # belirteçli: kök /ses/... 2026-11-23'te kalktı
        L = kaynak.get("satirlar") or []
        c = ceviri_satirlar([x.get("o") or x["t"] for x in L], dil)
        if c is None:
            raise RuntimeError("çeviri servisi cevap vermedi")
        d = {"v": kaynak.get("v", 1), "kaynak": "ceviri", "dil": dil, "muzik": bool(kaynak.get("muzik")),
             "satirlar": [{"s": x["s"], "e": x["e"], "t": t} for x, t in zip(L, c)]}
        s.json(yol, latinle(d))
        print(f"  çeviri: {vid} → {dil}, {len(c)} satır ({time.time() - t0:.0f} sn)", flush=True)
    except Exception as e:
        print(f"  çeviri olmadı: {vid} → {dil}: {type(e).__name__}: {str(e)[:120]}", flush=True)
        try:
            s.json(yol, {"yok": True})
        except Exception:
            pass


def sesli_araliklar(f: Path) -> list[tuple[float, float]]:
    """Vokal parçasında ses olan aralıklar (ffmpeg silencedetect)."""
    cikti = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", "silencedetect=noise=-38dB:d=0.4", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    sure = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", cikti)
    son = int(sure[1]) * 3600 + int(sure[2]) * 60 + float(sure[3]) if sure else 1e9
    out, t, sessiz = [], 0.0, False
    for m in re.finditer(r"silence_(start|end): (-?\d+(?:\.\d+)?)", cikti):
        x = float(m[2])
        sessiz = m[1] == "start"
        if sessiz:
            if x > t:
                out.append((round(t, 2), round(x, 2)))
        else:
            t = x
    if not sessiz and son > t:
        out.append((round(t, 2), round(son, 2)))
    return out


def _whisper_replicate(f: Path, token: str) -> dict:
    sinir = uuid.uuid4().hex
    govde = (f"--{sinir}\r\nContent-Disposition: form-data; name=\"content\"; filename=\"{f.name}\"\r\n"
             f"Content-Type: application/octet-stream\r\n\r\n").encode() + f.read_bytes() + f"\r\n--{sinir}--\r\n".encode()
    dosya = _replicate(token, "/files", govde, f"multipart/form-data; boundary={sinir}")
    try:
        p = _replicate(token, "/predictions", json.dumps({"version": WHISPER_SURUM, "input": {
            "audio": dosya["urls"]["get"], "language": "auto", "transcription": "plain text",
            "condition_on_previous_text": False}}).encode(), ek={"Prefer": "wait=60"})
        son = time.time() + REPLICATE_SURE
        while p.get("status") not in ("succeeded", "failed", "canceled"):
            if time.time() > son:
                _replicate(token, f"/predictions/{p['id']}/cancel", b"")
                raise RuntimeError("çok uzun sürdü, iptal edildi")
            time.sleep(3)
            p = _replicate(token, f"/predictions/{p['id']}")
        if p["status"] != "succeeded":
            raise RuntimeError(f"{p['status']}: {str(p.get('error'))[:150]}")
        print(f"  Whisper (Replicate): {float((p.get('metrics') or {}).get('predict_time') or 0):.0f} sn GPU", flush=True)
        return p["output"]
    finally:
        try:
            _replicate(token, f"/files/{dosya['id']}", yontem="DELETE")
        except Exception:
            pass


def _whisper_yerel(f: Path) -> dict:
    """Bu PC'de faster-whisper. Ses diziyle verilir: PyAV 19 ile decode_audio kırık (Hata Günlüğü #23)."""
    import torch      # ctranslate2'den önce (cublas DLL)
    import numpy as np
    from faster_whisper import WhisperModel
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    gpu = torch.cuda.is_available()
    model = WhisperModel("large-v3", device="cuda" if gpu else "cpu", compute_type="float16" if gpu else "int8")
    parcalar, bilgi = model.transcribe(np.frombuffer(ham, dtype=np.float32), condition_on_previous_text=False, vad_filter=False)
    return {"detected_language": bilgi.language, "segments": [
        {"start": g.start, "end": g.end, "text": g.text, "avg_logprob": g.avg_logprob, "compression_ratio": g.compression_ratio}
        for g in parcalar]}


def whisper_altyazi(s: "Sunucu", vid: str, vokal: Path, muzik: bool) -> None:
    """YouTube altyazısı ve LRCLIB sözü yoksa ayrılmış vokalden altyazı (2026-11-04, Emircan). Bulutta Replicate, evde
    faster-whisper varsa o, yoksa anahtar dosyası varsa Replicate. Olmazsa altyazı yok kalır; işi bozmaz."""
    try:
        sesli = sesli_araliklar(vokal)
        if sum(b - a for a, b in sesli) < SESLI_EN_AZ:
            print("  Whisper: vokalde ses yok, çalıştırılmadı")
            return
        token = REPLICATE_TOKEN or ("" if importlib.util.find_spec("faster_whisper") else gizli("REPLICATE_API_TOKEN", ".kio_replicate"))
        if token:
            cikti = _whisper_replicate(vokal, token)
        elif importlib.util.find_spec("faster_whisper"):
            cikti = _whisper_yerel(vokal)
        else:
            print("  Whisper: ne Replicate anahtarı ne faster-whisper var, çalıştırılmadı")
            return
        d = A.whisper_cevir(cikti, muzik, sesli)
        if d["satirlar"]:
            s.json(f"/altyazi/{vid}", latinle(d))
        print(f"  altyazı: Whisper, {len(d['satirlar'])} satır ({d['dil']})", flush=True)
    except Exception as e:
        print(f"  Whisper olmadı: {type(e).__name__}: {str(e)[:150]}", flush=True)


def altyazi(s: "Sunucu", vid: str, url: str, info: dict, klasor: Path) -> bool:
    """Sözleri / altyazıyı çek, satırlara çevir, yükle; bulunduysa True. Müzik mi, üç kapıdan biri yeter (Emircan onayı):
    1) YouTube kategorisi "Music", 2) sanatçı + şarkı adı bilgisi, 3) LRCLIB'de ad + süre (±3 sn) eşleşmesi.
    Kapı 3 için başlığı "Sanatçı - Şarkı" biçimindeki her videoda LRCLIB'e sorulur; bulunursa sözler
    LRCLIB'den (müzik), yoksa YouTube altyazısı. Hiçbiri yoksa "yok" bildirilir (sonra Whisper); işi bozmaz."""
    muzik = A.muzik_isareti(info)
    if A.lrclib_sorulsun(info):
        try:
            lrc = sozler(info)
            if lrc:
                d = A.lrc_cevir(lrc)
                if d["satirlar"]:
                    s.json(f"/altyazi/{vid}", latinle(d))
                    print(f"  sözler: LRCLIB, {len(d['satirlar'])} satır")
                    return True
            print(f"  sözler: LRCLIB'de yok ({'müzik' if muzik else 'müzik işareti yok'}), YouTube altyazısına bakılıyor")
        except Exception as e:
            print(f"  sözler: LRCLIB'e ulaşılamadı ({e}), YouTube altyazısına bakılıyor")
    try:
        iz = A.iz_sec(info)
        if not iz:
            s.json(f"/altyazi/{vid}", {"yok": True, "neden": "YouTube'da altyazı yok"})
            print("  altyazı: yok")
            return False
        dil, elle = iz
        yt_bilgiyle(info, klasor, url, "--skip-download", "--write-subs" if elle else "--write-auto-subs",
                    "--sub-langs", dil, "--sub-format", "json3", "-o", klasor / "alt")
        f = next(klasor.glob("alt*.json3"), None)
        if not f:
            raise RuntimeError("altyazı dosyası inmedi")
        d = A.json3_cevir(json.loads(f.read_text(encoding="utf-8")), dil.removesuffix("-orig"), muzik, elle)
        s.json(f"/altyazi/{vid}", latinle(d))
        print(f"  altyazı: {len(d['satirlar'])} satır ({d['kaynak']}, {d['dil']}{', müzik' if muzik else ''})")
        return True
    except Exception as e:                       # altyazı olmadan da oyun sürer
        print(f"  altyazı alınamadı: {e}")
        try:
            s.json(f"/altyazi/{vid}", {"yok": True, "neden": "altyazı çekilemedi"})
        except Exception:
            pass
        return False


def indir(url: str, klasor: Path, info: dict) -> Path:
    """Yalnız ses akışı (4 dk ≈ 4 MB). 10 dakikadan uzunsa hata."""
    sure = float(info.get("duration") or 0)
    if sure > EN_UZUN:
        raise RuntimeError(f"Video {int(sure // 60)} dakika; en çok {EN_UZUN // 60} dakika işlenir.")
    # Önce bilgi adımının çıkardığı bilgiyle (yeniden sayfa / player / JS çözümü yok). YouTube ses dosyasına ara sıra
    # 403 veriyor (2026-10-16, "Chicago" wAoq__SQpwk: varsayılan istemci iki kez 403, hemen sonra çalıştı; mweb ve
    # web_music istemcileri de indirdi). Pes etmeden önce başka istemciler baştan çıkarılarak denenir.
    for istemci in (None, *ISTEMCILER):
        for f in klasor.glob("kaynak.*"):
            f.unlink()
        ek = ["--extractor-args", f"youtube:player_client={istemci}"] if istemci else []
        hedef = ["--load-info-json", bilgi_dosyasi(info, klasor)] if istemci is None else [url]
        try:
            yt_calistir("-f", "bestaudio/best", *ek, "-o", klasor / "kaynak.%(ext)s", *hedef)
            return next(klasor.glob("kaynak.*"))
        except (subprocess.CalledProcessError, StopIteration):
            ad = "bilgi dosyasıyla" if istemci is None else f"{istemci or 'varsayılan'} istemci"
            print(f"  indirilemedi ({ad}), sıradaki deneniyor")
    raise RuntimeError("Videonun sesi alınamadı (birkaç kez denendi).")


def ayir(kaynak: Path, klasor: Path, model: str, cihaz: str) -> tuple[Path, Path]:
    from kio.separate import extract_audio, separate
    try:
        wav = extract_audio(kaynak, klasor / "audio.wav")
        return separate(wav, klasor, model=model, device=cihaz)
    except subprocess.CalledProcessError:
        raise RuntimeError("Ses ayrılamadı (demucs hatası; işçinin çıktısına bakın).")


def _replicate(token: str, yol: str, veri: bytes | None = None, tur: str = "application/json",
               yontem: str | None = None, ek: dict | None = None) -> dict:
    h = {"Authorization": f"Bearer {token}", **UA, **(ek or {})}
    if veri is not None:
        h["Content-Type"] = tur
    req = urllib.request.Request(yol if yol.startswith("http") else REPLICATE + yol, data=veri, headers=h,
                                 method=yontem or ("POST" if veri is not None else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            govde = r.read()
            return json.loads(govde) if govde else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Replicate {e.code}: {e.read()[:200].decode('utf-8', 'replace')}") from None


def replicate_ayir(kaynak: Path, klasor: Path, model: str, token: str) -> tuple[Path, Path]:
    """Ayırma Replicate'te (cjwbw/demucs, sabit sürüm): ses Files API'ye yüklenir, iki parça (vokal +
    geri kalanı, htdemucs, shifts 1, overlap 0.25: yereldeki --two-stems=vocals ile aynı) FLAC olarak iner.
    Yüklenen dosya iş bitince silinir (Replicate girdi / çıktıyı API'de 1 saat sonra kendisi de siler)."""
    girdi = klasor / "girdi.flac"            # kayıpsız, her Demucs sürümünün okuduğu biçim (YouTube'unki çoğu zaman webm / opus)
    t = [time.time()]                        # aşama süreleri: hazırlık, yükleme, Replicate (sıra + GPU), indirme
    run(["ffmpeg", "-y", *FFMPEG_QUIET, "-i", kaynak, "-vn", "-ac", "2", "-ar", "44100", girdi])
    t.append(time.time())
    sinir = uuid.uuid4().hex
    govde = (f"--{sinir}\r\nContent-Disposition: form-data; name=\"content\"; filename=\"{girdi.name}\"\r\n"
             f"Content-Type: application/octet-stream\r\n\r\n").encode() + girdi.read_bytes() + f"\r\n--{sinir}--\r\n".encode()
    dosya = _replicate(token, "/files", govde, f"multipart/form-data; boundary={sinir}")
    t.append(time.time())
    global SON_REPLICATE
    SON_REPLICATE = time.time()
    try:
        p = _replicate(token, "/predictions", json.dumps({"version": REPLICATE_SURUM, "input": {
            "audio": dosya["urls"]["get"], "model_name": model, "stem": "vocals", "output_format": "flac"}}).encode(),
            ek={"Prefer": "wait=60"})
        son = time.time() + REPLICATE_SURE
        while p.get("status") not in ("succeeded", "failed", "canceled"):
            if time.time() > son:
                _replicate(token, f"/predictions/{p['id']}/cancel", b"")
                raise RuntimeError("Replicate'te ayırma çok uzun sürdü, iptal edildi.")
            time.sleep(3)
            p = _replicate(token, f"/predictions/{p['id']}")
        if p["status"] != "succeeded":
            raise RuntimeError(f"Replicate'te ayırma olmadı ({p['status']}: {str(p.get('error'))[:150]}).")
        cikti = p.get("output") or {}
        vokal = cikti.get("vocals")
        geri = cikti.get("no_vocals") or next((u for k, u in cikti.items() if k != "vocals" and u), None)
        if not (vokal and geri):
            raise RuntimeError(f"Replicate'in çıktısı beklenmedik: {sorted(k for k, u in cikti.items() if u)}")
        t.append(time.time())
        yollar = []
        for ad, url in (("vocals", vokal), ("instrumental", geri)):
            f = klasor / f"{ad}.flac"
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
                f.write_bytes(r.read())
            yollar.append(f)
        t.append(time.time())
        gpu = float((p.get("metrics") or {}).get("predict_time") or 0)
        sira = replicate_sira(p)
        mb = lambda *fs: f"{sum(x.stat().st_size for x in fs) / 1e6:.0f} MB"
        print(f"  Replicate: hazırlık {t[1] - t[0]:.0f} sn · yükleme {t[2] - t[1]:.0f} sn ({mb(girdi)}) · "
              f"ayırma {t[3] - t[2]:.0f} sn (sıra {'?' if sira is None else f'{sira:.0f}'}, GPU {gpu:.0f}) · "
              f"indirme {t[4] - t[3]:.0f} sn ({mb(*yollar)})", flush=True)
        return yollar[0], yollar[1]
    finally:
        SON_REPLICATE = time.time()
        try:
            _replicate(token, f"/files/{dosya['id']}", yontem="DELETE")
        except Exception:
            pass


def replicate_sira(p: dict) -> float | None:
    """Replicate'in zaman damgalarından sırada bekleme (soğuksa modelin açılması dahil), sn."""
    try:
        return (datetime.fromisoformat(p["started_at"].replace("Z", "+00:00"))
                - datetime.fromisoformat(p["created_at"].replace("Z", "+00:00"))).total_seconds()
    except (KeyError, TypeError, AttributeError, ValueError):
        return None


def _kisik_ses() -> str:
    """Isıtma girdisi: 1 sn, mono, 22.05 kHz, çok kısık gürültü (tam sessizlik değil); data URI (~60 KB)."""
    import base64
    import io
    import wave
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"".join(random.randint(-30, 30).to_bytes(2, "little", signed=True) for _ in range(22050)))
    return "data:audio/wav;base64," + base64.b64encode(b.getvalue()).decode()


def isitici(s: "Sunucu", token: str) -> None:
    """Sitede etkin oyuncu varken (bağlı ve son 20 dk'da sayfaya dokunmuş; /dublaj/durum "etkin") Replicate'teki
    modeli açık tutar: son ISIT_ARALIK sn'de kullanılmadıysa kısa bir ayırma yollar. Soğuk başlangıç 41–142 sn
    sürüyordu (2026-10-27), açıkken 0. Açılış ve boşta bekleme bedava, yalnız GPU süresi faturalanır (ısıtma başı
    ~1 sn, ~0.02 sent). Hata işi bozmaz; günlükteki "sıra" aralığın yetip yetmediğini gösterir."""
    global SON_REPLICATE
    durum = s.taban.removesuffix("/isci") + "/durum"
    girdi = _kisik_ses()
    while True:
        time.sleep(30)
        if time.time() - SON_REPLICATE < ISIT_ARALIK:
            continue
        try:
            with urllib.request.urlopen(durum, timeout=10, context=s.ctx) as r:
                d = json.loads(r.read())
            if not d.get("etkin", d.get("oyuncu")):   # etkin: 20 dk içinde sayfaya dokunmuş bağlı oyuncu (eski sunucuda yok)
                continue
        except Exception:
            continue
        SON_REPLICATE = time.time()
        try:
            p = _replicate(token, "/predictions", json.dumps({"version": REPLICATE_SURUM, "input": {
                "audio": girdi, "model_name": "htdemucs", "stem": "vocals", "output_format": "flac"}}).encode(),
                ek={"Prefer": "wait=60"})
            son = time.time() + 300
            while p.get("status") not in ("succeeded", "failed", "canceled") and time.time() < son:
                time.sleep(5)
                p = _replicate(token, f"/predictions/{p['id']}")
            sira = replicate_sira(p)
            gpu = float((p.get("metrics") or {}).get("predict_time") or 0)
            print(f"  ısıtma: {p.get('status')} · sıra {'?' if sira is None else f'{sira:.0f}'} sn · GPU {gpu:.0f} sn", flush=True)
        except Exception as e:
            print(f"  ısıtma olmadı: {str(e)[:120]}", flush=True)
        SON_REPLICATE = time.time()


def nabiz(s: Sunucu, vid: str, dur: threading.Event) -> None:
    """Uzun ayırma sırasında sunucu bu işçiyi düşmüş saymasın, iş kirası uzasın."""
    while not dur.wait(NABIZ):
        try:
            s.json(f"/asama/{vid}", {"asama": None})
        except Exception:
            pass


def isle(s: Sunucu, vid: str, url: str, model: str, cihaz: str) -> None:
    t0 = time.time()
    dur = threading.Event()
    threading.Thread(target=nabiz, args=(s, vid, dur), daemon=True).start()
    try:
        _isle(s, vid, url, model, cihaz, t0)
    finally:
        dur.set()


def _isle(s: Sunucu, vid: str, url: str, model: str, cihaz: str, t0: float) -> None:
    global PROXY
    PROXY = proxy_sec()                      # bu işin bütün indirmeleri aynı IP'den
    with tempfile.TemporaryDirectory(prefix=f"kio-ses-{vid}-") as tmp:
        d = Path(tmp)
        sure: dict[str, float] = {}
        def adim(ad: str) -> None:             # son adımdan bu yana geçen süre bu adıma yazılır
            sure[ad] = time.time() - t0 - sum(sure.values())
        try:
            s.json(f"/asama/{vid}", {"asama": "indiriliyor"})
            info = bilgi(url)
            adim("bilgi")
            alt_var = altyazi(s, vid, url, info, d)
            adim("altyazı")
            kaynak = indir(url, d, info)
            adim("indirme")
            s.json(f"/asama/{vid}", {"asama": "ayriliyor"})
            vokal, muzik = replicate_ayir(kaynak, d, model, REPLICATE_TOKEN) if REPLICATE_TOKEN else ayir(kaynak, d, model, cihaz)
            adim("ayırma")
            s.json(f"/asama/{vid}", {"asama": "yukleniyor"})
            s.yukle(vid, aac(vokal, d / "vokal.m4a"), aac(muzik, d / "muzik.m4a"))
            adim("kodlama + yükleme")
            print(f"  hazır: {vid} ({time.time() - t0:.0f} sn: {' · '.join(f'{k} {v:.0f}' for k, v in sure.items())})")
            if not alt_var:                      # ses hazır, oda başlayabilir; altyazı arkadan gelir
                whisper_altyazi(s, vid, d / "vokal.m4a", A.muzik_isareti(info))
        except Exception as e:                       # işçi düşmesin; hata odaya gider
            hata = str(e) if isinstance(e, RuntimeError) else f"İşçide beklenmeyen hata ({type(e).__name__})."
            print(f"  HATA: {vid}: {hata}")
            try:
                s.json(f"/bitti/{vid}", {"ok": False, "hata": hata})
            except Exception:
                pass


def yalniz_altyazi(s: Sunucu, vid: str, url: str) -> None:
    """Sesi önceden hazır video: yalnız altyazıyı çek."""
    global PROXY
    PROXY = proxy_sec()
    with tempfile.TemporaryDirectory(prefix=f"kio-alt-{vid}-") as tmp:
        try:
            info = bilgi(url)
            if not altyazi(s, vid, url, info, Path(tmp)):     # sesi hazır video: vokal sunucudan
                f = Path(tmp) / "vokal.m4a"
                f.write_bytes(s.istek(f"/ses/{vid}/vokal.m4a", sure=120)[1])   # belirteçli (/isci/ses/...)
                whisper_altyazi(s, vid, f, A.muzik_isareti(info))
        except Exception as e:
            print(f"  altyazı alınamadı: {e}")
            try:
                s.json(f"/altyazi/{vid}", {"yok": True, "neden": "video bilgisi alınamadı"})
            except Exception:
                pass


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sunucu", default="https://karaoke.vmnotebook.cloud")
    ap.add_argument("--model", default="htdemucs", help="htdemucs (hızlı) ya da htdemucs_ft (4 kat yavaş, daha temiz)")
    ap.add_argument("--cihaz", default="auto", help="auto, cuda ya da cpu")
    ap.add_argument("--ad", default=os.environ.get("USERNAME", "").split(" ")[0] or "isimsiz",
                    help="odada görünen ad (varsayılan: Windows kullanıcı adının ilk sözcüğü)")
    ap.add_argument("--yedek", action="store_true", help="devralma: bu işçi aktif işçiyi devralmaz")
    ap.add_argument("--yukle", metavar="VIDEO_ID", help="hazır parçaları yükle ve çık")
    ap.add_argument("--vokal", type=Path)
    ap.add_argument("--muzik", type=Path)
    ap.add_argument("--ayirici", choices=("yerel", "replicate"), default="yerel",
                    help="yerel: bu PC'de demucs (GPU / CPU); replicate: Replicate'te, iş başına ödeme")
    ap.add_argument("--proxy", nargs="?", const="", default=None,
                    help="indirme proxy'den (yalnız istenince): değer verilmezse KIO_PROXY ya da ~/.kio_proxy "
                         "(\"kullanıcı:parola@host:port\"); evde kendi bağlantın varken gerekmez")
    ap.add_argument("--proxy-portlar", default=os.environ.get("KIO_PROXY_PORTLAR", ""),
                    help="sticky port aralığı, ör. 10000-20000: her iş aralıktan kendi portunu (IP'sini) alır")
    args = ap.parse_args()

    if anahtar := gizli("DEEPSEEK_API_KEY", ".kio_deepseek"):      # altyazı çevirisi (kio/llm.py ortamdan okur)
        os.environ["DEEPSEEK_API_KEY"] = anahtar
    dosya = Path.home() / ".kio_isci_token"
    token = os.environ.get("KIO_ISCI_TOKEN") or (dosya.read_text(encoding="utf-8").strip() if dosya.exists() else "")
    if not token:
        raise SystemExit(f"Belirteç yok: KIO_ISCI_TOKEN ortam değişkeni ya da {dosya}")
    s = Sunucu(args.sunucu, token, args.ad, args.yedek)

    if args.yukle:
        if not (args.vokal and args.muzik):
            raise SystemExit("--yukle için --vokal ve --muzik gerekli")
        with tempfile.TemporaryDirectory() as tmp:
            s.yukle(args.yukle, aac(args.vokal, Path(tmp) / "vokal.m4a"), aac(args.muzik, Path(tmp) / "muzik.m4a"))
        print("yüklendi:", args.yukle)
        return

    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg yok")
    global PROXY_TABAN, PROXY_PORTLAR, REPLICATE_TOKEN
    px = None if args.proxy is None else (args.proxy or gizli("KIO_PROXY", ".kio_proxy"))
    if args.proxy is not None and not px:
        raise SystemExit("Proxy bilgisi yok: KIO_PROXY ortam değişkeni ya da ~/.kio_proxy")
    if px:
        PROXY_TABAN = px if "://" in px else f"http://{px}"
        if args.proxy_portlar:
            a, b = (int(x) for x in args.proxy_portlar.split("-"))
            PROXY_PORTLAR = (a, b)
    if args.ayirici == "replicate":
        REPLICATE_TOKEN = gizli("REPLICATE_API_TOKEN", ".kio_replicate")
        if not REPLICATE_TOKEN:
            raise SystemExit("Replicate anahtarı yok: REPLICATE_API_TOKEN ortam değişkeni ya da ~/.kio_replicate")
        cihaz = "replicate"
    else:
        cihaz = pick_device(args.cihaz)
    yer = urllib.parse.urlsplit(PROXY_TABAN).hostname if PROXY_TABAN else None   # yalnız sunucu adı, parola yazılmaz
    print(f"Ses işçisi '{args.ad}'{' (yedek)' if args.yedek else ''}: {args.sunucu} · {args.model} · {cihaz}"
          f"{f' · proxy {yer}' + (f' (sticky {args.proxy_portlar})' if PROXY_PORTLAR else '') if yer else ''}. Durdurmak için Ctrl+C.")
    if REPLICATE_TOKEN:
        threading.Thread(target=isitici, args=(s, REPLICATE_TOKEN), daemon=True).start()
    try:
        dongu(s, args.model, cihaz)
    except KeyboardInterrupt:
        try:
            s.json("/cikis", {})              # beklemedeki işçi hemen devralsın
        except Exception:
            pass
        print("Kapandı.")


def dongu(s: Sunucu, model: str, cihaz: str) -> None:
    bekleme = 5
    while True:
        try:
            j = s.is_al()
            bekleme = 5
        except urllib.error.HTTPError as e:
            if e.code in (401, 404):
                raise SystemExit("Sunucu belirteci kabul etmedi (401/404): belirteç ya da sunucu sürümü yanlış.")
            print(f"  sunucu hatası {e.code}, {bekleme} sn sonra tekrar")
            time.sleep(bekleme); bekleme = min(bekleme * 2, 120)
            continue
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            print(f"  bağlantı yok ({e}), {bekleme} sn sonra tekrar")
            time.sleep(bekleme); bekleme = min(bekleme * 2, 120)
            continue
        if j and j.get("is") == "ceviri":
            print(f"iş (çeviri): {j['vid']} → {j['dil']}")
            ceviri_isi(s, j["vid"], j["dil"])
        elif j and j.get("is") == "altyazi":
            print(f"iş (yalnız altyazı): {j['vid']}")
            yalniz_altyazi(s, j["vid"], j["url"])
        elif j:
            print(f"iş: {j['vid']}")
            isle(s, j["vid"], j["url"], model, cihaz)


if __name__ == "__main__":
    main()
