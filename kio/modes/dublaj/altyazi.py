"""Dublaj altyazısı: YouTube'un kendi altyazısını (yt-dlp json3) ekrana uygun satırlara çevirir.

Karar (2026-10-16, Emircan): altyazı YouTube'dan (müzikte önce LRCLIB sözleri); zorlamalı hizalama ağır
kaldı. 2026-11-04 (Emircan): ikisi de yoksa ayrılmış vokalden Whisper (whisper_cevir). İşçi altyazıyı ses
indirirken çeker (sunucu ve telefon YouTube'dan çekemiyor), bu modülle satırlara çevirip sunucuya yükler.
Latin olmayan yazı Latin harflerine çevrilir (Değişmez #1): "t" Latin, "o" asıl yazı (işçi: latinle).

YouTube otomatik altyazısında kelime başına başlangıç zamanı var, bitiş yok.
Bilinen kayma (Güldür Güldür ölçümü): duraklamadan önceki kelimeyi bir sonraki
kelimeden tam 1.00 sn önceye koyuyor ("çoğaltıyorum" 0:59.6 yerine 1:11.2).
Düzeltme: böyle tek kalmış kelime önceki kelimenin hemen arkasına alınır
(zorlamalı hizalamayla sınandı: en büyük kayma 16.2 → 3.8 sn, p95 1.26 → 0.28 sn).
Yükleyicinin yazdığı altyazıda kelime zamanı yoktur; satır zamanları olduğu gibi kullanılır.

Çıktı (altyazi.json):
    {"v": 1, "kaynak": "youtube_auto"|"youtube_elle"|"lrclib"|"whisper", "dil": "tr", "muzik": bool,
     "satirlar": [{"s": 12.3, "e": 14.1, "t": "satır metni", "o": "asıl yazı", "k": [[12.3, "kelime"], ...]}]}
"""
from __future__ import annotations

import re

SURUM = 1
SATIR_ARA = 0.9        # kelimeler arası bu kadar boşluk → yeni satır
SATIR_HARF = 42        # bir satır en çok bu kadar harf
SATIR_SURE = 7.0       # bir satır en çok bu kadar sn ekranda
ETIKET = re.compile(r"^\[[^\]]*\]$")      # [Müzik], [Kahkaha], [ __ ] gibi
EN_COK_SATIR = 5000


def _kelime_suresi(k: str) -> float:
    return min(0.25 + 0.05 * len(k), 0.9)


def _kelimeler(data: dict) -> tuple[list[list], bool]:
    """json3 → [[başlangıç, kelime]], ve kelime zamanı var mı (otomatik altyazı)."""
    out, kelime_zamanli = [], False
    for ev in data.get("events") or []:
        t0 = (ev.get("tStartMs") or 0) / 1000
        for sg in ev.get("segs") or []:
            metin = (sg.get("utf8") or "").replace("\n", " ").strip()
            if not metin or ETIKET.match(metin):
                continue
            if "tOffsetMs" in sg:
                kelime_zamanli = True
            out.append([round(t0 + (sg.get("tOffsetMs") or 0) / 1000, 3), metin])
    out.sort(key=lambda x: x[0])
    return out, kelime_zamanli


def kaymayi_duzelt(k: list[list]) -> list[list]:
    """Sonrakinden tam 1.00 sn önce duran, öncekinden de uzak kalmış kelimeyi öne çeker."""
    for i in range(1, len(k) - 1):
        sonraki, onceki = k[i + 1][0] - k[i][0], k[i][0] - k[i - 1][0]
        if abs(sonraki - 1.0) < 0.015 and onceki > 0.8:
            k[i][0] = round(k[i - 1][0] + _kelime_suresi(k[i - 1][1]), 3)
    return k


