"""Latin olmayan yazıyı Latin harflerine çevirir.

    zh → pinyin (pypinyin)          ja → Hepburn (cutlet, bağlama bakar: は→wa, 日→hi)
    ko → Revised Romanization       ru → tablo (BGN/PCGN'ye yakın, işaretsiz)
    ar → harekesiz tablo: SADECE TABAN. Arapça yazıda kısa ünlüler yazılmaz,
         okunuş tahmin edilemez ("حمود" → "hmud", doğrusu "hammoud"). Faz 3'te
         DeepSeek ile hareke eklenecek.

lyrics.json orijinal yazıyla önbellekte kalır. Latin hali her çalıştırmada
ondan türetilir, böylece iki görünüm arasında geçmek için Whisper'ı yeniden
çalıştırmak gerekmez. Asıl yazı her kelimenin "orig" alanında durur.

Satırlar çeviriden SONRA bölünmeli (prepare.py bunu yapıyor). CJK satırı 16
karakterle sınırlı, aynı satır pinyin'de ~70 harfe çıkıp ekrandan taşıyor.
"""
from __future__ import annotations

import re
from functools import lru_cache

from .transcribe import joiner, word_gap

SUPPORTED = {"zh", "ja", "ko", "ru", "ar"}

PUNCT = str.maketrans({"，": ",", "。": ".", "？": "?", "！": "!", "、": ",",
                       "：": ":", "；": ";", "“": '"', "”": '"', "،": ",", "؟": "?"})
SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.?!:;])")

RU = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "zh",
      "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
      "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts",
      "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu",
      "я": "ya"}

AR = {"ا": "a", "أ": "a", "إ": "i", "آ": "aa", "ٱ": "a", "ب": "b", "ت": "t", "ث": "th",
      "ج": "j", "ح": "h", "خ": "kh", "د": "d", "ذ": "dh", "ر": "r", "ز": "z", "س": "s",
      "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "'", "غ": "gh", "ف": "f",
      "ق": "q", "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h", "ة": "a", "ى": "a",
      "ء": "'", "ؤ": "'", "ئ": "'", "ـ": "",
      # harekeler (yazılmışsa)
      "َ": "a", "ِ": "i", "ُ": "u", "ً": "an", "ٍ": "in",
      "ٌ": "un", "ْ": ""}
AR_SHADDA = "ّ"
AR_VOWEL_LETTERS = {"و": ("w", "u"), "ي": ("y", "i")}   # (ünsüz, ünlü) okunuşu


def can_romanize(language: str) -> bool:
    return language in SUPPORTED


def _pinyin(text: str) -> list[str]:
    from pypinyin import Style, lazy_pinyin

    # errors=list → Çince olmayan her karakter kendi öğesi olsun, 1:1 eşleşme bozulmasın
    return lazy_pinyin(text, style=Style.NORMAL, v_to_u=True, errors=lambda s: list(s))


def _join(src: str, parts: list[str]) -> str:
    """Heceleri boşlukla ayır ama Çince olmayan diziyi bitişik bırak.

    pypinyin Çince olmayan her karakteri ayrı öğe veriyor; hepsini boşlukla
    birleştirince "Super Idol" → "S u p e r I d o l", "105" → "1 0 5" oluyordu.
    """
    if len(parts) != len(src):
        return " ".join(p for p in parts if p.strip())
    tokens: list[str] = []
    run = False   # son token Çince olmayan bir dizinin devamı mı
    for ch, part in zip(src, parts):
        if not part.strip():
            run = False
        elif part != ch:          # çevrilen hece
            tokens.append(part)
            run = False
        elif run:
            tokens[-1] += part
        else:
            tokens.append(part)
            run = True
    return " ".join(tokens)


def _romanize_zh(words: list[dict], sources: list[str]) -> list[dict]:
    # Sözlerin tamamını tek seferde çevir: sesteş karakterlerde (都 dōu/dū,
    # 了 le/liǎo) pypinyin doğru okunuşu öbek sözlüğüyle bağlamdan seçiyor.
    whole = _pinyin("".join(sources))
    if len(whole) != sum(len(s) for s in sources):
        whole = None  # 1 karakter = 1 öğe varsayımı bozulduysa kelime kelime çevir

    out: list[dict] = []
    cursor = 0
    for word, src in zip(words, sources):
        if whole is not None:
            parts = whole[cursor:cursor + len(src)]
            cursor += len(src)
        else:
            parts = _pinyin(src)
        text = SPACE_BEFORE_PUNCT.sub(r"\1", _join(src, parts))
        if text:
            out.append({**word, "text": text, "orig": word["text"]})
    return out


@lru_cache(maxsize=1)
def _cutlet():
    import cutlet

    return cutlet.Cutlet()


def _ja_segments(text: str) -> list[tuple[int, str, bool]]:
    """(başladığı karakter, romaji, öncekine bitişik mi) listesi.

    Çekim ekleri (思い出し+た) ve noktalama öncekine bitişir: "omoidashita".
    """
    k = _cutlet()
    out: list[tuple[int, str, bool]] = []
    pos, prev_pos1 = 0, ""
    for tok in k.tagger(text):
        at = text.find(tok.surface, pos)
        if at < 0:
            continue
        pos = at + len(tok.surface)
        roma = k.romaji_word(tok)
        pos1 = tok.feature.pos1
        attach = (not roma.strip() or roma[0] in ",.?!:;"
                  or (pos1 in ("助動詞", "接尾辞") and prev_pos1 in ("動詞", "助動詞", "形容詞", "接尾辞")))
        out.append((at, roma, attach))
        prev_pos1 = pos1
    return out


