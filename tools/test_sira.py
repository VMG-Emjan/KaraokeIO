#!/usr/bin/env python
"""Dublaj şarkı sırasının (kio/modes/dublaj/sira.py) sınaması.

    python tools/test_sira.py            # birim: sıralama, hak (sunucu gerekmez)
    python tools/test_sira.py --ws       # gerçek sunucu + WS istemcileri: ekle, 👍, çıkar, oylama, ⏭ geçiş, kalıcılık, ~25 sn
    python tools/test_sira.py --sayfa [--shots klasör]   # oda sayfasında 3 tarayıcı: kutu, kart, ⏭ düğmesi, ~30 sn
"""
from __future__ import annotations

import asyncio
import json
import sys
import urllib.request
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8")
from kio.modes.dublaj import sira as q  # noqa: E402
from test_oylama import ALI, AYSE, CAN, VID, sunucuyla  # noqa: E402

V1, V2, V3, V4, V5 = "M7lc1UVf-VE", "9bZkp7q19f0", "kJQP7kiw5Fk", "fJ9rUzIMcZQ", "hTWKbfoikeg"   # gerçek videolar (kapak resmi için)


def birim() -> None:
    oda = SimpleNamespace(calan_kim=ALI, sira=[
        {"id": 1, "kim": ALI, "at": 1, "oy": []}, {"id": 2, "kim": AYSE, "at": 2, "oy": [CAN]},
        {"id": 3, "kim": CAN, "at": 3, "oy": [ALI]}, {"id": 4, "kim": ALI, "at": 4, "oy": [AYSE, CAN]}])
    assert [x["id"] for x in q.sirali(oda)] == [4, 2, 3, 1]          # 👍 çok olan önde, eşitse önce eklenen
    assert (q.hak(oda, ALI), q.hak(oda, AYSE), q.hak(oda, "z")) == (3, 1, 0)   # çalan da sayılır
    assert q.bul(oda, "3")["kim"] == CAN and q.bul(oda, 9) is None
    print("  sıralama: 👍 sayısı, eşitlikte önce eklenen; hak: sıradakiler + çalan")


