"""Kaynak sözleri webden bulur ve lyrics.source.txt yazar.

Kaynak: LRCLIB (lrclib.net), anahtarsız, açık bir söz API'si. Arama motorları
koddan gelen isteğe bot doğrulaması döndürüyor (DuckDuckGo) ya da sonuçları
JavaScript'le yüklüyor (Bing); engel aşılmaz, bu yüzden arama motoru yok.

Doğru şarkıyı seçmek: dosya adından gelen başlık çoğu zaman bozuk ("Can
Krklar", "ft Gksel") ve aynı şarkının birden çok kaydı var (Lose Yourself 327
ve 434 sn). Adaylar Whisper'ın ipucusuz duyduğu kelimelerle karşılaştırılır:
sözlerin ne kadarı gerçekten duyulmuş (örtüşme) ve süre ne kadar tutuyor.
Eşiği geçen yoksa hiçbir şey yazılmaz; yanlış şarkının sözü doğru şarkının
yanlış duyulmasından kötüdür.

İkinci yol, künye: sanatçı ve şarkı adının bütün kelimeleri başlıkta geçiyor ve
süre MAX_META_DIFF içinde tutuyorsa örtüşmeye bakılmaz. Whisper dili yanlış
seçip hiçbir şey duymadığında (Shallow, --lang tr: 0 kelime, doğru kayıt 0.1 sn
farkla bulundu ama örtüşme %0) doğru sözün reddedilmemesi için. Söz bulununca
dili DeepSeek kontrol eder ve gerekirse Whisper doğru dille yeniden dinler.

LRCLIB'de kim hangi bölümü söylüyor bilgisi yok. Solistler etiketsiz sözde
ses tınısından bulunur (kio/voices.py).
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .align import FILENAME, _norm
from .transcribe import NO_SPACE_LANGS

API = "https://lrclib.net/api/search"
UA = "KaraokeIO/0.1 (kisisel aile karaoke araci)"
RESULT = "lyrics.fetch.json"
MIN_OVERLAP = 0.35     # sözlerin en az bu kadarı Whisper'ın duyduklarında geçmeli
MAX_DURATION_DIFF = 20.0
MAX_META_DIFF = 2.0    # künye yolu: kesilmiş meme klibi bu kadar tutmaz
TRIES = 4

NOISE = re.compile(
    r"\((?:official|lyrics?|audio|video|hd|hq|4k|remaster)[^)]*\)|\[[^\]]*\]|"
    r"\b(?:official\s+(?:music\s+)?video|music\s+video|lyrics?\s+video|lyrics?|"
    r"y2mate\.is|hd|hq)\b",
    re.IGNORECASE)
FEAT = re.compile(r"\s+(?:ft\.?|feat\.?|featuring)\s+.*$", re.IGNORECASE)


def _get(params: dict) -> list[dict]:
    """LRCLIB araması; meşgulse (503/429) bekleyip yeniden dener."""
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(TRIES):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            if err.code not in (429, 500, 502, 503, 504):
                raise
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(2 ** (attempt + 1))
    return []


def queries(title: str) -> list[str]:
    """Temizlenmiş başlıktan aramalar: tam, sadece şarkı, sadece sanatçı."""
    clean = NOISE.sub(" ", title)
    clean = re.sub(r"[^\w\s\-'&]", " ", clean)
    clean = re.sub(r"\s+", " ", clean).strip(" -")
    out = [FEAT.sub("", clean)]
    if " - " in clean:
        artist, track = (FEAT.sub("", p.strip()) for p in clean.split(" - ", 1))
        out += [track, artist]
        # İndirilen dosya adında Türkçe harfler düşmüş olabiliyor ("Can Krklar"
        # = "Can Kırıkları"). Sanatçı + şarkı adının tek tek kelimeleri: sağlam
        # kalan kelime ("Can") doğru şarkıyı buluyor. Arama Ş/S ayırmıyor.
        out += [f"{artist} {w}" for w in track.split() if len(w) >= 3][:3]
    seen, uniq = set(), []
    for q in out:
        if q and q.lower() not in seen:
            seen.add(q.lower())
            uniq.append(q)
    return uniq


def _tokens(text: str, language: str) -> list[str]:
    if language in NO_SPACE_LANGS:   # boşluksuz dil: karakter karakter
        return [c for c in text if c.strip() and _norm(c)]
    return [t for t in (_norm(w) for w in text.split()) if t]


def overlap(lyrics: str, heard: set[str], language: str) -> float:
    """Söz kelimelerinin Whisper'ın duyduklarında geçen oranı."""
    toks = _tokens(lyrics, language)
    return sum(t in heard for t in toks) / len(toks) if toks else 0.0


