"""Canlı sitede P2P yayın denetimi (deploy/oyun/README.md "Canlı P2P açılışı"). Gönderimden sonra çalıştırılır.

    python tools/canli_p2p_denetim.py                                   # https://karaoke.vmnotebook.cloud/dublaj/
    python tools/canli_p2p_denetim.py --site http://127.0.0.1:8590/dublaj/

Bir oda kurar, tek oyuncuyla ("Denetim") bağlanır, /o/<KOD>/turn'u oyuncunun kimliği + anahtarıyla ister:
- /dublaj/ 200, /o/<KOD>/p2p.js 200 (bayrak açık), /turn 200 + no-store, TURN adresleri (turn: / turns:) var mı.
- Yanıttaki kullanıcı adı ve parola (credential) yazdırılmaz; yalnız adres şemaları ve sayıları.
Oda boş kalınca kendiliğinden kapanır (5 dk). Cloudflare'de bir kimlik üretir (oyuncu çıkınca 60 sn sonra iptal edilir).
Çıkış kodu: 0 TURN var, 1 bir adım KALDI, 2 P2P açık ama yalnız STUN (TURN anahtarı yok ya da Cloudflare hata verdi).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
import uuid

import aiohttp

sys.stdout.reconfigure(encoding="utf-8")
ZAMAN = aiohttp.ClientTimeout(total=15)


async def welcome_bekle(ws) -> dict:
    async for msg in ws:
        if msg.type == aiohttp.WSMsgType.TEXT and (m := json.loads(msg.data)).get("t") == "welcome":
            return m
    raise AssertionError("welcome gelmedi")


def adresler(ice: list[dict]) -> dict[str, int]:
    """iceServers → {şema: sayı} (stun, turn, turns); kimlik bilgisi dokunulmaz."""
    say: dict[str, int] = {}
    for s in ice:
        urls = s.get("urls")
        for u in [urls] if isinstance(urls, str) else urls or []:
            sema = str(u).split(":", 1)[0]
            say[sema] = say.get(sema, 0) + 1
    return say


async def denetle(site: str) -> int:
    site = site.rstrip("/") + "/"
    async with aiohttp.ClientSession(timeout=ZAMAN) as s:
        async with s.get(site) as r:
            print(f"{site} → {r.status}")
            if r.status != 200:
                return 1
        async with s.post(site + "oda") as r:
            kod = (await r.json())["kod"]
        print(f"oda kuruldu: {kod}")
        async with s.get(f"{site}o/{kod}/p2p.js") as r:
            print(f"p2p.js → {r.status}" + ("" if r.status == 200 else "  (P2P kapalı: KIO_P2P=1 değil)"))
            if r.status != 200:
                return 1
        ws_adres = site.replace("https://", "wss://", 1).replace("http://", "ws://", 1) + f"o/{kod}/ws"
        pid = uuid.uuid4().hex
        async with s.ws_connect(ws_adres) as ws:
            await ws.send_json({"t": "hello", "pid": pid, "name": "Denetim", "av": 0})
            anahtar = (await welcome_bekle(ws)).get("anahtar")
            async with s.get(f"{site}o/{kod}/turn", headers={"X-Pid": pid, "X-Anahtar": anahtar or ""}) as r:
                govde = await r.json(content_type=None) if r.status == 200 else None
                cc = r.headers.get("Cache-Control", "")
                print(f"turn → {r.status}, Cache-Control: {cc or '(yok)'}")
        if not govde or cc != "no-store":
            return 1
        say = adresler(govde.get("iceServers") or [])
        print(f"turn: {govde.get('turn')}, ttl: {govde.get('ttl')}, adresler: {say}")
        if govde.get("turn") and (say.get("turn") or say.get("turns")):
            print("GEÇTİ: TURN adresleri var")
            return 0
        print("UYARI: yalnız STUN (TURN anahtarı yok, kota dolu ya da Cloudflare hata verdi)")
        return 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="https://karaoke.vmnotebook.cloud/dublaj/")
    return asyncio.run(denetle(ap.parse_args().site))


if __name__ == "__main__":
    sys.exit(main())
