"""Oyun kodunu sunucuya gönderir ve oyunu yeniden başlatır (deploy/oyun/README.md).

    python deploy/oyun/gonder.py                       # kod, oyunu yeniden başlat
    python deploy/oyun/gonder.py --isci-gizli          # ses işçisinin anahtarlarını da koy (bir kez)
    python deploy/oyun/gonder.py --turn-gizli          # Cloudflare TURN anahtarını da koy (bir kez; P2P)
    python deploy/oyun/gonder.py --p2p 1               # P2P'yi aç (0: kapat); sunucudaki .env'e yazılır, kalıcı
    python deploy/oyun/gonder.py --kuru [...]          # bağlanmadan sunucu ayarını ve yapılacak adımları göster

Kodla birlikte ses işçisi (tools/ses_iscisi.py, kap karaokeio-isci) de gider ve yeniden
başlar. --isci-gizli ~/.kio_proxy, ~/.kio_replicate ve varsa ~/.kio_deepseek'i (içeriği okunmadan) sunucuda
/opt/karaokeio/isci/'ye, işçi belirtecini oraya kopyalar; anahtar yenilenince tekrar verilir.

P2P (KIO Oda ve P2P Tasarımı; deploy/oyun/README.md "Canlı P2P açılışı"): --turn-gizli ~/.kio_turn/'deki
anahtar_kimligi ve belirtec'i (içeriği okunmadan) sunucuda /opt/karaokeio/turn-gizli/'ye koyar (700 / 600); kap onu
/turn-gizli olarak salt okunur görür (KIO_TURN_GIZLI). --p2p 1|0 sunucuda oyun/.env'deki KIO_P2P satırını yazar;
docker compose up kabı yeni değerle yeniden kurar. --p2p verilmezse .env'e dokunulmaz (yoksa P2P kapalı).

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
TURN_YEREL = Path.home() / ".kio_turn"
TURN_DOSYALAR = ("anahtar_kimligi", "belirtec")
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


def turn_yerel() -> list[Path]:
    """~/.kio_turn/'deki iki dosya; biri yoksa açık hata. İçerik okunmaz (yalnız var mı)."""
    yerel = [TURN_YEREL / f for f in TURN_DOSYALAR]
    eksik = [f.name for f in yerel if not f.is_file()]
    if eksik:
        raise SystemExit(f"{TURN_YEREL}: {', '.join(eksik)} yok")
    return yerel


def turn_gizli() -> None:
    """Cloudflare TURN anahtarı sunucuda ../turn-gizli/'ye (yalnız root okur). İçerik ekrana / günlüğe yazılmaz."""
    yerel = turn_yerel()
    ssh(f"umask 077 && mkdir -p {UZAK}/turn-gizli && chmod 700 {UZAK}/turn-gizli")
    scp([str(f) for f in yerel], f"{UZAK}/turn-gizli/")
    ssh(f"cd {UZAK}/turn-gizli && chmod 600 {' '.join(TURN_DOSYALAR)}")
    print("TURN anahtarı kondu")


def p2p_ayar(deger: str) -> None:
    """Sunucuda oyun/.env'deki KIO_P2P satırı (öteki satırlar kalır). docker compose bu değeri kaba verir."""
    ssh(f"cd {UZAK}/oyun && umask 077 && touch .env && {{ grep -v '^KIO_P2P=' .env || true; }} > .env.yeni"
        f" && echo KIO_P2P={deger} >> .env.yeni && mv .env.yeni .env")
    print(f"KIO_P2P={deger} yazıldı")


def kuru(args) -> None:
    """Bağlanmadan: sunucu ayarı ve gerçek koşuda yapılacak adımlar. Gizli dosyaların yalnız varlığı yazılır."""
    print(f"hedef: {AYAR['hedef']}")
    print(f"anahtar: {AYAR.get('anahtar') or '(ssh varsayılanı)'}")
    print(f"ağ: {AYAR['ag']}")
    turn_var = all((TURN_YEREL / f).is_file() for f in TURN_DOSYALAR)
    print(f"TURN anahtarı (yerel {TURN_YEREL}): {'var' if turn_var else 'yok'}")
    print("adımlar:")
    print(f"  1. {UZAK}/oyun, songs/_dublaj, turn-gizli (700) klasörleri")
    print("  2. kod (kio/, tools/party.py, ses_iscisi.py, raporlar.py) ve Dockerfile / docker-compose.yml")
    if args.isci_gizli:
        print(f"  -  işçi anahtarları → {UZAK}/isci/ (600)")
    if args.turn_gizli:
        print(f"  -  TURN anahtarı (anahtar_kimligi, belirtec) → {UZAK}/turn-gizli/ (600)"
              + ("" if turn_var else "  [YEREL DOSYA YOK: gerçek koşu durur]"))
    if args.p2p is not None:
        print(f"  -  {UZAK}/oyun/.env: KIO_P2P={args.p2p}")
    else:
        print("  -  KIO_P2P: sunucudaki oyun/.env neyse o (.env'de yoksa 0, kapalı)")
    print("  3. docker compose up -d --build && docker compose restart (oyun yeniden başlar)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--isci-gizli", action="store_true", help="ses işçisinin anahtar dosyalarını da kopyala")
    ap.add_argument("--turn-gizli", action="store_true", help="Cloudflare TURN anahtarını (~/.kio_turn/) da kopyala")
    ap.add_argument("--p2p", choices=("0", "1"), help="P2P'yi aç (1) ya da kapat (0); sunucudaki oyun/.env'e kalıcı yazılır")
    ap.add_argument("--kuru", action="store_true", help="bağlanmadan sunucu ayarını ve adımları göster, çık")
    args = ap.parse_args()
    AYAR.update(sunucu.oku(gerekli=("hedef", "ag")))
    if args.kuru:
        kuru(args)
        return
    if args.turn_gizli:
        turn_yerel()                          # bağlanmadan önce: dosya yoksa hiçbir şey gönderilmeden dur
    # turn-gizli boş da olsa var olmalı: kap onu salt okunur bağlar (yoksa docker root'a ait boş klasör açar)
    ssh(f"mkdir -p {UZAK}/oyun {UZAK}/songs/_dublaj && (umask 077 && mkdir -p {UZAK}/turn-gizli && chmod 700 {UZAK}/turn-gizli)")
    kod()
    if args.isci_gizli:
        isci_gizli()
    if args.turn_gizli:
        turn_gizli()
    if args.p2p is not None:
        p2p_ayar(args.p2p)
    # up: yeni / değişen kap (ör. komut ya da Dockerfile değişti) kurulur; restart: kod değiştiği için ikisi de baştan
    # KIO_WEB_AG: docker-compose.yml'deki Caddy ağının adı (depoda yok). KIO_P2P burada verilmez: oyun/.env'den gelir
    ssh(f"cd {UZAK}/oyun && export KIO_WEB_AG={shlex.quote(AYAR['ag'])}"
        " && docker compose up -d --build 2>&1 | tail -3 && docker compose restart 2>&1 | tail -2")


if __name__ == "__main__":
    main()
