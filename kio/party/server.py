"""Site sunucusu (aiohttp): giriş, ortak dosyalar ve oyun modları.

/ giriş ekranına (/dublaj/) gider. Ortak görsel dil ve yardımcılar (kio.css,
kio.js, kio-dinle.js, kio-dil.js) bütün sayfalara buradan verilir; modlar
kio/modes'tan /<ad>/ altına bağlanır.

Hep birlikte (lobi, /host, aynı anda söyleme, kio.mixdown ile birleştirme)
2026-11-02'de kaldırıldı (Güven: "Sadece dublaj modu ile devam edilecek");
eski kod git geçmişinde.
"""
from __future__ import annotations

import shutil
import time
from pathlib import Path

from aiohttp import web

STATIC = Path(__file__).parent / "static"
EXT = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/aac": "aac",
       "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-wav": "wav"}


def now_ms() -> float:
    return time.time() * 1000


def make_app(veri: Path) -> web.Application:
    """veri: modların kalıcı klasörü (Dublaj: odalar, ayrı ses deposu, raporlar, işçi belirteci)."""
    app = web.Application(client_max_size=40 * 1024 * 1024)

    async def shared(request: web.Request) -> web.FileResponse:
        """Ortak görsel dil (kio.css, kio.js), dinleme (kio-dinle.js), İngilizce sözlük (kio-dil.js)."""
        return web.FileResponse(STATIC / request.match_info["name"], headers={"Cache-Control": "no-cache"})

    async def ana(_: web.Request) -> web.Response:   # 2026-10-29: site giriş ekranıyla açılır
        raise web.HTTPFound("/dublaj/")

    app.router.add_get("/", ana)
    app.router.add_get(r"/{name:kio(?:-dinle|-dil)?\.(?:css|js)}", shared)
    from ..modes import mount        # oyun modları sitenin bölümleri (/dublaj/)
    mount(app, veri)
    from ..hesap import mount as hesap_bagla   # üyelik (/hesap/): KIO_HESAP=1 değilse bağlanmaz (karar 4.2 a, 4.8 a)
    hesap_bagla(app)
    return app


def check_ffmpeg() -> None:
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg bulunamadı (PATH'te olmalı)")
