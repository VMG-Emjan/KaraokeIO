"""qa.png — karaoke.mp4'ten seçilmiş kareler, tek sayfada.

Her bölümün ilk satırı, her solist değişimi ve raporun bulduğu her boşluk
için bir kare. Yazının taşması, yanlış solistin yanması ya da sözsüz kalan
bir bölüm bu sayfaya bakınca görünür; videoyu baştan izlemek gerekmez.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .util import FFMPEG_QUIET

MAX_FRAMES = 12
MAX_GAP_FRAMES = 4   # boşluk kareleri önce seçilir, gerisi diğer olaylardan
MIN_SPACING = 1.5    # bundan yakın iki olaydan ilki kalır (s)
CELL = (480, 270)
COLS = 4
LABEL_H = 30
HEADER_H = 64


def _font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def _line_moment(line: dict) -> float:
    """Satırın dolmaya başladığı an: vurgu karede görünsün."""
    return line["start"] + min(1.0, 0.5 * (line["end"] - line["start"]))


def pick_moments(lines: list[dict], segments: list[dict], report: dict,
                 names: dict[str, str], duration: float) -> list[tuple[float, str]]:
    events: list[tuple[float, str]] = []
    for seg in segments:
        events.append((_line_moment(lines[seg["lines"][0]]), seg["label"]))
    prev = None
    for line in lines:
        who = line.get("singers")
        if who and who != prev:
            events.append((_line_moment(line), " + ".join(names.get(s, s) for s in who)))
        prev = who
    events.sort()

    kept: list[tuple[float, str]] = []
    for t, label in events:
        if not kept or t - kept[-1][0] >= MIN_SPACING:
            kept.append((t, label))
        elif label not in kept[-1][1]:
            kept[-1] = (kept[-1][0], f"{kept[-1][1]} · {label}")

    # sızıntı (dinlenince söz çıkmayan) boşluklar kare harcamasın
    gaps = [((g["start"] + g["end"]) / 2, f"BOŞLUK {g['start']:.0f}–{g['end']:.0f} sn")
            for g in report["uncovered"] if g.get("kind") != "sızıntı"][:MAX_GAP_FRAMES]
    room = MAX_FRAMES - len(gaps)
    if not kept and not gaps:
        n = 6
        kept = [(duration * (i + 0.5) / n, "") for i in range(n)]
    if len(kept) > room:
        step = len(kept) / room
        kept = [kept[int(i * step)] for i in range(room)]
    return sorted(kept + gaps)


def make_qa(song_dir: Path, video: Path, moments: list[tuple[float, str]],
            title: str, summary_line: str) -> Path:
    rows = (len(moments) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * CELL[0], HEADER_H + rows * (CELL[1] + LABEL_H)), "#15151c")
    draw = ImageDraw.Draw(sheet)
    draw.text((12, 8), title, fill="white", font=_font(22))
    draw.text((12, 38), summary_line, fill="#b8b8c8", font=_font(16))

    label_font = _font(16)
    with tempfile.TemporaryDirectory() as tmp:
        for i, (t, label) in enumerate(moments):
            frame = Path(tmp) / f"{i}.png"
            subprocess.run(["ffmpeg", "-y", *FFMPEG_QUIET, "-ss", f"{t:.2f}", "-i", str(video),
                            "-frames:v", "1", "-vf",
                            f"scale={CELL[0]}:{CELL[1]}:force_original_aspect_ratio=decrease,"
                            f"pad={CELL[0]}:{CELL[1]}:(ow-iw)/2:(oh-ih)/2",
                            str(frame)], check=True)
            x = (i % COLS) * CELL[0]
            y = HEADER_H + (i // COLS) * (CELL[1] + LABEL_H)
            if frame.exists():
                with Image.open(frame) as img:
                    sheet.paste(img.convert("RGB"), (x, y))
            m, s = divmod(t, 60)
            color = "#ff6b6b" if label.startswith("BOŞLUK") else "white"
            draw.text((x + 8, y + CELL[1] + 6), f"{int(m):02d}:{s:04.1f}  {label}",
                      fill=color, font=label_font)

    dest = song_dir / "qa.png"
    sheet.save(dest)
    return dest