def _romanize_ja(words: list[dict], sources: list[str]) -> list[dict]:
    """Whisper Japoncada kelimeyi karakter parçalarına bölüyor (人 / 類). Metnin
    tamamı cutlet'e verilir, çıkan her sözcük başladığı parçaya yazılır.
    Kendine sözcük düşmeyen parça öncekine katılır: zamanı da birleşir."""
    # Latin kelimeler arasındaki boşluk korunmalı, yoksa cutlet "IwishIwere"yi tek sözcük sanıyor
    text, starts = "", []
    for src in sources:
        if text and word_gap(text, src, "") == " ":
            text += " "
        starts.append(len(text))
        text += src
    segments = _ja_segments(text)
    out: list[dict] = []
    s = 0
    for word, src, start in zip(words, sources, starts):
        end = start + len(src)
        text, owns_head = "", False
        while s < len(segments) and segments[s][0] < end:
            _, roma, attach = segments[s]
            if not text:
                owns_head = not attach
                text = roma
            else:
                text += roma if attach else " " + roma
            s += 1
        if out and not owns_head:
            prev = out[-1]
            prev["text"] = SPACE_BEFORE_PUNCT.sub(r"\1", (prev["text"] + text).strip())
            prev["end"] = word["end"]
            prev["orig"] += word["text"]
        elif text.strip():
            out.append({**word, "text": text.strip(), "orig": word["text"]})
    return out


def _ru(word: str) -> str:
    out = []
    for ch in word:
        low = ch.lower()
        roma = RU.get(low)
        if roma is None:
            out.append(ch)
        else:
            out.append(roma.capitalize() if ch != low else roma)
    return "".join(out)


def _ar(word: str) -> str:
    """Harekesiz Arapça için kaba okunuş: و/ي ünsüzden sonra ünlü sayılır,
    kelime başı "ال" → "al-". Kısa ünlüler yazılmadığı için eksik kalır."""
    if word.startswith("ال") and len(word) > 3:
        return "al-" + _ar(word[2:])
    out: list[str] = []
    for i, ch in enumerate(word):
        if ch == AR_SHADDA and out:
            out.append(out[-1])
        elif ch in AR_VOWEL_LETTERS:
            consonant, vowel = AR_VOWEL_LETTERS[ch]
            out.append(vowel if i > 0 and word[i - 1] not in "اوي" else consonant)
        else:
            out.append(AR.get(ch, ch))
    return "".join(out)


@lru_cache(maxsize=1)
def _korean():
    from korean_romanizer.romanizer import Romanizer

    return lambda word: Romanizer(word).romanize()


def _per_word(words: list[dict], sources: list[str], convert) -> list[dict]:
    out = []
    for word, src in zip(words, sources):
        text = convert(src).strip()
        if text:
            out.append({**word, "text": text, "orig": word["text"]})
    return out


def _romanize_ar(words: list[dict], sources: list[str], song_dir) -> list[dict]:
    """DeepSeek varsa harekeli okunuş ("hammoud"), yoksa tablo ("hmud").

    Kelimeler satırlara (arada 0.9 sn'den uzun sessizlik) bölünüp gönderilir:
    bağlam okunuşu seçmeye yarıyor. Dönen kelime sayısı tutmazsa tablo."""
    from .llm import arabic_latin
    from .transcribe import LINE_GAP

    groups: list[list[int]] = []
    for i, w in enumerate(words):
        if not groups or w["start"] - words[groups[-1][-1]]["end"] > LINE_GAP:
            groups.append([])
        groups[-1].append(i)
    latin = arabic_latin(song_dir, [[sources[i] for i in g] for g in groups])
    if latin is None:
        return _per_word(words, sources, _ar)
    flat = [t for line in latin for t in line]
    return _per_word(words, flat, lambda t: t)


def romanize_words(words: list[dict], language: str, song_dir=None) -> list[dict]:
    """Kelime metnini Latin harflerine çevirir, asıl yazıyı "orig" alanında tutar."""
    sources = [w["text"].translate(PUNCT) for w in words]
    if language == "zh":
        return _romanize_zh(words, sources)
    if language == "ja":
        return _romanize_ja(words, sources)
    if language == "ar":
        return _romanize_ar(words, sources, song_dir)
    convert = _korean() if language == "ko" else _ru
    return _per_word(words, sources, convert)


def tidy_lines(lines: list[dict], language: str) -> None:
    """Latin satır metnindeki noktalama boşluğunu temizler, asıl yazıyı "orig"a koyar."""
    orig_sep = joiner(language)
    for line in lines:
        line["text"] = SPACE_BEFORE_PUNCT.sub(r"\1", line["text"])
        line["orig"] = orig_sep.join(w.get("orig", w["text"]) for w in line["words"])