async def _ws_akis(base, kod, oda, ddir, ac, kapa) -> None:
    import aiohttp
    from test_dinleme import Ist

    async def son(k):                            # yok sayılan iletiden sonra: son durum (başlık yayınları da gelir)
        await asyncio.sleep(0.4)
        return next(m for _, m in reversed(k.gelen) if m.get("t") == "state")

    async def state(k, kosul, sure=3.0):
        return (await k.bekle("state", kosul, sure=sure))[1]

    async def hata(k, parca):
        return (await k.bekle("error", lambda m: parca in m["text"]))[1]

    def ids(m):
        return [x["vid"] for x in m["sira"]["liste"]]

    async def indirmeye(kisiler):
        for adim in (1, 2):                       # Çekim → Hype → İndirme: herkes hazır
            for k in kisiler:
                await k.yolla({"t": "asama", "yon": "ileri"})
            await state(kisiler[0], lambda m: m["acik"] == adim and all(m["ekran"].get(k.pid) == adim for k in kisiler))

    async with aiohttp.ClientSession() as s:
        ali, ayse, can = uc = [Ist("Ali", ALI), Ist("Ayşe", AYSE), Ist("Can", CAN)]
        for k in uc:
            await k.bagla(s, base, kod)

        # ekleme: oda dolu (video açık) → sıraya; 3 hak; aynı video ve açık video olmaz; bozuk link
        for v in (V1, V2, V3):
            await ali.yolla({"t": "sira_ekle", "url": f"https://youtu.be/{v}"})
            await state(ayse, lambda m, v=v: v in ids(m))
        await ali.yolla({"t": "sira_ekle", "url": V4})
        await hata(ali, "En çok 3 şarkı")
        await ali.yolla({"t": "video", "url": VID})              # eski sayfanın "Aç"ı da sıraya ekler
        await hata(ali, "şu an açık")
        await ayse.yolla({"t": "sira_ekle", "url": f"https://www.youtube.com/watch?v={V1}"})
        await hata(ayse, "zaten sırada (Ali ekledi)")
        await ayse.yolla({"t": "sira_ekle", "url": "selam"})
        await hata(ayse, "YouTube linki değil")
        await ayse.yolla({"t": "sira_ekle", "url": V4})
        m = await state(can, lambda m: V4 in ids(m))
        assert ids(m) == [V1, V2, V3, V4] and m["video"]["id"] == VID and m["sira"]["hak"] == 3
        print("  ekleme: video açıkken sıraya, kişi başına 3, aynı / açık video ve bozuk link uyarı")

        # 👍: sıra kendiliğinden dizilir; kendi şarkına oy yok; geri alınır
        await ayse.yolla({"t": "sira_oy", "id": m["sira"]["liste"][1]["id"], "evet": True})
        await can.yolla({"t": "sira_oy", "id": m["sira"]["liste"][1]["id"], "evet": True})
        id4 = m["sira"]["liste"][3]["id"]
        await can.yolla({"t": "sira_oy", "id": id4, "evet": True})
        m = await state(ali, lambda m: ids(m) == [V2, V4, V1, V3])
        await ali.yolla({"t": "sira_oy", "id": m["sira"]["liste"][2]["id"], "evet": True})   # kendi şarkısı: yok sayılır
        assert (await son(ali))["sira"]["liste"][2]["oy"] == []
        await can.yolla({"t": "sira_oy", "id": id4, "evet": False})
        m = await state(ali, lambda m: ids(m) == [V2, V1, V3, V4])
        assert set(m["sira"]["liste"][0]["oy"]) == {AYSE, CAN}
        print("  👍: en çok oy alan önde, eşitlikte önce eklenen; kendi şarkına oy yok; oy geri alındı")

        # çıkarma: yalnız ekleyen; hakkı geri gelir
        L = {x["vid"]: x["id"] for x in m["sira"]["liste"]}
        await ayse.yolla({"t": "sira_cikar", "id": L[V1]})
        await hata(ayse, "yalnız ekleyen")
        await ali.yolla({"t": "sira_cikar", "id": L[V3]})
        m = await state(can, lambda m: V3 not in ids(m))
        await ali.yolla({"t": "sira_ekle", "url": V5})               # hak geri geldi
        m = await state(can, lambda m: V5 in ids(m))
        await ali.yolla({"t": "sira_cikar", "id": next(x["id"] for x in m["sira"]["liste"] if x["vid"] == V5)})
        await state(can, lambda m: V5 not in ids(m))
        print("  çıkarma: yalnız ekleyen; çıkarınca hak geri geldi")

        # uygunsuz şarkı: Can, Ali'nin V1'i için oylama açar; Ali (ekleyen) oy veremez, Ayşe Evet → sıradan çıkar
        for k in uc:
            k.atla()
        await can.yolla({"t": "oy_ac", "tur": "sira", "hedef": L[V1]})
        _, mm = await ali.bekle("chat", lambda m: "sıradan çıkarılsın mı?" in m.get("text", ""))
        o = (await ali.bekle("oylama", lambda m: m["o"]))[1]["o"]
        assert o["tur"] == "sira" and o["hedefim"] and not o["benim"]["secmen"]
        await ayse.yolla({"t": "oy", "evet": True})
        await ali.bekle("chat", lambda m: "Oylama geçti" in m.get("text", "") and "sıradan çıkarıldı" in m.get("text", ""), sure=4)
        m = await state(ali, lambda m: V1 not in ids(m))
        assert ids(m) == [V2, V4] and "sira" not in m["ceza"]
        print("  oylama: ekleyen oy veremez, Evet ile şarkı sıradan çıktı, ceza kalmadı")

        # ⏭ geçiş: yalnız İndirme'de; dönenin basışı düşer; herkes basınca en öndeki açılır, hakkı çalan sayılır
        await ali.yolla({"t": "sira_gec", "evet": True})               # Çekim'de: yok sayılır
        assert (await son(ali))["sira"]["gecen"] == []
        await indirmeye(uc)
        await ali.yolla({"t": "sira_gec", "evet": True})
        await ayse.yolla({"t": "sira_gec", "evet": True})
        await state(can, lambda m: m["sira"]["gecen"] == sorted([ALI, AYSE]))
        await ayse.yolla({"t": "asama", "yon": "geri"})               # Hype'a döndü: basışı düşer
        await state(can, lambda m: m["sira"]["gecen"] == [ALI])
        await ayse.yolla({"t": "asama", "yon": "ileri"})
        await ayse.yolla({"t": "sira_gec", "evet": True})
        await can.yolla({"t": "sira_gec", "evet": True})
        await ali.bekle("chat", lambda m: m.get("text", "").startswith("⏭ Sıradaki şarkı açıldı:") and "(Ali ekledi)" in m["text"])
        m = await state(ali, lambda m: m["video"]["id"] == V2)
        assert ids(m) == [V4] and m["sira"]["calan_kim"] == ALI and m["acik"] == 0 and not m["ekran"] and not m["sira"]["gecen"]
        print("  ⏭: Çekim'de yok sayıldı, dönenin basışı düştü, herkes basınca en öndeki açıldı (oda Çekim'de)")

        # basmayan çıkınca da geçilir; sıra boşken ⏭ yok sayılır
        await indirmeye(uc)
        await ali.yolla({"t": "sira_gec", "evet": True})
        await ayse.yolla({"t": "sira_gec", "evet": True})
        await state(ali, lambda m: len(m["sira"]["gecen"]) == 2)
        await can.kapat()
        m = await state(ali, lambda m: m["video"]["id"] == V4)
        assert ids(m) == [] and m["sira"]["calan_kim"] == AYSE
        print("  basmayan çıkınca sıradaki açıldı; sıra boş")

        # kalıcılık: sıra ve çalanı ekleyen state.json'dan geri gelir
        await ayse.yolla({"t": "sira_ekle", "url": V3})
        await state(ali, lambda m: ids(m) == [V3])
        for k in (ali, ayse):
            await k.kapat()
    kapa()
    ac()
    async with aiohttp.ClientSession() as s:
        await ali.bagla(s, base, kod)                # aynı anahtarla (yoksa sunucu yeni kimlik verir)
        m = await state(ali, lambda m: True)
        assert ids(m) == [V3] and m["sira"]["calan_kim"] == AYSE and m["video"]["id"] == V4
        print("  kalıcılık: sıra ve çalanı ekleyen yeniden başlatmadan sonra yerinde")

        # boş oda: ilk eklenen hemen açılır, sıraya girmez, hakkı çalan olarak sayılır
        with urllib.request.urlopen(urllib.request.Request(base + "oda", method="POST"), timeout=5) as rq:
            kod2 = json.loads(rq.read())["kod"]
        yeni = Ist("Ali", ALI)
        await yeni.bagla(s, base, kod2)
        assert (await state(yeni, lambda m: True))["video"] is None
        await yeni.yolla({"t": "sira_ekle", "url": V1})
        m = await state(yeni, lambda m: m["video"] and m["video"]["id"] == V1)
        assert ids(m) == [] and m["sira"]["calan_kim"] == ALI
        print("  boş oda: ilk eklenen hemen açıldı, hakkı çalan olarak sayılıyor")
        await yeni.kapat()
        await ali.kapat()


