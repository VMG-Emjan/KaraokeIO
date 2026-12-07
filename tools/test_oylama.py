#!/usr/bin/env python
"""Raporlama ve oylama çekirdeğinin (kio/oylama.py, kio/rapor.py) sınaması: sunucu gerekmez.

    python tools/test_oylama.py            # birim
    python tools/test_oylama.py --ws       # gerçek sunucu (Dublaj odası) + 5 WS istemcisi, ~30 sn
    python tools/test_oylama.py --sayfa [--shots klasör]   # oda sayfasında 3 tarayıcı: menü, oylama bandı, ~30 sn
"""
from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from kio import oylama as o  # noqa: E402
from kio import rapor as r  # noqa: E402

ALI, AYSE, CAN, DEM, EGE = "a" * 32, "b" * 32, "c" * 32, "d" * 32, "e" * 32
DORT = {ALI, AYSE, CAN, DEM}


def esik() -> None:
    assert [o.gerek(n) for n in range(1, 7)] == [2, 2, 2, 3, 3, 4]
    m = o.Masa()
    assert m.ac("sustur", ALI, AYSE, {ALI, AYSE}, kisiler={ALI}, an=0) == (None, "az")    # 2 kişilik oda
    v, h = m.ac("sustur", ALI, AYSE, {ALI, AYSE, CAN}, kisiler={ALI}, an=0)                # 3 kişi: 2 seçmen, 2 gerek
    assert h is None and v.gerek == 2 and v.evet() == 1 and m.bak(0) is None               # açanın oyu Evet
    assert m.oy(CAN, True, 1) == (True, "gecti") and m.cezalar.var("sustur", ALI)
    print("  eşik: yarıdan fazla + en az 2; 2 kişide açılmaz; 3 kişide ikisi de Evet")


def akis() -> None:
    m = o.Masa()
    v, _ = m.ac("sustur", ALI, AYSE, DORT, kisiler={ALI}, an=0)                            # 3 seçmen, 2 gerek
    assert m.ac("foto", CAN, DEM, DORT, kisiler={CAN}, an=1) == (None, "suruyor")          # tek oylama
    assert m.oy(ALI, True, 1) == (False, None)                                            # hedef oy veremez
    assert m.oy(EGE, True, 1) == (False, None)                                            # sonradan giren de
    assert m.oy(CAN, False, 2) == (True, None) and v.view(CAN)["benim"] == {"secmen": True, "oy": False}
    vw = v.view(ALI)
    assert vw["hedefim"] and not vw["benim"]["secmen"] and (vw["evet"], vw["hayir"], vw["secmen"]) == (1, 1, 3)
    assert "acan" not in vw and AYSE not in json.dumps(vw)                                 # kim ne dedi yok
    assert m.oy(CAN, True, 3) == (True, "gecti")                                          # oyunu değiştirdi
    assert m.cezalar.var("sustur", ALI) and m.aktif is None and m.son is v
    assert m.ac("sustur", ALI, CAN, DORT, kisiler={ALI}, an=4) == (None, "zaten")
    print("  akış: tek oylama, hedef ve sonradan giren oy veremez, oy değişir, yayında kimin ne dediği yok")


def dusme() -> None:
    m = o.Masa()
    m.ac("foto", CAN, AYSE, DORT, kisiler={CAN}, an=0)
    assert m.oy(ALI, False, 1) == (True, None)
    assert m.oy(DEM, False, 2) == (True, "dustu") and not m.cezalar.var("foto", CAN)        # 2 Hayır: geçemez
    assert m.ac("foto", CAN, DEM, DORT, kisiler={CAN}, an=10) == (None, "bekle")           # düşen öneri bekler
    assert m.ac("sustur", CAN, DEM, DORT, kisiler={CAN}, an=10)[1] is None                 # başka öneri serbest
    assert m.bak(10 + o.SURE - 1) is None and m.bak(10 + o.SURE) == "dustu"                # süre doldu
    assert m.ac("foto", CAN, DEM, DORT, kisiler={CAN}, an=10 + o.ACMA_ARA - 1) == (None, "sik")    # DEM 10'da açtı
    assert m.ac("foto", CAN, ALI, DORT, kisiler={CAN}, an=2 + o.DUSEN_BEKLE)[1] is None
    print("  düşme: Hayır'la erken, süre dolunca; düşen öneri bekler; kişi 2 dk'da bir açar")


