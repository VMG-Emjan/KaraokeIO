"""Oyun modları: sitenin ayrı bölümleri.

Her mod kendi paketinde durur (kio/modes/<ad>/) ve site sunucusuna alt
uygulama olarak /<ad>/ altına bağlanır. Bir modun hatası öbürünü bozmaz.
Şu an tek mod Dublaj; Sırayla 2026-10-29'da, Hep birlikte 2026-11-02'de kaldırıldı.

Yeni mod: kio/modes/<ad>/ paketini yaz (ID, TITLE, DESC, make_app(veri)), MODES'a ekle.
"""
from __future__ import annotations

from pathlib import Path

from aiohttp import web

from . import dublaj

MODES = [dublaj]


def mount(app: web.Application, veri: Path) -> None:
    """Modları ana uygulamaya bağlar; /modes mod listesidir."""
    infos = []
    for mod in MODES:
        app.add_subapp(f"/{mod.ID}/", mod.make_app(veri))
        infos.append({"id": mod.ID, "title": mod.TITLE, "desc": mod.DESC, "url": f"/{mod.ID}/"})

    async def modes(_: web.Request) -> web.Response:
        return web.json_response(infos)

    async def bare(request: web.Request) -> web.Response:      # /dublaj → /dublaj/
        raise web.HTTPFound(request.path + "/")

    app.router.add_get("/modes", modes)
    for mod in MODES:
        app.router.add_get(f"/{mod.ID}", bare)
