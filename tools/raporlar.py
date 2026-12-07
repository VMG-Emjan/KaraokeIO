"""Raporları incele, bildirim gelince içeriği kaldır (Hukuki Uyum S1 / K8, 2026-11-05).

kio/rapor.py raporları <veri>/raporlar/<id>/rapor.json (+ foto.jpg ya da kopya.<uzantı>) olarak yazar; bu araç onları okur.
Rapor türleri (2026-11-23, K7): foto, ad, sohbet (metin rapor.json'da "icerik"), kayit, altyazi, emoji.
Kaldırma komutları çalışan sunucunun yönetim uçlarına gider (kio/modes/dublaj/server.py, /dublaj/yonetim/...):
belirteç KIO_YONETIM_TOKEN ya da <veri>/yonetim_token. Belirteç ekrana ve günlüğe yazılmaz.

Sunucuda (konteynerin içinde, veri /songs/_dublaj):
    docker compose exec karaokeio-oyun python tools/raporlar.py listele
    docker compose exec karaokeio-oyun python tools/raporlar.py goster <rapor id>
    docker compose exec karaokeio-oyun python tools/raporlar.py odalar
    docker compose exec karaokeio-oyun python tools/raporlar.py foto-sil <KOD> <oyuncu kimliği>
    docker compose exec karaokeio-oyun python tools/raporlar.py altyazi-sil <KOD>
    docker compose exec karaokeio-oyun python tools/raporlar.py kayit-sil <KOD> <bölüm numarası>
    docker compose exec karaokeio-oyun python tools/raporlar.py mesaj-sil <KOD> <mesaj kimliği>
    docker compose exec karaokeio-oyun python tools/raporlar.py emoji-sil <KOD> <emoji kimliği>
Bölüm, mesaj ve emoji kimliği raporun "oge" alanında yazar (kayıtta "video:bölüm:dosya"); "odalar" da listeler.
    docker compose exec karaokeio-oyun python tools/raporlar.py kapat <KOD>
Yerelde: --veri <klasör> --sunucu https://localhost:8443 (kendinden imzalı sertifika kabul edilir).
"""
from __future__ import annotations

import argparse
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

VARSAYILAN_VERI = Path("/songs/_dublaj") if Path("/songs/_dublaj").exists() else Path.home() / "KaraokeIO-dublaj"


def raporlar(veri: Path) -> list[tuple[str, dict]]:
    kok = veri / "raporlar"
    out = []
    for d in sorted(kok.glob("*/rapor.json"), reverse=True):
        try:
            out.append((d.parent.name, json.loads(d.read_text(encoding="utf-8"))))
        except (OSError, ValueError):
            pass
    return out


def listele(args) -> None:
    L = raporlar(args.veri)
    if not L:
        print("rapor yok")
        return
    print(f"{'id':<32} {'tür':<8} {'oda':<7} {'hedef':<12} {'kimden':<12} {'sonuç':<9} öğe")
    for rid, r in L:
        sonuc = r.get("sonuc") or ("bekliyor" if r.get("tur") in ("foto", "ad", "kayit") else "-")   # ötekilerde oylama yok
        print(f"{rid:<32} {r.get('tur', '?'):<8} {r.get('oda', '?'):<7} {r['hedef'].get('ad', '')[:12]:<12} "
              f"{r['kimden'].get('ad', '')[:12]:<12} {sonuc:<9} {r.get('oge') or ''}")


def goster(args) -> None:
    d = args.veri / "raporlar" / args.id
    f = d / "rapor.json"
    if d.parent != args.veri / "raporlar" or not f.exists():
        sys.exit("böyle bir rapor yok")
    r = json.loads(f.read_text(encoding="utf-8"))
    print(json.dumps(r, ensure_ascii=False, indent=1))
    print("zaman:", time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r.get("at", 0) / 1000)))
    for k in sorted(x for x in d.iterdir() if x.name != "rapor.json"):
        print("içeriğin kopyası:", k)


