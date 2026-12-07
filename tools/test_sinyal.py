#!/usr/bin/env python
"""P2P sinyali ve TURN kimliği sınaması (masaüstü uygulaması Aşama 2.2; kio/modes/dublaj/sinyal.py, turn.py).

    python tools/test_sinyal.py        # gerçek sunucu (tools/party.py) + WS istemcileri + taklit Cloudflare, ~20 sn

Ağ ve gerçek Cloudflare hesabı gerekmez: TURN ucu yereldeki taklit sunucuya gider (KIO_TURN_URL), gizli dosyalar
geçici klasörde sahte değerlerle. Bakılanlar:
- KIO_P2P yokken: /turn ve /p2p.js 404, rtc iletisi iletilmez (bugünkü davranış).
- from'u sunucu yazar; d süzülür; başka odaya, bilinmeyene, kendine iletilmez; yanlış type, büyük ileti, hız aşımı
  sessizce düşer ve bağlantı kopmaz; sunucuda ses dosyası oluşmaz, ses ucu istenmez.
- /turn: anahtarsız, yanlış anahtarla, bağlı olmayana 403; doğru oyuncuya Cloudflare'in listesi, no-store, önbellek,
  dakikada 10 sınırı; Cloudflare hata verince ve gizli dosya yokken STUN; dönüş süresinde gelmeyenin ve oda
  kapanınca kimliğin iptali, süre içinde dönenin iptal edilmemesi.
- Üretim kotası (inceleme, 2026-12-03): oda ve IP başına sınır aşılınca STUN (hata değil), önbellekten verilen sayılmaz.
- Birim: kapanan hedefe rtc yollanırken hata gönderene taşmaz; TURN istek kaydı oda kapanınca ve dönmeyende silinir.
Sunucu (Sunucu sınıfı) sınama kancalarıyla açılır (KIO_P2P_SINAMA=1); öteki P2P sınamaları da bunu kullanır.
"""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_dinleme import Ist  # noqa: E402

KOK = Path(__file__).resolve().parent.parent
PORT, CF_PORT = 8591, 8592
BASE = f"http://127.0.0.1:{PORT}/dublaj/"
A, B, C = "a1" * 16, "b2" * 16, "c3" * 16
SDP = "v=0\r\no=- 1 2 IN IP4 127.0.0.1\r\ns=-\r\nt=0 0\r\n"
DONUS = 1.0


