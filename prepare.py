#!/usr/bin/env python
"""KaraokeIO içerik hazırlama boru hattı.

    python prepare.py "https://www.youtube.com/watch?v=..."
    python prepare.py "C:/muzik/sarki.mp4" --whisper medium
    python prepare.py <hedef> --force transcribe      # sadece sözleri yeniden çıkar
    python prepare.py <hedef> --force all             # her şeyi baştan
    python prepare.py songs/<slug> --force render     # hazır klasörden yeniden üret
    python prepare.py uzun.mp4 --max-seconds 60        # sadece ilk dakika

Çıktı: songs/<slug>/ içinde source.*, instrumental.wav+mp3, vocals.wav,
lyrics.json, lyrics.ass, karaoke.mp4 ve hepsini bağlayan song.json.

Adımlar tamamlanan çıktıyı atlar; demucs yavaş olduğu için altyazıyla
oynarken her seferinde baştan ayırma yapmak zorunda kalmıyorsun.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

# adım başlıkları ffmpeg/demucs çıktısıyla aynı sırada görünsün; çıktı dosyaya
# yönlendirilince Windows cp1252 seçiyor ve Türkçe karakterde çöküyor
sys.stdout.reconfigure(line_buffering=True, encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

from kio import align, llm, lyrics_fetch, repair, singers, voices
from kio.download import acquire, source_file, trim
from kio.qa import make_qa, pick_moments
from kio.render import canvas_size, render
from kio.report import summary, write_report
from kio.romanize import can_romanize, romanize_words, tidy_lines
from kio.separate import extract_audio, separate, to_mp3
from kio.song import write_lyrics_txt, write_song
from kio.subtitles import layout, write_ass
from kio.transcribe import build_lines, build_segments, joiner, tidy_words, transcribe
from kio.util import media_info, pick_device, require

STEPS = ["separate", "transcribe", "lyrics", "repair", "render"]


def parse_force(raw: str) -> set[str]:
    raw = raw.strip()
    if not raw:
        return set()
    if raw == "all":
        return set(STEPS)
    forced = {s.strip() for s in raw.split(",") if s.strip()}
    unknown = forced - set(STEPS)
    if unknown:
        raise SystemExit(f"Bilinmeyen adım: {', '.join(sorted(unknown))}. "
                         f"Geçerli: {', '.join(STEPS)}, all")
    return forced


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Müzik videosunu karaoke varlıklarına çevirir.")
    ap.add_argument("target", help="YouTube linki ya da yerel dosya yolu")
    ap.add_argument("--songs", default="songs", help="çıktı kökü (varsayılan: songs)")
    ap.add_argument("--slug", default=None, help="klasör adını elle belirle")
    ap.add_argument("--lang", default="auto",
                    help="şarkı dili: auto (varsayılan, Whisper tahmin eder) ya da tr, en, ...")
    ap.add_argument("--demucs", default="htdemucs_ft",
                    help="htdemucs_ft (kaliteli/yavaş) | htdemucs (hızlı)")
    ap.add_argument("--whisper", default="large-v3", help="large-v3 | medium | small")
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--force", default="",
                    help=f"yeniden çalıştır: all ya da virgüllü liste ({', '.join(STEPS)})")
    ap.add_argument("--script", default="latin", choices=["latin", "orig"],
                    help="latin: Latin olmayan yazıyı çevir (zh, ja, ko, ru, ar), "
                         "orig: orijinal yazıyı koru (varsayılan: latin)")
    ap.add_argument("--max-seconds", type=float, default=None,
                    help="kaynak bundan uzunsa sadece ilk bu kadar saniyesini kullan")
    ap.add_argument("--no-fetch", action="store_true",
                    help="lyrics.source.txt yoksa sözleri webden (LRCLIB) arama")
    ap.add_argument("--no-render", action="store_true", help="karaoke.mp4 üretme")
    args = ap.parse_args()

    forced = parse_force(args.force)
    require("ffmpeg")
    require("ffprobe")
    device = pick_device(args.device)
    songs_root = Path(args.songs).resolve()
    started = time.time()

    print(f"\n[1/6] kaynak alınıyor  (cihaz: {device})")
    song_dir, slug, title = acquire(args.target, songs_root, args.slug)
    source = source_file(song_dir)
    duration, has_video, width, height = media_info(source)
    if args.max_seconds and duration > args.max_seconds + 0.5:
        print(f"  {duration:.1f}s → ilk {args.max_seconds:g}s kırpılıyor")
        trim(source, args.max_seconds)
        duration, has_video, width, height = media_info(source)
    print(f"  {title}\n  {duration:.1f}s · video={'var' if has_video else 'yok'} "
          f"{width}x{height}")

    print("\n[2/6] vokal ayrılıyor (demucs)")
    audio = extract_audio(source, song_dir / "audio.wav", force="separate" in forced)
    vocals, instrumental = separate(audio, song_dir, args.demucs, device,
                                    force="separate" in forced)
    to_mp3(instrumental, song_dir / "instrumental.mp3", force="separate" in forced)

    print("\n[3/6] sözler çıkarılıyor (whisper, vokal stem'i üzerinde)")
    known_lyrics = align.load_source(song_dir)
    if known_lyrics:
        print(f"  {align.FILENAME} bulundu: sözler Whisper'a ipucu olarak veriliyor")
    lyrics = transcribe(vocals, song_dir / "lyrics.json", args.whisper, args.lang,
                        device, force="transcribe" in forced,
                        hint=align.hint_text(known_lyrics) if known_lyrics else None)
    language = lyrics.get("language", "")

    # Kaynak söz yoksa webden ara. Doğru şarkı, Whisper'ın ipucusuz duyduklarıyla
    # örtüşmeden anlaşılır; bulunursa Whisper sözler ipucu verilerek yeniden
    # çalışır (Dursun Zaman'da ipucu 92 kelimeyi 151'e çıkarmıştı).
    if not known_lyrics and not args.no_fetch:
        heard = [w for line in lyrics["lines"] for w in line["words"]]
        if lyrics_fetch.fetch(song_dir, title, heard, duration, language,
                              force="lyrics" in forced):
            print(f"  sözler bulundu: {lyrics_fetch.describe(song_dir)}")
            known_lyrics = align.load_source(song_dir)
            lyrics = transcribe(vocals, song_dir / "lyrics.json", args.whisper, language,
                                device, hint=align.hint_text(known_lyrics))
        elif (song_dir / lyrics_fetch.RESULT).exists():
            print(f"  söz araması: {lyrics_fetch.describe(song_dir)}")

    # Whisper'ın seçtiği dil sözlerin diliyle tutmuyorsa sözlere güven: Herr
    # Mannelig'i Latince ve İtalyanca arasında gidip geldi, sözler İtalyanca.
    if known_lyrics and llm.available():
        text_lang = llm.lyrics_language(song_dir, "\n".join(" ".join(ln) for ln in known_lyrics))
        from faster_whisper.tokenizer import _LANGUAGE_CODES
        if text_lang and text_lang != language and text_lang in _LANGUAGE_CODES:
            print(f"  sözlerin dili {text_lang}, Whisper {language} seçmişti: {text_lang} ile yeniden")
            language = text_lang
            lyrics = transcribe(vocals, song_dir / "lyrics.json", args.whisper, language,
                                device, force=True, hint=align.hint_text(known_lyrics))

    # Satırlar her seferinde kelime listesinden yeniden kuruluyor: lyrics.json'da
    # bir kelimenin zamanı elle düzeltilince satır bölmesi de kendiliğinden uyar.
    words = sorted((w for line in lyrics["lines"] for w in line["words"]),
                   key=lambda w: w["start"])

    # Whisper'ın döngü, boşluk ve ipucu kopyası hatalarını pencere pencere onar.
    # Elle yazılmış singers.json'daki vokaliz parçaları söz sayılır, boşluk değil.
    manual_cast = singers.load(song_dir)
    sung = [(p["start"], p["end"]) for p in (manual_cast or {}).get("parts", []) if "text" in p]
    words, repaired = repair.run(song_dir, words, known_lyrics, vocals, duration, language,
                                 args.whisper, device,
                                 force=bool({"repair", "transcribe"} & forced), sung=sung)
    print(f"  onarım: {repair.summary(repaired)}")
    words = tidy_words(words)

    rep = None
    if known_lyrics:
        words, rep = align.align_words(words, known_lyrics, vocals, duration)
        print(f"  hizalama: {rep['matched']} kelime kaynakla eşleşti, "
              f"{rep['filled']} eksik kelime tamamlandı, {rep['misheard']} yanlış duyulan atıldı, "
              f"{rep['extra']} kelime kaynakta yok (intro/köprü, olduğu gibi kaldı), "
              f"{rep['occurrences']} satır söylenişi, "
              f"{rep['skipped_filled']} atlanmış satır yerine kondu")
        if rep["unheard_lines"]:
            print(f"  hiç duyulmayan kaynak satırları: {rep['unheard_lines']}, "
                  f"sesli bölgeye yerleştirilen: {rep['placed_lines']}")

    sep = joiner(language)
    romanized = args.script == "latin" and can_romanize(language)
    if romanized:
        words = romanize_words(words, language, song_dir)
        sep = " "
        print(f"  Latin harflerine çevrildi ({language})")

    # altyazı, render'ın üreteceği görüntüyle aynı ölçüde yazılmalı: sesli
    # kaynakta düz zemin, küçük videoda büyütülmüş tuval
    canvas = canvas_size(has_video, width, height)
    lay = layout(*canvas, cjk=not sep)

    # Solistler: elle yazılmış singers.json > sözdeki [Ad] etiketleri > ses tınısı
    cast = singers.load(song_dir)
    labels = align.load_labels(song_dir) if known_lyrics else None
    if labels and (cast is None or cast.get("auto")):
        cast = singers.from_labels(words, labels, duration)
        singers.save(song_dir, cast)
        print(f"  şarkıcılar bölüm etiketlerinden: "
              + ", ".join(f"{s['name']} = {s['look']}" for s in cast["singers"]))
    elif cast is None or cast.get("method") == "ses":
        cast = voices.from_voices(song_dir, build_lines(words, sep, line_chars=lay["max_chars"]),
                                  vocals, duration, title)
        print("  şarkıcılar sesten: " + (f"{len(cast['singers'])} solist tahmin edildi"
                                         if cast else "tek solist (ayrışma zayıf ya da satır az)"))
    if cast:
        words = singers.assign(words, cast)
        print(f"  şarkıcılar: {len(cast['singers'])} kişi, {len(cast['parts'])} parça "
              f"({singers.FILENAME})")

    lines = build_lines(words, sep, line_chars=lay["max_chars"])
    if romanized:
        tidy_lines(lines, language)
    segments = build_segments(lines)

    print("\n[4/6] karaoke altyazısı yazılıyor")
    if canvas != (width, height) and has_video:
        print(f"  video {width}x{height} → {canvas[0]}x{canvas[1]} büyütülecek")
    ass = write_ass(lines, song_dir / "lyrics.ass", *canvas, sep=sep,
                    cast=cast, duration=duration, band=has_video)
    write_lyrics_txt(song_dir, title, lines, segments, cast)
    print(f"  {ass.name} · {len(lines)} satır · {len(segments)} bölüm")

    if args.no_render:
        print("\n[5/6] render atlandı (--no-render)")
    else:
        print("\n[5/6] karaoke.mp4 üretiliyor")
        render(song_dir, source, instrumental, ass, duration, has_video,
               force="render" in forced, canvas=canvas)

    write_song(song_dir, slug, title, args.target, duration, lines, segments, cast,
               lang=args.lang)

    print("\n[6/6] rapor ve kontrol karesi")
    report = write_report(song_dir, title=title, duration=duration, lyrics=lyrics,
                          lines=lines, vocals=vocals, align_rep=rep,
                          source_lines=len(known_lyrics or []), source=known_lyrics, cast=cast,
                          has_video=has_video, size=(width, height), romanized=romanized,
                          repaired=repaired)
    print(f"  {summary(report)}")
    video = song_dir / "karaoke.mp4"
    if video.exists():
        names = {s["id"]: s["name"] for s in cast["singers"]} if cast else {}
        make_qa(song_dir, video, pick_moments(lines, segments, report, names, duration),
                title, summary(report))
        print("  qa.png yazıldı")
    print(f"\nBitti — {time.time() - started:.0f}s")
    print(f"{song_dir}\n")


if __name__ == "__main__":
    main()
