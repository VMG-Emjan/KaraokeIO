#!/usr/bin/env python
"""DeepSeek istemlerinin testi: her istem için mutlu yol, kenar durum, hata durumu.

    python tools/test_prompts.py

DEEPSEEK_API_KEY gerekir (ortam ya da .env). Önbellek kullanılmaz; istem ya
da model değişince buradan kontrol edilir.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

from kio import llm  # noqa: E402


def latin_only(words: list[list[str]]) -> bool:
    return all(ch.isascii() for line in words for w in line for ch in w)


CASES = [
    ("arabic_latin: mutlu yol (Mısır lehçesi meme)",
     lambda: llm.arabic_latin(None, [["حمود", "حمود", "حبيبي"], ["قوم", "من", "النوم"]]),
     lambda r: r is not None and latin_only(r) and r[0][2].startswith("hab")),
    ("arabic_latin: kenar — Arapça içinde İngilizce ve rakam",
     lambda: llm.arabic_latin(None, [["baby", "يا", "حبيبي", "2024"]]),
     lambda r: r is not None and r[0][0] == "baby" and r[0][3] == "2024" and latin_only(r)),
    ("arabic_latin: hata — kelime sayısı korunmalı (tek harfli ve uzun kelime)",
     lambda: llm.arabic_latin(None, [["و", "المستشفيات", "ل"]]),
     lambda r: r is not None and len(r[0]) == 3),
    ("lyrics_language: mutlu yol — İtalyanca (Herr Mannelig, Haggard)",
     lambda: llm.lyrics_language(None, "All'alba, prima che sorgesse il sole\nQuando gli uccelli cantavano"),
     lambda r: r == "it"),
    ("lyrics_language: kenar — Türkçe içinde İngilizce kelimeler",
     lambda: llm.lyrics_language(None, "Başladı countdown, sona kalan hero\nKöpürürsün blup, blub, blup\nBurası merkez Fight Kulüp"),
     lambda r: r == "tr"),
    ("lyrics_language: hata — anlamsız metin iki harfli kod dışı dönmemeli",
     lambda: llm.lyrics_language(None, "rejitaibarudo taiwarudo riidii"),
     lambda r: r is None or (len(r) == 2 and r.isalpha())),
]


def main() -> None:
    if not llm.available():
        raise SystemExit("DEEPSEEK_API_KEY yok (ortam değişkeni ya da proje kökünde .env).")
    failed = 0
    for name, run, check in CASES:
        result = run()
        ok = check(result)
        failed += not ok
        print(f"{'GEÇTİ' if ok else 'KALDI'}  {name}\n        {result}")
    print(f"\n{len(CASES) - failed}/{len(CASES)} geçti")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
