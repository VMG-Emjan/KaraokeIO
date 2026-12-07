"""Ortak yardımcılar: slug, ffmpeg/ffprobe çağrıları, cihaz seçimi."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

TR_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

# ffmpeg her çağrıda 30 satır banner + build config basıyor; boru hattının
# kendi çıktısı okunmaz hale geliyor.
FFMPEG_QUIET = ["-hide_banner", "-loglevel", "error"]
FFMPEG_PROGRESS = ["-hide_banner", "-loglevel", "error", "-stats"]


def slugify(text: str, fallback: str = "song") -> str:
    original = text
    text = text.translate(TR_MAP)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    text = re.sub(r"[\s_-]+", "-", text)
    # Latin harfi olmayan adlar (Arapça, emoji) boş kalıyor: hepsi aynı
    # klasöre yazılmasın diye asıl addan kısa bir iz ekle
    return text[:60] or f"{fallback}-{hashlib.sha1(original.encode()).hexdigest()[:6]}"


def run(cmd: list, cwd: Path | None = None) -> None:
    # uzun mutlak yollar satırı taşırıyor; log için dosya adına indir
    pretty = " ".join(Path(c).name if isinstance(c, Path) else str(c) for c in cmd)
    print(f"  $ {pretty[:180]}{'…' if len(pretty) > 180 else ''}", flush=True)
    subprocess.run([str(c) for c in cmd], cwd=str(cwd) if cwd else None, check=True)


def capture(cmd: list) -> str:
    res = subprocess.run(
        [str(c) for c in cmd],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return res.stdout.strip()


def require(tool: str) -> None:
    if shutil.which(tool) is None:
        raise SystemExit(f"'{tool}' PATH'te bulunamadı. Kurulum için README'ye bak.")


def media_info(path: Path) -> tuple[float, bool, int, int]:
    """(süre, gerçek_video_var_mı, genişlik, yükseklik)"""
    raw = capture(["ffprobe", "-v", "error", "-print_format", "json",
                   "-show_format", "-show_streams", str(path)])
    info = json.loads(raw)
    duration = float(info.get("format", {}).get("duration") or 0.0)
    width = height = 0
    has_video = False
    for stream in info.get("streams", []):
        if stream.get("codec_type") != "video":
            continue
        # mp3 kapak resmi de "video" görünür; onu video sayma
        if stream.get("disposition", {}).get("attached_pic"):
            continue
        has_video = True
        width = int(stream.get("width") or 0)
        height = int(stream.get("height") or 0)
        break
    return duration, has_video, width, height


def pick_device(requested: str = "auto") -> str:
    if requested != "auto":
        return requested
    try:
        import torch

        if torch.cuda.is_available():
            return "cuda"
    except Exception:
        pass
    return "cpu"


def has_encoder(name: str) -> bool:
    try:
        return name in capture(["ffmpeg", "-hide_banner", "-encoders"])
    except Exception:
        return False
