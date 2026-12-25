#!/usr/bin/env python
"""Hukuk sayfaları, İngilizce çeviri ve rapor düğmelerinin sınaması (2026-11-23; kararlar 3.2 a, 3.3 a). Ağ gerekmez
(YouTube oynatması gerekmez); Playwright gerekir.

    python tools/test_hukuk.py [--shots klasör]

Sınanan: metin sürümü altı yerde aynı (Değişmez #34), sarı boşluklar iki dilde aynı sayıda; İngilizce seçili cihazda
Gizlilik / Koşullar İngilizce sayfaya gider, "?dil=tr" Türkçe kalır; İngilizcede giriş, oda, ayarlar, oyuncu menüsü ve
mikrofon penceresinde çevrilmemiş Türkçe metin kalmaz (KIO_EN.eksik()); sohbet mesajı ve kayıt sayfadan raporlanır,
raporlayanın ekranında gizlenir, kayıt raporu "finalden çıkarılsın mı" oylamasını açar.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.stdout.reconfigure(encoding="utf-8")

from test_oylama import ALI, AYSE, CAN, VID, sunucuyla       # noqa: E402

STATIC = ROOT / "kio" / "modes" / "dublaj" / "static"


def _al(url: str) -> str:
    return urllib.request.urlopen(url, timeout=5).read().decode("utf-8")


def sayfalar(base: str) -> str:
    tr_g, tr_k, en_g, en_k = (_al(base + x) for x in ("gizlilik", "kosullar", "gizlilik.en", "kosullar.en"))
    surum = {re.search(r'id="surum">([\d-]+)<', s).group(1) for s in (tr_g, tr_k, en_g, en_k)}
    surum |= {re.search(r"AYDIN_SURUM = ['\"]([\d-]+)['\"]", (STATIC / ad).read_text(encoding="utf-8")).group(1)
              for ad in ("giris.html", "index.html")}
    assert len(surum) == 1, f"metin sürümü altı yerde aynı değil: {surum}"
    bos = [s.count('class="bos"') for s in (tr_g, en_g, tr_k, en_k)]
    assert bos[0] == bos[1] > 0 and bos[2] == bos[3] > 0, f"sarı boşluk sayısı iki dilde farklı: {bos}"
    assert all("The binding text is the" in s and "?dil=tr" in s for s in (en_g, en_k)), "İngilizce sayfada 'bağlayıcı metin Türkçedir' yok"
    assert 'href="gizlilik.en"' in tr_g and 'href="kosullar.en"' in tr_k
    for s in (tr_g, en_g):                      # rapor kopyaları aydınlatma tablosunda (Değişmez #34)
        assert s.count("30 ") >= 5, "aydınlatma tablosunda rapor kopyası satırları eksik"
    try:
        urllib.request.urlopen(base + "gizlilik.de", timeout=5)
        raise AssertionError("gizlilik.de açıldı")
    except urllib.error.HTTPError as e:
        assert e.code == 404
    (v,) = surum
    print(f"sayfalar: dört sayfa açılıyor, sürüm altı yerde {v}, sarı boşluklar iki dilde aynı ({bos[0]} + {bos[2]})")
    return v


def ev_odasi() -> str:
    """Uygulamanın ev odası (app/py/kio_app/oda_sunucu.py) bandı, koşullar cümlesini ve bağlantıları verirken değiştirir: bu
    metinler değiştiyse uyarla() hata verir ve uygulamada "Oda kur" çalışmaz."""
    sys.path.insert(0, str(ROOT / "app" / "py"))
    from kio_app import oda_sunucu as o
    s = o.uyarla(ROOT / "kio", "https://bir-iki-uc.trycloudflare.com")
    assert len(s) == 4
    for yol in (r"/dublaj/o/[^/]+/", r"/dublaj/"):
        t = s[yol][0]
        kotu = [k for k in ("Sunucumuz", "kosullar", "30 gün", "sunucuya yüklenir", "sunucudan silinir", "yöneticilere") if k in t]
        assert o.BAND in t and not kotu, f"ev odası sayfası eksik uyarlandı: {yol} {kotu}"
    assert all(json.dumps(en, ensure_ascii=False) in s[r"/kio-dil\.js"][0] for en in (o.BAND_EN, o.KOSUL_EN, *(m[2] for m in o.METIN))), "ev odası metninin İngilizcesi eksik"
    assert o.BAND_EN in s[r"/kio-dil\.js"][0] and 'class="bos"' not in o.EV_BILGI
    return "ev odası sayfaları site metniyle uyumlu"


def _akis(base, kod, oda, ddir, ac, kapa, shots: Path | None = None) -> None:
    from playwright.sync_api import sync_playwright
    surum = sayfalar(base)
    url = f"{base}o/{kod}/"

    def eksik(pg, nerede: str) -> None:
        # oyuncu adı ("Ayşe") ve sohbete yazılan metin çevrilmez; onlar sayılmaz
        e = [x for x in pg.evaluate("KIO_EN.eksik()") if "Ayşe" not in x and "kaba" not in x]
        assert not e, f"İngilizcede çevrilmemiş metin ({nerede}): {e}"

    with sync_playwright() as p:
        b = p.chromium.launch()
        hatalar = []

        def ac_sayfa(betik: str, adres: str):
            ctx = b.new_context(viewport={"width": 1400, "height": 900})
            ctx.add_init_script(f"try {{ {betik} }} catch (e) {{}}")
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: hatalar.append(str(e)))
            pg.goto(adres)
            return pg

        # 1. giriş ekranı İngilizce: band, bağlantılı cümle doğru sırada, çevrilmemiş metin yok
        g = ac_sayfa("localStorage.setItem('kio-dil', 'en');", base)
        g.wait_for_function("window.KIO_EN && document.querySelector('#aydin-ok').textContent.trim() === \"I've read it\"", timeout=10000)
        g.wait_for_selector("#login:not([hidden])")
        band = " ".join(g.inner_text("#aydin").split())
        assert "By playing you accept the Terms of Use." in band and "Details: Privacy Notice" in band, band
        eksik(g, "giriş, profil")
        g.fill("#nick", "Zed")
        g.click("#aydin-ok")
        g.click("#login button.big")
        g.wait_for_selector("#lobi:not([hidden])")
        eksik(g, "giriş, oda kur")
        if shots:
            g.screenshot(path=str(shots / "hukuk-giris-en.png"))
        print("giriş (İngilizce): band çevrildi, 'By playing you accept the Terms of Use.' doğru sırada, eksik yok")

        # 2. hukuk sayfaları: İngilizce seçiliyse İngilizcesi, ?dil=tr ile Türkçesi; Türkçe cihazda yönlendirme yok
        g.goto(base + "gizlilik")
        g.wait_for_url("**/gizlilik.en", timeout=5000)
        assert g.title().startswith("Privacy Notice") and g.inner_text("#surum") == surum
        g.goto(base + "kosullar#x")
        g.wait_for_url("**/kosullar.en#x", timeout=5000)
        g.click("text=Türkçe")
        g.wait_for_url("**/kosullar?dil=tr", timeout=5000)
        assert g.title().startswith("Kullanım Koşulları")
        t = ac_sayfa("", base + "gizlilik")
        t.wait_for_timeout(300)
        assert t.url.endswith("/gizlilik") and t.title().startswith("Gizlilik")
        if shots:
            g.goto(base + "gizlilik.en")
            g.screenshot(path=str(shots / "hukuk-gizlilik-en.png"), full_page=True)
        print("hukuk sayfaları: İngilizce cihazda .en sayfasına gider, '?dil=tr' Türkçe kalır, Türkçe cihazda yönlendirme yok")

        # 3. oda sayfası: Ali İngilizce (mikrofon bilgisini görmemiş), Ayşe ve Can Türkçe
        def oyuncu(pid: str, ad: str, ek: str = ""):
            return ac_sayfa(f"localStorage.setItem('kio-dub-pid', '{pid}'); localStorage.setItem('kio-dub-name', '{ad}'); "
                            f"localStorage.setItem('kio-dub-av', '1'); sessionStorage.setItem('kio-dub-giris', '1'); "
                            f"localStorage.setItem('kio-aydinlatma', '{surum}'); {ek}", url)

        ali = oyuncu(ALI, "Ali", "localStorage.setItem('kio-dil', 'en');")
        ayse = oyuncu(AYSE, "Ayşe", f"localStorage.setItem('kio-mik-bilgi', '{surum}');")
        can = oyuncu(CAN, "Can", f"localStorage.setItem('kio-mik-bilgi', '{surum}');")
        for pg in (ali, ayse, can):
            pg.wait_for_function("document.querySelectorAll('#players .pl').length >= 3", timeout=15000)
        ali.wait_for_function("window.KIO_EN && document.documentElement.lang === 'en'", timeout=10000)
        eksik(ali, "oda")
        ali.click("#ayar-btn")
        ali.wait_for_selector("#ayarlar:not([hidden])")
        ayar = ali.inner_text("#ayarlar")
        assert "Privacy Notice" in ayar and "about" in ayar.lower(), ayar
        eksik(ali, "ayarlar")
        ali.click("#ayar-btn")
        ali.click(f"[data-plmenu='{CAN}']")
        assert "Reports go to the administrators" in ali.inner_text(".plmenu")
        eksik(ali, "oyuncu menüsü")
        ali.click(f"[data-plmenu='{CAN}']")
        ali.evaluate("void kioMikBilgi()")
        ali.wait_for_selector(".mikbilgi")
        assert "uploaded to the server" in ali.inner_text(".mikbilgi") and "kept for 30 days" in ali.inner_text(".mikbilgi")
        eksik(ali, "mikrofon penceresi")
        ali.click(".mikbilgi button")
        if shots:
            ali.screenshot(path=str(shots / "hukuk-oda-en.png"))
        print("oda (İngilizce): oda, ayarlar, oyuncu menüsü ve mikrofon penceresinde eksik yok")

        # 4. sohbet mesajı raporu: başkasının mesajında 🚩; raporlayanda gizlenir, ötekinde durur
        ayse.fill("#chat", "kaba bir mesaj")
        ayse.press("#chat", "Enter")
        ali.wait_for_selector("#log .mrap", timeout=5000)
        assert ayse.locator("#log .mrap").count() == 0, "kendi mesajında 🚩 var"
        ali.click("#log .mrap")
        ali.wait_for_function("document.querySelector('#log').textContent.includes('The message you reported is hidden.')", timeout=5000)
        assert "kaba bir mesaj" not in ali.inner_text("#log") and "kaba bir mesaj" in can.inner_text("#log")
        rap = [json.loads(f.read_text(encoding="utf-8")) for f in (ddir / "raporlar").glob("*/rapor.json")]
        assert [r["tur"] for r in rap] == ["sohbet"] and rap[0]["icerik"] == "kaba bir mesaj"
        ali.reload()                                # yeniden bağlanınca da gizli (bu cihazda hatırlanır)
        ali.wait_for_function("document.querySelector('#log').textContent.includes('The message you reported is hidden.')", timeout=10000)
        eksik(ali, "sohbet, rapordan sonra")
        print("sohbet raporu: 🚩 yalnız başkasının mesajında; raporlayanda gizlendi (yenileyince de), ötekinde duruyor")

        # 5. kayıt raporu: bölüm panelinden; "finalden çıkarılsın mı" oylaması açılır, raporlayanda kaydın sesi 0
        ali.wait_for_selector(".sec[data-id='2']", timeout=10000)
        ali.click(".sec[data-id='2']")
        ali.wait_for_selector("#secpanel [data-a='rapor']", timeout=5000)
        ali.click(".sec[data-id='1']")              # kendi kaydında rapor düğmesi yok
        ali.wait_for_function("!document.querySelector(\"#secpanel [data-a='rapor']\")", timeout=5000)
        ali.click(".sec[data-id='2']")
        ali.click("#secpanel [data-a='rapor']")
        can.wait_for_selector("#oylama:not([hidden])", timeout=5000)
        assert "finalden çıkarılsın mı?" in can.inner_text("#oylama")
        ali.wait_for_selector("#oylama:not([hidden])", timeout=5000)
        assert "from the final?" in ali.inner_text("#oylama"), ali.inner_text("#oylama")
        eksik(ali, "oylama bandı")
        kvol = ali.evaluate("JSON.parse(localStorage.getItem('kio-dub-kvol2') || '{}')")
        assert kvol.get(f"take/{VID}/t2.mp3") == 0, kvol
        assert any(json.loads(f.read_text(encoding="utf-8"))["tur"] == "kayit" and (f.parent / "kopya.mp3").exists()
                   for f in (ddir / "raporlar").glob("*/rapor.json"))
        if shots:
            ali.screenshot(path=str(shots / "hukuk-kayit-raporu-en.png"))
        print("kayıt raporu: bölüm panelinden, kopyası alındı, oylama açıldı, raporlayanda kaydın sesi 0")
        assert not hatalar, hatalar
        b.close()


def main() -> None:
    print(ev_odasi())
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    shots = Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    sunucuyla(lambda *a: _akis(*a, shots))
    print("GEÇTİ")


if __name__ == "__main__":
    main()
