#!/usr/bin/env python
"""Hype çekirdeğinin (kio/dinleme.py) sınaması: sunucu ve şarkı gerekmez.

    python tools/test_dinleme.py            # birim
    python tools/test_dinleme.py --ws       # gerçek sunucu (Dublaj odası) + 4 WS istemcisi, ~1 dk
    python tools/test_dinleme.py --sayfa [--shots klasör]   # tarayıcıda dinleme sayfası (PC + telefon)
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from kio import dinleme as d  # noqa: E402

ALI, AYSE, CAN, DEM, IZ = "a" * 32, "b" * 32, "c" * 32, "d" * 32, "e" * 32
BOLUMLER = [{"id": 1, "s": 10.0, "e": 20.0, "kim": [ALI], "ad": "Giriş"},
            {"id": 2, "s": 20.5, "e": 30.0, "kim": [AYSE]},
            {"id": 3, "s": 24.0, "e": 26.0, "kim": [CAN]},           # 2'nin içinde kısa bölüm
            {"id": 4, "s": 40.0, "e": 45.0, "kim": [ALI, CAN]}]      # düet


def bolum_bulma() -> None:
    bl = d.Defter(BOLUMLER).bolumler
    assert d.bolum_bul(bl, 15)["id"] == "1"
    assert d.bolum_bul(bl, 25)["id"] == "3"                      # iç içe: kısa olan
    assert d.bolum_bul(bl, 30.5)["id"] == "2"                    # bitişten 0,5 sn sonra: geç pay
    assert d.bolum_bul(bl, 31.0) is None and d.bolum_bul(bl, 5) is None
    print("  bölüm bulma: içinde, iç içe, geç pay, boş")


def sinirlar() -> None:
    df = d.Defter(BOLUMLER)
    r = df.hype(AYSE, 15.0)
    assert r["ok"] and r["k"]["to"] == [ALI] and r["k"]["p"] == d.HYPE_PUAN == 100 and r["kalan"] == 2
    assert df.hype(ALI, 15.0)["neden"] == "kendi"
    assert df.hype(AYSE, 15.0)["ok"] and df.hype(AYSE, 15.0)["ok"]   # bekleme yok: art arda üç
    r = df.hype(AYSE, 15.0)
    assert r["neden"] == "sinir" and r["kalan"] == 0
    assert df.hype(AYSE, 25.0)["ok"]                             # başka bölüm: hakkı ayrı
    assert df.hype(DEM, 5.0)["neden"] == "bos"
    assert df.benim(AYSE) == {"1": 3, "3": 1}
    assert "ara" not in d.KURAL and not hasattr(d, "ARA")
    print("  sınırlar: kendi, bekleme yok, 3/3, başka bölüm, boş an")


def duet_ve_emoji() -> None:
    df = d.Defter(BOLUMLER)
    r = df.hype(AYSE, 42.0, e="😍")
    assert r["k"]["to"] == [ALI, CAN] and r["k"]["e"] == "😍"
    assert df.hype(ALI, 42.0)["neden"] == "kendi" and df.hype(CAN, 42.0)["neden"] == "kendi"
    tb = df.tablo()
    assert {k["pid"]: k["puan"] for k in tb["kisi"]} == {ALI: 100, CAN: 100, AYSE: 0}   # düet: ikisine tam
    assert df.hype(DEM, 42.0, e="<script>")["k"]["e"] == d.EMOJI[0]                   # bilinmeyen → 🔥
    print("  düet: iki sahibe tam puan; emoji Hype, bilinmeyen emoji 🔥 olur")


def izleyici() -> None:
    df = d.Defter(BOLUMLER)
    for _ in range(3):
        assert df.hype(IZ, 15.0, rol=d.IZLEYICI)["ok"]
    assert df.hype(IZ, 15.0, rol=d.IZLEYICI)["neden"] == "sinir"          # izleyicide de bölüm başına 3
    tb = df.tablo()
    assert all(k["puan"] == 0 for k in tb["kisi"]) and tb["toplam"] == 0 and tb["izleyici"] == 3
    df.hype(AYSE, 15.0)
    assert df.tablo()["bolum"][0] == {"id": "1", "puan": 100, "n": 1, "kisi": 1, "iz": 3}
    assert d.Defter(BOLUMLER, df.kayit).tablo() == df.tablo() and df.comert() == [(AYSE, 1)]
    print("  izleyici: bölüm başına 3, puan vermez, bölümde ayrı sayılır")


def istemci_ani() -> None:
    df = d.Defter(BOLUMLER)
    assert df.hype(CAN, 15.0, 14.2)["k"]["ft"] == 14.2           # 0,8 sn geride: istemci anı
    assert df.hype(DEM, 15.0, 3.0)["k"]["ft"] == 15.0            # 12 sn sapma: sunucu anı
    assert df.hype(DEM, 15.0, True)["k"]["ft"] == 15.0           # sayı olmayan an: sunucu anı
    assert df.hype(AYSE, 20.2)["k"]["b"] == "1"                  # bölüm 1 bitti, 2 başlamadı: geç pay → 1
    print("  istemci anı: pay içinde kullanılır, dışında sunucu anı; geç pay")


def dalga() -> None:
    df, at = d.Defter(BOLUMLER), 1_000_000.0
    assert not df.hype(AYSE, 12, at=at)["dalga"]
    assert not df.hype(IZ, 12, rol=d.IZLEYICI, at=at + 500)["dalga"]   # izleyici dalgaya sayılmaz
    assert not df.hype(CAN, 12, at=at + 1000)["dalga"]
    r = df.hype(DEM, 12, at=at + 2000)
    assert r["dalga"] and r["k"]["p"] == d.HYPE_PUAN + d.DALGA_EK == 150
    assert not df.hype(AYSE, 12, at=at + 2500)["dalga"]          # aynı kişiler: yeni dalga yok
    df2 = d.Defter(BOLUMLER)
    df2.hype(AYSE, 12, at=at)
    df2.hype(CAN, 12, at=at + 1000)
    assert not df2.hype(DEM, 12, at=at + 5000)["dalga"]          # 3 sn'yi aştı
    print("  dalga: 3 sn'de 3 kişi +50, izleyici sayılmaz, tekrar yok, süre aşımı yok")


def tablo() -> None:
    df = d.Defter(BOLUMLER)
    df.hype(AYSE, 12, at=0)                                      # Ali +100
    df.hype(ALI, 25, at=10_000)                                  # Can +100 (sonra ulaştı)
    tb = df.tablo()
    assert [k["pid"] for k in tb["kisi"]] == [ALI, CAN, AYSE]    # eşitlikte önce ulaşan üstte; 0 puanlı da var
    df.hype(AYSE, 25, at=20_000)                                 # Can +100 → 200
    tb = df.tablo()
    assert tb["kisi"][0] == {"pid": CAN, "puan": 200, "n": 2}
    assert tb["bolum"][0] == {"id": "3", "puan": 200, "n": 2, "kisi": 2, "iz": 0} and tb["toplam"] == 3
    assert d.Defter(BOLUMLER, df.kayit).tablo() == tb             # günlükten yeniden kurma
    assert df.comert()[0] == (AYSE, 2)
    print("  tablo: sıra, eşitlik, bölüm sırası, yeniden kurma, en cömert")


# --- WS sınaması: gerçek sunucu (Dublaj odası) + 4 istemci ------------------------------------------
PORT = 8576
VID = "kioDinle001"
ODA_BOS = 5                    # sınamada boş oda 5 sn sonra kapanır (bakım 15 sn'de bir bakar)


class Ist:
    """WS istemcisi: gelen iletiler sırayla birikir; bekle() imleçten sonrakileri tarar ve tüketir."""

    def __init__(self, ad: str, pid: str):
        self.ad, self.pid, self.gelen, self.i = ad, pid, [], 0
        self.anahtar = None   # sunucunun ilk girişte verdiği gizli oyuncu anahtarı (yeniden bağlanırken gerekir)

    async def bagla(self, s, base: str, kod: str) -> None:
        import aiohttp
        self.ws = await s.ws_connect(f"{base}o/{kod}/ws")
        self.gelen, self.i = [], 0

        async def oku():
            async for msg in self.ws:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    self.gelen.append((time.perf_counter(), json.loads(msg.data)))
        self.okuyucu = asyncio.ensure_future(oku())
        await self.yolla({"t": "hello", "pid": self.pid, "name": self.ad, "av": 0, "anahtar": self.anahtar})
        _, m = await self.bekle("welcome")
        self.anahtar = m.get("anahtar") or self.anahtar

    async def yolla(self, m: dict) -> float:
        t0 = time.perf_counter()
        await self.ws.send_json(m)
        return t0

    async def bekle(self, t: str, kosul=lambda m: True, sure: float = 3.0) -> tuple[float, dict]:
        son = time.perf_counter() + sure
        while time.perf_counter() < son:
            for j in range(self.i, len(self.gelen)):
                ts, m = self.gelen[j]
                if m.get("t") == t and kosul(m):
                    self.i = j + 1
                    return ts, m
            await asyncio.sleep(0.01)
        raise AssertionError(f"{self.ad}: {t} gelmedi; gelenler {[m.get('t') for _, m in self.gelen[self.i:]]}")

    async def hic(self, turler: set[str], sure: float = 0.4) -> None:
        await asyncio.sleep(sure)
        yeni = [m for _, m in self.gelen[self.i:] if m.get("t") in turler]
        assert not yeni, f"{self.ad} beklenmeyen ileti aldı: {yeni}"

    def atla(self) -> None:
        self.i = len(self.gelen)

    async def kapat(self) -> None:
        await self.ws.close()
        self.okuyucu.cancel()


def sunucuyla(akis) -> None:
    """Geçici Dublaj kökünde sunucu + sahte oda / video / iki final; akis(base, kod, oda, ac, kapa, http)."""
    import os
    import shutil
    import subprocess
    import tempfile
    import urllib.request
    root = Path(__file__).resolve().parent.parent
    tmp = Path(tempfile.mkdtemp(prefix="kio-dinleme-"))
    ddir = tmp / "dublaj"
    env = os.environ | {"KIO_DUBLAJ_DIR": str(ddir), "KIO_ODA_BOS": str(ODA_BOS), "KIO_ISCI_TOKEN": "",
                        "PYTHONIOENCODING": "utf-8"}
    base = f"http://127.0.0.1:{PORT}/dublaj/"
    proc = None

    def ac():
        nonlocal proc
        proc = subprocess.Popen([sys.executable, str(root / "tools" / "party.py"), "--port", str(PORT),
                                 "--public", f"http://127.0.0.1:{PORT}/", "--no-browser"], env=env, cwd=root,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                urllib.request.urlopen(base + "durum", timeout=1)
                return
            except OSError:
                time.sleep(0.2)
        raise RuntimeError("sunucu açılmadı")

    def kapa():
        proc.terminate()
        proc.wait(timeout=10)

    def http(yol: str, method: str = "GET") -> tuple[int, dict]:
        try:
            with urllib.request.urlopen(urllib.request.Request(base + yol, method=method), timeout=5) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, {}

    ac()
    try:
        kod = http("oda", "POST")[1]["kod"]
        kapa()
        # sahte oda: 3 bölüm (Ali, Ayşe, Can), Dem yalnız dinler; Final 1 haritalı, Final 2 haritasız (eski final)
        oda = ddir / "odalar" / kod
        sec = [{"id": 1, "s": 1.0, "e": 6.0, "p": ALI}, {"id": 2, "s": 7.0, "e": 12.0, "p": AYSE},
               {"id": 3, "s": 13.0, "e": 18.0, "p": CAN}]
        takes = {str(x["id"]): {"pid": x["p"], "file": f"t{x['id']}.mp3", "vt0": x["s"], "nudge_ms": 0} for x in sec}
        bol = [{"id": x["id"], "s": x["s"], "e": x["e"], "kim": [x["p"]], "ad": ""} for x in sec]
        fin = [{"n": 1, "url": f"final/{VID}/final-1.mp3", "kim": "Ali", "at": 0, "saniye": 20.0, "bolumler": bol},
               {"n": 2, "url": f"final/{VID}/final-2.mp3", "kim": "Ali", "at": 0, "saniye": 20.0}]
        players = {p: {"name": ad, "av": i, "c": c, "score": 0}
                   for i, (p, ad, c) in enumerate(((ALI, "Ali", "#FF4FA3"), (AYSE, "Ayşe", "#4FC3FF"),
                                                   (CAN, "Can", "#3CC878"), (DEM, "Dem", "#FFC83D")))}
        (oda / "state.json").write_text(json.dumps({"videos": {VID: {"title": "Sahte", "sections": sec, "takes": takes,
                                                                    "finaller": fin, "final_n": 2}},
                                                   "current": VID, "nid": 4, "players": players}), encoding="utf-8")
        (oda / "final" / VID).mkdir(parents=True)
        for n in (1, 2):
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                            "sine=f=440:d=20", "-c:a", "libmp3lame", "-q:a", "6", str(oda / "final" / VID / f"final-{n}.mp3")],
                           check=True)
        (oda / "hype").mkdir()
        (oda / "hype" / f"{VID}-0.json").write_text("[]", encoding="utf-8")     # silinmiş finalin günlüğü
        ac()
        akis(base, kod, oda, ac, kapa, http)
    finally:
        if proc and proc.poll() is None:
            kapa()
    shutil.rmtree(tmp, ignore_errors=True)


async def _ws_akis(base, kod, oda, ac, kapa, http) -> None:
    import aiohttp
    async with aiohttp.ClientSession() as s:
        ali, ayse, can, dem = herkes = [Ist("Ali", ALI), Ist("Ayşe", AYSE), Ist("Can", CAN), Ist("Dem", DEM)]
        for k in herkes:
            await k.bagla(s, base, kod)

        # açma: herkese kişiye özel görüntü, 3 satır 0 puan; silinmiş finalin günlüğü temizlendi
        await ali.yolla({"t": "dinle_ac", "n": 1})
        for k in herkes:
            _, g = await k.bekle("dinle")
            assert not g["yedek"] and [r["puan"] for r in g["tablo"]["kisi"]] == [0, 0, 0] and g["kural"]["puan"] == 100
        assert not (oda / "hype" / f"{VID}-0.json").exists()
        print("  açma: dört istemciye görüntü, tablo 3 kişi 0 puan, eski günlük silindi")

        # Hype: herkese, 300 ms içinde; tabloda ve genel puanda Ali 100
        await ali.yolla({"t": "dinle_oynat", "ft": 2.0})
        for k in herkes:
            await k.bekle("dinle_calma", lambda m: m["calma"]["playing"])
        t0 = await ayse.yolla({"t": "hype", "ft": 2.1})
        gecikme = []
        for k in herkes:
            ts, h = await k.bekle("hype")
            gecikme.append((ts - t0) * 1000)
            assert h["to"] == [ALI] and h["p"] == 100 and h["genel"] == {ALI: 100} and h["tablo"]["kisi"][0]["pid"] == ALI
        assert max(gecikme) < 300, gecikme
        print(f"  hype: dört istemciye en geç {max(gecikme):.0f} ms; tabloda ve genel puanda Ali 100")

        # retler yalnız basana; bekleme yok, 3/3
        for k in herkes:
            k.atla()
        await ali.yolla({"t": "hype", "ft": 2.3})
        assert (await ali.bekle("hype_red"))[1]["neden"] == "kendi"
        for k in (ayse, can, dem):
            await k.hic({"hype", "hype_red"}, 0.3)
        await ayse.yolla({"t": "hype", "ft": 2.4})
        await ayse.yolla({"t": "hype", "ft": 2.5})
        for _ in range(2):
            await ayse.bekle("hype")
        await ayse.yolla({"t": "hype", "ft": 2.6})
        assert (await ayse.bekle("hype_red"))[1]["neden"] == "sinir"
        await asyncio.sleep(0.3)
        for k in (ali, can, dem):
            turler = [m.get("t") for _, m in k.gelen if m.get("t") in ("hype", "hype_red")]
            beklenen = ["hype"] * 3 + (["hype_red"] if k is ali else [])     # Ali'nin kendi reddi
            assert sorted(turler) == beklenen, (k.ad, turler)
            k.atla()
        ayse.atla()
        await can.yolla({"t": "hype", "ft": 2.7, "e": "😍"})
        for k in herkes:
            assert (await k.bekle("hype"))[1]["e"] == "😍"
        print("  ret: kendi ve 3/3 yalnız basana; art arda üç kabul; emoji herkese")

        # dalga: Can'ın bölümünde 3 sn içinde 3 kişi → üçüncüye 150
        await ali.yolla({"t": "dinle_oynat", "ft": 14.0})
        for k in herkes:
            await k.bekle("dinle_calma")
        for k in (ali, ayse, dem):
            await k.yolla({"t": "hype", "ft": 14.1})
            await k.bekle("hype", lambda m, k=k: m["from"] == k.pid)
        _, h = await can.bekle("hype", lambda m: m["from"] == DEM)
        assert h["d"] and h["p"] == 150 and h["genel"] == {CAN: 350}, h
        await dem.yolla({"t": "dinle_oynat", "ft": 19.5})
        await dem.bekle("dinle_calma")
        await dem.yolla({"t": "hype"})
        assert (await dem.bekle("hype_red"))[1]["neden"] == "bos"
        await dem.yolla({"t": "dinle_durdur"})
        await dem.bekle("dinle_calma", lambda m: not m["calma"]["playing"])
        await dem.yolla({"t": "hype"})
        assert (await dem.bekle("hype_red"))[1]["neden"] == "calmiyor"
        print("  dalga: üçüncü basış 150, Can'ın genel puanı 350; boş an ve duraklatmada ret")

        # yeniden bağlanma: görüntü ve "benim" doğru
        await can.kapat()
        await can.bagla(s, base, kod)
        await can.yolla({"t": "dinle_iste"})
        _, g = await can.bekle("dinle")
        assert g["benim"] == {"1": 1} and g["tablo"]["toplam"] == 7, g["benim"]
        tablo = g["tablo"]

        # 1 sn gecikmeli yazma: günlük ve genel puan diskte
        await asyncio.sleep(1.5)
        kayit = json.loads((oda / "hype" / f"{VID}-1.json").read_text(encoding="utf-8"))
        puan = {p: x["score"] for p, x in json.loads((oda / "state.json").read_text(encoding="utf-8"))["players"].items()}
        assert len(kayit) == 7 and puan[ALI] == 400 and puan[CAN] == 350 and puan[AYSE] == 0, (len(kayit), puan)
        print("  yeniden bağlanma: görüntü ve verdiklerim doğru; günlük (7) ve genel puan (Ali 400, Can 350) diskte")

        # yeniden başlatma: tablo günlükten aynı
        for k in herkes:
            await k.kapat()
        kapa()
        ac()
        for k in herkes:
            await k.bagla(s, base, kod)
        await ali.yolla({"t": "dinle_iste"})
        assert (await ali.bekle("dinle"))[1].get("yok")
        await ali.yolla({"t": "dinle_ac", "n": 1})
        _, g = await ayse.bekle("dinle")
        assert g["tablo"] == tablo and g["benim"] == {"1": 3, "3": 1} and g["genel"][ALI] == 400
        print("  yeniden başlatma: oturum kapanır, yeniden açınca tablo ve verdiklerim aynı")

        # yedek yol: haritasız final → bugünkü bölümler
        await ali.yolla({"t": "dinle_ac", "n": 2})
        _, g = await dem.bekle("dinle", lambda m: m["n"] == 2)
        assert g["yedek"] and [b["id"] for b in g["bolumler"]] == ["1", "2", "3"] and g["tablo"]["toplam"] == 0
        await ali.yolla({"t": "dinle_ac", "n": 9})
        assert "bulunamadı" in (await ali.bekle("error"))[1]["text"]
        print("  yedek yol: haritasız finalde bölümler bugünkü kayıtlardan, yedek uyarısı; olmayan final hata")

        # oda dinlerken (soket açık) kapanmaz; herkes çıkınca kapanır
        await asyncio.sleep(ODA_BOS + 16)
        assert http(f"oda/{kod}")[0] == 200
        for k in herkes:
            await k.kapat()
        for _ in range(40):
            await asyncio.sleep(1)
            if http(f"oda/{kod}")[0] == 404:
                break
        else:
            raise AssertionError("boş oda kapanmadı")
        print(f"  oda: bağlıyken {ODA_BOS + 16} sn sonra açık, herkes çıkınca kapandı")


def sayfa_akis(base, kod, oda, ac, kapa, http, shots: Path | None) -> None:
    """Tarayıcıda dinleme sayfası: Ali PC'de (1280 px), Ayşe telefonda (390 px)."""
    from playwright.sync_api import sync_playwright
    hatalar: list[str] = []
    satir = lambda pid: f".dn-kisiler [data-id='{pid}']"
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])

        def sayfa(pid, ad, w, h):
            ctx = br.new_context(viewport={"width": w, "height": h})
            ctx.add_init_script(f"localStorage.setItem('kio-dub-pid', '{pid}'); localStorage.setItem('kio-dub-name', '{ad}')")
            p = ctx.new_page()
            p.on("pageerror", lambda e: hatalar.append(f"{ad}: {e}"))
            p.on("console", lambda m: hatalar.append(f"{ad}: {m.text}") if m.type == "error" else None)
            p.goto(f"{base}o/{kod.lower()}/dinle")                 # küçük harf, sonda / yok → /o/<KOD>/dinle/
            return p

        def cek(p, ad):
            if shots:
                shots.mkdir(parents=True, exist_ok=True)
                p.screenshot(path=str(shots / ad), full_page=True)

        a, b = sayfa(ALI, "Ali", 1280, 900), sayfa(AYSE, "Ayşe", 390, 844)
        assert a.url.endswith(f"/o/{kod}/dinle/"), a.url
        a.wait_for_selector("[data-ac='1']", timeout=10000)
        assert b.locator("[data-ac]").count() == 2
        cek(b, "1-telefon-final-sec.png")
        a.click("[data-ac='1']")
        for p in (a, b):
            p.wait_for_selector("[data-k=oturum]:not([hidden])", timeout=5000)
            assert p.locator("[data-k=uyari]").is_hidden() and p.locator(".dn-kutu").count() == 3
            p.click("[data-k=katil]")
            p.wait_for_function("dnDebug.durum().katildi && document.querySelector('[data-k=katilk]').hidden")
        a.click("[data-k=oynat]")
        b.wait_for_function("dnDebug.durum().s.calma.playing && dnDebug.durum().calan", timeout=10000)
        fark = abs(a.evaluate("dnDebug.durum().an") - b.evaluate("dnDebug.durum().an"))
        assert fark < 0.25, fark
        print(f"  açılış: final listesi, Birlikte dinle, iki cihaz katıldı; ▶ ikisinde çalıyor (saat farkı {fark * 1000:.0f} ms)")

        # Ali'nin bölümünde Ayşe Hype'lar: Ali'nin satırı PC'de 300 ms içinde 100
        b.wait_for_function("dnDebug.durum().an > 1.4", timeout=10000)
        assert b.inner_text("[data-k=basyazi]").startswith("🔥 HYPE · Ali"), b.inner_text("[data-k=basyazi]")
        assert "Senin bölümün" in a.inner_text("[data-k=basyazi]") and a.locator("[data-k=bas]").is_disabled()
        a.evaluate(f"""(() => {{ window._t = null; const bak = () => {{
            const el = document.querySelector("{satir(ALI)} .dn-puan b");
            if (el && el.dataset.v === '100') window._t = Date.now(); else requestAnimationFrame(bak); }}; bak(); }})()""")
        tb = b.evaluate("(() => { const t = Date.now(); document.querySelector('[data-k=bas]').click(); return t; })()")
        a.wait_for_function("window._t", timeout=3000)
        ms = a.evaluate("window._t") - tb
        assert ms < 300, ms
        assert b.locator(".dn-nokta i.dolu").count() == 2
        assert a.locator(".dn-yazi").count() >= 1                    # sol alttan HYPE yazısı
        a.wait_for_function(f"document.querySelector(\"{satir(ALI)} .dn-puan small\").textContent === 'toplam 100'")
        cek(b, "2-telefon-hype.png")
        print(f"  hype: Ayşe bastı, Ali'nin satırı PC'de {ms} ms'de 100, genel puan sayacı 100; Ali'de 'Senin bölümün'; noktalar ●●○")

        b.click("[data-k=bas]")
        b.click("[data-k=bas]")
        b.wait_for_function("dnDebug.durum().bekleyen === 0 && document.querySelector('[data-k=basyazi]').textContent.includes('3/3')")
        n = b.evaluate("dnDebug.durum().gonderilen")
        b.click("[data-k=bas]", force=True)
        b.wait_for_timeout(200)
        assert b.evaluate("dnDebug.durum().gonderilen") == n, "3/3'ten sonra ileti gitti"
        print("  sınır: art arda iki basış daha kabul, düğme '3/3', dördüncü tık hiçbir ileti yollamadı")

        # Can'ın bölümü: Ali 3 Hype (Can 300, eşitlikte Ali üstte), Ayşe 😍 → Can 400, birinciliğe kayar (FLIP)
        a.evaluate("dnDebug.yonet(true, 13.3)")
        a.wait_for_function("document.querySelector('[data-k=basyazi]').textContent.includes('Can')", timeout=5000)
        b.wait_for_function("document.querySelector('[data-k=basyazi]').textContent.includes('Can')", timeout=5000)
        for _ in range(3):
            a.click("[data-k=bas]")
        a.wait_for_function(f"document.querySelector(\"{satir(CAN)} .dn-puan b\").dataset.v === '300'")
        assert a.evaluate("document.querySelector('.dn-kisiler').firstElementChild.dataset.id") == ALI
        b.click(".dn-em[data-e='😍']")
        a.wait_for_function(f"""(() => {{ const r = document.querySelector('.dn-kisiler').firstElementChild;
            return r.dataset.id === '{CAN}' && r.getAnimations().some(x => x.effect && x.effect.getKeyframes().some(k => k.transform)); }})()""",
            timeout=3000)
        assert a.locator(".dn-yag", has_text="😍").count() >= 1
        assert a.locator(f"{satir(CAN)} .dn-tac").count() == 1
        a.wait_for_timeout(900)                                      # kayma ve sayılar otursun
        cek(a, "3-pc-tablo.png")
        print("  tablo: Can 400 ile birinciliğe kaydı (FLIP), taç geçti; Ayşe'nin 😍 Hype'ı PC'de alttan yağdı")

        # azaltılmış hareket: efekt yok, kayma yok
        b.emulate_media(reduced_motion="reduce")
        a.click("[data-k=bas]", force=True)                          # Ali 3/3 Can'a: düğme kapalı, yollamaz
        a.evaluate("dnDebug.yonet(true, 8.0)")                        # Ayşe'nin bölümü
        a.wait_for_function("document.querySelector('[data-k=basyazi]').textContent.includes('Ayşe')", timeout=5000)
        b.wait_for_function("!document.querySelector('.dn-yag, .dn-yazi')", timeout=5000)   # önceki efektler bitsin
        a.click(".dn-em[data-e='👏']")
        b.wait_for_function(f"document.querySelector(\"{satir(AYSE)} .dn-puan b\").dataset.v === '100'")
        b.wait_for_timeout(150)
        assert b.locator(".dn-yag, .dn-yazi").count() == 0
        print("  azaltılmış hareket: telefonda yağmur ve HYPE yazısı yok, puan yine anında")

        # çekmece (telefon), taşma
        b.click("[data-k=tablo]")
        b.wait_for_selector(".dn.acik .dn-bolumler li")
        cek(b, "4-telefon-cekmece.png")
        b.click("[data-k=tablo]")
        for p, ad in ((a, "PC"), (b, "telefon")):
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{ad}: yatay taşma"
        print("  telefon: dar şeritten tam tablo çekmecesi açıldı; iki ekranda yatay taşma yok")

        # bitiş: podyum, Tekrar dinle'de haklar sürüyor
        a.evaluate("dnDebug.yonet(true, 19.2)")
        for p in (a, b):
            p.wait_for_selector("[data-k=bitti]:not([hidden]) .dn-podyum", timeout=5000)
        assert "Can" in a.inner_text(".dn-podyum")
        cek(a, "5-pc-bitti.png")
        b.click("[data-tekrar]")
        b.wait_for_function("dnDebug.durum().s.calma.playing && dnDebug.durum().an < 1", timeout=5000)
        b.wait_for_function("dnDebug.durum().an > 1.3", timeout=5000)
        assert "3/3" in b.inner_text("[data-k=basyazi]")
        print("  bitiş: podyum; Tekrar dinle → Ayşe'nin Ali'deki hakkı yine 3/3")
        br.close()
    assert not hatalar, hatalar


def main() -> None:
    if "--ws" in sys.argv:
        sunucuyla(lambda *a: asyncio.run(_ws_akis(*a)))
        print("GEÇTİ (WS)")
        return
    if "--sayfa" in sys.argv:
        shots = Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
        sunucuyla(lambda *a: sayfa_akis(*a, shots))
        print("GEÇTİ (sayfa)")
        return
    for f in (bolum_bulma, sinirlar, duet_ve_emoji, izleyici, istemci_ani, dalga, tablo):
        f()
    print("GEÇTİ")


if __name__ == "__main__":
    main()
