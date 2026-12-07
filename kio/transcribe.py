"""faster-whisper ile otomatik söz çıkarma, kelime bazlı zamanlama.

Whisper miks üzerinde değil, ayrılmış vokal stem'i üzerinde çalışıyor —
enstrümanlar gittiği için doğruluk belirgin şekilde artıyor.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
import re
from functools import lru_cache
from pathlib import Path

# Whisper'ın YouTube altyazı verisinden öğrendiği kalıplar: enstrümantal
# bölümlerde bunları uyduruyor ve no_speech_prob onları yakalamıyor
# (ölçülen örnek: "Altyazı M.K." ns=0.24 ile geçti). "Allah'a emanet olun" ve
# tek başına "MÜZİK", rock şarkılarında vokal kanalına sızan gitarda çıktı.
HALLUCINATION = re.compile(
    r"^(altyaz[ıi]|abone ol|bu videoyu|amara\.org|subtitles? by|"
    r"transcription by|thanks for watching|izlediğiniz için|allah'?a emanet ol|"
    # Whisper'ın altyazı veri setinden ezberlediği künyeler (Boss Music'te müzik
    # bölümünü "Субтитры подогнал «Симон»" diye yazdı)
    r"субтитры|редактор субтитров|продолжение следует|"
    r"ご視聴ありがとうございました|チャンネル登録|字幕|请不吝点赞|"
    r"\W*m[üu]z[iİı]k\W*$)",
    re.IGNORECASE,
)

MAX_CHARS = 38        # bir altyazı satırına sığdıracağımız kabaca karakter
MAX_WORDS = 9
LINE_GAP = 0.9        # bu kadar sessizlikten sonra yeni satır
SEGMENT_GAP = 2.5     # bu kadar ara = yeni bölüm (oyunda kişi başına dağıtım birimi)

# Kelimeleri boşlukla ayırmayan diller: Whisper bunlarda karakter karakter
# "kelime" döndürüyor, boşlukla birleştirince "遗 忘 遗 忘" çıkıyor.
NO_SPACE_LANGS = {"zh", "yue", "ja", "th", "lo", "my", "km", "bo"}
CJK_MAX_CHARS = 16    # bir CJK karakteri ~2 Latin harfi genişliğinde


def joiner(language: str) -> str:
    return "" if language in NO_SPACE_LANGS else " "


def _latin_edge(ch: str) -> bool:
    return ch.isascii() and ch.isalnum()


def word_gap(prev: str, nxt: str, sep: str) -> str:
    """İki kelime arası. Boşluksuz dillerde (ja/zh) bile iki Latin kelime
    arasına boşluk girer: yoksa "I wish I were" → "IwishIwere" oluyordu."""
    if sep or not prev or not nxt:
        return sep
    return " " if _latin_edge(prev[-1]) and _latin_edge(nxt[0]) else ""


def join_words(texts: list[str], sep: str) -> str:
    out = ""
    for text in texts:
        out += (word_gap(out, text, sep) if out else "") + text
    return out


HYPHEN_GAP = 0.3   # "sha" "-ha" arası bundan kısaysa tek kelimedir


def tidy_words(words: list[dict]) -> list[dict]:
    """Kelime listesini ekrana hazır hale getirir: zamana göre sıralı, üst üste
    binmeyen, tireyle bölünmüş parçaları birleşik.

    - Whisper "sha-ha-sha-ha-low"u "sha" "-ha" "-sha"… diye böler; hizalama ilk
      parçayı kaynak kelimeyle eşleyince kalanlar ayrı satır oluyordu (Shallow).
    - Onarım penceresinin kenarına taşan eski kelime yeni kelimelerle çakışabilir
      ("deep" 166.69–166.99, "watch" 166.74'te başlıyor). Önceki kelimenin sonu
      sonrakinin başına çekilir, sıra bozulmaz.
    """
    out: list[dict] = []
    for w in sorted(words, key=lambda w: w["start"]):
        text = w["text"].strip()
        if (out and text.startswith("-") and text[1:2].isalpha()
                and w["start"] - out[-1]["end"] < HYPHEN_GAP
                and out[-1]["text"][-1:].isalpha()):
            prev = out[-1]
            out[-1] = {**prev, "text": prev["text"] + text, "end": max(prev["end"], w["end"]),
                       "p": min(prev.get("p", 1.0), w.get("p", 1.0))}
            continue
        if out and w["start"] < out[-1]["end"]:
            out[-1] = {**out[-1], "end": max(out[-1]["start"], w["start"])}
        out.append(w)
    return out


def transcribe(vocals: Path, dest: Path, model_size: str = "large-v3",
               language: str = "tr", device: str = "cpu", force: bool = False,
               hint: str | None = None) -> dict:
    """hint: doğru sözler (lyrics.source.txt). Whisper'a her pencerede ipucu olarak
    verilir. Değişirse önbellekteki lyrics.json geçersiz sayılır."""
    hint_sha = hashlib.sha1(hint.encode("utf-8")).hexdigest()[:12] if hint else None
    if dest.exists() and not force:
        cached = json.loads(dest.read_text(encoding="utf-8"))
        if cached.get("hint_sha") == hint_sha:
            print("  atlandı: lyrics.json zaten var")
            return cached
        print("  söz ipucu değişti, Whisper yeniden çalışıyor")

    model = load_model(model_size, device)
    _seed()
    segments, info = model.transcribe(
        str(vocals),
        # "auto" → Whisper dili kendisi tespit etsin
        language=None if language == "auto" else language,
        **_options(hint),
    )

    # dil elle verildiyse Whisper tespit yapmaz, güven değeri anlamsız
    probability = None
    if language == "auto":
        language = info.language
        probability = round(info.language_probability, 3)
        print(f"  tespit edilen dil: {language} (%{info.language_probability * 100:.0f} güven)")

    words, dropped = collect_words(segments)
    lines = build_lines(words, joiner(language))
    data = {"language": language, "language_probability": probability,
            "model": model_size, "hint_sha": hint_sha, "lines": lines}
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  {len(words)} kelime, {len(lines)} satır"
          f"{f' ({dropped} segment elendi)' if dropped else ''}")
    return data


@lru_cache(maxsize=2)
def load_model(model_size: str, device: str):
    """Model bir kez yüklenir: onarım aşaması aynı modeli pencere pencere kullanır."""
    # CTranslate2 cuBLAS DLL'lerini kendi bulamıyor; torch import edilince
    # süreç içine yükleniyor ve CUDA çalışıyor. Bu import şart.
    import torch  # noqa: F401
    from faster_whisper import WhisperModel

    compute_type = "float16" if device == "cuda" else "int8"
    print(f"  model yükleniyor: {model_size} ({device}/{compute_type})")
    # Önce önbellekten: model inmişken de açılışta Hugging Face'e sorulan
    # güncelleme kontrolü ağ sorunlu olunca süreci dakikalarca takıyordu
    # (IPv6 bağlantısı SynSent'te kaldı). İnmemişse bir kez indirilir.
    try:
        return WhisperModel(model_size, device=device, compute_type=compute_type,
                            local_files_only=True)
    except Exception:
        return WhisperModel(model_size, device=device, compute_type=compute_type)


def listen(model, audio, lo: float, hi: float, language: str,
           hint: str | None = None) -> list[dict]:
    """Sesin [lo, hi) penceresini dinle. audio: 16 kHz mono dizi
    (faster_whisper.decode_audio). Kelime zamanları şarkıya göre mutlak."""
    clip = audio[int(lo * 16000):int(hi * 16000)]
    if len(clip) < 16000 * 0.3:
        return []
    _seed()
    segments, _ = model.transcribe(clip, language=language, **_options(hint))
    words, _ = collect_words(segments, offset=lo)
    return words


SEED = 0


def _seed() -> None:
    """İpucusuz dinlemede sıcaklık yedeği örnekleme yapar; tohum sabitlenmezse aynı
    klip her koşuda farklı çıkıyordu (Atma Türkü onarımı bir koşuda 79, sonrakinde
    60 kelime). Her Whisper çağrısından önce aynı tohum: örnekleme kalır, sonuç
    tekrarlanabilir olur."""
    import ctranslate2
    ctranslate2.set_random_seed(SEED)


def _options(hint: str | None) -> dict:
    return dict(
        word_timestamps=True,
        beam_size=5,
        # Bu üçü iki şarkılık ölçüm matrisiyle seçildi, varsayılan değil.
        # Kelime sayısı / ardışık tekrar (döngü), vad_filter hepsinde kapalı:
        #
        #                     Can Kırıkları (tr)   Lose Yourself (en)
        #   cond=F thresh=-        120 / 0             595 / 0
        #   cond=F thresh=2        129 / 0             796 / 0   ← seçilen
        #   cond=T thresh=-        137 / 2             140 / 96  ← çöküş
        #   cond=T thresh=2        106 / 6             801 / 1
        #
        # vad_filter=True şarkıyı kesiyor: VAD konuşma için ayarlı, uzayan
        # vokali sessizlik sanıyor. Can Kırıkları'nda tam şarkıda 0 kelime
        # verdi — ilk sürümün sıfır sonuç vermesinin tek sebebi buydu.
        #
        # condition_on_previous_text=True bağlam verip tek tek cümleleri
        # düzeltiyor ama modeli tekrar döngüsüne sokuyor: Lose Yourself'te
        # 101 segmentin 96'sı aynı metni tekrarladı. Kararlılık, cümle
        # kalitesinden önce gelir.
        condition_on_previous_text=False,
        vad_filter=False,
        hallucination_silence_threshold=2.0,
        hotwords=hint,
        # İpucu varken sıcaklık 0: Whisper her çalıştırmada aynı sonucu verir
        # (ölçüldü, iki çalıştırma birebir aynı). İpucusuzken sıcaklık yedeği
        # tekrar döngülerinden kurtarıyor, varsayılan kalıyor.
        **({"temperature": 0.0} if hint else {}),
    )


def collect_words(segments, offset: float = 0.0) -> tuple[list[dict], int]:
    """Segmentlerden kelimeler; sessizlik ve uydurma segmentleri atlanır."""
    words: list[dict] = []
    dropped = 0
    for seg in segments:
        if seg.no_speech_prob > 0.8 or HALLUCINATION.match(seg.text.strip()):
            dropped += 1
            continue
        for w in seg.words or []:
            text = w.word.strip()
            if not text:
                continue
            words.append({
                "text": text,
                "start": round(w.start + offset, 3),
                "end": round(w.end + offset, 3),
                "p": round(w.probability, 3),
            })
    return words, dropped


def _balanced(group: list[dict], sep: str, max_chars: int, max_words: int) -> list[list[dict]]:
    """Uzun satırı eşit uzunlukta parçalara böl: 38'de kesince "together" gibi
    tek kelimelik yetim satırlar kalıyordu."""
    sizes = [len(w["text"]) + len(sep) for w in group]
    total = sum(sizes)
    n = max(math.ceil(total / max_chars), math.ceil(len(group) / max_words))
    if n <= 1:
        return [group]
    cum = list(itertools.accumulate(sizes))
    cuts, last = [], 0
    for k in range(1, n):
        # k. parça sınırı: birikimli uzunluğu k/n'e en yakın kelime sonu
        at = min(range(last + 1, len(group) - (n - k) + 1),
                 key=lambda i: abs(cum[i - 1] - total * k / n))
        cuts.append(at)
        last = at
    bounds = [0, *cuts, len(group)]
    return [group[a:b] for a, b in zip(bounds, bounds[1:])]


def build_lines(words: list[dict], sep: str = " ", line_chars: int | None = None) -> list[dict]:
    max_chars, max_words = (MAX_CHARS, MAX_WORDS) if sep else (CJK_MAX_CHARS, CJK_MAX_CHARS)
    if line_chars:  # dar/dikey ekran: subtitles.layout satırı kısalttı
        max_chars = min(max_chars, line_chars)
    groups: list[list[dict]] = []
    for word in words:
        # şarkıcı değişince yeni satır: bir satır tek renk grubuna ait olmalı.
        # "line" kaynak sözlerin (lyrics.source.txt) satır numarası: orijinal
        # satır yapısı korunsun
        if (groups and word["start"] - groups[-1][-1]["end"] <= LINE_GAP
                and word.get("singers") == groups[-1][-1].get("singers")
                and word.get("line") == groups[-1][-1].get("line")):
            groups[-1].append(word)
        else:
            groups.append([word])

    lines: list[dict] = []
    for group in groups:
        for part in _balanced(group, sep, max_chars, max_words):
            line = {
                "start": part[0]["start"],
                "end": part[-1]["end"],
                "text": join_words([w["text"] for w in part], sep),
                "words": part,
            }
            if "singers" in part[0]:
                line["singers"] = part[0]["singers"]
            lines.append(line)
    return lines


def build_segments(lines: list[dict]) -> list[dict]:
    """Uzun enstrümantal boşluklara göre bölümle — oyunda oyuncu başına verilecek parça."""
    segments: list[dict] = []
    bucket: list[int] = []

    def flush() -> None:
        if not bucket:
            return
        first, last = lines[bucket[0]], lines[bucket[-1]]
        segments.append({
            "id": f"s{len(segments) + 1}",
            "label": f"Bölüm {len(segments) + 1}",
            "start": first["start"],
            "end": last["end"],
            "lines": list(bucket),
        })
        bucket.clear()

    for i, line in enumerate(lines):
        if bucket and line["start"] - lines[bucket[-1]]["end"] > SEGMENT_GAP:
            flush()
        bucket.append(i)
    flush()
    return segments
