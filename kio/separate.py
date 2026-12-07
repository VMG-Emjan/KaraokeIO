"""Demucs ile vokal / enstrümantal ayrımı."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

from .util import FFMPEG_QUIET, run


def extract_audio(source: Path, dest: Path, force: bool = False) -> Path:
    if dest.exists() and not force:
        print("  atlandı: audio.wav zaten var")
        return dest
    run(["ffmpeg", "-y", *FFMPEG_QUIET, "-i", source, "-vn", "-ac", "2", "-ar", "44100",
         "-c:a", "pcm_s16le", dest])
    return dest


def separate(audio: Path, song_dir: Path, model: str = "htdemucs_ft",
             device: str = "cpu", force: bool = False) -> tuple[Path, Path]:
    """--two-stems=vocals doğrudan vocals + no_vocals veriyor; 4 stem'i toplamaya gerek yok."""
    vocals = song_dir / "vocals.wav"
    instrumental = song_dir / "instrumental.wav"
    if vocals.exists() and instrumental.exists() and not force:
        print("  atlandı: stem'ler zaten var")
        return vocals, instrumental

    work = song_dir / "_demucs"
    run([sys.executable, "-m", "demucs", "--two-stems=vocals",
         "-n", model, "-d", device, "-o", str(work), str(audio)])

    produced = work / model / audio.stem
    shutil.move(str(produced / "vocals.wav"), str(vocals))
    shutil.move(str(produced / "no_vocals.wav"), str(instrumental))
    shutil.rmtree(work, ignore_errors=True)
    return vocals, instrumental


def to_mp3(src: Path, dest: Path, force: bool = False) -> Path:
    """Oyun tarafı wav değil mp3 stream edecek; ikisini de tutuyoruz."""
    if dest.exists() and not force:
        return dest
    run(["ffmpeg", "-y", *FFMPEG_QUIET, "-i", src, "-c:a", "libmp3lame", "-q:a", "2", dest])
    return dest