def cikan() -> None:
    m = o.Masa()
    m.ac("sustur", ALI, AYSE, {ALI, AYSE, CAN, DEM, EGE}, kisiler={ALI}, an=0)             # 4 seçmen, 3 gerek
    assert m.aktif.gerek == 3
    m.oy(CAN, True, 1)
    assert m.cikti(CAN, 2) is None and m.aktif.evet() == 1                                 # çıkanın oyu düşer
    assert m.oy(CAN, True, 3) == (False, None)                                            # çıkan geri gelse de
    assert m.cikti(DEM, 4) == "dustu"                                                     # kalan 2 kişi, 3 gerek
    print("  çıkan seçmen: oyu düşer, eşik aynı kalır, geçemeyecekse düşer")


def kaldirma_ve_kalicilik() -> None:
    m = o.Masa()
    assert m.ac("cikar", "vid:7", AYSE, DORT, kisiler={ALI}, kaldir=True, an=0) == (None, "yok")
    m.ac("cikar", "vid:7", AYSE, DORT, kisiler={ALI}, an=0)
    m.oy(CAN, True, 1)
    m.ac("ad", DEM, CAN, DORT, kisiler={DEM}, an=200)
    m.oy(AYSE, True, 201)
    d = m.cezalar.dict()
    assert d == {"cikar": ["vid:7"], "ad": [DEM]}
    m2 = o.Masa(json.loads(json.dumps(d)))                                                # state.json'dan
    assert m2.cezalar.var("cikar", "vid:7") and m2.cezalar.var("ad", DEM) and not m2.cezalar.var("sustur", DEM)
    v, h = m2.ac("cikar", "vid:7", DEM, DORT, kisiler={ALI}, kaldir=True, an=0)
    assert h is None and v.view(DEM)["kaldir"]
    m2.oy(CAN, True, 1)
    assert not m2.cezalar.var("cikar", "vid:7") and m2.cezalar.dict() == {"ad": [DEM]}
    m2.ac("sustur", ALI, AYSE, DORT, kisiler={ALI}, an=500)
    assert m2.dusur() is not None and m2.aktif is None and m2.ac("sustur", ALI, CAN, DORT, kisiler={ALI}, an=501)[1] is None
    assert m2.ac("x", ALI, CAN, DORT, kisiler={ALI}) == (None, "tur") and all(k in o.HATA for k in ("az", "sik", "bekle"))
    print("  kaldırma oylamayla, cezalar dict'ten geri gelir, düşürülen oylama beklemesiz")


def raporlar() -> None:
    with tempfile.TemporaryDirectory() as t:
        kok = Path(t) / "raporlar"
        foto = Path(t) / "f.jpg"
        foto.write_bytes(b"\xff\xd8\xff" + b"x" * 100)
        rp = r.Raporlar(kok)
        rid, h = rp.yaz("foto", "K7QF3M", {"pid": ALI, "ad": "Ali"}, {"pid": AYSE, "ad": "Ayşe"},
                        ip="1.2.3.4", foto=foto, an=1_800_000_000)
        assert h is None and (kok / rid / "foto.jpg").read_bytes() == foto.read_bytes()
        bilgi = json.loads((kok / rid / "rapor.json").read_text(encoding="utf-8"))
        assert bilgi["hedef"]["ad"] == "Ali" and bilgi["foto"] and bilgi["sonuc"] is None
        assert "1.2.3.4" not in (kok / rid / "rapor.json").read_text(encoding="utf-8")       # IP dosyaya girmez
        assert rp.yaz("foto", "K7QF3M", {"pid": ALI}, {"pid": AYSE}, ip="9.9.9.9") == (None, "tekrar")
        for i in range(r.SAATTE - 1):
            assert rp.yaz("ad", "K7QF3M", {"pid": str(i)}, {"pid": CAN}, ip="1.2.3.4", an=1_800_000_000 + i)[1] is None
        assert rp.yaz("ad", "K7QF3M", {"pid": "z"}, {"pid": CAN}, ip="1.2.3.4", an=1_800_000_100) == (None, "sik")
        assert rp.yaz("ad", "K7QF3M", {"pid": "z"}, {"pid": CAN}, ip="1.2.3.4", an=1_800_003_700)[1] is None   # saat geçti
        # K7 (2026-11-23): sohbet mesajı (metin), kayıt (dosya kopyası); öğe kimliği tekrar anahtarına girer
        ali, dem = {"pid": ALI, "ad": "Ali"}, {"pid": DEM, "ad": "Dem"}
        rid2, h = rp.yaz("sohbet", "K7QF3M", ali, dem, ip="5.5.5.5", icerik="kötü söz", oge="m1", an=1_800_000_000)
        b2 = json.loads((kok / rid2 / "rapor.json").read_text(encoding="utf-8"))
        assert h is None and b2["icerik"] == "kötü söz" and b2["oge"] == "m1" and "dosya" not in b2 and not b2["foto"]
        assert rp.yaz("sohbet", "K7QF3M", ali, dem, ip="5.5.5.5", icerik="kötü söz", oge="m1") == (None, "tekrar")
        assert rp.yaz("sohbet", "K7QF3M", ali, dem, ip="5.5.5.5", icerik="başka", oge="m2", an=1_800_000_000)[1] is None
        mp3 = Path(t) / "k.MP3"
        mp3.write_bytes(b"ID3" + b"m" * 50)
        rid4, h = rp.yaz("kayit", "K7QF3M", ali, dem, ip="5.5.5.5", dosya=mp3, oge="v:1:k.mp3", an=1_800_000_000)
        b4 = json.loads((kok / rid4 / "rapor.json").read_text(encoding="utf-8"))
        assert h is None and b4["dosya"] == "kopya.mp3" and (kok / rid4 / "kopya.mp3").read_bytes() == mp3.read_bytes()
        rp.sonuc_yaz(rid, "gecti")
        ls = rp.liste()
        assert len(ls) == r.SAATTE + 4 and next(x for x in ls if x["id"] == rid)["sonuc"] == "gecti"
        assert rp.temizle(1_800_000_000 + r.SAKLA_GUN * 86400 - 10) == 0
        assert rp.temizle(1_800_003_700 + r.SAKLA_GUN * 86400 + 1) == r.SAATTE + 4 and not list(kok.glob("*"))
    print("  rapor: foto kopyası, IP dosyada yok, aynı rapor bir kez, saatte 10, sonuç, 30 gün temizliği;"
          " mesaj metni ve kayıt kopyası, farklı öğe ayrı raporlanır")


