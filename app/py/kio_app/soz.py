"""Sözler: kullanıcının LRC / SRT / VTT dosyası, yoksa LRCLIB (dosyanın etiketindeki sanatçı, ad ve süreyle).
Biçim Dublaj'ınkiyle aynı (altyazi.json: {"v", "kaynak", "dil", "muzik", "satirlar": [{"s", "e", "t", "o"?}]}),
böylece Aşama 2'de odaya olduğu gibi gider. Latin dışı yazı Latin harflerine çevrilir (Değişmez #1): "t" Latin,
"o" asıl yazı; kütüphane yoksa asıl yazı kalır. YouTube altyazısı yok.

Ortak kod: kio/modes/dublaj/altyazi.py dosya yolundan yüklenir (paketi içe aktarmak sunucunun aiohttp'sini
çekerdi); kio/romanize.py paket olarak.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import yollar

LRCLIB = "https://lrclib.net/api"
UA = "KaraokeIO-uygulama (https://karaoke.vmnotebook.cloud)"
SURE_FARKI = 3            # LRCLIB kaydının süresi dosyanınkinden en çok bu kadar sn farklı olabilir
EN_AZ_SATIR = 8           # bozuk / deneme kayıtlarını eler (ses_iscisi.py lrc_yeterli ile aynı)
EN_AZ_KAPSAMA = 0.4
_A = None


def A():
    """kio/modes/dublaj/altyazi.py (yalnız re kullanır)."""
    global _A
    if _A is None:
        yol = yollar.ortak() / "kio" / "modes" / "dublaj" / "altyazi.py"
        spec = importlib.util.spec_from_file_location("kio_altyazi", yol)
        _A = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_A)
    return _A


def dosyadan(yol: Path) -> dict:
    """LRC ya da SRT / VTT dosyası → altyazı gövdesi. Zamanlı satır yoksa ValueError."""
    metin = yol.read_text(encoding="utf-8-sig", errors="replace")
    if yol.suffix.lower() == ".lrc" or re.search(r"^\[\d+:\d{2}[.:]\d{1,3}\]", metin, re.M):
        d = A().lrc_cevir(metin)
        d["kaynak"] = "dosya"
        if not d["satirlar"]:
            raise ValueError("LRC dosyasında zamanlı satır yok")
        return d
    return A().srt_vtt_cevir(metin, muzik=True)


def yeterli(d: dict, sure: float) -> bool:
    s = d.get("satirlar") or []
    if len(s) < EN_AZ_SATIR:
        return False
    return not sure or (s[-1]["e"] - s[0]["s"]) >= EN_AZ_KAPSAMA * sure


def _lrclib(yol: str, **params):
    req = urllib.request.Request(f"{LRCLIB}/{yol}?" + urllib.parse.urlencode(params), headers={"User-Agent": UA})
    for bekle in (2, 5, None):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code not in (429, 503) or bekle is None:
                raise
            time.sleep(bekle)


def lrclib(sanatci: str, ad: str, sure: float, sorgu=_lrclib) -> dict | None:
    """Etiketteki sanatçı ve adla LRCLIB'de zamanlı söz arar; süre ±3 sn ve söz yeterli olmalı. Bulamazsa None.
    İstek kullanıcının bilgisayarından gider; giden yalnız sanatçı, şarkı adı ve süre."""
    if not (sanatci and ad):
        return None
    def uygun(k):
        if not k or not k.get("syncedLyrics") or abs(float(k.get("duration") or 0) - sure) > SURE_FARKI:
            return None
        d = A().lrc_cevir(k["syncedLyrics"])
        return d if yeterli(d, sure) else None
    try:
        d = uygun(sorgu("get", artist_name=sanatci, track_name=ad, duration=round(sure)))
        if d:
            return d
        bulunan = sorgu("search", artist_name=sanatci, track_name=ad)
        bulunan = [k for k in bulunan if isinstance(k, dict)] if isinstance(bulunan, list) else []
        adaylar = [(abs(float(k.get("duration") or 0) - sure), uygun(k)) for k in bulunan]
        adaylar = [a for a in adaylar if a[1]]
        return min(adaylar, key=lambda a: a[0])[1] if adaylar else None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None


def latinle(d: dict) -> dict:
    """tools/ses_iscisi.py latinle ile aynı kural (Değişmez #1)."""
    L = d.get("satirlar") or []
    dil = A().yazi_dili(" ".join(x["t"] for x in L))
    if not dil:
        return d
    try:
        if str(yollar.ortak()) not in sys.path:
            sys.path.insert(0, str(yollar.ortak()))
        from kio import romanize as R
        for x in L:
            kelime = {"text": x["t"], "start": x["s"], "end": x["e"]}
            sonuc = R._per_word([kelime], [x["t"].translate(R.PUNCT)], R._ar) if dil == "ar" else R.romanize_words([kelime], dil)
            latin = " ".join(y["text"] for y in sonuc).strip()
            if latin:
                x["o"], x["t"] = x["t"], latin
                x.pop("k", None)
        d["dil"] = d.get("dil") or dil
    except Exception:
        pass
    return d