def _sayfa_akis(base, kod, oda, ddir, ac, kapa, shots: Path | None) -> None:
    """Üç tarayıcı: link kutusu sıraya ekler, kart (hak, 👍, ✕, 🗳️), İndirme'de ⏭ Sıradaki şarkı herkeste."""
    from playwright.sync_api import sync_playwright
    url = f"{base}o/{kod}/"
    with sync_playwright() as p:
        b = p.chromium.launch()
        sayfa, hatalar = {}, []
        for ad, pid in (("Ali", ALI), ("Ayşe", AYSE), ("Can", CAN)):
            ctx = b.new_context(viewport={"width": 1536, "height": 900})
            ctx.add_init_script(f"""try {{ localStorage.setItem('kio-dub-pid', '{pid}'); localStorage.setItem('kio-dub-name', '{ad}');
              localStorage.setItem('kio-dub-av', '1'); sessionStorage.setItem('kio-dub-giris', '1'); localStorage.setItem('kio-aydinlatma', '2026-11-23'); localStorage.setItem('kio-mik-bilgi', '2026-11-23'); }} catch (e) {{}}""")
            pg = ctx.new_page()
            pg.on("pageerror", lambda e, a=ad: hatalar.append(f"{a}: {e}"))
            pg.goto(url)
            sayfa[ad] = pg
        ali, ayse, can = sayfa["Ali"], sayfa["Ayşe"], sayfa["Can"]
        for pg in sayfa.values():
            pg.wait_for_function("document.querySelectorAll('#players .pl').length >= 3", timeout=15000)

        assert "Sıra boş" in ali.inner_text("#sira") and "3 hakkın kaldı" in ali.inner_text("#sira")
        assert ali.inner_text("#linkform button").strip() == "+ Sıraya ekle"
        for pg, v in ((ali, V1), (ali, V2), (ayse, V3)):
            pg.fill("#link", f"https://youtu.be/{v}")
            pg.press("#link", "Enter")
            can.wait_for_function(f"!!document.querySelector('#sira img[src*=\"{v}\"]')", timeout=5000)
        assert "1 hakkın kaldı" in ali.inner_text("#sira") and "3 hakkın kaldı" in can.inner_text("#sira")
        assert ali.locator("#sira li.ben").count() == 2 and ali.locator("#sira [data-sira-cik]").count() == 2
        assert ali.locator("#sira [data-sira-oy]:disabled").count() == 2 and ali.locator("#sira [data-sira-oyla]").count() == 1
        print("  kutu sıraya ekledi; kart: hak 2/3, kendi satırları sarı ve ✕'li, kendine 👍 kapalı, ötekine 🗳️")

        can.click(f"#sira li:has(img[src*='{V3}']) [data-sira-oy]")       # Ayşe'nin şarkısı öne geçer
        ali.wait_for_function(f"document.querySelector('#sira li img').src.includes('{V3}')", timeout=5000)
        assert can.locator(f"#sira li:has(img[src*='{V3}']) [data-sira-oy][aria-pressed='true']").count() == 1
        ali.click(f"#sira li:has(img[src*='{V2}']) [data-sira-cik]")
        ayse.wait_for_function(f"!document.querySelector('#sira img[src*=\"{V2}\"]')", timeout=5000)
        if shots:
            ali.locator(".rightcol").screenshot(path=str(shots / "sira-kart.png"))
        print("  👍 ile Ayşe'nin şarkısı öne geçti; Ali kendi şarkısını ✕ ile çıkardı")

        for adim in ("Hype", "İndirme"):                                # herkes hazır → İndirme
            ali.wait_for_timeout(900)                                   # hazirBas: 800 ms'de bir
            for pg in sayfa.values():
                pg.click("#hazir-btn")
            for pg in sayfa.values():
                pg.wait_for_function(f"document.querySelector('#s-room').classList.contains('asama{1 if adim == 'Hype' else 2}')", timeout=5000)
        for pg in sayfa.values():
            pg.wait_for_function("!document.querySelector('#hazirkart').hidden && document.querySelector('#hz-baslik').textContent === 'Sıradaki şarkı'", timeout=5000)
        assert ali.inner_text("#hazir-btn") == "⏭ Sıradaki şarkı"
        ali.wait_for_timeout(900)
        ali.click("#hazir-btn")
        can.wait_for_function("document.querySelector('#hz-not').textContent.startsWith('1/3 hazır')", timeout=5000)
        ali.wait_for_function("document.querySelector('#hazir-btn').textContent === 'Hazırım ✓ · Vazgeç'", timeout=5000)   # yayın Can'dan ms sonra gelebilir
        if shots:
            ali.screenshot(path=str(shots / "sira-indirme.png"))
        ayse.click("#hazir-btn")
        can.click("#hazir-btn")
        for pg in sayfa.values():
            pg.wait_for_function("!document.querySelector('#s-room').classList.contains('asama2') && document.querySelectorAll('#sira li').length === 1", timeout=6000)
        assert ali.locator(f"#sira img[src*='{V1}']").count() == 1
        assert "2 hakkın kaldı" in ayse.inner_text("#sira") and ali.locator("#sira li").count() == 1
        print("  İndirme'de kart ⏭ Sıradaki şarkı oldu; üçü basınca Ayşe'nin şarkısı herkeste açıldı (Çekim)")

        tel = b.new_context(viewport={"width": 390, "height": 844}).new_page()   # telefon: kart taşmasın
        tel.add_init_script("try { localStorage.setItem('kio-dub-name', 'Tel'); sessionStorage.setItem('kio-dub-giris', '1'); localStorage.setItem('kio-aydinlatma', '2026-11-23'); localStorage.setItem('kio-mik-bilgi', '2026-11-23'); } catch (e) {}")
        tel.goto(url)
        tel.wait_for_selector("#sira:not([hidden])", timeout=15000)
        # yalnız sıra kartı (sayfanın kendisi 390 px'te miks kartının ok düğmesinden 13 px taşıyor; önceden de vardı)
        tasma = tel.evaluate("[...document.querySelectorAll('#sira, #sira *')].filter(e => e.getBoundingClientRect().right > innerWidth).map(e => e.className)")
        assert tel.locator("#sira li").count() == 1 and not tasma, tasma
        if shots:
            tel.locator("#sira").screenshot(path=str(shots / "sira-telefon.png"))
        print("  telefon genişliğinde kart taşmıyor")
        assert not hatalar, hatalar
        b.close()


def main() -> None:
    if "--sayfa" in sys.argv:
        shots = Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
        print("Şarkı sırası, oda sayfası:")
        sunucuyla(lambda *a: _sayfa_akis(*a, shots))
        print("GEÇTİ (sayfa)")
        return
    if "--ws" in sys.argv:
        print("Şarkı sırası, gerçek sunucu:")
        sunucuyla(lambda *a: asyncio.run(_ws_akis(*a)))
        print("GEÇTİ (WS)")
        return
    print("Şarkı sırası:")
    birim()
    print("GEÇTİ")


if __name__ == "__main__":
    main()
