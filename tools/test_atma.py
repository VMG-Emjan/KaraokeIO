#!/usr/bin/env python
"""Odadan atma ve davet sınaması (kio/modes/dublaj/atma.py, 2026-12-07). Ağ, şarkı ve tarayıcı gerekmez.

    python tools/test_atma.py [--arayuz [--shots <klasör>]]

--arayuz (Playwright, yerel sunucu, ağ gerekmez): sahip oyuncu menüsünden onaylayıp atar, atılanın giriş kartında
kalıcı yazı, davetsiz yeniden deneme reddedilir, sahip çarktan davet üretir, atılan bağlantıyla girer.

Sınanan (P2P bayrağı kapalı; IP'ler X-Forwarded-For ile):
- Oda sahibi ilk giren; sahip olmayan atamaz, davet üretemez; sahip kendini atamaz.
- Atılan aynı kimlik + anahtarla, yeni kimlikle aynı IP'den giremez (hata yazısı, WS 4003). Aynı IP'den daha önce
  girmiş atılmamış oyuncu ve başka IP'den yeni kişi kodla girer (normal giriş değişmedi).
- Davetle girer, engeli kalkar; aynı davet ikinci kez çalışmaz; süresi dolmuş davet çalışmaz.
- Yönetim uçları (at, davet) belirteç ister; bayrak kapalıyken de var.
- state.json'da engel var, düz IP yok; tuz oda klasöründe değil. Sunucu yeniden başlayınca engel ve sahip durur.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from aiohttp import WSMsgType  # noqa: E402
from aiohttp.test_utils import TestClient, TestServer  # noqa: E402

from kio.modes.dublaj import atma, server as S  # noqa: E402

YONETIM = "sinama-yonetim-belirteci"
IP_SAHIP, IP_EV, IP_BASKA = "10.0.0.1", "10.0.0.2", "10.0.0.9"


async def oku(ws, kosul, sure: float = 3.0) -> dict:
    """kosul(ileti) tutana dek okur; bağlantı kapanırsa {"_kapandi": kod}."""
    son = time.monotonic() + sure
    while True:
        kalan = son - time.monotonic()
        if kalan <= 0:
            raise AssertionError("beklenen ileti gelmedi")
        msg = await ws.receive(timeout=kalan)
        if msg.type in (WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.CLOSING):
            return {"_kapandi": ws.close_code}
        if msg.type == WSMsgType.TEXT and kosul(m := json.loads(msg.data)):
            return m


async def gir(c, kod: str, ip: str, ad: str, pid: str | None = None, anahtar: str | None = None, davet: str | None = None):
    """hello → (ws, yanıt). Yanıt welcome ya da error."""
    ws = await c.ws_connect(f"/o/{kod}/ws", headers={"X-Forwarded-For": ip})
    await ws.send_json({"t": "hello", "pid": pid, "name": ad, "av": 0, "anahtar": anahtar, **({"davet": davet} if davet else {})})
    return ws, await oku(ws, lambda m: m.get("t") in ("welcome", "error"))


async def reddedildi(c, kod: str, ip: str, ad: str, **kw) -> None:
    ws, m = await gir(c, kod, ip, ad, **kw)
    assert m.get("t") == "error" and m.get("atildi") and m["text"] == atma.ENGEL_YAZI, m
    assert (await oku(ws, lambda _: False)).get("_kapandi") == atma.ATILDI
    await ws.close()


async def girdi(c, kod: str, ip: str, ad: str, **kw):
    ws, m = await gir(c, kod, ip, ad, **kw)
    assert m.get("t") == "welcome", m
    return ws, m


async def yonetim(c, yol: str, belirtec: str | None = YONETIM):
    r = await c.post(f"/yonetim/{yol}", headers={"Authorization": f"Bearer {belirtec}"} if belirtec else {})
    return r.status, (await r.json() if r.status == 200 else None)


async def birinci(kok: Path) -> dict:
    """Sahip, atma, davet. → yeniden başlama sınamasına gereken kimlikler."""
    app = S.make_app(kok)
    async with TestClient(TestServer(app)) as c:
        kod = (await (await c.post("/oda")).json())["kod"]
        room = app["kio_odalar"].acik[kod]
        ws_s, w = await girdi(c, kod, IP_SAHIP, "Sahip")
        sahip, an_s = w["pid"], w["anahtar"]
        ws_b, w = await girdi(c, kod, IP_EV, "Bora")
        bora, an_b = w["pid"], w["anahtar"]
        ws_c, w = await girdi(c, kod, IP_EV, "Cem")              # aynı evden (aynı IP) ikinci oyuncu
        cem, an_c = w["pid"], w["anahtar"]
        st = await oku(ws_s, lambda m: m.get("t") == "state" and len(m["players"]) == 3)
        assert st["sahip"] == sahip and room.sahip == sahip, (st["sahip"], sahip)
        print("  sahip: odaya ilk giren, durumda 'sahip'")

        await ws_b.send_json({"t": "at", "pid": sahip})
        assert "yalnız oda sahibi" in (await oku(ws_b, lambda m: m.get("t") == "error"))["text"]
        await ws_b.send_json({"t": "davet"})
        assert "yalnız oda sahibi" in (await oku(ws_b, lambda m: m.get("t") == "error"))["text"]
        await ws_s.send_json({"t": "at", "pid": sahip})
        await asyncio.sleep(0.2)
        assert not room.atilan and not room.davetler, (room.atilan, room.davetler)
        assert await yonetim(c, f"oda/{kod}/at/{cem}", None) == (401, None)
        assert await yonetim(c, f"oda/{kod}/davet", "yanlis") == (401, None)
        print("  sahip olmayan atamadı, davet üretemedi; sahip kendini atamadı; yönetim uçları belirteçsiz 401")

        await ws_s.send_json({"t": "at", "pid": bora})
        assert (await oku(ws_b, lambda _: False)).get("_kapandi") == atma.ATILDI
        assert (await oku(ws_s, lambda m: m.get("t") == "chat" and "odadan çıkarıldı" in m["text"]))
        await reddedildi(c, kod, IP_EV, "Bora", pid=bora, anahtar=an_b)
        await reddedildi(c, kod, IP_EV, "Bora2")                   # yeni kimlik, aynı IP
        await reddedildi(c, kod, IP_BASKA, "Bora3", pid=bora, anahtar=an_b)   # aynı kimlik, başka IP
        await ws_c.close()
        ws_c, _ = await girdi(c, kod, IP_EV, "Cem", pid=cem, anahtar=an_c)    # aynı evden atılmamış oyuncu döner
        ws_d, w = await girdi(c, kod, IP_BASKA, "Deniz")                       # normal giriş değişmedi
        deniz = w["pid"]
        print("  atılan: aynı kimlikle, yeni kimlik + aynı IP'yle, aynı kimlik + başka IP'yle giremedi (4003, yazı);"
              " aynı evden eski oyuncu ve başka IP'den yeni kişi kodla girdi")

        metin = room.state_file.read_text(encoding="utf-8")
        assert bora in json.loads(metin)["engel"]["pid"] and len(json.loads(metin)["engel"]["ip"]) == 1
        assert not any(ip in metin for ip in (IP_SAHIP, IP_EV, IP_BASKA)), "state.json'da düz IP var"
        assert (kok / "atma_tuz").exists() and not list(room.root.glob("*tuz*"))
        print("  state.json: engel (kimlik + IP özeti) var, düz IP yok; tuz oda klasöründe değil")

        await ws_s.send_json({"t": "davet"})
        tok = (await oku(ws_s, lambda m: m.get("t") == "davet"))["davet"]
        assert tok not in room.state_file.read_text(encoding="utf-8"), "düz davet belirteci diske yazıldı"
        ws_b, _ = await girdi(c, kod, IP_EV, "Bora", pid=bora, anahtar=an_b, davet=tok)
        assert bora not in room.atilan and not room.atilan_ip and not room.davetler
        await ws_b.close()
        ws_b, _ = await girdi(c, kod, IP_EV, "Bora", pid=bora, anahtar=an_b)   # engel kalktı: davetsiz döner
        print("  davetle girdi; engeli kalktı (sonra davetsiz de döndü), davet harcandı")

        await ws_s.send_json({"t": "at", "pid": bora})
        assert (await oku(ws_b, lambda _: False)).get("_kapandi") == atma.ATILDI
        await reddedildi(c, kod, IP_EV, "Bora", pid=bora, anahtar=an_b, davet=tok)
        print("  aynı davet ikinci kez çalışmadı")

        await ws_s.send_json({"t": "davet"})
        eski = (await oku(ws_s, lambda m: m.get("t") == "davet"))["davet"]
        room.davetler = {h: time.time() - 1 for h in room.davetler}          # süresi dolmuş
        await reddedildi(c, kod, IP_EV, "Bora", pid=bora, anahtar=an_b, davet=eski)
        await reddedildi(c, kod, IP_EV, "Bora", pid=bora, anahtar=an_b, davet="uydurma-belirtec")
        print("  süresi dolmuş ve uydurma davet çalışmadı")

        durum, d = await yonetim(c, f"oda/{kod}/davet")
        assert durum == 200 and d["yol"] == f"o/{kod}/?davet={d['davet']}", d
        r = await c.get(f"/o/{kod.lower()}?davet={d['davet']}", allow_redirects=False)
        assert r.status == 302 and r.headers["Location"].endswith(f"/o/{kod}/?davet={d['davet']}"), r.headers.get("Location")
        assert await yonetim(c, f"oda/{kod}/at/{deniz}") == (200, {"ok": True})
        assert (await oku(ws_d, lambda _: False)).get("_kapandi") == atma.ATILDI
        print("  yönetim: davet ve atma belirteçle çalıştı (bayrak kapalı); davetli bağlantı yönlendirmede korunur")
        for ws in (ws_s, ws_c):
            await ws.close()
        return {"kod": kod, "sahip": sahip, "an_s": an_s, "bora": bora, "an_b": an_b, "deniz": deniz, "davet": d["davet"]}


async def ikinci(kok: Path, k: dict) -> None:
    """Aynı klasörle yeni sunucu (yeniden başlama)."""
    app = S.make_app(kok)
    async with TestClient(TestServer(app)) as c:
        kod = k["kod"]
        room = app["kio_odalar"].acik[kod]
        assert room.sahip == k["sahip"] and {k["bora"], k["deniz"]} <= room.atilan, (room.sahip, room.atilan)
        await reddedildi(c, kod, IP_EV, "Bora", pid=k["bora"], anahtar=k["an_b"])
        await reddedildi(c, kod, IP_EV, "Yeni")
        ws_s, _ = await girdi(c, kod, IP_SAHIP, "Sahip", pid=k["sahip"], anahtar=k["an_s"])
        st = await oku(ws_s, lambda m: m.get("t") == "state")
        assert st["sahip"] == k["sahip"]
        ws_b, _ = await girdi(c, kod, IP_EV, "Bora", pid=k["bora"], anahtar=k["an_b"], davet=k["davet"])   # yönetimin daveti
        await ws_b.close()
        await ws_s.close()
    print("  yeniden başlama: engel (kimlik ve IP) ve sahip durdu; öncesinde üretilen davet çalıştı")


PORT = 8598
INIT = """try { localStorage.setItem('kio-dub-pid', '%s'); localStorage.setItem('kio-dub-name', '%s'); localStorage.setItem('kio-dub-av', '1');
  sessionStorage.setItem('kio-dub-giris', '1'); localStorage.setItem('kio-aydinlatma', '2026-12-07'); localStorage.setItem('kio-mik-bilgi', '2026-12-07'); } catch (e) {}"""


def arayuz(shots: Path | None) -> None:
    """--arayuz: oda sayfası (Playwright, tools/party.py alt süreçte; YouTube istekleri engelli)."""
    import subprocess
    import urllib.request
    from playwright.sync_api import sync_playwright
    base = f"http://127.0.0.1:{PORT}/dublaj/"
    env = os.environ | {"KIO_DUBLAJ_DIR": tempfile.mkdtemp(prefix="kio-atma-arayuz-"), "KIO_ISCI_TOKEN": "", "PYTHONIOENCODING": "utf-8"}
    env.pop("KIO_P2P", None)
    proc = subprocess.Popen([sys.executable, str(ROOT / "tools" / "party.py"), "--port", str(PORT), "--public", f"http://127.0.0.1:{PORT}/",
                             "--no-browser"], env=env, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(base + "durum", timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        with urllib.request.urlopen(urllib.request.Request(base + "oda", method="POST"), timeout=5) as r:
            kod = json.loads(r.read())["kod"]
        sahip, misafir = "a" * 32, "b" * 32
        with sync_playwright() as p:
            b = p.chromium.launch()
            sayfalar = []
            for pid, ad in ((sahip, "Sahip"), (misafir, "Misafir")):
                ctx = b.new_context(viewport={"width": 1280, "height": 860})
                ctx.add_init_script(INIT % (pid, ad))
                ctx.route("**/*", lambda r: r.abort() if any(h in r.request.url for h in ("youtube.com", "ytimg.com", "googlevideo")) else r.fallback())
                pg = ctx.new_page()
                pg.goto(f"{base}o/{kod}/")
                pg.wait_for_function("() => window.kioDebug && kioDebug().pid", timeout=20000)
                sayfalar.append(pg)
            s, m = sayfalar
            s.wait_for_function("() => kioDebug().sahip")
            assert not m.evaluate("() => kioDebug().sahip")
            s.click(f'[data-plmenu="{misafir}"]')
            s.click("[data-at]")
            assert "odadan atılsın mı?" in s.inner_text(".plmenu")
            if shots:
                s.screenshot(path=str(shots / "atma-onay.png"))
            s.click("[data-at-evet]")
            m.wait_for_selector("#atildi-not", state="visible", timeout=5000)
            assert m.is_visible("#s-login") and not m.is_visible("#s-room")
            if shots:
                m.screenshot(path=str(shots / "atma-atildi.png"))
            print("  arayüz: sahip menüden onaylayıp attı; atılanın giriş kartında kalıcı yazı")
            m.click("#login button.big")                          # davetsiz yeniden deneme
            m.wait_for_timeout(800)
            assert m.is_visible("#atildi-not") and not m.is_visible("#s-room")
            s.click("#ayar-btn")
            s.click("[data-davet]")
            s.wait_for_selector(".davet-url", timeout=5000)
            url = s.input_value(".davet-url")
            assert f"/o/{kod}/?davet=" in url, url
            if shots:
                s.screenshot(path=str(shots / "atma-davet.png"))
            m.goto(url)
            m.wait_for_function("() => kioDebug().pid && !document.querySelector('#s-room').hidden && !location.search", timeout=10000)
            assert m.is_hidden("#atildi-not")
            print("  arayüz: davetsiz yeniden deneme reddedildi; sahip çarktan davet üretti, atılan bağlantıyla girdi (adresten silindi)")
            b.close()
    finally:
        proc.terminate()
        proc.wait(timeout=10)


async def main() -> None:
    os.environ["KIO_YONETIM_TOKEN"] = YONETIM
    os.environ.pop("KIO_P2P", None)
    os.environ.pop("KIO_ATMA_TUZ", None)
    kok = Path(tempfile.mkdtemp(prefix="kio-atma-"))
    print("Odadan atma ve davet:")
    k = await birinci(kok)
    await ikinci(kok, k)


if __name__ == "__main__":
    asyncio.run(main())
    if "--arayuz" in sys.argv:
        i = sys.argv.index("--shots") + 1 if "--shots" in sys.argv else 0
        arayuz(Path(sys.argv[i]) if i else None)
    print("GEÇTİ")
