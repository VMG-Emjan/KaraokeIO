"""Gönderme betiklerinin (oyun/gonder.py, onizleme/yayinla.py) sunucu ayarı. Depoda sunucu adresi ya da anahtar adı yok.

Önce ortam değişkenleri, yoksa ev klasöründeki ~/.kio_sunucu (depoya girmez; içeriği gizli değil ama kişisel):

    hedef=<kullanıcı>@<sunucu>          # KIO_SUNUCU
    anahtar=C:/Users/<ad>/.ssh/<dosya>  # KIO_ANAHTAR (isteğe bağlı; yoksa ssh kendi varsayılanını kullanır)
    ag=<docker ağı>                     # KIO_WEB_AG: ters vekilin (Caddy) dış ağı, docker-compose.yml'de

# ile başlayan satır yorumdur. Anahtar dosyasının içeriği okunmaz, yalnız yolu ssh'a verilir.
"""
from __future__ import annotations

import os
from pathlib import Path

DOSYA = Path.home() / ".kio_sunucu"
ALANLAR = {"hedef": "KIO_SUNUCU", "anahtar": "KIO_ANAHTAR", "ag": "KIO_WEB_AG"}


def dosyayi_oku(dosya: Path) -> dict[str, str]:
    if not dosya.exists():
        return {}
    ayar: dict[str, str] = {}
    for satir in dosya.read_text(encoding="utf-8").splitlines():
        satir = satir.strip()
        if not satir or satir.startswith("#") or "=" not in satir:
            continue
        ad, deger = (p.strip() for p in satir.split("=", 1))
        if ad in ALANLAR and deger:
            ayar[ad] = deger
    return ayar


def oku(gerekli: tuple[str, ...] = ("hedef",), dosya: Path | None = None, ortam: dict | None = None) -> dict[str, str]:
    """hedef / anahtar / ag: ortam değişkeni dosyadakinin önüne geçer. Gerekli alan yoksa açık bir hatayla durur."""
    ortam = os.environ if ortam is None else ortam
    dosya = DOSYA if dosya is None else dosya
    ayar = dosyayi_oku(dosya)
    for ad, degisken in ALANLAR.items():
        if ortam.get(degisken):
            ayar[ad] = ortam[degisken]
    eksik = [ad for ad in gerekli if not ayar.get(ad)]
    if eksik:
        raise SystemExit(
            "Sunucu ayarı eksik: " + ", ".join(f"{ad} ({ALANLAR[ad]})" for ad in eksik)
            + f".\nOrtam değişkeni ver ya da {dosya} dosyasına 'ad=değer' satırı yaz (deploy/oyun/README.md → 'Sunucu ayarı').")
    return ayar


def ssh_secenekleri(ayar: dict[str, str]) -> list[str]:
    return (["-i", ayar["anahtar"]] if ayar.get("anahtar") else []) + ["-o", "BatchMode=yes"]