def _otomatik_satirlar(k: list[list]) -> list[dict]:
    satirlar, cur = [], []
    for i, (t, w) in enumerate(k):
        if cur:
            metin = " ".join(x[1] for x in cur)
            if (t - cur[-1][0] > SATIR_ARA + _kelime_suresi(cur[-1][1]) or cur[-1][1][-1:] in ".?!…"
                    or len(metin) + 1 + len(w) > SATIR_HARF or t - cur[0][0] > SATIR_SURE):
                satirlar.append(cur)
                cur = []
        cur.append([t, w])
    if cur:
        satirlar.append(cur)
    out = []
    for j, s in enumerate(satirlar):
        bas = s[0][0]
        son = max(s[-1][0] + _kelime_suresi(s[-1][1]) + 0.3, bas + 0.5)
        if j + 1 < len(satirlar):
            son = min(son, satirlar[j + 1][0][0])
        out.append({"s": round(bas, 2), "e": round(max(son, bas + 0.1), 2),
                    "t": " ".join(x[1] for x in s), "k": [[round(t, 2), w] for t, w in s]})
    return out


def _elle_satirlar(data: dict) -> list[dict]:
    out = []
    for ev in data.get("events") or []:
        metin = " ".join((sg.get("utf8") or "") for sg in ev.get("segs") or []).replace("\n", " ")
        metin = re.sub(r"\s+", " ", metin).strip()
        if not metin or ETIKET.match(metin):
            continue
        s = (ev.get("tStartMs") or 0) / 1000
        e = s + (ev.get("dDurationMs") or 2000) / 1000
        out.append({"s": round(s, 2), "e": round(e, 2), "t": metin})
    return out


def json3_cevir(data: dict, dil: str, muzik: bool, elle: bool) -> dict:
    """yt-dlp'nin indirdiği json3 → altyazi.json gövdesi."""
    if elle:
        satirlar = _elle_satirlar(data)
    else:
        k, zamanli = _kelimeler(data)
        satirlar = _otomatik_satirlar(kaymayi_duzelt(k)) if zamanli else _elle_satirlar(data)
    return {"v": SURUM, "kaynak": "youtube_elle" if elle else "youtube_auto", "dil": dil,
            "muzik": bool(muzik), "satirlar": satirlar[:EN_COK_SATIR]}


def muzik_isareti(info: dict) -> bool:
    """Kapı 1–2 (2026-10-16, Emircan onayı): YouTube kategorisi "Music" ya da yt-dlp bilgisinde
    sanatçı + şarkı adı (YouTube Music parçalarında hep var: YouTube videoyu şarkı olarak tanıyor)."""
    return "Music" in (info.get("categories") or []) or bool(info.get("artist") and info.get("track"))


def lrclib_sorulsun(info: dict) -> bool:
    """Kapı 3 için LRCLIB'e sorulur mu: müzik işareti varsa ya da başlık "Sanatçı - Şarkı" biçimindeyse
    (kategoriden bağımsız). Eşleşme ancak süre ±3 sn tutarsa kabul edilir (işçideki sozler())."""
    return muzik_isareti(info) or " - " in (info.get("title") or "")


LRC_SATIR = re.compile(r"^\[(\d+):(\d+(?:\.\d+)?)\](.*)$")


def lrc_cevir(lrc: str) -> dict:
    """LRCLIB'in zamanlı sözleri ("[mm:ss.xx] satır") → altyazi.json gövdesi (müzik).
    YouTube Music'teki "Şarkı sözleri" YouTube altyazısı değildir; resmi parçaların çoğunda
    altyazı yoktur (2026-10-16, "Chicago"). Boş zaman satırı ("[01:20.00]") arayı işaretler."""
    zaman = []
    for satir in (lrc or "").splitlines():
        m = LRC_SATIR.match(satir.strip())
        if m:
            zaman.append((int(m.group(1)) * 60 + float(m.group(2)), m.group(3).strip()))
    zaman.sort(key=lambda x: x[0])
    out = []
    for i, (s, t) in enumerate(zaman):
        if not t or ETIKET.match(t):
            continue
        sonraki = zaman[i + 1][0] if i + 1 < len(zaman) else s + 6
        out.append({"s": round(s, 2), "e": round(max(min(sonraki, s + SATIR_SURE), s + 0.3), 2), "t": t})
    return {"v": SURUM, "kaynak": "lrclib", "dil": "", "muzik": True, "satirlar": out[:EN_COK_SATIR]}


ZAMAN = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})\s*-->\s*(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})")
ETIKET_HTML = re.compile(r"<[^>]*>|\{[^}]*\}")


