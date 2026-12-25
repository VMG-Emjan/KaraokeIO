"""ffmpeg / ffprobe işleri: etiketler, kapak resmi, çözme, kodlama. Kaynak dosya hiçbir yere gönderilmez; sesi
çıkarılır, kapak resmi (varsa) küçük bir jpg, görüntüsü (varsa) odada gösterilecek sessiz 480p kopya olarak alınır."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

import numpy as np

from . import yollar

SR = 44100
SESSIZ = ["-hide_banner", "-loglevel", "error", "-nostdin"]
UZANTILAR = {".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg", ".opus", ".wma", ".mp4", ".mkv", ".mov", ".webm", ".avi"}
EN_COK_SN = 20 * 60           # 20 dakikadan uzun dosya ayrılmaz (bellek: 20 dk stereo float32 ≈ 420 MB)
VIDEO_EN_COK_SN = 10 * 60     # odanın sınırı (kio/modes/dublaj/sarki.py): daha uzun şarkı odaya giremez, görüntüsü hazırlanmaz
VIDEO_EN_COK = 20 << 20       # bayt: odanın parça sınırı
VIDEO_KBIT = 700              # 480p kopyanın hedef hızı; küçük karede ve (dosya sınıra sığsın diye) uzun şarkıda düşer
_GIZLE = getattr(subprocess, "CREATE_NO_WINDOW", 0)   # Windows'ta her ffmpeg çağrısında konsol penceresi açılmasın


def _calistir(args: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(args, check=True, capture_output=True, creationflags=_GIZLE, **kw)


def kimlik(yol: Path) -> str:
    """Şarkı kimliği: dosya içeriğinin SHA-256'sının ilk 16 hanesi. Aynı dosya hep aynı kimliği alır."""
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()[:16]


