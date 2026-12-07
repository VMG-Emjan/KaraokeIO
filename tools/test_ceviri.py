#!/usr/bin/env python
"""Dublaj altyazı çevirisinin sınaması (kio/modes/dublaj/ses.py, tools/ses_iscisi.py, oda sayfası). Ağ ve anahtar gerekmez:
çeviri servisi sahte, YouTube oynatması gerekmez.

    python tools/test_ceviri.py

Sınanan: satır sayısı tutmazsa parça bölünür, çevrilemezse None; dil seçimi kişiye özel (Ali Türkçe, Ayşe asıl dilde); iş yalnız
çeviri anahtarı olan işçiye gider (beklemede de olsa); hazır çeviri ikinci kişiye para harcatmaz; Latin dışı hedef dilde "t" Latin,
"o" asıl yazı; asıl altyazı değişince çeviriler silinir; yanlış dil yok sayılır; çeviri servisi olmazsa asıl altyazı kalır.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.stdout.reconfigure(encoding="utf-8")

_spec = importlib.util.spec_from_file_location("ses_iscisi", ROOT / "tools" / "ses_iscisi.py")
I = importlib.util.module_from_spec(_spec)
_argv, sys.argv = sys.argv, ["x"]
_spec.loader.exec_module(I)
sys.argv = _argv

from kio import llm                                     # noqa: E402
from test_oylama import ALI, AYSE, VID, sunucuyla       # noqa: E402

TOKEN = "sinama"
KAYNAK = {"v": 1, "kaynak": "youtube_auto", "dil": "ko", "muzik": False,
          "satirlar": [{"s": 1.0, "e": 2.0, "t": "오빠 강남 스타일"}, {"s": 3.0, "e": 4.0, "t": "나는 사나이"}]}


def birim() -> None:
    cagri = []

    def sahte(sistem, kullanici, en_cok):
        L = json.loads(kullanici)["satirlar"]
        cagri.append(len(L))
        return {"satirlar": [x.upper() for x in (L[:-1] if len(L) > 2 else L)]}     # 2'den çoksa bir satır eksik (model birleştirdi)

    gercek, llm._call = llm._call, sahte
    try:
        L = [f"satır {i}" for i in range(100)]
        c = I.ceviri_satirlar(L, "tr")
        assert c == [x.upper() for x in L], c[:5]
        assert max(cagri) <= I.CEVIRI_PARTI and len(cagri) > 3, cagri
        print(f"satır sayısı: tutmayan parça bölündü ({len(cagri)} çağrı), 100 satır sırayla geldi")
        llm._call = lambda *a: None
        assert I.ceviri_satirlar(["a", "b"], "tr") is None
        llm._call = lambda *a: {"satirlar": "bozuk"}
        assert I.ceviri_satirlar(["a"], "tr") == ["a"]
        print("servis cevap vermezse None; model tek satırı bozarsa asıl metin kalır")
    finally:
        llm._call = gercek


def _isci(base: str, ad: str, ceviri: bool) -> "I.Sunucu":
    s = I.Sunucu(base.removesuffix("/dublaj/"), TOKEN, ad, yedek=True)
    s.kimlik["X-Isci-Ceviri"] = "1" if ceviri else "0"
    return s


def _is(s) -> dict | None:
    kod, govde = s.istek("/is?bekle=0", sure=10)
    return json.loads(govde) if kod == 200 else None


def _akis(base, kod, oda, ddir, ac, kapa) -> None:
    from playwright.sync_api import sync_playwright
    anahtarsiz, cevirici = _isci(base, "Ev", False), _isci(base, "Bulut", True)
    _is(anahtarsiz), _is(cevirici)               # iki işçi de tanınsın (bekleyen altyazı işi varsa alınır)
    cevirici.json(f"/altyazi/{VID}", KAYNAK)
    url = f"{base}o/{kod}/"
    with sync_playwright() as p:
        b = p.chromium.launch()
        sayfa, hatalar = {}, []
        for ad, pid in (("Ali", ALI), ("Ayşe", AYSE)):
            ctx = b.new_context(viewport={"width": 1400, "height": 900})
            ctx.add_init_script(f"""try {{ localStorage.setItem('kio-dub-pid', '{pid}'); localStorage.setItem('kio-dub-name', '{ad}');
              localStorage.setItem('kio-dub-av', '1'); sessionStorage.setItem('kio-dub-giris', '1'); localStorage.setItem('kio-aydinlatma', '2026-12-07'); localStorage.setItem('kio-mik-bilgi', '2026-12-07'); }} catch (e) {{}}""")
            pg = ctx.new_page()
            pg.on("pageerror", lambda e, a=ad: hatalar.append(f"{a}: {e}"))
            pg.goto(url)
            sayfa[ad] = pg
        ali, ayse = sayfa["Ali"], sayfa["Ayşe"]
        for pg in sayfa.values():
            pg.wait_for_function("kioDebug().altKaynak === 'youtube_auto' && !!document.querySelector('[data-altdil]')", timeout=15000)
        assert ali.input_value("[data-altdil]") == "", "varsayılan dil asıl dil değil"
        print("menü: asıl altyazı gelince dil seçimi çıktı, varsayılan Orijinal")

        # Ali Türkçe seçer; iş yalnız anahtarı olan işçiye (beklemede de olsa) gider
        ali.select_option("[data-altdil]", "tr")
        ali.wait_for_function("document.querySelector('#sesrow').textContent.includes('Altyazı çevriliyor')", timeout=5000)
        assert (_is(anahtarsiz) or {}).get("is") != "ceviri", "anahtarsız işçiye çeviri gitti"
        j = _is(cevirici)
        assert j and j["is"] == "ceviri" and j["vid"] == VID and j["dil"] == "tr", j

        llm_gercek, cagri = llm._call, []

        def sahte(sistem, kullanici, en_cok):
            cagri.append(sistem)
            return {"satirlar": ["Привет аби", "Я мужчина"] if "Russian" in sistem else ["Abi Gangnam tarzı", "Ben bir erkeğim"]}

        llm._call = sahte
        try:
            I.ceviri_isi(cevirici, VID, "tr")
            ali.wait_for_function("kioDebug().altKaynak === 'ceviri' && kioDebug().altDil === 'tr'", timeout=5000)
            ayse.wait_for_timeout(500)
            assert ayse.evaluate("kioDebug().altKaynak") == "youtube_auto", "Ali'nin dili Ayşe'yi etkiledi"
            d = json.loads(urllib.request.urlopen(base + f"o/{kod}/ses/{VID}/altyazi.tr.json", timeout=5).read())
            assert [x["t"] for x in d["satirlar"]] == ["Abi Gangnam tarzı", "Ben bir erkeğim"] and d["satirlar"][1]["s"] == 3.0, d
            print("kişiye özel: Ali Türkçeye geçti, Ayşe asıl dilde; zamanlar asıl altyazıdan")

            # hazır çeviri: ikinci kişi yeni iş açmaz
            n = len(cagri)
            ayse.select_option("[data-altdil]", "tr")
            ayse.wait_for_function("kioDebug().altKaynak === 'ceviri'", timeout=5000)
            assert (_is(cevirici) or {}).get("is") != "ceviri" and len(cagri) == n, "hazır çeviri yeniden istendi"
            print("hazır çeviri: Ayşe de Türkçe aldı, yeni iş açılmadı (para gitmedi)")

            # Latin dışı hedef dil: "t" Latin, "o" asıl yazı; çark'ta Latin / Orijinal
            ali.select_option("[data-altdil]", "ru")
            ali.wait_for_function("document.querySelector('#sesrow').textContent.includes('Altyazı çevriliyor')", timeout=5000)
            j = _is(cevirici)
            assert j and j["dil"] == "ru", j
            I.ceviri_isi(cevirici, VID, "ru")
            ali.wait_for_function("kioDebug().altDil === 'ru' && kioDebug().altKaynak === 'ceviri'", timeout=5000)
            d = json.loads(urllib.request.urlopen(base + f"o/{kod}/ses/{VID}/altyazi.ru.json", timeout=5).read())
            assert d["satirlar"][0]["o"] == "Привет аби" and not I.A.yazi_dili(d["satirlar"][0]["t"]), d["satirlar"][0]
            print(f"Latin: Rusça hedefte '{d['satirlar'][0]['t']}' (asıl yazı saklı)")

            # servis olmazsa asıl altyazı kalır, uyarı çıkar
            llm._call = lambda *a: None
            ali.select_option("[data-altdil]", "de")
            ali.wait_for_function("document.querySelector('#sesrow').textContent.includes('Altyazı çevriliyor')", timeout=5000)
            j = _is(cevirici)
            I.ceviri_isi(cevirici, VID, "de")
            ali.wait_for_function("document.querySelector('#sesrow').textContent.includes('Altyazı çevrilemedi') && kioDebug().altKaynak === 'youtube_auto'", timeout=5000)
            print("servis olmazsa: 'çevrilemedi' uyarısı, asıl altyazı gösteriliyor")

            # asıl altyazı değişince çeviriler silinir, seçili dil yeniden istenir
            llm._call = sahte
            ali.select_option("[data-altdil]", "tr")
            ali.wait_for_function("kioDebug().altKaynak === 'ceviri'", timeout=5000)
            cevirici.json(f"/altyazi/{VID}", {**KAYNAK, "satirlar": KAYNAK["satirlar"][:2]})
            ali.wait_for_function("document.querySelector('#sesrow').textContent.includes('Altyazı çevriliyor')", timeout=8000)
            try:
                urllib.request.urlopen(base + f"o/{kod}/ses/{VID}/altyazi.ru.json", timeout=5)
                raise AssertionError("eski çeviri silinmedi")
            except urllib.error.HTTPError as e:
                assert e.code == 404
            print("asıl altyazı değişti: eski çeviriler silindi, seçili dil yeniden istendi")

            # yanlış dil ve yanlış adres
            ali.evaluate("void 0")
            for yol in (f"ses/{VID}/altyazi.xx.json", f"ses/{VID}/altyazi.ev.il.json"):
                try:
                    urllib.request.urlopen(base + yol, timeout=5)
                    raise AssertionError(yol)
                except urllib.error.HTTPError as e:
                    assert e.code == 404, (yol, e.code)
            assert not hatalar, hatalar
            print("yanlış dil 404; sayfa hatası yok")
        finally:
            llm._call = llm_gercek
        b.close()


def main() -> None:
    birim()
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    sunucuyla(_akis)
    print("GEÇTİ")


if __name__ == "__main__":
    main()