def belirtec(veri: Path) -> str:
    t = os.environ.get("KIO_YONETIM_TOKEN") or ""
    if not t and (veri / "yonetim_token").exists():
        t = (veri / "yonetim_token").read_text(encoding="utf-8").strip()
    if not t:
        sys.exit("yönetim belirteci yok: KIO_YONETIM_TOKEN ya da <veri>/yonetim_token")
    return t


def istek(args, yol: str, post: bool = False):
    url = args.sunucu.rstrip("/") + "/dublaj/yonetim" + yol
    req = urllib.request.Request(url, method="POST" if post else "GET", data=b"" if post else None,
                                 headers={"Authorization": f"Bearer {belirtec(args.veri)}"})
    ctx = ssl._create_unverified_context() if url.startswith("https://") else None   # yerelde kendinden imzalı
    try:
        with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        sys.exit(f"sunucu {e.code}: {e.read().decode(errors='replace')[:200]}")


def odalar(args) -> None:
    for o in istek(args, "/odalar"):
        print(f"{o['kod']}  bağlı {o['oyuncu']}  video {o['video'] or '-'}  oda altyazısı {'var' if o['oda_altyazi'] else 'yok'}")
        for p in o["oyuncular"]:
            print(f"    {p['pid']}  {p['ad']}{'  (fotoğraf)' if p['foto'] else ''}")
        for k in o.get("kayitlar", []):
            print(f"    kayıt: bölüm {k['bolum']}  video {k['video']}  oyuncu {k['pid']}")
        for e in o.get("emojiler", []):
            print(f"    emoji: {e['id']}  oyuncu {e.get('kim')}")
        for m in o.get("mesajlar", []):
            print(f"    mesaj: {m['id']}  oyuncu {m['pid']}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--veri", type=Path, default=VARSAYILAN_VERI, help="Dublaj'ın kalıcı klasörü")
    ap.add_argument("--sunucu", default=os.environ.get("KIO_YONETIM_SUNUCU", "http://127.0.0.1:8080"),
                    help="çalışan oyun sunucusu (konteynerin içinden varsayılan doğru)")
    alt = ap.add_subparsers(dest="komut", required=True)
    alt.add_parser("listele", help="raporlar, en yeni üstte")
    g = alt.add_parser("goster", help="bir raporun ayrıntısı")
    g.add_argument("id")
    alt.add_parser("odalar", help="açık odalar ve oyuncuları")
    f = alt.add_parser("foto-sil", help="odada bir oyuncunun fotoğrafını kaldır")
    f.add_argument("kod")
    f.add_argument("pid")
    a = alt.add_parser("altyazi-sil", help="odanın yüklenen altyazısını kaldır")
    a.add_argument("kod")
    for ad, oge, yardim in (("kayit-sil", "bolum", "odada bir bölümün kaydını kaldır (dosya silinir)"),
                            ("mesaj-sil", "mesaj", "odada bir sohbet mesajını kaldır"),
                            ("emoji-sil", "emoji", "odada bir özel emojiyi kaldır")):
        x = alt.add_parser(ad, help=yardim)
        x.add_argument("kod")
        x.add_argument(oge)
    k = alt.add_parser("kapat", help="odayı hemen kapat, içeriğini sil")
    k.add_argument("kod")
    args = ap.parse_args()
    if args.komut == "listele":
        listele(args)
    elif args.komut == "goster":
        goster(args)
    elif args.komut == "odalar":
        odalar(args)
    elif args.komut == "foto-sil":
        print(istek(args, f"/oda/{args.kod}/foto/{args.pid}/sil", post=True))
    elif args.komut == "altyazi-sil":
        print(istek(args, f"/oda/{args.kod}/altyazi/sil", post=True))
    elif args.komut == "kayit-sil":
        print(istek(args, f"/oda/{args.kod}/kayit/{args.bolum}/sil", post=True))
    elif args.komut == "mesaj-sil":
        print(istek(args, f"/oda/{args.kod}/mesaj/{args.mesaj}/sil", post=True))
    elif args.komut == "emoji-sil":
        print(istek(args, f"/oda/{args.kod}/emoji/{args.emoji}/sil", post=True))
    elif args.komut == "kapat":
        print(istek(args, f"/oda/{args.kod}/kapat", post=True))


if __name__ == "__main__":
    main()