def srt_vtt_cevir(metin: str, muzik: bool = False) -> dict:
    """Kullanıcının yüklediği .srt / .vtt → altyazi.json gövdesi (kaynak "dosya"). Satırdaki <i>, {\\an8} gibi
    biçimler atılır; zaman satırı olmayan bloklar (VTT başlığı, NOTE, numaralar) yok sayılır."""
    def sn(h, m, s, ms):
        return int(h or 0) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000
    out, blok = [], None
    for satir in (metin or "").replace("\ufeff", "").splitlines() + [""]:
        z = ZAMAN.search(satir)
        if z:
            blok = {"s": sn(*z.groups()[:4]), "e": sn(*z.groups()[4:]), "t": []}
        elif not satir.strip():
            if blok and blok["t"]:
                t = " ".join(blok["t"]).strip()
                if t and not ETIKET.match(t):
                    out.append({"s": round(blok["s"], 2), "e": round(max(blok["e"], blok["s"] + 0.3), 2), "t": t})
            blok = None
        elif blok is not None:
            blok["t"].append(ETIKET_HTML.sub("", satir).strip())
    if not out:
        raise ValueError("altyazı dosyasında zamanlı satır yok")
    out.sort(key=lambda x: x["s"])
    return {"v": SURUM, "kaynak": "dosya", "dil": "", "muzik": muzik, "satirlar": out[:EN_COK_SATIR]}


# Whisper dili adıyla verir (Replicate) ya da kodla (faster-whisper)
WHISPER_DIL = {"afrikaans": "af", "arabic": "ar", "azerbaijani": "az", "bulgarian": "bg", "chinese": "zh", "croatian": "hr",
               "czech": "cs", "danish": "da", "dutch": "nl", "english": "en", "finnish": "fi", "french": "fr", "german": "de",
               "greek": "el", "hebrew": "he", "hindi": "hi", "hungarian": "hu", "indonesian": "id", "italian": "it",
               "japanese": "ja", "kazakh": "kk", "korean": "ko", "latin": "la", "persian": "fa", "polish": "pl",
               "portuguese": "pt", "romanian": "ro", "russian": "ru", "serbian": "sr", "spanish": "es", "swedish": "sv",
               "thai": "th", "turkish": "tr", "ukrainian": "uk", "vietnamese": "vi"}
WHISPER_LOGPROB = -1.2      # ortalaması bundan düşük segment uydurma sayılır
# sıkışma oranı bundan yüksek = kendini döngüye sokmuş metin. Whisper'ın kendi 2.4'ü olmaz: değer satırın değil pencerenin,
# nakarat doğal olarak yüksek (Rick Astley: 2.41–2.99'da 16 doğru satır atılıyordu)
WHISPER_SIKISMA = 4.0
WHISPER_SATIR = 10.0        # bir satır en çok bu kadar sn ekranda
WHISPER_HARF_SN = 0.12      # söylenen harf başına en az bu kadar sn (hızlı konuşma ~8 harf / sn)


def whisper_cevir(cikti: dict, muzik: bool, sesli: list[tuple[float, float]] | None = None) -> dict:
    """Whisper çıktısı → altyazi.json gövdesi. sesli: vokalde ses olan aralıklar. Whisper satırın başını sessizliğin
    başına koyabiliyor (Rick Astley: ilk satır 0.0–21.9), sessizde de uydurabiliyor: satır ses olan yere kırpılır,
    sesle hiç kesişmeyen satır atılır. Satır birkaç ses bloğuna yayıldıysa başı, metnin sığdığı son bloklara alınır
    (vokalde 8. sn'de sızıntı vardı, söz 18.8'de). no_speech_prob kullanılmaz: vokal parçasında doğru satırda da yüksek (41/57)."""
    out = []
    for g in cikti.get("segments") or []:
        t = str(g.get("text") or "").strip()
        s, e = float(g.get("start") or 0), float(g.get("end") or 0)
        if (not t or ETIKET.match(t) or e <= s or float(g.get("avg_logprob") or 0) < WHISPER_LOGPROB
                or float(g.get("compression_ratio") or 0) > WHISPER_SIKISMA):
            continue
        if sesli is not None:
            kesisen = [(a, b) for a, b in sesli if b > s and a < e]
            if not kesisen:
                continue
            gerek, top, bas = WHISPER_HARF_SN * len(t), 0.0, s
            for a, b in reversed(kesisen):
                top, bas = top + min(b, e) - max(a, s), a
                if top >= gerek:
                    break
            s, e = max(s, bas), min(e, kesisen[-1][1])
        out.append({"s": round(s, 2), "e": round(max(min(e, s + WHISPER_SATIR), s + 0.3), 2), "t": t})
    dil = str(cikti.get("detected_language") or "").lower()
    return {"v": SURUM, "kaynak": "whisper", "dil": WHISPER_DIL.get(dil, dil if len(dil) <= 3 else ""), "muzik": muzik,
            "satirlar": out[:EN_COK_SATIR]}