PORT, VID, SURE_WS = 8577, "dQw4w9WgXcQ", 3
JPG = b"\xff\xd8\xff\xe0" + b"j" * 500


def sunucuyla(akis) -> None:
    """Geçici Dublaj kökünde sunucu + sahte oda (3 kayıtlı bölüm, ayrı ses hazır); akis(base, kod, oda, ddir, ac, kapa)."""
    import os
    import shutil
    import subprocess
    import urllib.request
    root = Path(__file__).resolve().parent.parent
    tmp = Path(tempfile.mkdtemp(prefix="kio-oylama-"))
    ddir = tmp / "dublaj"
    env = os.environ | {"KIO_DUBLAJ_DIR": str(ddir), "KIO_ODA_BOS": "5", "KIO_ISCI_TOKEN": "sinama", "KIO_YONETIM_TOKEN": "yonet",
                        "KIO_OYLAMA_SURE": str(SURE_WS), "PYTHONIOENCODING": "utf-8"}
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

    def ses(out: Path, d: float, f: int = 440) -> None:
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=f={f}:d={d}",
                        "-ac", "2", str(out)], check=True)

    ac()
    try:
        with urllib.request.urlopen(urllib.request.Request(base + "oda", method="POST"), timeout=5) as rq:
            kod = json.loads(rq.read())["kod"]
        kapa()
        oda = ddir / "odalar" / kod
        sec = [{"id": 1, "s": 1.0, "e": 5.0, "p": ALI}, {"id": 2, "s": 6.0, "e": 10.0, "p": AYSE},
               {"id": 3, "s": 11.0, "e": 15.0, "p": CAN}]
        takes = {str(x["id"]): {"pid": x["p"], "file": f"t{x['id']}.mp3", "url": f"take/{VID}/t{x['id']}.mp3",
                                "vt0": x["s"], "nudge_ms": 0, "serial": x["id"]} for x in sec}
        for x in sec:
            ses(oda / "takes" / VID / f"t{x['id']}.mp3", 4, 300 + 100 * x["id"])
        for parca in ("muzik", "vokal"):
            ses(ddir / "ses" / VID / f"{parca}.m4a", 16)
        players = {p: {"name": ad, "av": i, "c": "#FF4FA3", "score": 0}
                   for i, (p, ad) in enumerate(((ALI, "Ali"), (AYSE, "Ayşe"), (CAN, "Can"), (DEM, "Dem"), (EGE, "Ege")))}
        (oda / "state.json").write_text(json.dumps({"videos": {VID: {"title": "Sahte", "sections": sec, "takes": takes}},
                                                   "current": VID, "nid": 4, "players": players,
                                                   "cezalar": {"ad": [DEM]}}), encoding="utf-8")
        ac()
        akis(base, kod, oda, ddir, ac, kapa)
    finally:
        if proc and proc.poll() is None:
            kapa()
    shutil.rmtree(tmp, ignore_errors=True)


