"""Oyun kodunu sunucuya gönderir ve oyunu yeniden başlatır (deploy/oyun/README.md).

    python deploy/oyun/gonder.py                       # kod, oyunu yeniden başlat
    python deploy/oyun/gonder.py --isci-gizli          # ses işçisinin anahtarlarını da koy (bir kez)
    python deploy/oyun/gonder.py --kuru                # bağlanmadan sunucu ayarını göster

Kodla birlikte ses işçisi (tools/ses_iscisi.py, kap karaokeio-isci) de gider ve yeniden
başlar. --isci-gizli ~/.kio_proxy, ~/.kio_replicate ve varsa ~/.kio_deepseek'i (içeriği okunmadan) sunucuda
/opt/karaokeio/isci/'ye, işçi belirtecini oraya kopyalar; anahtar yenilenince tekrar verilir.

Şarkı gönderme (--sarki / --cal) Hep birlikte'yle 2026-11-02'de kalktı. Sunucu, anahtar ve Caddy'nin docker ağı
depoda yok: KIO_SUNUCU / KIO_ANAHTAR / KIO_WEB_AG ya da ~/.kio_sunucu (deploy/sunucu.py).
"""
from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "deploy"))
import sunucu  # noqa: E402  (deploy/sunucu.py)

UZAK = "/opt/karaokeio"
AYAR: dict[str, str] = {}            # main() doldurur: hedef, anahtar, ag


def ssh_ayar() -> tuple[list[str], str]:
    return sunucu.ssh_secenekleri(AYAR), AYAR["hedef"]


def ssh(cmd: str) -> None:
    secenek, hedef = ssh_ayar()
    subprocess.run(["ssh", *secenek, hedef, cmd], check=True)


def scp(paths: list[str], dst: str) -> None:
    secenek, hedef = ssh_ayar()
    subprocess.run(["scp", "-p", *secenek, *paths, f"{hedef}:{dst}"], check=True)


def kod() -> None:
    """kio/, tools/party.py, tools/ses_iscisi.py ve tools/raporlar.py'yi tar ile gönderir (__pycache__ hariç), eskisinin yerine."""
    tgz = Path(tempfile.mkdtemp()) / "kod.tgz"
    subprocess.run(["tar", "czf", str(tgz), "--exclude=__pycache__", "kio", "tools/party.py", "tools/ses_iscisi.py", "tools/raporlar.py"],
                   cwd=ROOT, check=True)
    for f in ("Dockerfile", "Dockerfile.isci", "docker-compose.yml"):
        scp([str(ROOT / "deploy" / "oyun" / f)], f"{UZAK}/oyun/")
    scp([str(tgz)], "/tmp/kio-kod.tgz")
    ssh(f"rm -rf {UZAK}/oyun/app.yeni && mkdir -p {UZAK}/oyun/app.yeni && tar xzf /tmp/kio-kod.tgz -C {UZAK}/oyun/app.yeni"
        f" && rm -rf {UZAK}/oyun/app && mv {UZAK}/oyun/app.yeni {UZAK}/oyun/app && rm /tmp/kio-kod.tgz")


def isci_gizli() -> None:
    """İşçinin anahtar dosyaları sunucuda ../isci/'ye (yalnız root okur). İçerik ekrana / günlüğe yazılmaz."""
    yerel = [Path.home() / f for f in (".kio_proxy", ".kio_replicate")]
    eksik = [f.name for f in yerel if not f.exists()]
    if (Path.home() / ".kio_deepseek").exists():      # isteğe bağlı: altyazı çevirisi
        yerel.append(Path.home() / ".kio_deepseek")
    if eksik:
        raise SystemExit(f"{', '.join(eksik)} yok (ev klasöründe)")
    ssh(f"umask 077 && mkdir -p {UZAK}/isci && chmod 700 {UZAK}/isci")
    scp([str(f) for f in yerel], f"{UZAK}/isci/")
    ssh(f"cd {UZAK}/isci && chmod 600 .kio_*"
        f" && install -m 600 {UZAK}/songs/_dublaj/isci_token .kio_isci_token")
    print("işçi anahtarları kondu")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--isci-gizli", action="store_true", help="ses işçisinin anahtar dosyalarını da kopyala")
    ap.add_argument("--kuru", action="store_true", help="bağlanmadan sunucu ayarını göster ve çık")
    args = ap.parse_args()
    AYAR.update(sunucu.oku(gerekli=("hedef", "ag")))
    if args.kuru:
        print(f"hedef: {AYAR['hedef']}")
        print(f"anahtar: {AYAR.get('anahtar') or '(ssh varsayılanı)'}")
        print(f"ağ: {AYAR['ag']}")
        return
    ssh(f"mkdir -p {UZAK}/oyun {UZAK}/songs/_dublaj")
    kod()
    if args.isci_gizli:
        isci_gizli()
    # up: yeni / değişen kap (ör. komut ya da Dockerfile değişti) kurulur; restart: kod değiştiği için ikisi de baştan
    # KIO_WEB_AG: docker-compose.yml'deki Caddy ağının adı (depoda yok)
    ssh(f"cd {UZAK}/oyun && export KIO_WEB_AG={shlex.quote(AYAR['ag'])}"
        " && docker compose up -d --build 2>&1 | tail -3 && docker compose restart 2>&1 | tail -2")


if __name__ == "__main__":
    main()