class Sunucu:
    """tools/party.py alt süreçte; geçici Dublaj kökü."""

    def __init__(self, ddir: Path, ek: dict):
        self.env = os.environ | {"KIO_DUBLAJ_DIR": str(ddir), "KIO_ODA_BOS": "60", "KIO_ISCI_TOKEN": "",
                                 "KIO_YONETIM_TOKEN": "yonet", "PYTHONIOENCODING": "utf-8", "KIO_P2P_SINAMA": "1"} | ek
        for k in ("KIO_P2P", "KIO_TURN_GIZLI", "KIO_TURN_URL", "KIO_TURN_IP_SAATTE", "KIO_TURN_ODA_SAATTE"):
            if k not in ek:
                self.env.pop(k, None)
        self.proc = None

    def __enter__(self):
        self.proc = subprocess.Popen([sys.executable, str(KOK / "tools" / "party.py"), "--port", str(PORT),
                                      "--public", f"http://127.0.0.1:{PORT}/", "--no-browser"], env=self.env, cwd=KOK,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                urllib.request.urlopen(BASE + "durum", timeout=1)
                return self
            except OSError:
                time.sleep(0.2)
        raise RuntimeError("sunucu açılmadı")

    def __exit__(self, *_):
        self.proc.terminate()
        self.proc.wait(timeout=10)


class Cloudflare:
    """Taklit Cloudflare Realtime TURN: kimlik üretir, iptalleri kaydeder; `bozuk` iken 500."""

    def __init__(self):
        self.uretilen: list[str] = []
        self.iptal: list[str] = []
        self.istekler: list[dict] = []
        self.bozuk = False

    async def ac(self):
        from aiohttp import web

        async def uret(r: web.Request) -> web.Response:
            self.istekler.append({"auth": r.headers.get("Authorization"), "kid": r.match_info["kid"], "govde": await r.json()})
            if self.bozuk or r.headers.get("Authorization") != "Bearer sahte-belirtec":
                return web.json_response({"error": "x"}, status=500)
            ad = f"kullanici{len(self.uretilen) + 1}"
            self.uretilen.append(ad)
            return web.json_response({"iceServers": [{"urls": ["stun:stun.taklit:3478"]},
                                                     {"urls": ["turn:turn.taklit:3478?transport=udp"], "username": ad,
                                                      "credential": "parola"}]}, status=201)

        async def iptal(r: web.Request) -> web.Response:
            self.iptal.append(r.match_info["ad"])
            return web.Response(status=204)

        app = web.Application()
        app.router.add_post("/keys/{kid}/credentials/generate-ice-servers", uret)
        app.router.add_post("/keys/{kid}/credentials/{ad}/revoke", iptal)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        await web.TCPSite(self.runner, "127.0.0.1", CF_PORT).start()

    async def kapat(self):
        await self.runner.cleanup()


async def oda_kur(s) -> str:
    async with s.post(BASE + "oda") as r:
        return (await r.json())["kod"]


async def turn_iste(s, kod: str, pid: str | None, anahtar: str | None, ip: str | None = None) -> tuple[int, dict | None, str]:
    h = {k: v for k, v in (("X-Pid", pid), ("X-Anahtar", anahtar), ("X-Forwarded-For", ip)) if v}
    async with s.get(BASE + f"o/{kod}/turn", headers=h) as r:
        govde = await r.json() if r.status == 200 else None
        return r.status, govde, r.headers.get("Cache-Control", "")


def rtc(to: str, d: dict, **ek) -> dict:
    return {"t": "rtc", "to": to, "d": d, **ek}


async def kapali(ddir: Path) -> None:
    import aiohttp
    with Sunucu(ddir, {}):
        async with aiohttp.ClientSession() as s:
            kod = await oda_kur(s)
            for yol in ("turn", "p2p.js"):
                async with s.get(BASE + f"o/{kod}/{yol}") as r:
                    assert r.status == 404, (yol, r.status)
            a, b = Ist("A", A), Ist("B", B)
            await a.bagla(s, BASE, kod)
            await b.bagla(s, BASE, kod)
            b.atla()
            await a.yolla(rtc(B, {"type": "offer", "sdp": SDP, "bag": "x1"}))
            await b.hic({"rtc"})
            await a.kapat()
            await b.kapat()
    print("  KIO_P2P yokken: /turn ve /p2p.js 404, rtc iletilmiyor")


async def sinyal(s, kod: str, kod2: str, ddir: Path) -> tuple[Ist, Ist]:
    a, b, c = Ist("A", A), Ist("B", B), Ist("C", C)
    await a.bagla(s, BASE, kod)
    await b.bagla(s, BASE, kod)
    await c.bagla(s, BASE, kod2)
    async with s.get(BASE + f"o/{kod}/p2p.js") as r:
        assert r.status == 200 and "KIOP2P" in await r.text()

    # from'u sunucu yazar, d süzülür (bilinmeyen alan düşer)
    b.atla()
    await a.yolla(rtc(B, {"type": "offer", "sdp": SDP, "bag": "aBag1", "hedef": None, "ses": "x" * 100}, **{"from": C}))
    _, m = await b.bekle("rtc")
    assert m["from"] == A and m["d"] == {"type": "offer", "sdp": SDP, "bag": "aBag1", "hedef": None}, m
    aday = {"candidate": "candidate:1 1 udp 2122260223 10.0.0.5 50000 typ host", "sdpMid": "0", "sdpMLineIndex": 0,
            "usernameFragment": "abcd", "fazla": 1}
    await a.yolla(rtc(B, {"type": "candidate", "candidate": aday, "bag": "aBag1", "hedef": "bBag1"}))
    _, m = await b.bekle("rtc")
    assert m["d"]["candidate"] == {k: aday[k] for k in ("candidate", "sdpMid", "sdpMLineIndex", "usernameFragment")}
    assert m["d"]["hedef"] == "bBag1"
    print("  from sunucunun, sahte from ezildi; d yalnız bilinen alanlarla")

    # başka oda, bilinmeyen, kendine; yanlış type, bozuk alanlar, büyük ileti: düşer, bağlantı kopmaz
    a.atla(), b.atla(), c.atla()
    dusenler = [rtc(C, {"type": "offer", "sdp": SDP, "bag": "k"}),                 # başka odadaki oyuncu
                rtc("f" * 32, {"type": "offer", "sdp": SDP, "bag": "k"}),          # odada yok
                rtc(A, {"type": "offer", "sdp": SDP, "bag": "k"}),                 # kendine
                rtc(B, {"type": "bye", "bag": "k"}),                               # yanlış type
                rtc(B, {"type": "offer", "sdp": "ses verisi", "bag": "k"}),        # SDP değil
                rtc(B, {"type": "offer", "sdp": SDP}),                              # bağlantı kimliği yok
                rtc(B, {"type": "offer", "sdp": SDP, "bag": "k/../x"}),            # kimlik biçimi
                rtc(B, {"type": "candidate", "candidate": {"candidate": "x" * 2000}, "bag": "k"}),
                rtc(B, {"type": "offer", "sdp": SDP + "a=x\r\n" * 4000, "bag": "k"}),   # ~24 KB > 16 KB
                {"to": B, "t": "rtc", "d": {"type": "offer", "sdp": SDP + "a=" + "ş" * 8500, "bag": "k"}}]   # t sonda; 8,6 bin karakter, 17 KB
    for m in dusenler:
        await a.ws.send_str(json.dumps(m, ensure_ascii=False))
    await b.hic({"rtc"}, 0.6)
    await c.hic({"rtc"}, 0.1)
    await a.hic({"rtc"}, 0.1)
    await a.yolla(rtc(B, {"type": "answer", "sdp": SDP, "bag": "k"}))
    _, m = await b.bekle("rtc")
    assert m["d"]["type"] == "answer" and not a.ws.closed
    print(f"  {len(dusenler)} uymayan ileti düştü (başka oda, bilinmeyen, kendine, type, SDP, kimlik, aday, 16 KB); bağlantı açık")

    # oturum açmamış (hello'suz) bağlantının rtc'si iletilmez
    import aiohttp
    async with s.ws_connect(BASE + f"o/{kod}/ws") as ws:
        await ws.send_json(rtc(B, {"type": "offer", "sdp": SDP, "bag": "k"}))
        await b.hic({"rtc"}, 0.4)

    # hız sınırı: art arda 300 iletinin bir kısmı geçer (kova 120 + dolum), kalanı düşer; bağlantı açık
    b.atla()
    for i in range(300):
        await a.yolla(rtc(B, {"type": "candidate", "candidate": {"candidate": f"candidate:{i}"}, "bag": "k"}))
    await asyncio.sleep(0.8)
    gecen = sum(1 for _, m in b.gelen[b.i:] if m.get("t") == "rtc")
    assert 110 <= gecen < 200, gecen
    b.atla()
    await asyncio.sleep(0.5)
    await a.yolla(rtc(B, {"type": "answer", "sdp": SDP, "bag": "k"}))
    await b.bekle("rtc")
    print(f"  hız sınırı: 300 iletinin {gecen}'i geçti, kalanı düştü; dolunca yine iletiyor")

    # sunucu ses taşımıyor: ses deposu boş, ses ucu hiç istenmedi
    ses_dir = ddir / "ses"
    assert not ses_dir.exists() or not any(p.is_file() for p in ses_dir.rglob("*"))
    gunluk = "".join(p.read_text(encoding="utf-8") for p in (ddir / "log").glob("*.log"))
    assert "/ses/" not in gunluk
    print("  sunucuda ses dosyası yok, ses ucu istenmedi")
    await c.kapat()
    return a, b


async def turn_sinamasi(s, kod: str, a: Ist, b: Ist, cf: Cloudflare, gizli: Path) -> None:
    assert (await turn_iste(s, kod, None, None))[0] == 403
    assert (await turn_iste(s, kod, A, None))[0] == 403
    assert (await turn_iste(s, kod, A, "0" * 64))[0] == 403
    assert (await turn_iste(s, kod, "9" * 32, "0" * 64))[0] == 403
    durum, g, cc = await turn_iste(s, kod, A, a.anahtar)
    assert durum == 200 and cc == "no-store" and g["turn"] and g["ttl"] == 3600, (durum, g, cc)
    assert g["iceServers"][1]["username"] == "kullanici1" and g["iceServers"][1]["credential"] == "parola"
    assert cf.istekler[-1] == {"auth": "Bearer sahte-belirtec", "kid": "sahte-kimlik", "govde": {"ttl": 3600}}
    durum, g2, _ = await turn_iste(s, kod, A, a.anahtar)
    assert durum == 200 and g2["iceServers"] == g["iceServers"] and len(cf.uretilen) == 1        # önbellekten
    print("  /turn: anahtarsız, yanlış anahtar, bilinmeyen 403; doğru oyuncuya Cloudflare listesi, no-store, önbellek")

    for _ in range(8):
        assert (await turn_iste(s, kod, A, a.anahtar))[0] == 200
    assert (await turn_iste(s, kod, A, a.anahtar))[0] == 429                                    # 11. istek
    print("  /turn: oyuncu başına dakikada 10, 11. istek 429")

    # Cloudflare hata verince STUN
    cf.bozuk = True
    durum, g, _ = await turn_iste(s, kod, B, b.anahtar)
    assert durum == 200 and not g["turn"] and all("turn:" not in json.dumps(x) for x in g["iceServers"]), g
    cf.bozuk = False
    durum, g, _ = await turn_iste(s, kod, B, b.anahtar)
    assert g["turn"] and g["iceServers"][1]["username"] == "kullanici2"
    print("  Cloudflare 500 verince STUN listesi, düzelince kimlik")

    # bağlı olmayana 403; kısa kopmada iptal yok, dönmeyende DONUS sonra iptal
    await a.kapat()
    await asyncio.sleep(0.2)
    assert (await turn_iste(s, kod, A, a.anahtar))[0] == 403
    await a.bagla(s, BASE, kod)
    await asyncio.sleep(DONUS + 1.0)
    assert "kullanici1" not in cf.iptal, cf.iptal
    await b.kapat()
    for _ in range(40):
        if "kullanici2" in cf.iptal:
            break
        await asyncio.sleep(0.1)
    assert "kullanici2" in cf.iptal, cf.iptal
    print(f"  bağlantısı kopan 403; {DONUS:.0f} sn içinde dönen iptal edilmedi, dönmeyenin kimliği iptal")

    # gizli dosya yokken STUN (dosyalar her istekte okunur)
    await b.bagla(s, BASE, kod)
    sakla = gizli.with_name("gizli-yok")
    gizli.rename(sakla)
    try:
        durum, g, _ = await turn_iste(s, kod, B, b.anahtar)
        assert durum == 200 and not g["turn"] and g["iceServers"] == [{"urls": ["stun:stun.cloudflare.com:3478"]}], g
    finally:
        sakla.rename(gizli)
    print("  gizli dosya yokken STUN listesi")

    # oda kapanınca (yönetim) bütün kimlikler iptal
    async with s.post(BASE + f"yonetim/oda/{kod}/kapat", headers={"Authorization": "Bearer yonet"}) as r:
        assert r.status == 200
    for _ in range(40):
        if "kullanici1" in cf.iptal:
            break
        await asyncio.sleep(0.1)
    assert "kullanici1" in cf.iptal, cf.iptal
    print("  oda kapanınca kimlik iptal edildi")


async def acik(ddir: Path) -> None:
    import aiohttp
    gizli = ddir.parent / "turn-gizli"
    gizli.mkdir(parents=True)
    (gizli / "anahtar_kimligi").write_text("sahte-kimlik", encoding="utf-8")
    (gizli / "belirtec").write_text("sahte-belirtec\n", encoding="utf-8")
    cf = Cloudflare()
    await cf.ac()
    try:
        with Sunucu(ddir, {"KIO_P2P": "1", "KIO_TURN_GIZLI": str(gizli), "KIO_TURN_URL": f"http://127.0.0.1:{CF_PORT}/keys",
                           "KIO_P2P_DONUS": str(DONUS)}):
            async with aiohttp.ClientSession() as s:
                kod, kod2 = await oda_kur(s), await oda_kur(s)
                a, b = await sinyal(s, kod, kod2, ddir)
                await turn_sinamasi(s, kod, a, b, cf, gizli)
                gunluk = "".join(p.read_text(encoding="utf-8") for p in (ddir / "log").glob("*.log"))
                assert "sahte-belirtec" not in gunluk and "parola" not in gunluk
                for x in (a, b):
                    if not x.ws.closed:
                        await x.kapat()
    finally:
        await cf.kapat()


async def kota(ddir: Path) -> None:
    """Üretim kotası: oda başına 2, IP başına 3 (sınama değerleri; gerçekte 40 / 30). Aşılınca STUN."""
    import aiohttp
    gizli = ddir.parent / "turn-gizli"
    gizli.mkdir(parents=True)
    (gizli / "anahtar_kimligi").write_text("sahte-kimlik", encoding="utf-8")
    (gizli / "belirtec").write_text("sahte-belirtec", encoding="utf-8")
    cf = Cloudflare()
    await cf.ac()
    try:
        with Sunucu(ddir, {"KIO_P2P": "1", "KIO_TURN_GIZLI": str(gizli), "KIO_TURN_URL": f"http://127.0.0.1:{CF_PORT}/keys",
                           "KIO_TURN_ODA_SAATTE": "2", "KIO_TURN_IP_SAATTE": "3"}):
            async with aiohttp.ClientSession() as s:
                kod, kod2 = await oda_kur(s), await oda_kur(s)
                oy = {pid: Ist(pid[:2], pid) for pid in ("e5" * 16, "f6" * 16, "a7" * 16, "b8" * 16, "c9" * 16)}
                p1, p2, p3, p4, p5 = oy.values()
                for x, k in ((p1, kod), (p2, kod), (p3, kod), (p4, kod2), (p5, kod2)):
                    await x.bagla(s, BASE, k)

                async def turn(x: Ist, k: str, ip: str) -> bool:
                    durum, g, _ = await turn_iste(s, k, x.pid, x.anahtar, ip)
                    assert durum == 200, durum
                    return g["turn"]

                ev, oteki = "10.0.0.1", "10.0.0.2"
                assert await turn(p1, kod, ev) and await turn(p2, kod, ev)
                assert not await turn(p3, kod, oteki)                      # oda başına 2 doldu (başka IP de olsa)
                assert await turn(p1, kod, ev)                              # önbellekten: sayılmaz
                assert await turn(p4, kod2, ev)                             # IP'nin 3.'sü
                assert not await turn(p5, kod2, ev)                         # IP başına 3 doldu
                assert await turn(p5, kod2, oteki)                          # başka IP: yer var
                assert len(cf.uretilen) == 4, cf.uretilen
                for x in oy.values():
                    await x.kapat()
    finally:
        await cf.kapat()
    print("  üretim kotası: oda başına ve IP başına sınır aşılınca STUN (hata değil); önbellekten verilen sayılmadı")


def birim() -> None:
    """Sunucusuz: sinyal.ilet kapanan hedefte, turn.istek temizliği."""
    sys.path.insert(0, str(KOK))
    from types import SimpleNamespace
    from kio.modes.dublaj import sinyal as S, turn as T

    class KapananWS:
        closed = False

        async def send_str(self, _):
            raise ConnectionResetError("Cannot write to closing transport")

    sy = S.Sinyal()
    oda = SimpleNamespace(kod="K", players={B: {"ws": KapananWS()}})
    m = rtc(B, {"type": "offer", "sdp": SDP, "bag": "k"})
    asyncio.run(sy.ilet(oda, m, A, json.dumps(m)))                 # istisna gönderene taşmamalı
    assert sy.dusen == 1 and sy.iletilen == 0, (sy.dusen, sy.iletilen)
    for _ in range(S.KOVA_SARKI):
        assert sy.izin_sarki("K", A)
    assert not sy.izin_sarki("K", A) and sy.izin_sarki("K", B)       # oyuncu başına ayrı kova
    sy.unut("K")
    assert not sy.kova_sarki

    async def temizlik() -> None:
        t = T.Turn(None)
        assert t.sinir("K", A) and t.sinir("K", B) and t.sinir("L", A)
        await t.oda_kapandi("K")
        assert set(t.istek) == {("L", A)}, t.istek
        T.DONUS = 0.05
        t.koptu("L", A, lambda: False)                                # kimliği olmayan (STUN almış) da
        await asyncio.sleep(0.2)
        assert not t.istek, t.istek
        await t.kapat()
    asyncio.run(temizlik())

    from kio.modes.dublaj import sarki as K

    async def zamanlayici() -> None:                                  # oda kapanınca kopma zamanlayıcısı iptal
        oda2 = SimpleNamespace(atilan=set(), p2p_oy={}, p2p_gorev=set(), players={})
        K.koptu(oda2, A)
        g = next(iter(oda2.p2p_gorev))
        K.kapandi(oda2)
        await asyncio.gather(g, return_exceptions=True)
        assert g.cancelled() and not oda2.p2p_gorev
    asyncio.run(zamanlayici())
    print("  birim: kapanan hedefe rtc düştü, gönderen etkilenmedi; şarkı iletisi kovası oyuncu başına;"
          " TURN istek kaydı oda kapanınca ve dönmeyende silindi; oda kapanınca P2P zamanlayıcısı iptal")


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="kio-sinyal-"))
    try:
        print("P2P sinyali ve TURN:")
        birim()
        asyncio.run(kapali(tmp / "kapali" / "dublaj"))
        asyncio.run(acik(tmp / "acik" / "dublaj"))
        asyncio.run(kota(tmp / "kota" / "dublaj"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("GEÇTİ")


if __name__ == "__main__":
    main()
