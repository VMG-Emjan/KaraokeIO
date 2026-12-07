#!/usr/bin/env python
"""Site sunucusunu başlatır (yalnız Dublaj; Hep birlikte 2026-11-02'de kaldırıldı).

    python tools/party.py [--veri KLASÖR] [--port 8443]

Yerelde: telefonlar ev Wi-Fi'ından bağlanır; mikrofon için HTTPS şart olduğundan
kendinden imzalı sertifika üretilir, ilk açılışta "güvenli değil" uyarısı geçilir.
Windows güvenlik duvarı ilk çalıştırmada izin isteyebilir: "Özel ağlar"a izin ver.

--veri: Dublaj'ın kalıcı klasörü (odalar, ayrı ses deposu, raporlar, işçi belirteci).
KIO_DUBLAJ_DIR ortam değişkeni önce gelir. Eski kullanımda verilen şarkı klasörünün
yanındaki _dublaj kullanılır (şarkının kendisi artık okunmaz).

--public https://karaoke.vmnotebook.cloud/: internet sunucusunda, HTTPS'i
sonlandıran bir ters vekilin (Caddy) arkasında. Sertifika üretilmez, düz HTTP
dinlenir (deploy/oyun/README.md).
"""
from __future__ import annotations

import argparse
import os
import ssl
import sys
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
# Windows'ta HTTPS üzerinden sendfile, istemci indirmeyi yarıda kesince (ses
# öğesi parça parça ister) asyncio içinde çöküyor; düz parça yazımı kullan.
os.environ.setdefault("AIOHTTP_NOSENDFILE", "1")

from aiohttp import web  # noqa: E402

from kio.party.cert import ensure_cert, lan_ips  # noqa: E402
from kio.party.server import check_ffmpeg, make_app  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("eski", type=Path, nargs="?", help=argparse.SUPPRESS)   # eski kullanım: şarkı klasörü
    ap.add_argument("--veri", type=Path, default=None, help="Dublaj'ın kalıcı klasörü")
    ap.add_argument("--hesap", type=Path, default=None,
                    help="üyelik verisinin klasörü (hesap.db). Üyelik yalnız KIO_HESAP=1 ile açılır; kapalıyken /hesap/ 404")
    ap.add_argument("--port", type=int, default=8443)
    ap.add_argument("--no-browser", action="store_true", help="tarayıcıda açma")
    ap.add_argument("--ip", default=None, help="gösterilen adres (otomatik seçim yanlışsa, ör. VPN açıkken)")
    ap.add_argument("--public", default=None, metavar="URL",
                    help="ters vekil arkasında internet adresi: düz HTTP dinler")
    args = ap.parse_args()

    check_ffmpeg()
    veri = Path(os.environ.get("KIO_DUBLAJ_DIR") or args.veri
                or (args.eski.resolve().parent / "_dublaj" if args.eski else Path.home() / "KaraokeIO-dublaj"))
    if args.hesap:
        os.environ.setdefault("KIO_HESAP_DIR", str(args.hesap))
    if args.public:
        os.environ.setdefault("KIO_SITE", args.public.rstrip("/"))   # hesap e-postalarındaki bağlantıların kökü
        print(f"Adres: {args.public.rstrip('/')}/dublaj/\nVeri: {veri}\nDinlenen: http://0.0.0.0:{args.port}", flush=True)
        web.run_app(make_app(veri), host="0.0.0.0", port=args.port, print=None)
        return
    ips = lan_ips()
    if args.ip:
        ips = [args.ip] + [ip for ip in ips if ip != args.ip]
    if not ips:
        raise SystemExit("Yerel ağ adresi bulunamadı (Wi-Fi/Ethernet bağlı mı?)")
    cert, key = ensure_cert(ips)
    ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    ctx.load_cert_chain(cert, key)
    print(f"Telefonlar için: https://{ips[0]}:{args.port}/dublaj/")
    for ip in ips[1:]:
        print(f"  (başka ağ: https://{ip}:{args.port}/dublaj/)")
    print(f"Veri: {veri}\nDurdurmak için Ctrl+C.")
    if not args.no_browser:
        webbrowser.open(f"https://localhost:{args.port}/dublaj/")
    web.run_app(make_app(veri), host="0.0.0.0", port=args.port, ssl_context=ctx, print=None)


if __name__ == "__main__":
    main()
