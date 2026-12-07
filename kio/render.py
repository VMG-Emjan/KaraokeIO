"""karaoke.mp4: kaynak görüntü + enstrümantal + gömülü karaoke altyazısı."""
from __future__ import annotations

from pathlib import Path

from .util import FFMPEG_PROGRESS, has_encoder, run

# ses-only kaynakta üretilen zemin; altyazı da bu ölçüye göre yazılmalı
BG_SIZE = (1280, 720)
MIN_HEIGHT = 720   # bundan küçük video büyütülür: 144p'de yazı okunmuyordu


def canvas_size(has_video: bool, width: int, height: int) -> tuple[int, int]:
    """karaoke.mp4'ün ölçüsü; altyazı bu ölçüye göre yazılır."""
    if not has_video:
        return BG_SIZE
    if height >= MIN_HEIGHT:
        return width, height
    scale = MIN_HEIGHT / height
    return round(width * scale / 2) * 2, MIN_HEIGHT   # h264 çift ölçü ister


def render(song_dir: Path, source: Path, instrumental: Path, ass: Path,
           duration: float, has_video: bool, dest_name: str = "karaoke.mp4",
           force: bool = False, canvas: tuple[int, int] | None = None) -> Path:
    dest = song_dir / dest_name
    if dest.exists() and not force:
        print("  atlandı: karaoke.mp4 zaten var")
        return dest

    vcodec = "h264_nvenc" if has_encoder("h264_nvenc") else "libx264"
    quality = ["-cq", "23"] if vcodec == "h264_nvenc" else ["-crf", "20", "-preset", "medium"]
    print(f"  encoder: {vcodec}")

    if has_video:
        inputs = ["-i", source.name]
    else:
        # ses-only kaynak: düz renk zemin üret, sözler onun üstüne binsin
        inputs = ["-f", "lavfi", "-t", f"{duration:.3f}",
                  "-i", f"color=c=0x101018:s={BG_SIZE[0]}x{BG_SIZE[1]}:r=24"]

    # küçük video önce tuvale büyütülür, altyazı büyük ölçüde çizilsin
    scale = f"scale={canvas[0]}:{canvas[1]}," if has_video and canvas else ""

    # ass= filtresinin Windows yol kaçışı (C:\...) baş belası; şarkı klasörünün
    # içinden göreli dosya adıyla çalıştırarak sorunu tamamen atlıyoruz.
    run(["ffmpeg", "-y", *FFMPEG_PROGRESS, *inputs, "-i", instrumental.name,
         "-vf", f"{scale}ass={ass.name}",
         "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", vcodec, *quality,
         "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k",
         "-shortest", dest_name],
        cwd=song_dir)
    return dest