def yazi_dili(metin: str) -> str:
    """Metin Latin dışı bir yazıyla mı yazılmış: "ja" | "zh" | "ko" | "ru" | "ar" | "" (Latin ya da bilinmeyen). Dil
    etiketine değil yazıya bakar: YouTube etiketi yanlış olabiliyor, LRCLIB'de hiç yok. Latin harf çoğunluktaysa "".
    Kana bir kez geçiyorsa ja (Japoncada Çince karakter de var)."""
    say = {"latin": 0, "han": 0, "kana": 0, "ko": 0, "ru": 0, "ar": 0}
    for c in metin:
        n = ord(c)
        if c.isascii():
            say["latin"] += c.isalpha()
        elif 0x00C0 <= n <= 0x024F:
            say["latin"] += 1
        elif 0x3040 <= n <= 0x30FF:
            say["kana"] += 1
        elif 0x4E00 <= n <= 0x9FFF or 0x3400 <= n <= 0x4DBF:
            say["han"] += 1
        elif 0xAC00 <= n <= 0xD7AF or 0x1100 <= n <= 0x11FF:
            say["ko"] += 1
        elif 0x0400 <= n <= 0x04FF:
            say["ru"] += 1
        elif 0x0600 <= n <= 0x06FF:
            say["ar"] += 1
    if say["latin"] >= sum(say.values()) - say["latin"]:      # Latin çoğunlukta (ya da hiç harf yok)
        return ""
    if say["kana"]:
        return "ja"
    if say["han"]:
        return "zh"
    return max(("ko", "ru", "ar"), key=lambda k: say[k])


def dogrula(d: dict) -> dict:
    """Sunucu tarafı: işçiden gelen gövdeyi sınırlar ve temizler; bozuksa ValueError."""
    if not isinstance(d, dict) or not isinstance(d.get("satirlar"), list):
        raise ValueError("satirlar yok")
    satirlar = []
    for x in d["satirlar"][:EN_COK_SATIR]:
        s, e, t = float(x["s"]), float(x["e"]), str(x["t"])[:300]
        if not (0 <= s < 36000 and s <= e):
            raise ValueError("zaman bozuk")
        satir = {"s": round(s, 2), "e": round(e, 2), "t": t}
        if x.get("o"):
            satir["o"] = str(x["o"])[:300]
        if isinstance(x.get("k"), list):
            satir["k"] = [[round(float(a), 2), str(b)[:60]] for a, b in x["k"][:80]]
        satirlar.append(satir)
    return {"v": int(d.get("v", 1)), "kaynak": str(d.get("kaynak", ""))[:20], "dil": str(d.get("dil", ""))[:12],
            "muzik": bool(d.get("muzik")), "satirlar": satirlar}


def iz_sec(info: dict) -> tuple[str, bool] | None:
    """yt-dlp bilgisinden altyazı izi: (dil kodu, elle mi). Önce yükleyicinin orijinal dildeki
    altyazısı, sonra otomatik altyazının orijinal dili ("xx-orig"). Çeviri izleri alınmaz (429 riski)."""
    oto = info.get("automatic_captions") or {}
    elle = info.get("subtitles") or {}
    orijinal = next((k[:-5] for k in oto if k.endswith("-orig")), None) or info.get("language") or None
    adaylar = [orijinal] if orijinal else []
    adaylar += [d for d in ("tr", "en") if d not in adaylar]
    for dil in adaylar:
        uygun = [k for k in elle if k == dil or k.startswith(dil + "-")]
        if uygun:
            return uygun[0], True
    if orijinal:
        for k in (f"{orijinal}-orig", orijinal):
            if k in oto:
                return k, False
    return None