def bilgi(yol: Path) -> dict:
    """Süre, etiketler (ad, sanatçı, albüm), ses akışı ve kapak resmi var mı."""
    p = _calistir([yollar.ffprobe(), "-hide_banner", "-loglevel", "error", "-print_format", "json", "-show_format", "-show_streams", str(yol)])
    d = json.loads(p.stdout)
    etiket = {k.lower(): v for k, v in (d.get("format", {}).get("tags") or {}).items()}
    akislar = d.get("streams") or []
    ses = [s for s in akislar if s.get("codec_type") == "audio"]
    kapak = any(s.get("codec_type") == "video" and (s.get("disposition") or {}).get("attached_pic") for s in akislar)
    video = any(s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic") for s in akislar)
    bas = d.get("format", {}).get("start_time"), (ses[0].get("start_time") if ses else None)
    try:                                      # sesin dosya başından ne kadar sonra başladığı (görüntü buna göre kırpılır)
        ses_bas = max(0.0, float(bas[1]) - float(bas[0]))
    except (TypeError, ValueError):
        ses_bas = 0.0
    piksel = max([int(s.get("width") or 0) * int(s.get("height") or 0) for s in akislar if s.get("codec_type") == "video"], default=0)
    return {"sure": float(d.get("format", {}).get("duration") or 0), "ses": bool(ses), "kapak": kapak, "video": video,
            "ses_bas": ses_bas, "piksel": piksel,
            "ad": (etiket.get("title") or "").strip(), "sanatci": (etiket.get("artist") or etiket.get("album_artist") or "").strip(),
            "album": (etiket.get("album") or "").strip()}


def kapak_al(yol: Path, hedef: Path) -> bool:
    """Dosyaya gömülü kapak resmini 512 px'lik jpg olarak çıkarır. Kapak yoksa False."""
    try:
        _calistir([yollar.ffmpeg(), *SESSIZ, "-y", "-i", str(yol), "-an", "-map", "0:v:0", "-frames:v", "1",
                   "-vf", "scale='min(512,iw)':-2", "-q:v", "3", str(hedef)])
        return hedef.exists() and hedef.stat().st_size > 0
    except subprocess.CalledProcessError:
        hedef.unlink(missing_ok=True)
        return False


def video_yap(yol: Path, hedef: Path, sure: float, ses_bas: float = 0.0, piksel: int = 0, iptal=lambda: False) -> bool:
    """Videonun odada gösterilecek sessiz kopyası: VP9 WebM, en çok 854x480, en çok 30 kare. Yapılamazsa False (şarkı
    görüntüsüz kalır). VP9: LGPL ffmpeg'de var, Chrome / Edge / Electron çalar."""
    kare = max(250, int(VIDEO_KBIT * piksel / (854 * 480))) if piksel else VIDEO_KBIT
    kbit = min(VIDEO_KBIT, kare, int(VIDEO_EN_COK * 0.85 * 8 / 1000 / max(1.0, sure)))
    gecici = hedef.with_name(hedef.stem + ".tmp.webm")
    olcek = "scale=iw*sar:ih,scale=w='min(854,iw)':h='min(480,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1"
    try:
        for hiz in (kbit, kbit // 2):         # sınırı aşarsa bir kez daha, yarı hızla
            p = subprocess.Popen([yollar.ffmpeg(), *SESSIZ, "-y", *(["-ss", f"{ses_bas:.3f}"] if ses_bas > 0.04 else []), "-i", str(yol),
                                  "-map", "0:V:0", "-an", "-sn", "-dn", "-map_metadata", "-1", "-vf", olcek, "-fpsmax", "30",
                                  "-pix_fmt", "yuv420p", "-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "7", "-row-mt", "1",
                                  "-tile-columns", "1", "-threads", str(min(8, os.cpu_count() or 2)), "-g", "60",
                                  "-b:v", f"{hiz}k", "-maxrate", f"{hiz * 3 // 2}k", "-bufsize", f"{hiz * 3}k", str(gecici)],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=_GIZLE)
            while True:
                try:
                    p.wait(0.3)
                    break
                except subprocess.TimeoutExpired:
                    if iptal():
                        p.kill()
                        p.wait()
                        return False
            if p.returncode or not gecici.exists() or not gecici.stat().st_size:
                return False
            if gecici.stat().st_size <= VIDEO_EN_COK:
                gecici.replace(hedef)
                return True
        return False
    except OSError:
        return False
    finally:
        gecici.unlink(missing_ok=True)


def coz(yol: Path) -> np.ndarray:
    """Dosyanın sesi → (2, örnek) float32, 44,1 kHz stereo. Video akışı okunmaz."""
    p = _calistir([yollar.ffmpeg(), *SESSIZ, "-i", str(yol), "-vn", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"])
    x = np.frombuffer(p.stdout, dtype=np.float32)
    return x.reshape(-1, 2).T.copy()


def yaz(x: np.ndarray, hedef: Path, bicim: str, kanal: int) -> None:
    """(kanal, örnek) float32 → dosya. bicim: "flac" (kayıpsız, kütüphanede), "m4a" (AAC; çalma ve P2P),
    "wav" (dışa aktarma). Mono istenirse kanallar ortalanır."""
    if kanal == 1 and x.shape[0] > 1:
        x = x.mean(axis=0, keepdims=True)
    tepe = float(np.max(np.abs(x))) if x.size else 0.0
    if tepe > 0.999:                          # kırpılmasın diye tepe 0,999'a çekilir
        x = x * (0.999 / tepe)
    kod = {"flac": ["-c:a", "flac"], "wav": ["-c:a", "pcm_s16le"],
           "m4a": ["-c:a", "aac", "-b:a", "128k" if kanal == 2 else "64k", "-movflags", "+faststart"]}[bicim]
    _calistir([yollar.ffmpeg(), *SESSIZ, "-y", "-f", "f32le", "-ac", str(x.shape[0]), "-ar", str(SR), "-i", "-",
               "-ac", str(kanal), *kod, str(hedef)], input=np.ascontiguousarray(x.T, dtype=np.float32).tobytes())


def donustur(kaynak: Path, hedef: Path, bicim: str) -> None:
    """Kütüphanedeki flac → dışa aktarma biçimi (wav ya da m4a)."""
    kod = {"wav": ["-c:a", "pcm_s16le"], "m4a": ["-c:a", "aac", "-b:a", "256k"], "flac": ["-c:a", "flac"]}[bicim]
    _calistir([yollar.ffmpeg(), *SESSIZ, "-y", "-i", str(kaynak), *kod, str(hedef)])
