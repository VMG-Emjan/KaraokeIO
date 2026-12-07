"""Gönderme betiklerinin sunucu ayarı (deploy/sunucu.py) sınaması. Bağlanmaz, ağ gerekmez.

    python tools/test_sunucu_ayar.py

- ~/.kio_sunucu biçimi: yorum ve boş satır atlanır, bilinmeyen ad yok sayılır
- ortam değişkeni dosyanın önüne geçer
- gerekli alan yoksa açık bir hatayla durur; anahtar yoksa ssh'a -i verilmez
- gonder.py --kuru bağlanmadan ayarı yazar; P2P adımlarını (--turn-gizli, --p2p) gösterir, gizli içerik yazmaz
- gonder.py --turn-gizli yerel dosya eksikse bağlanmadan durur
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "deploy"))
import sunucu  # noqa: E402

HATALAR: list[str] = []


def bak(kosul: bool, ad: str) -> None:
    print(("  ✓ " if kosul else "  ✗ ") + ad)
    if not kosul:
        HATALAR.append(ad)


def main() -> int:
    d = Path(tempfile.mkdtemp(prefix="kio-sunucu-"))
    dosya = d / ".kio_sunucu"
    dosya.write_text("# yorum\n\nhedef = kullanici@ornek.invalid\nanahtar=C:/yol/anahtar\nbilinmeyen=1\nag=web_ag\n", encoding="utf-8")
    ayar = sunucu.oku(("hedef", "ag"), dosya=dosya, ortam={})
    bak(ayar == {"hedef": "kullanici@ornek.invalid", "anahtar": "C:/yol/anahtar", "ag": "web_ag"}, f"dosya okunur: {ayar}")
    ayar = sunucu.oku(dosya=dosya, ortam={"KIO_SUNUCU": "baska@ornek.invalid"})
    bak(ayar["hedef"] == "baska@ornek.invalid" and ayar["ag"] == "web_ag", "ortam değişkeni dosyanın önüne geçer")
    bak(sunucu.ssh_secenekleri(ayar)[:2] == ["-i", "C:/yol/anahtar"], "anahtar ssh'a -i ile verilir")
    bak(sunucu.ssh_secenekleri({"hedef": "x"}) == ["-o", "BatchMode=yes"], "anahtar yoksa -i yok")
    try:
        sunucu.oku(("hedef", "ag"), dosya=d / "yok", ortam={})
        bak(False, "ayar yoksa durur")
    except SystemExit as e:
        bak("hedef (KIO_SUNUCU)" in str(e) and "ag (KIO_WEB_AG)" in str(e), "ayar yoksa eksik alanları sayarak durur")
    ortam = {k: v for k, v in os.environ.items() if not k.startswith("KIO_")}
    ortam |= {"KIO_SUNUCU": "kuru@ornek.invalid", "KIO_WEB_AG": "kuru_ag", "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, str(KOK / "deploy" / "oyun" / "gonder.py"), "--kuru"], env=ortam,
                       capture_output=True, text=True, encoding="utf-8", timeout=30)
    bak(r.returncode == 0 and "kuru@ornek.invalid" in r.stdout and "kuru_ag" in r.stdout, "gonder.py --kuru bağlanmadan yazar")
    # P2P adımları (2026-12-07): sahte ev klasöründe ~/.kio_turn; içerik çıktıya girmez, ssh çağrılmaz
    ev = d / "ev"
    (ev / ".kio_turn").mkdir(parents=True)
    for ad in ("anahtar_kimligi", "belirtec"):
        (ev / ".kio_turn" / ad).write_text("GIZLI_ICERIK_" + ad, encoding="utf-8")
    ortam_ev = ortam | {"USERPROFILE": str(ev), "HOME": str(ev), "PATH": ""}   # PATH boş: ssh / scp bulunamaz
    r = subprocess.run([sys.executable, str(KOK / "deploy" / "oyun" / "gonder.py"), "--kuru", "--turn-gizli", "--p2p", "1"],
                       env=ortam_ev, capture_output=True, text=True, encoding="utf-8", timeout=30)
    bak(r.returncode == 0 and "TURN anahtarı" in r.stdout and ": var" in r.stdout and "/opt/karaokeio/turn-gizli/" in r.stdout
        and "KIO_P2P=1" in r.stdout, "--kuru --turn-gizli --p2p 1 adımları gösterir")
    bak("GIZLI_ICERIK" not in r.stdout + r.stderr, "TURN dosyalarının içeriği çıktıda yok")
    (ev / ".kio_turn" / "belirtec").unlink()
    r = subprocess.run([sys.executable, str(KOK / "deploy" / "oyun" / "gonder.py"), "--kuru", "--turn-gizli"],
                       env=ortam_ev, capture_output=True, text=True, encoding="utf-8", timeout=30)
    bak(r.returncode == 0 and ": yok" in r.stdout and "YEREL DOSYA YOK" in r.stdout and "oyun/.env neyse o" in r.stdout,
        "--kuru: TURN dosyası eksikse söyler, --p2p yoksa .env'e dokunmaz")
    r = subprocess.run([sys.executable, str(KOK / "deploy" / "oyun" / "gonder.py"), "--turn-gizli"],
                       env=ortam_ev, capture_output=True, text=True, encoding="utf-8", timeout=30)
    bak(r.returncode != 0 and "belirtec yok" in r.stderr, "--turn-gizli: yerel dosya eksikse bağlanmadan durur")
    shutil.rmtree(ev)
    dosya.unlink()
    d.rmdir()
    print("GEÇTİ" if not HATALAR else f"KALDI: {len(HATALAR)} madde")
    return 1 if HATALAR else 0


if __name__ == "__main__":
    sys.exit(main())