async def _ws_akis(base, kod, oda, ddir, ac, kapa) -> None:
    import aiohttp
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_dinleme import Ist

    async def http(s, yol, method="GET", ist=None, veri=None) -> int:
        h = {"X-Anahtar": ist.anahtar} if ist else {}
        async with s.request(method, base + f"o/{kod}/" + yol, headers=h, data=veri) as rq:
            await rq.read()
            return rq.status

    def son_state(k):
        return next(m for _, m in reversed(k.gelen) if m.get("t") == "state")

    async def oylama(k, kosul):
        return (await k.bekle("oylama", lambda m: kosul(m["o"])))[1]["o"]

    async def sohbet(k, parca, sure=3.0):
        return (await k.bekle("chat", lambda m: parca in m.get("text", ""), sure=sure))[1]

    async with aiohttp.ClientSession() as s:
        ali, ayse, can, dem = dort = [Ist("Ali", ALI), Ist("Ayşe", AYSE), Ist("Can", CAN), Ist("Dem", DEM)]
        ege = Ist("Ege", EGE)
        for k in dort:
            await k.bagla(s, base, kod)
            assert (await k.bekle("oylama"))[1]["o"] is None
        assert await http(s, f"foto/{ALI}", "POST", ali, JPG) == 200

        # "ad" cezası (state.json'dan): Dem herkeste "Oyuncu 4", sohbeti de öyle
        await asyncio.sleep(0.3)
        st = son_state(ali)
        assert {p["pid"]: p["name"] for p in st["players"]}[DEM] == "Oyuncu 4" and st["ceza"]["ad"] == [DEM]
        assert next(p for p in st["players"] if p["pid"] == ALI)["foto"]
        await dem.yolla({"t": "chat", "text": "selam"})
        _, m = await ali.bekle("chat", lambda m: m.get("text") == "selam")
        assert m["name"] == "Oyuncu 4"
        print("  ad cezası state.json'dan geri geldi: Dem herkeste ve sohbette 'Oyuncu 4'")

        # susturma: Ayşe açar, Can (hedef) oy veremez, Dem Evet → geçer (3 seçmen, 2 gerek)
        for k in dort:
            k.atla()
        await ayse.yolla({"t": "oy_ac", "tur": "sustur", "hedef": CAN})
        m = await sohbet(ali, "Oylama açıldı")
        assert "Can susturulsun mu?" in m["text"] and "Ayşe" not in m["text"]      # açan görünmez
        o = await oylama(can, lambda o: o)
        assert o["hedefim"] and not o["benim"]["secmen"] and (o["evet"], o["secmen"], o["gerek"]) == (1, 3, 2)
        o = await oylama(ali, lambda o: o)
        assert o["benim"] == {"secmen": True, "oy": None} and AYSE not in json.dumps(o)
        await can.yolla({"t": "oy", "evet": False})
        await can.hic({"oylama"})
        await dem.yolla({"t": "oy", "evet": True})
        await sohbet(ali, "Oylama geçti (2 Evet): Can susturuldu")
        await oylama(ali, lambda o: o is None)
        await asyncio.sleep(0.2)
        assert son_state(ali)["ceza"]["sustur"] == [CAN]
        print("  susturma: açan görünmez, hedef oy veremez, yayında kim ne dedi yok, 2 Evet ile geçti")

        # susturulan: sohbet gitmez (kendisine uyarı), indirmede kayıtları yok
        await can.yolla({"t": "chat", "text": "duyan var mı"})
        await can.bekle("error", lambda m: "susturuldun" in m["text"])
        await ali.hic({"chat"})
        assert await http(s, f"indir/kisi/{CAN}") == 404 and await http(s, f"indir/kisi/{ALI}") == 200
        print("  susturulan: sohbete yazamaz, kayıtları indirilemez")

        # düşme: Ali, Ayşe'nin bölümünü önerir; Can ve Dem Hayır → hemen düşer, aynı öneri bekler
        await ali.yolla({"t": "oy_ac", "tur": "cikar", "sid": 2})
        await sohbet(dem, "bölümü (Ayşe) finalden çıkarılsın mı?")
        o = await oylama(ayse, lambda o: o and o["tur"] == "cikar")
        assert o["hedefim"] and not o["benim"]["secmen"]
        await can.yolla({"t": "oy", "evet": False})
        await dem.yolla({"t": "oy", "evet": False})
        await sohbet(ali, "Oylama düştü (1 Evet, 2 Hayır)")
        await dem.yolla({"t": "oy_ac", "tur": "cikar", "sid": 2})
        await dem.bekle("error", lambda m: "az önce düştü" in m["text"])
        await ali.yolla({"t": "oy_ac", "tur": "cikar", "sid": 1})
        await ali.bekle("error", lambda m: "Kendin için" in m["text"])           # kendi bölümü
        print("  düşme: iki Hayır ile hemen; düşen öneri bekler; kendi bölümüne oylama yok")

        # bölümü çıkarma: Dem, Ali'nin bölümünü önerir, Can Evet → geçer; Ali o bölüme kayıt yapamaz
        await dem.yolla({"t": "oy_ac", "tur": "cikar", "sid": 1})
        await oylama(can, lambda o: o and o["tur"] == "cikar")
        await can.yolla({"t": "oy", "evet": True})
        await sohbet(ali, "finalden çıkarıldı")
        await asyncio.sleep(0.2)
        assert son_state(ayse)["ceza"]["cikar"] == [1]
        assert await http(s, f"upload/1/{ALI}", "POST", ali, b"x") == 403
        print("  bölüm finalden çıkarıldı: state.ceza.cikar, o bölüme kayıt 403")

        # final: yalnız Ayşe'nin kaydı (Ali'nin bölümü çıkarıldı, Can susturuldu)
        await ayse.yolla({"t": "final"})
        await sohbet(ayse, "mp3'ü hazır", sure=20)
        await asyncio.sleep(0.2)
        fin = json.loads((oda / "state.json").read_text(encoding="utf-8"))["videos"][VID]["finaller"][-1]
        assert fin["kayit"] == 1, fin
        print("  final: 3 kayıttan yalnız 1'i girdi")

        # rapor: Can (susturulmuş da raporlar) Ali'nin fotoğrafını raporlar → kayıt + oylama; Ege sonradan girer
        await can.yolla({"t": "rapor", "tur": "foto", "hedef": ALI})
        await can.bekle("rapor_ok")
        await oylama(ayse, lambda o: o and o["tur"] == "foto")
        rap = list((ddir / "raporlar").glob("*/rapor.json"))
        assert len(rap) == 1 and (rap[0].parent / "foto.jpg").read_bytes() == JPG
        await ege.bagla(s, base, kod)
        o = await oylama(ege, lambda o: o)
        assert o["tur"] == "foto" and not o["benim"]["secmen"] and o["secmen"] == 3     # sonradan giren seçmen değil
        await ege.yolla({"t": "oy", "evet": True})
        await ege.hic({"oylama"})
        await ayse.yolla({"t": "oy", "evet": True})
        await sohbet(ali, "fotoğrafı gizlendi")
        await asyncio.sleep(0.2)
        st = son_state(ali)
        assert next(p for p in st["players"] if p["pid"] == ALI)["foto"] is None and st["ceza"]["foto"] == [ALI]
        assert not (oda / "foto" / f"{ALI}.jpg").exists() and await http(s, f"foto/{ALI}", "POST", ali, JPG) == 403
        assert json.loads(rap[0].read_text(encoding="utf-8"))["sonuc"] == "gecti"
        await can.yolla({"t": "rapor", "tur": "foto", "hedef": ALI})
        await can.bekle("error", lambda m: "fotoğrafı yok" in m["text"])
        await can.yolla({"t": "rapor", "tur": "ad", "hedef": ALI})
        await can.bekle("rapor_ok")
        await can.bekle("error", lambda m: "Oylama açılmadı" in m["text"])           # Can 2 dk'da bir açar
        await can.yolla({"t": "rapor", "tur": "ad", "hedef": ALI})
        await can.bekle("error", lambda m: "zaten raporladın" in m["text"])
        print("  rapor: foto kopyası, oylama; sonradan giren oy veremez; geçince foto yok, yükleme 403, rapora sonuç")

        # kaldırma: Ege açar (4 seçmen, 3 gerek)
        await ege.yolla({"t": "oy_ac", "tur": "sustur", "hedef": CAN, "kaldir": True})
        o = await oylama(ali, lambda o: o and o["kaldir"])
        assert (o["secmen"], o["gerek"]) == (4, 3)
        await ali.yolla({"t": "oy", "evet": True})
        await ayse.yolla({"t": "oy", "evet": True})
        await sohbet(dem, "için susturma kalktı")
        await asyncio.sleep(0.2)
        assert son_state(ali)["ceza"]["sustur"] == [] and await http(s, f"indir/kisi/{CAN}") == 200
        print("  kaldırma: oylamayla, kayıtlar yeniden iner")

        for k in dort + [ege]:
            await k.kapat()

        # yeniden başlatma: cezalar yerinde; süre dolan oylama kendiliğinden düşer; seçmenler kopunca düşer
        kapa()
        ac()
        for k in dort:
            await k.bagla(s, base, kod)
        await asyncio.sleep(0.3)
        st = son_state(ali)
        assert st["ceza"]["cikar"] == [1] and st["ceza"]["foto"] == [ALI] and st["ceza"]["ad"] == [DEM]

        # K7 (2026-11-23): sohbet mesajı, emoji, altyazı ve kayıt raporu; içeriğin kopyası rapora girer
        def rapor(tur):
            return [json.loads(f.read_text(encoding="utf-8")) | {"_d": f.parent}
                    for f in sorted((ddir / "raporlar").glob("*/rapor.json")) if json.loads(f.read_text(encoding="utf-8"))["tur"] == tur]

        async def yonetim(yol, belirtec="yonet") -> int:
            async with s.post(base + "yonetim/" + yol, headers={"Authorization": f"Bearer {belirtec}"}) as rq:
                await rq.read()
                return rq.status

        for k in dort:
            k.atla()
        await ayse.yolla({"t": "chat", "text": "uygunsuz söz"})
        _, msg = await ali.bekle("chat", lambda m: m.get("text") == "uygunsuz söz")
        assert msg["pid"] == AYSE and msg["id"]
        await ayse.yolla({"t": "rapor", "tur": "sohbet", "mid": msg["id"]})           # kendi mesajı raporlanmaz
        await ayse.hic({"rapor_ok", "error"})
        await ali.yolla({"t": "rapor", "tur": "sohbet", "mid": msg["id"]})
        _, ok = await ali.bekle("rapor_ok")
        assert (ok["tur"], ok["oge"], ok["hedef"]) == ("sohbet", msg["id"], AYSE)
        rs = rapor("sohbet")
        assert len(rs) == 1 and rs[0]["icerik"] == "uygunsuz söz" and rs[0]["hedef"]["pid"] == AYSE and rs[0]["oge"] == msg["id"]
        await ali.hic({"oylama"})                                                    # sohbet raporu oylama açmaz
        await ali.yolla({"t": "rapor", "tur": "sohbet", "mid": msg["id"]})
        await ali.bekle("error", lambda m: "zaten raporladın" in m["text"])
        await ayse.yolla({"t": "chat", "text": "ikinci söz"})
        _, msg2 = await ali.bekle("chat", lambda m: m.get("text") == "ikinci söz")
        await ali.yolla({"t": "rapor", "tur": "sohbet", "mid": msg2["id"]})           # aynı kişinin başka mesajı ayrı raporlanır
        await ali.bekle("rapor_ok")
        await ali.yolla({"t": "rapor", "tur": "sohbet", "mid": "yok"})
        await ali.bekle("error", lambda m: "Mesaj bulunamadı" in m["text"])
        assert len(rapor("sohbet")) == 2
        print("  sohbet raporu: metnin kopyası, oylama yok, aynı mesaj bir kez, başka mesaj ayrı, kendi mesajı raporlanmaz")

        PNG = b"\x89PNG\r\n\x1a\n" + b"p" * 200
        assert await http(s, f"emoji/{AYSE}", "POST", ayse, PNG) == 200
        await asyncio.sleep(0.2)
        eid = son_state(ali)["emojiler"][-1]["id"]
        await dem.yolla({"t": "rapor", "tur": "emoji", "eid": eid})
        _, ok = await dem.bekle("rapor_ok")
        re_ = rapor("emoji")
        assert ok["oge"] == eid and len(re_) == 1 and re_[0]["dosya"] == "kopya.png" and (re_[0]["_d"] / "kopya.png").read_bytes() == PNG
        SRT = "1\n00:00:01,000 --> 00:00:03,000\nmerhaba\n".encode()
        assert await http(s, f"altyazi/{AYSE}", "POST", ayse, SRT) == 200
        await asyncio.sleep(0.2)
        st = son_state(can)
        assert st["oda_altyazi"] and st["oda_altyazi_kim"] == AYSE
        await can.yolla({"t": "rapor", "tur": "altyazi"})
        _, ok = await can.bekle("rapor_ok")
        ra = rapor("altyazi")
        assert ok["oge"] == st["oda_altyazi"] and len(ra) == 1 and ra[0]["hedef"]["pid"] == AYSE and (ra[0]["_d"] / "kopya.json").exists()
        print("  emoji ve altyazı raporu: dosyanın kopyası, hedef yükleyen")

        await ali.yolla({"t": "rapor", "tur": "kayit", "sid": 1})                      # kendi kaydı raporlanmaz
        await ali.hic({"rapor_ok", "error"})
        for k in dort:
            k.atla()
        await can.yolla({"t": "rapor", "tur": "kayit", "sid": 2})                      # Ayşe'nin kaydı → "finalden çıkarılsın mı"
        _, ok = await can.bekle("rapor_ok")
        o = await oylama(dem, lambda o: o and o["tur"] == "cikar")
        rk = rapor("kayit")
        assert ok["oge"] == 2 and len(rk) == 1 and rk[0]["oge"] == f"{VID}:2:t2.mp3" and rk[0]["sonuc"] is None
        assert (rk[0]["_d"] / "kopya.mp3").read_bytes() == (oda / "takes" / VID / "t2.mp3").read_bytes()
        await dem.yolla({"t": "oy", "evet": True})
        await sohbet(ali, "finalden çıkarıldı")
        await asyncio.sleep(0.2)
        assert son_state(ali)["ceza"]["cikar"] == [1, 2] and rapor("kayit")[0]["sonuc"] == "gecti"
        print("  kayıt raporu: kaydın kopyası, 'finalden çıkarılsın mı' oylaması, geçince rapora sonuç")

        # yönetim (bildirim üzerine kaldırma): mesaj, emoji, kayıt
        assert await yonetim(f"oda/{kod}/mesaj/{msg2['id']}/sil", "yanlis") == 401
        assert await yonetim(f"oda/{kod}/mesaj/{msg2['id']}/sil") == 200
        _, m = await ali.bekle("chat_sil")
        assert m["id"] == msg2["id"]
        await sohbet(ali, "sohbet mesajı bildirim üzerine kaldırıldı")
        assert await yonetim(f"oda/{kod}/mesaj/{msg2['id']}/sil") == 404
        assert await yonetim(f"oda/{kod}/emoji/{eid}/sil") == 200 and await yonetim(f"oda/{kod}/kayit/3/sil") == 200
        await asyncio.sleep(0.2)
        st = son_state(ali)
        assert st["emojiler"] == [] and not (oda / "emoji" / f"{eid}.png").exists()
        assert "3" not in st["takes"] and "2" in st["takes"] and not (oda / "takes" / VID / "t3.mp3").exists()
        assert await yonetim(f"oda/{kod}/kayit/3/sil") == 404 and await yonetim(f"oda/{kod}/emoji/{eid}/sil") == 404
        print("  yönetim: mesaj (açık sayfalardan da silinir), emoji ve kayıt kaldırılır; belirteçsiz 401")
        for k in dort:
            k.atla()
        await ali.yolla({"t": "oy_ac", "tur": "sustur", "hedef": DEM})
        await oylama(ayse, lambda o: o)
        t0 = time.perf_counter()
        await sohbet(ayse, "Oylama düştü (1 Evet, 0 Hayır)", sure=SURE_WS + 3)
        assert SURE_WS - 0.5 < time.perf_counter() - t0 < SURE_WS + 2, time.perf_counter() - t0
        await ayse.yolla({"t": "oy_ac", "tur": "sustur", "hedef": ALI})               # 4 kişi: 3 seçmen, 2 gerek
        await oylama(can, lambda o: o)
        await can.kapat()
        await dem.kapat()                                                           # kalan Ayşe yetmez → düşer
        await sohbet(ali, "Oylama düştü")
        for k in (ali, ayse):
            await k.kapat()
        print(f"  yeniden başlatma: cezalar yerinde; süre dolunca düştü ({SURE_WS} sn); seçmenler kopunca düştü")


