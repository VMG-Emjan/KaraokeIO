#!/usr/bin/env python
"""Dublaj altyazı çeviricisinin (kio/modes/dublaj/altyazi.py) sınaması; ağ ve şarkı gerekmez.

    python tools/test_altyazi.py

Sınanan: otomatik altyazıda kelime zamanları → satırlar; LRCLIB zamanlı sözleri (LRC); bilinen YouTube kayması
(duraklamadan önceki kelime sonrakinden tam 1.00 sn önce) düzeltilir; [Müzik]
gibi etiketler atılır; yükleyici altyazısında satır zamanları korunur; iz seçimi
(önce elle, sonra "-orig"); sunucu doğrulaması bozuk gövdeyi reddeder.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
_spec = importlib.util.spec_from_file_location("altyazi", ROOT / "kio" / "modes" / "dublaj" / "altyazi.py")
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)


def oto(kelimeler: list[tuple[float, str]]) -> dict:
    """Kelimeleri YouTube json3 biçimine koyar (her olay bir satır başı, kelime tOffsetMs ile)."""
    return {"events": [{"tStartMs": int(kelimeler[0][0] * 1000),
                        "segs": [{"utf8": w, "tOffsetMs": int((t - kelimeler[0][0]) * 1000)} for t, w in kelimeler]}]}


def main() -> None:
    # 1) kayma: "çoğaltıyorum." duraklamadan sonra 11 sn ileriye konmuş (sonrakinden tam 1.00 sn önce)
    d = oto([(59.0, "Her"), (59.3, "gece"), (59.6, "sizi"), (71.2, "çoğaltıyorum."), (72.2, "Sizi"), (72.5, "dinlene"),
             (73.0, "[Kahkaha]"), (73.4, "çoğaltıyorum"), (73.9, "hocam.")])
    out = A.json3_cevir(d, "tr", False, False)
    S = out["satirlar"]
    k = {w: t for s in S for t, w in s["k"]}
    assert out["kaynak"] == "youtube_auto" and not out["muzik"]
    assert abs(k["çoğaltıyorum."] - 59.6 - (0.25 + 0.05 * 4)) < 0.01, k["çoğaltıyorum."]
    assert S[0]["t"] == "Her gece sizi çoğaltıyorum.", S[0]["t"]
    assert all("[" not in s["t"] for s in S), "etiket atılmadı"
    assert S[1]["t"] == "Sizi dinlene çoğaltıyorum hocam.", S[1]["t"]
    assert all(a["e"] <= b["s"] for a, b in zip(S, S[1:])), "satırlar üst üste"
    print(f"otomatik: {len(S)} satır, kayma düzeltildi (çoğaltıyorum. 71.2 → {k['çoğaltıyorum.']:.2f})")

    # 2) uzun satır harf sınırında bölünür
    uzun = oto([(i * 0.4, f"kelime{i}") for i in range(20)])
    S = A.json3_cevir(uzun, "tr", True, False)["satirlar"]
    assert len(S) > 2 and all(len(s["t"]) <= A.SATIR_HARF for s in S), [len(s["t"]) for s in S]
    print(f"uzun satır: {len(S)} satıra bölündü (en çok {A.SATIR_HARF} harf), müzik={A.json3_cevir(uzun, 'tr', True, False)['muzik']}")

    # 3) yükleyici altyazısı: satır zamanları olduğu gibi, \n birleşir, etiket satırı atılır
    elle = {"events": [{"tStartMs": 1000, "dDurationMs": 2500, "segs": [{"utf8": "Merhaba\nhocam"}]},
                       {"tStartMs": 4000, "dDurationMs": 1500, "segs": [{"utf8": "[Müzik]"}]},
                       {"tStartMs": 6000, "dDurationMs": 2000, "segs": [{"utf8": "Sen kimsin?"}]}]}
    out = A.json3_cevir(elle, "tr", False, True)
    assert out["kaynak"] == "youtube_elle"
    assert [(s["s"], s["e"], s["t"]) for s in out["satirlar"]] == [(1.0, 3.5, "Merhaba hocam"), (6.0, 8.0, "Sen kimsin?")], out
    print("elle: satır zamanları korundu, etiket satırı atıldı")

    # 4) iz seçimi
    assert A.iz_sec({"automatic_captions": {"tr-orig": [], "tr": [], "de": []}, "subtitles": {}}) == ("tr-orig", False)
    assert A.iz_sec({"automatic_captions": {"en-orig": []}, "subtitles": {"en": [], "tr": []}}) == ("en", True)
    assert A.iz_sec({"automatic_captions": {}, "subtitles": {}, "language": "tr"}) is None
    print("iz seçimi: önce yükleyici (orijinal dil), sonra otomatik -orig; çeviri izleri yok")

    # 5) LRCLIB zamanlı sözleri: satır sonu = sonraki satır; boş zaman satırı ara; etiket atılır
    lrc = "[00:03.01]I met her on my way to chicago\n[00:06.42]Where she was all alone\n[00:09.42]\n[01:20.50][Müzik]\n[01:30.00]Son satır"
    out = A.lrc_cevir(lrc)
    assert out["kaynak"] == "lrclib" and out["muzik"] is True
    assert [(s["s"], s["e"], s["t"]) for s in out["satirlar"]] == [
        (3.01, 6.42, "I met her on my way to chicago"), (6.42, 9.42, "Where she was all alone"), (90.0, 96.0, "Son satır")], out
    print("LRCLIB: satırlar ve aralar doğru")

    # 6) müzik kapıları: 1) kategori "Music", 2) sanatçı + şarkı; 3) için LRCLIB'e "Sanatçı - Şarkı" başlıkta da sorulur
    assert A.muzik_isareti({"categories": ["Music"]}) and A.muzik_isareti({"artist": "Michael Jackson", "track": "Chicago"})
    assert not A.muzik_isareti({"categories": ["Comedy"], "title": "Sizi Dinlene Dinlene Çoğaltıyorum Hocam! - Güldür Güldür Show"})
    assert not A.muzik_isareti({"artist": "X"}), "yalnız sanatçı yetmez"
    assert A.lrclib_sorulsun({"categories": ["Entertainment"], "title": "Tarkan - Şımarık (Official Video)"})
    assert not A.lrclib_sorulsun({"categories": ["Comedy"], "title": "Güldür Güldür Show 312. Bölüm"})
    print("müzik kapıları: kategori / sanatçı + şarkı müzik sayar; 'Sanatçı - Şarkı' başlıkta LRCLIB'e sorulur")

    # 7) sunucu doğrulaması
    ok = A.dogrula({"satirlar": [{"s": 1, "e": 2, "t": "x" * 999, "k": [[1, "y"]]}], "muzik": 1})
    assert len(ok["satirlar"][0]["t"]) == 300 and ok["muzik"] is True
    for bozuk in ({}, {"satirlar": "x"}, {"satirlar": [{"s": 5, "e": 1, "t": "a"}]}, {"satirlar": [{"s": "a", "e": 1, "t": "a"}]}):
        try:
            A.dogrula(bozuk)
        except (ValueError, KeyError, TypeError):
            continue
        raise AssertionError(f"bozuk gövde kabul edildi: {bozuk}")
    print("doğrulama: bozuk gövdeler reddedildi")
    assert A.dogrula({"satirlar": [{"s": 1, "e": 2, "t": "oppa", "o": "오빠"}]})["satirlar"][0]["o"] == "오빠", "asıl yazı düştü"

    # 8) Whisper (ölçüler Rick Astley / Gangnam Style deneyinden)
    sesli = [(8.26, 9.27), (9.7, 13.7), (18.77, 22.18), (22.65, 158.0)]
    W = A.whisper_cevir({"detected_language": "english", "segments": [
        {"start": 0, "end": 21.9, "text": " We're no strangers to love", "avg_logprob": -0.46, "compression_ratio": 0.93},   # başı sessiz, sızıntılı
        {"start": 165.3, "end": 169.2, "text": "sessizde uydurma", "avg_logprob": -0.2, "compression_ratio": 1.0},           # sesle kesişmiyor
        {"start": 100, "end": 102, "text": "Never gonna give you up", "avg_logprob": -0.28, "compression_ratio": 2.99},      # nakarat: kalır
        {"start": 110, "end": 112, "text": "la la la", "avg_logprob": -0.3, "compression_ratio": 9.0},                       # döngü: atılır
        {"start": 120, "end": 122, "text": "gürültü", "avg_logprob": -2.0, "compression_ratio": 1.0},                        # düşük güven: atılır
        {"start": 130, "end": 131, "text": "[Music]", "avg_logprob": -0.2, "compression_ratio": 1.0}]}, True, sesli)
    assert W["kaynak"] == "whisper" and W["dil"] == "en" and W["muzik"] is True
    assert [x["t"] for x in W["satirlar"]] == ["We're no strangers to love", "Never gonna give you up"], W["satirlar"]
    assert W["satirlar"][0]["s"] == 18.77 and W["satirlar"][0]["e"] == 21.9, W["satirlar"][0]
    assert A.whisper_cevir({"detected_language": "tr", "segments": []}, False)["dil"] == "tr"
    print("Whisper: satır ses olan yere kırpıldı (0.0 → 18.77), sessizdeki / döngü / düşük güvenli satır atıldı, nakarat kaldı")

    # 9) yazı dili: etikete değil yazıya bakar
    for dil, metin in (("ko", "오빠 강남 스타일"), ("ru", "Я помню чудное мгновенье"), ("ja", "君の名は ありがとう"), ("zh", "我爱你中国"),
                       ("ar", "حبيبي يا نور العين"), ("", "We're no strangers"), ("", "Sana bir soru sorayım mı"), ("", "♪ ♪"),
                       ("", "Gangnam style 오빠")):
        assert A.yazi_dili(metin) == dil, (metin, A.yazi_dili(metin))
    print("yazı dili: Korece, Rusça, Japonca, Çince, Arapça ayrıldı; Latin çoğunluk (Türkçe harfler dahil) dokunulmaz")
    print("GEÇTİ")


if __name__ == "__main__":
    main()
