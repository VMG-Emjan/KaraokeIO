"""Fikir İstasyonu prototiplerini önizleme sunucusuna gönderir (deploy/onizleme/README.md).

Kullanım:  python deploy/onizleme/yayinla.py [--kuru]
  --kuru   dosyaları hazırlar, göndermez (çıktı klasörünü yazar)
Sunucu ve anahtar depoda yok: KIO_SUNUCU / KIO_ANAHTAR ya da ~/.kio_sunucu (deploy/sunucu.py).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "deploy"))
import sunucu  # noqa: E402  (deploy/sunucu.py)

FIKIR = ROOT / "Fikir İstasyonu"
HEDEF = "/opt/karaokeio/site/"
ROBOTS = '<meta name="robots" content="noindex, nofollow">'

# yayın adı → (kaynak, doctype'sız mı)
SAYFALAR = {
    "index.html": (FIKIR / "parti-arayuzu.html", True),
    "duzeltme-istasyonu.html": (FIKIR / "duzeltme-istasyonu.html", False),
}


def hazirla(src: Path, ciplak: bool) -> str:
    html = src.read_text(encoding="utf-8")
    if ciplak:      # claude.ai yayını sarıyor; sunucuda kendimiz sarıyoruz
        return f'<!doctype html>\n<html lang="tr">\n{ROBOTS}\n{html}\n</html>\n'
    return html.replace("<head>", f"<head>\n{ROBOTS}", 1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kuru", action="store_true")
    args = ap.parse_args()
    out = Path(tempfile.mkdtemp(prefix="kio-onizleme-"))
    for ad, (src, ciplak) in SAYFALAR.items():
        (out / ad).write_text(hazirla(src, ciplak), encoding="utf-8", newline="\n")
    if args.kuru:
        print(out)
        return
    ayar = sunucu.oku()
    subprocess.run(["scp", *sunucu.ssh_secenekleri(ayar), *[str(out / ad) for ad in SAYFALAR],
                    f"{ayar['hedef']}:{HEDEF}"], check=True)
    print("gönderildi:", ", ".join(SAYFALAR), "→", HEDEF)


if __name__ == "__main__":
    main()
