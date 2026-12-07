"""Kaynak videoyu indirir (yt-dlp) ya da yerel dosyayı şarkı klasörüne kopyalar."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from .util import FFMPEG_QUIET, capture, run, slugify


def is_url(target: str) -> bool:
    return target.startswith(("http://", "https://"))


def ytdlp() -> list[str]:
    """yt-dlp komutu. YouTube indirmek için JS motoru ister (yoksa HTTP 403):
    varsayılanı deno; deno yok ama node varsa node kullanılır. Çözücü betikler
    yt-dlp-ejs paketinden gelir (requirements.txt)."""
    cmd = [sys.executable, "-m", "yt_dlp", "--no-playlist"]
    if not shutil.which("deno") and shutil.which("node"):
        cmd += ["--js-runtimes", "node"]
    return cmd


def fetch_title(url: str) -> str:
    return capture([*ytdlp(), "--skip-download", "--print", "%(title)s", url]) or "song"


def acquire(target: str, songs_root: Path, slug: str | None = None) -> tuple[Path, str, str]:
    """Kaynağı <songs_root>/<slug>/source.<ext> haline getirir.

    Döner: (şarkı klasörü, slug, başlık). source.* zaten varsa tekrar indirmez;
    yeniden indirmek için o dosyayı sil.
    """
    if is_url(target):
        title = fetch_title(target)
        slug = slug or slugify(title)
        song_dir = songs_root / slug
        song_dir.mkdir(parents=True, exist_ok=True)
        if not any(song_dir.glob("source.*")):
            run([*ytdlp(), "-f", "bv*+ba/b", "--merge-output-format", "mp4",
                 "-o", str(song_dir / "source.%(ext)s"), target])
        return song_dir, slug, title

    src = Path(target).expanduser().resolve()
    if src.is_dir() and any(src.glob("source.*")):
        # Hazır şarkı klasörü: orijinal dosya taşınmış/silinmiş olsa da içindeki
        # source.* kopyasından yeniden üretilebilsin.
        meta = src / "song.json"
        title = json.loads(meta.read_text(encoding="utf-8"))["title"] if meta.exists() else src.name
        return src, src.name, title
    if not src.exists():
        raise SystemExit(f"Dosya bulunamadı: {src}")
    title = src.stem
    slug = slug or slugify(title)
    song_dir = songs_root / slug
    song_dir.mkdir(parents=True, exist_ok=True)
    dest = song_dir / f"source{src.suffix.lower()}"
    if not dest.exists():
        shutil.copy2(src, dest)
    return song_dir, slug, title


def trim(source: Path, seconds: float) -> Path:
    """source.*'i ilk `seconds` saniyeye kısalt (yerinde). Yeniden kodlamadan
    kopyalar: baştan kesildiği için anahtar kare sorunu olmaz."""
    tmp = source.with_name(f"_trim{source.suffix}")
    run(["ffmpeg", "-y", *FFMPEG_QUIET, "-i", source, "-t", f"{seconds:g}",
         "-map", "0", "-c", "copy", tmp])
    tmp.replace(source)
    return source


def source_file(song_dir: Path) -> Path:
    files = sorted(song_dir.glob("source.*"))
    if not files:
        raise SystemExit(f"{song_dir} içinde source.* bulunamadı.")
    return files[0]
