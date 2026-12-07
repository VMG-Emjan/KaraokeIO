"""song.json — hem render'ın hem de ileride oyunun tek gerçek kaynağı.

karaoke.mp4 nihai ürün değil, buradaki varlıklardan türetilmiş bir görünüm.
Oyun aşamasında enstrümantal, vokal ve zamanlanmış sözler ayrı ayrı lazım olacak.
"""
from __future__ import annotations

import json
from pathlib import Path

ASSETS = [
    ("video", None),  # source.* — çalışma anında bulunuyor
    ("instrumental", "instrumental.wav"),
    ("instrumentalMp3", "instrumental.mp3"),
    ("vocals", "vocals.wav"),
    ("lyrics", "lyrics.json"),
    ("lyricsTxt", "lyrics.txt"),
    ("lyricsSource", "lyrics.source.txt"),
    ("subtitles", "lyrics.ass"),
    ("singers", "singers.json"),
    ("karaoke", "karaoke.mp4"),
    ("report", "report.json"),
    ("qa", "qa.png"),
]


def _clock(t: float) -> str:
    m, s = divmod(t, 60)
    return f"{int(m):02d}:{s:05.2f}"


def write_lyrics_txt(song_dir: Path, title: str, lines: list[dict],
                     segments: list[dict], cast: dict | None = None) -> Path:
    """Sözlerin insan okuyacak hali — transkripsiyon kalitesini gözle denetlemek için."""
    names = {s["id"]: s["name"] for s in cast["singers"]} if cast else {}
    seg_of_line: dict[int, dict] = {}
    for seg in segments:
        for index in seg["lines"]:
            seg_of_line[index] = seg

    out = [title, "=" * max(8, len(title))]
    current: dict | None = None
    for i, line in enumerate(lines):
        seg = seg_of_line.get(i)
        if seg is not None and seg is not current:
            current = seg
            out.append(f"\n--- {seg['label']}  "
                       f"({_clock(seg['start'])} → {_clock(seg['end'])}) ---")
        who = " + ".join(names[s] for s in line.get("singers", []) if s in names)
        out.append(f"[{_clock(line['start'])}] {f'({who}) ' if who else ''}{line['text']}")

    if not lines:
        out.append("\n(söz bulunamadı)")

    dest = song_dir / "lyrics.txt"
    dest.write_text("\n".join(out) + "\n", encoding="utf-8")
    return dest


def write_song(song_dir: Path, slug: str, title: str, source_target: str,
               duration: float, lines: list[dict], segments: list[dict],
               cast: dict | None = None, lang: str | None = None) -> Path:
    source_name = next((p.name for p in sorted(song_dir.glob("source.*"))), None)

    files: dict[str, str] = {}
    for key, filename in ASSETS:
        name = source_name if key == "video" else filename
        if name and (song_dir / name).exists():
            files[key] = name

    data = {
        "slug": slug,
        "title": title,
        "source": source_target,
        "duration": round(duration, 3),
        # istenen dil ayarı (auto ya da kod); korpus yeniden koşarken aynısını verir
        "lang": lang,
        "files": files,
        "segments": segments,
        "lines": lines,
    }
    if cast:
        data["singers"] = cast["singers"]
        data["parts"] = cast["parts"]

    dest = song_dir / "song.json"
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return dest
