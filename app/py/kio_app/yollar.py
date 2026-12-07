"""Uygulamanın klasörleri ve dış araçları. Paketli uygulamada Electron ortam değişkenleriyle verir; geliştirmede
varsayılanlar depoya göre çözülür."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

DEPO = Path(__file__).resolve().parents[3]          # geliştirmede depo kökü (app/py/kio_app → kök)


def kutuphane() -> Path:
    """Ayrılmış şarkıların klasörü: <kütüphane>/<şarkı kimliği>/. Kullanıcının kendi bilgisayarında kalır."""
    k = os.environ.get("KIO_KUTUPHANE")
    if k:
        p = Path(k)
    else:
        p = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / "KaraokeIO" / "kutuphane"
    p.mkdir(parents=True, exist_ok=True)
    return p


def ortak() -> Path:
    """kio/ paketinin bulunduğu klasör (altyazi.py, romanize.py ortak kod)."""
    return Path(os.environ.get("KIO_ORTAK") or DEPO)


def ffmpeg() -> str:
    return os.environ.get("KIO_FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"


def ffprobe() -> str:
    f = Path(ffmpeg())
    aday = f.with_name(f.name.replace("ffmpeg", "ffprobe"))
    return str(aday) if aday.exists() else (shutil.which("ffprobe") or "ffprobe")