def _sayfa_akis(base, kod, oda, ddir, ac, kapa, shots: Path | None) -> None:
    """Oda sayfasında üç tarayıcı (Ali, Ayşe, Can): sütunlar, ada tıklayınca menü, oylama bandı, susturma, foto raporu."""
    import urllib.request
    from playwright.sync_api import sync_playwright
    url = f"{base}o/{kod}/"
    with sync_playwright() as p:
        b = p.chromium.launch()
        sayfa, hatalar = {}, []
        for ad, pid in (("Ali", ALI), ("Ayşe", AYSE), ("Can", CAN)):
            ctx = b.new_context(viewport={"width": 1536, "height": 900})     # 1920 px ekran, %125 yakınlaştırma
            ctx.add_init_script(f"""try {{ localStorage.setItem('kio-dub-pid', '{pid}'); localStorage.setItem('kio-dub-name', '{ad}');
              localStorage.setItem('kio-dub-av', '1'); sessionStorage.setItem('kio-dub-giris', '1'); localStorage.setItem('kio-aydinlatma', '2026-12-07'); localStorage.setItem('kio-mik-bilgi', '2026-12-07'); }} catch (e) {{}}""")
            pg = ctx.new_page()
            pg.on("pageerror", lambda e, a=ad: hatalar.append(f"{a}: {e}"))
            pg.goto(url)
            sayfa[ad] = pg
        ali, ayse, can = sayfa["Ali"], sayfa["Ayşe"], sayfa["Can"]
        for pg in sayfa.values():
            pg.wait_for_function("document.querySelectorAll('#players .pl').length >= 3", timeout=15000)

        gen = ali.evaluate("['.leftcol', '.stage', '.rightcol'].map(q => Math.round(document.querySelector(q).getBoundingClientRect().width))")
        assert gen == [268, 798, 310], gen          # orta sütun %15 geniş (2026-11-02): eskiden 320 / 696 / 360
        print(f"  sütunlar 1536 px'te: sol {gen[0]}, orta {gen[1]}, sağ {gen[2]}")

        ali.click(f"[data-plmenu='{CAN}']")
        menu = ali.inner_text(".plmenu")
        assert "Adını raporla" in menu and "Susturma oylaması aç" in menu and "Benim için sustur" in menu, menu
        assert ali.locator(f"[data-plmenu='{ALI}']").count() == 0          # kendi adında menü yok
        if shots:
            ali.screenshot(path=str(shots / "oylama-menu.png"))
        ali.click("[data-oy='sustur']")
        for pg in sayfa.values():
            pg.wait_for_selector("#oylama:not([hidden])", timeout=5000)
        assert "Can susturulsun mu?" in ayse.inner_text("#oylama") and ayse.locator("[data-oyver]").count() == 2
        assert "senin hakkında" in can.inner_text("#oylama") and can.locator("[data-oyver]").count() == 0
        if shots:
            ayse.screenshot(path=str(shots / "oylama-bant.png"))
        print("  ada tıklayınca menü; oylama bandı üç ekranda, hedef oy veremiyor")

        ayse.click("[data-oyver='1']")
        for pg in sayfa.values():
            pg.wait_for_selector("#oylama[hidden]", state="attached", timeout=5000)
        ali.wait_for_function("document.querySelector('#players').innerText.includes('susturuldu')", timeout=5000)
        assert ali.evaluate("document.querySelectorAll('.sec.ceza').length") == 1
        if shots:
            ali.screenshot(path=str(shots / "oylama-susturuldu.png"))
        print("  Evet ile geçti: bant kapandı, Can'da 🔇 susturuldu, bölümü çizgili")

        anahtar = ali.evaluate("JSON.parse(localStorage.getItem('kio-dub-anahtar') || '{}')")[kod]
        urllib.request.urlopen(urllib.request.Request(f"{url}foto/{ALI}", data=JPG, method="POST",
                                                      headers={"X-Anahtar": anahtar})).read()
        ayse.wait_for_function("!!document.querySelector('#players img')", timeout=5000)
        ayse.click(f"[data-plmenu='{ALI}']")
        ayse.click("[data-rapor='foto']")
        ayse.wait_for_function("!document.querySelector('#players img')", timeout=5000)   # bu cihazda hemen gizli
        assert ali.locator("#players img").count() >= 1
        print("  foto raporu: raporlayanda hemen çizgi avatar, sahibinde foto duruyor")
        assert not hatalar, hatalar
        b.close()


def main() -> None:
    if "--sayfa" in sys.argv:
        shots = Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
        print("Oylama, oda sayfası:")
        sunucuyla(lambda *a: _sayfa_akis(*a, shots))
        print("GEÇTİ (sayfa)")
        return
    if "--ws" in sys.argv:
        print("Oylama, gerçek sunucu:")
        sunucuyla(lambda *a: asyncio.run(_ws_akis(*a)))
        print("GEÇTİ (WS)")
        return
    print("Oylama çekirdeği:")
    for f in (esik, akis, dusme, cikan, kaldirma_ve_kalicilik, raporlar):
        f()
    print("GEÇTİ")


if __name__ == "__main__":
    main()
