#!/usr/bin/env python
"""Ayarlarda "IP'mi gizle" (P2P kararı, 2026-12-07; index.html ipGizle / ipGizleDegis, p2p.js yalnizRelay).

    python tools/test_ip_gizle.py [--goster]   # yerel sunucu (KIO_P2P=1, TURN anahtarı yok) + 2 oda sayfası, ~20 sn

Gerçek oda sayfası iki Chromium bağlamında; Ali'nin sinyale giden iletileri (offer / answer / candidate) kaydedilir.
Bakılanlar:
- Düğme yalnız P2P açıkken çarkta, varsayılan Kapalı; P2P ağı "all" ile kurulur, Ali ile Ayşe doğrudan bağlanır ve
  Ali'nin adaylarında yerel adres (typ host) vardır.
- Açık: localStorage'a yazılır, ağ ve kurulu bağlantılar "relay" olur, kurulu bağlantı baştan kurulur; bundan sonra
  Ali'den çıkan hiçbir aday ve SDP'de relay dışı aday (host / srflx / prflx) yoktur. Sınamada TURN yok: bağlantı
  kurulamaz (doğrudan bağlantıya düşülmez) ve oyuncu uyarılır.
- Sayfa yenilenince ayar kalır, ağ ilk bağlantıdan önce "relay" kurulur.
- Kapalı: ayar silinir, "all"a döner, Ali ile Ayşe yine doğrudan bağlanır.
- P2P kapalı sunucuda düğme çarkta yok.
Gerçek TURN'le aktarım burada sınanmaz (yerelde TURN sunucusu yok; tools/canli_p2p_denetim.py canlıda TURN adresini denetler).
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_sinyal  # noqa: E402

# Öteki P2P sınamaları 8591'i kullanıyor; aynı anda koşabilsin diye ayrı kapı.
test_sinyal.PORT = 8597
test_sinyal.BASE = BASE = f"http://127.0.0.1:{test_sinyal.PORT}/dublaj/"
Sunucu = test_sinyal.Sunucu

ALI, AYSE = "a1" * 16, "b2" * 16
INIT = """try { localStorage.setItem('kio-dub-pid', '%s'); localStorage.setItem('kio-dub-name', '%s'); localStorage.setItem('kio-dub-av', '1');
  sessionStorage.setItem('kio-dub-giris', '1'); localStorage.setItem('kio-aydinlatma', '2026-12-07'); localStorage.setItem('kio-mik-bilgi', '2026-12-07'); } catch (e) {}"""
KAYDET = """() => { if (kioSinama.ag().yolla.kayitli) return; const y = kioSinama.ag().yolla; window.giden = [];
  kioSinama.ag().yolla = m => { if (m && m.t === 'rtc') giden.push(JSON.parse(JSON.stringify(m.d))); y(m); }; kioSinama.ag().yolla.kayitli = true; }"""
ACIK = "pid => { const es = kioSinama.ag() && kioSinama.ag().esler.get(pid); return !!es && !es.kapali && es.dc.readyState === 'open'; }"


def adaylar(giden: list[dict]) -> list[str]:
    """Giden sinyaldeki aday türleri (candidate iletileri + SDP'deki a=candidate satırları)."""
    tur = []
    for d in giden:
        if d.get("type") == "candidate":
            c = (d.get("candidate") or {}).get("candidate") or ""
            if c:
                tur.append(re.search(r" typ (\w+)", c).group(1))
        for satir in (d.get("sdp") or "").splitlines():
            if satir.startswith("a=candidate"):
                tur.append(re.search(r" typ (\w+)", satir).group(1))
    return tur


class Sayfa:
    def __init__(self, b, kod: str, ad: str, pid: str, p2p: bool = True):
        self.hatalar: list[str] = []
        self.ctx = b.new_context(viewport={"width": 1280, "height": 860})
        self.ctx.add_init_script(INIT % (pid, ad))
        self.ctx.route("**/*", lambda r: r.abort() if any(
            h in r.request.url for h in ("youtube.com", "ytimg.com", "youtube-nocookie.com", "googlevideo")) else r.fallback())
        self.page = self.ctx.new_page()
        self.page.on("pageerror", lambda e: self.hatalar.append(str(e)))
        self.ac(kod, p2p)

    def ac(self, kod: str, p2p: bool = True) -> None:
        self.page.goto(f"{BASE}o/{kod}/")
        self.page.wait_for_function("() => window.kioDebug && kioDebug().pid", timeout=20000)
        if p2p:
            self.bekle("() => !!(window.kioSinama && kioSinama.ag())")

    def js(self, kod: str, arg=None):
        return self.page.evaluate(kod, arg)

    def bekle(self, kosul: str, sure: float = 15, arg=None) -> None:
        self.page.wait_for_function(kosul, arg=arg, timeout=sure * 1000, polling=50)

    def cark(self) -> dict:
        """Çarkı açar; IP'mi gizle satırı (yoksa None) ve basılı seçenek."""
        if self.js("() => document.querySelector('#ayarlar').hidden"):
            self.page.click("#ayar-btn")
        self.bekle("() => !document.querySelector('#ayarlar').hidden")
        return self.js("""() => { const b = [...document.querySelectorAll('#ayarlar [data-ayar="ipgizle"]')];
            return b.length ? { secili: (b.find(x => x.getAttribute('aria-pressed') === 'true') || {}).dataset?.v || null,
              ad: b[0].closest('.ay').querySelector('.ay-ad').textContent.trim() } : null; }""")

    def sec(self, v: str) -> None:
        self.cark()
        self.page.click(f'#ayarlar [data-ayar="ipgizle"][data-v="{v}"]')


def p2p_acik() -> None:
    from playwright.sync_api import sync_playwright
    with urllib.request.urlopen(urllib.request.Request(BASE + "oda", method="POST"), timeout=5) as rq:
        kod = json.loads(rq.read())["kod"]
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless="--goster" not in sys.argv,
                               args=["--disable-features=WebRtcHideLocalIpsWithMdns,LocalNetworkAccessChecks"])
        ali, ayse = Sayfa(b, kod, "Ali", ALI), Sayfa(b, kod, "Ayşe", AYSE)

        # Varsayılan: Kapalı, "all", doğrudan bağlantı, yerel aday çıkıyor
        satir = ali.cark()
        assert satir and satir["secili"] == "kapali" and "IP'mi gizle" in satir["ad"], satir
        assert ali.js("() => kioSinama.ag().config.iceTransportPolicy") == "all"
        assert ali.js("() => localStorage.getItem('kio-dub-ipgizle')") is None
        ali.js(KAYDET)
        ali.js("pid => kioSinama.ag().baglan(pid)", AYSE)
        ali.bekle(ACIK, arg=AYSE)
        ayse.bekle(ACIK, arg=ALI)
        tur = adaylar(ali.js("() => giden"))
        assert "host" in tur, tur
        print(f"  varsayılan Kapalı: 'all', Ali ile Ayşe doğrudan bağlandı (Ali'nin adayları: {sorted(set(tur))})")

        # Açık: relay, kurulu bağlantı baştan, relay dışı aday yok, uyarı
        ali.js("() => { giden.length = 0; }")
        ali.sec("acik")
        assert ali.cark()["secili"] == "acik"
        assert ali.js("() => localStorage.getItem('kio-dub-ipgizle')") == "1"
        assert ali.js("() => kioSinama.ag().config.iceTransportPolicy") == "relay"
        ali.bekle("() => document.querySelector('#toast').textContent.includes('IP gizleme açık') && !document.querySelector('#toast').hidden", sure=3)
        ali.bekle(f"() => !({ACIK})('{AYSE}')", sure=5)
        ali.js("pid => kioSinama.ag().baglan(pid)", AYSE)
        assert ali.js("pid => kioSinama.ag().esler.get(pid).pc.getConfiguration().iceTransportPolicy", AYSE) == "relay"
        ali.page.wait_for_timeout(4000)
        tur = adaylar(ali.js("() => giden"))
        assert not [t for t in tur if t != "relay"], tur
        assert not ali.js(ACIK, AYSE), "TURN yokken bağlantı açıldı (doğrudan bağlantıya düşülmüş)"
        assert any(d.get("type") in ("offer", "answer") for d in ali.js("() => giden")), "yeniden bağlanma denenmedi"
        print(f"  Açık: ayar kaydedildi, 'relay', kurulu bağlantı kapandı; 4 sn'de Ali'den {len(tur)} aday, relay dışı yok;"
              " TURN yokken bağlantı kurulmadı, uyarı çıktı")

        # Yenileyince kalıyor, ağ ilk bağlantıdan önce relay
        ali.ac(kod)
        assert ali.js("() => kioSinama.ag().config.iceTransportPolicy") == "relay"
        assert ali.cark()["secili"] == "acik"
        ali.js(KAYDET)
        ali.js("pid => kioSinama.ag().baglan(pid)", AYSE)
        ali.page.wait_for_timeout(3000)
        tur = adaylar(ali.js("() => giden"))
        assert not [t for t in tur if t != "relay"], tur
        print("  yenileyince ayar kaldı, ağ baştan 'relay' kuruldu, relay dışı aday yok")

        # Kapalı: all'a dönüş, yine doğrudan bağlanıyor
        ali.sec("kapali")
        assert ali.js("() => localStorage.getItem('kio-dub-ipgizle')") is None
        assert ali.js("() => kioSinama.ag().config.iceTransportPolicy") == "all"
        ali.js("pid => kioSinama.ag().baglan(pid)", AYSE)
        ali.bekle(ACIK, arg=AYSE)
        print("  Kapalı: ayar silindi, 'all', Ali ile Ayşe yine doğrudan bağlandı")

        # İngilizce arayüz: satır, "?" açıklaması ve uyarı çevrilmiş
        ayse.js("() => localStorage.setItem('kio-dil', 'en')")
        ayse.ac(kod)
        satir = ayse.cark()
        assert satir and "Hide my IP" in satir["ad"], satir
        ayse.sec("acik")
        ayse.bekle("() => document.querySelector('#toast').textContent.includes('Hide my IP is on')", sure=3)
        ayse.page.click('#ayarlar .ay:has([data-ayar="ipgizle"]) .bilgi')
        ayse.page.wait_for_timeout(300)
        eks = [x for x in ayse.js("KIO_EN.eksik()") if "IP" in x or "aktarıcı" in x or "TURN" in x]
        assert not eks, f"İngilizcede çevrilmemiş: {eks}"
        ayse.sec("kapali")
        print("  İngilizce arayüz: 'Hide my IP', açıklama ve uyarı çevrilmiş")

        hatalar = ali.hatalar + ayse.hatalar
        assert not hatalar, hatalar
        b.close()


def p2p_kapali() -> None:
    from playwright.sync_api import sync_playwright
    with urllib.request.urlopen(urllib.request.Request(BASE + "oda", method="POST"), timeout=5) as rq:
        kod = json.loads(rq.read())["kod"]
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless="--goster" not in sys.argv)
        ali = Sayfa(b, kod, "Ali", ALI, p2p=False)
        assert ali.cark() is None
        assert not ali.hatalar, ali.hatalar
        b.close()
    print("  P2P kapalı sunucuda düğme çarkta yok")


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="kio-ip-gizle-"))
    t0 = time.time()
    print("IP'mi gizle:")
    try:
        with Sunucu(tmp / "dublaj", {"KIO_P2P": "1"}):
            p2p_acik()
        with Sunucu(tmp / "dublaj2", {}):
            p2p_kapali()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"  süre {time.time() - t0:.0f} sn")
    print("GEÇTİ")


if __name__ == "__main__":
    main()