def _all_in(name: str, title_norm: set[str]) -> bool:
    """Adın (parantez içleri hariç) bütün kelimeleri başlıkta geçiyor mu."""
    toks = [t for t in (_norm(w) for w in re.sub(r"\([^)]*\)", " ", name).split()) if t]
    return bool(toks) and all(t in title_norm for t in toks)


def fetch(song_dir: Path, title: str, words: list[dict], duration: float,
          language: str, force: bool = False) -> bool:
    """Bulursa lyrics.source.txt yazar ve True döner. Her denemenin kaydı
    lyrics.fetch.json'da; bulunamadıysa her çalıştırmada tekrar sorulmaz."""
    record_path = song_dir / RESULT
    if record_path.exists() and not force:
        record = json.loads(record_path.read_text(encoding="utf-8"))
        print(f"  atlandı: söz araması daha önce yapıldı "
              f"({'bulundu' if record.get('chosen') else 'bulunamadı'})")
        return False

    heard = {t for w in words for t in _tokens(w["text"], language)}
    seen: dict[int, dict] = {}
    for q in queries(title):
        for item in _get({"q": q}):
            if item.get("id") not in seen and item.get("plainLyrics") and not item.get("instrumental"):
                seen[item["id"]] = item
        time.sleep(1)   # nazik ol: ücretsiz, tek sunuculu bir hizmet

    title_norm = " ".join(_norm(w) for w in title.split())
    title_words = set(title_norm.split())
    scored = []
    for item in seen.values():
        ov = overlap(item["plainLyrics"], heard, language)
        diff = abs((item.get("duration") or 0) - duration)
        # sanatçı adı başlıkta geçiyorsa küçük pay: aynı sözün "Somebody" diye
        # yüklenmiş kopyası yerine Gotye'nin kendi kaydı seçilsin
        artist_hit = all(_norm(w) in title_norm for w in item["artistName"].split()[:1])
        meta = (diff <= MAX_META_DIFF and _all_in(item["artistName"], title_words)
                and _all_in(item["trackName"], title_words))
        heard_ok = ov >= MIN_OVERLAP and diff <= MAX_DURATION_DIFF
        scored.append({"id": item["id"], "artist": item["artistName"], "track": item["trackName"],
                       "duration": item.get("duration"), "overlap": round(ov, 3),
                       "duration_diff": round(diff, 1), "artist_in_title": artist_hit,
                       "ok": heard_ok or meta,
                       "by": "örtüşme" if heard_ok else ("künye" if meta else None)})
    scored.sort(key=lambda s: (s["ok"], s["by"] == "örtüşme",
                               s["overlap"] - 0.005 * s["duration_diff"]
                               + 0.03 * s["artist_in_title"]), reverse=True)
    chosen = scored[0] if scored and scored[0]["ok"] else None

    record = {"queries": queries(title), "candidates": scored[:15], "chosen": chosen}
    if chosen:
        item = seen[chosen["id"]]
        record["synced"] = item.get("syncedLyrics")
        header = [f"# Kaynak: LRCLIB #{item['id']} — {item['artistName']} — {item['trackName']} "
                  f"({item.get('duration')} sn), örtüşme %{chosen['overlap'] * 100:.0f}"
                  + (" (künyeyle seçildi)" if chosen["by"] == "künye" else ""),
                  "# Solist etiketi yok; [Ad] satırları elle eklenebilir"]
        body = [ln.rstrip() for ln in item["plainLyrics"].replace("\r", "").split("\n")]
        (song_dir / FILENAME).write_text("\n".join(header + body).rstrip() + "\n", encoding="utf-8")
    record_path.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
    return chosen is not None


def describe(song_dir: Path) -> str:
    record = json.loads((song_dir / RESULT).read_text(encoding="utf-8"))
    c = record.get("chosen")
    if not c:
        best = record["candidates"][0] if record["candidates"] else None
        return ("bulunamadı" + (f" (en yakın: {best['artist']} — {best['track']}, "
                                f"örtüşme %{best['overlap'] * 100:.0f}, süre farkı {best['duration_diff']} sn)"
                                if best else " (aday yok)"))
    how = ", künyeyle: ad ve süre tuttu" if c.get("by") == "künye" else ""
    return (f"{c['artist']} — {c['track']} ({c['duration']} sn, örtüşme %{c['overlap'] * 100:.0f}{how})")
