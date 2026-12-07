#!/usr/bin/env python
"""P2P dosya aktarımı sınaması (masaüstü uygulaması Aşama 2.3; kio/modes/dublaj/static/p2p.js).

    python tools/test_p2p.py [--goster]      # yerel sunucu (KIO_P2P=1) + 4 Chromium bağlamı, gerçek WebRTC, ~40 sn

Her bağlam ayrı oyuncu: odanın WS'ine hello ile bağlanır, sinyal sunucudan geçer, parçalar veri kanalından
(yerel ağ adayı; TURN yok) gider. Sahte parçalar rastgele bayt. Sayfa, sunucunun p2p.js'ini yükleyen küçük bir
sınama sayfası (Playwright'ın route'uyla oda adresinin altında; sunucuya sayfa eklenmez). Bakılanlar:
- 6 MB aktarım, SHA-256 tutuyor; sinyalde geçen bayt küçük; sunucuda ses dosyası ve ses ucu yok.
- 3 alıcı, gönderen aynı anda en çok 2 (esZaman=2): biri kuyrukta bekler ("sirada"), üçü de tamam; aktarım
  sürerken restartIce aktarımı bozmuyor.
- Yarıda kesme: gönderen bağlantıyı kapatır, sonra alıcı kapatır; ikisinde de son doğrulanmış bloktan sürer.
- İptal: alıcı vazgeçince gönderen durur.
- Ret: içeriği bozuk (özet tutmuyor), sırası bozuk blok, manifestteki boyutu aşan, 10 MB'ı aşan manifest.
- "IP'mi gizle": yalnizRelay → iceTransportPolicy "relay".
"""
from __future__ import annotations

import json
import secrets
import shutil
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_sinyal import BASE, Sunucu  # noqa: E402

MB = 1 << 20
SAYFA = """<!doctype html><meta charset="utf-8"><title>p2p sınama</title><script src="p2p.js"></script><script>
window.T = { olaylar: [], rtcBayt: 0, aktif: 0, enCokAktif: 0 };
window.P = {}; window.S = {};
window.kur = (ad, pid, secenek) => new Promise((tamam, ret) => {
  const u = new URL('ws', location.href); u.protocol = 'ws:';
  const ws = new WebSocket(u);
  ws.onopen = () => ws.send(JSON.stringify({ t: 'hello', pid, name: ad, av: 0 }));
  ws.onerror = () => ret(new Error('ws'));
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    if (m.t === 'welcome') {
      window.ag = KIOP2P.ag(Object.assign({ ben: m.pid, yolla: x => ws.send(JSON.stringify(x)) }, secenek || {}));
      for (const ad of ['ilerleme', 'gonderim', 'baglanti', 'hata'])
        ag.on(ad, x => T.olaylar.push([ad, JSON.parse(JSON.stringify(x, (k, v) => k === 'e' ? String(v) : v))]));
      ag.on('gonderim', x => { if (x.durum === 'basladi') { T.aktif++; T.enCokAktif = Math.max(T.enCokAktif, T.aktif); } else T.aktif--; });
      tamam(m.pid);
    }
    if (m.t === 'rtc') { T.rtcBayt += e.data.length; ag.gelen(m); }
  };
});
window.rasgele = (n) => { const b = new Uint8Array(n); for (let i = 0; i < n; i += 65536) crypto.getRandomValues(b.subarray(i, Math.min(n, i + 65536))); return b.buffer; };
window.hazirla = async (id, m, v) => { P[id] = { muzik: rasgele(m), vokal: rasgele(v) }; return KIOP2P.manifest(id, 240, P[id]); };
window.al = (kaynak, man) => {
  S[man.id] = { durum: 'suruyor' };
  const t0 = performance.now();
  ag.al(kaynak, man).then(async r => {
    S[man.id] = { durum: 'tamam', ms: performance.now() - t0, muzik: await KIOP2P.ozet(r.muzik), vokal: await KIOP2P.ozet(r.vokal),
                  boyut: r.muzik.byteLength + r.vokal.byteLength };
  }, e => { S[man.id] = { durum: 'hata', neden: e.neden || String(e) }; });
};
window.alinan = (id) => { const x = ag.durum().gelen.find(g => g.id === id); return x ? x.alinan / x.toplam : -1; };
</script>"""


def pid() -> str:
    return secrets.token_hex(16)


class Oyuncu:
    def __init__(self, tarayici, kod: str, ad: str, secenek: dict | None = None):
        self.ctx = tarayici.new_context()
        adres = BASE + f"o/{kod}/p2p-sinama.html"
        self.ctx.route(adres, lambda r: r.fulfill(body=SAYFA, content_type="text/html; charset=utf-8"))
        self.page = self.ctx.new_page()
        self.hatalar: list[str] = []
        self.page.on("pageerror", lambda e: self.hatalar.append(str(e)))
        self.page.goto(adres)
        self.pid = self.page.evaluate("([a, p, s]) => kur(a, p, s)", [ad, pid(), secenek or {}])

    def js(self, kod: str, arg=None):
        return self.page.evaluate(kod, arg)

    def baglan(self, kaynak: "Oyuncu") -> None:
        """Kanal açılana dek bekler (istekler aynı anda gitsin diye)."""
        self.js("p => ag.baglan(p)", kaynak.pid)
        self.page.wait_for_function("p => ag.durum().esler.some(e => e.pid === p && e.kanal === 'open')",
                                    arg=kaynak.pid, timeout=15000)

    def al(self, kaynak: "Oyuncu", man: dict) -> None:
        self.js("([k, m]) => al(k, m)", [kaynak.pid, man])

    def sonuc(self, sid: str, sure: float = 30) -> dict:
        self.page.wait_for_function("id => S[id] && S[id].durum !== 'suruyor'", arg=sid, timeout=sure * 1000)
        return self.js("id => S[id]", sid)

    def bekle_oran(self, sid: str, oran: float, sure: float = 20) -> None:
        self.page.wait_for_function("([id, o]) => alinan(id) >= o", arg=[sid, oran], timeout=sure * 1000, polling=20)

    def olaylar(self, ad: str) -> list[dict]:
        return [x for a, x in self.js("T.olaylar") if a == ad]


def tutuyor(r: dict, man: dict) -> bool:
    return r["durum"] == "tamam" and r["muzik"] == man["parcalar"]["muzik"]["sha256"] and r["vokal"] == man["parcalar"]["vokal"]["sha256"]


def aktarim(s: Oyuncu, r1: Oyuncu) -> None:
    man = s.js("() => hazirla('s1', 4 * 1048576, 2 * 1048576)")
    s.js("m => ag.sun(m, P['s1'])", man)
    r1.al(s, man)
    r = r1.sonuc("s1")
    assert tutuyor(r, man), r
    assert r["boyut"] == 6 * MB
    print(f"  6 MB aktarım: {r['ms'] / 1000:.2f} sn ({6 * 8 / (r['ms'] / 1000):.0f} Mbit/sn), iki özet tutuyor")


def kuyruk(s: Oyuncu, alicilar: list[Oyuncu]) -> None:
    s.js("() => { ag.esZaman = 2; T.enCokAktif = 0; }")
    man = s.js("() => hazirla('s2', 3 * 1048576, 1048576)")
    s.js("m => ag.sun(m, P['s2'])", man)
    for o in alicilar:
        o.baglan(s)
    for o in alicilar:
        o.al(s, man)
    alicilar[1].bekle_oran("s2", 0.05)
    alicilar[1].js("() => { for (const es of ag.esler.values()) es.pc.restartIce(); }")
    sonuclar = [o.sonuc("s2", 60) for o in alicilar]
    assert all(tutuyor(r, man) for r in sonuclar), sonuclar
    en_cok = s.js("T.enCokAktif")
    sirada = [o for o in alicilar if any(x.get("sira") for x in o.olaylar("ilerleme") if x["id"] == "s2")]
    assert en_cok == 2 and sirada, (en_cok, len(sirada))
    s.js("() => { ag.esZaman = 3; }")
    print(f"  3 alıcı: aynı anda en çok {en_cok} gönderim, {len(sirada)} alıcı kuyrukta bekledi, üçünün de özeti tutuyor;"
          " restartIce aktarımı bozmadı")


def surdurme(s: Oyuncu, r1: Oyuncu) -> None:
    man = s.js("() => hazirla('s3', 4 * 1048576, 2 * 1048576)")
    s.js("m => ag.sun(m, P['s3'])", man)
    s.js("() => { T.olaylar = []; }")
    r1.al(s, man)
    r1.bekle_oran("s3", 0.3)
    s.js("p => ag.kapat(p)", r1.pid)                     # gönderen tarafı kesti
    r1.bekle_oran("s3", 0.7, 30)
    r1.js("p => ag.kapat(p)", s.pid)                     # alıcı tarafı kesti
    r = r1.sonuc("s3", 60)
    assert tutuyor(r, man), r
    baslar = [(x["parca"], x["bas"]) for x in s.olaylar("gonderim") if x["id"] == "s3" and x["durum"] == "basladi"]
    surenler = [b for b in baslar if b[1] > 0]
    assert len(surenler) >= 2, baslar
    print(f"  yarıda kesme (önce gönderen, sonra alıcı kapattı): kaldığı bloktan sürdü {surenler}, özet tutuyor")


def iptal(s: Oyuncu, r2: Oyuncu) -> None:
    man = s.js("() => hazirla('s4', 6 * 1048576, 1048576)")
    s.js("m => ag.sun(m, P['s4'])", man)
    r2.al(s, man)
    r2.bekle_oran("s4", 0.1)
    r2.js("() => ag.iptal('s4')")
    assert r2.sonuc("s4")["neden"] == "iptal"
    s.page.wait_for_function("() => ag.durum().giden === 0", timeout=5000)
    son = [x["durum"] for x in s.olaylar("gonderim") if x["id"] == "s4"][-1]
    assert son in ("durdu", "bitti"), son
    print(f"  iptal: alıcı vazgeçti, gönderen durdu ({son})")


def ret(s: Oyuncu, r1: Oyuncu) -> None:
    # içerik bozuk, manifestin özeti gerçek parçanın: SHA-256 tutmaz
    man = s.js("() => hazirla('s5', 1048576, 300000)")
    s.js("""m => { const k = { muzik: P['s5'].muzik.slice(0), vokal: P['s5'].vokal };
                   new Uint8Array(k.muzik)[123456] ^= 1; ag.sun(m, k); }""", man)
    r1.al(s, man)
    assert r1.sonuc("s5")["neden"] == "ozet"

    # sırası bozuk blok (kötü niyetli gönderen ilk blok yerine 1. bloğu yollar)
    man = s.js("() => hazirla('s6', 500000, 100000)")
    s.js("""m => { ag.sun(m, P['s6']); const asil = ag._gonder.bind(ag);
                   ag._gonder = async g => { if (g.id !== 's6') return asil(g);
                     const b = new Uint8Array(KIOP2P.BLOK); const dv = new DataView(b.buffer);
                     dv.setUint32(0, g.no); dv.setUint32(4, 1); g.es.dc.send(b); }; }""", man)
    r1.al(s, man)
    assert r1.sonuc("s6")["neden"] == "bozuk-blok"

    # manifestteki boyutu aşan (gönderenin parçası 5000 bayt büyük)
    man = s.js("() => hazirla('s7', 300000, 100000)")
    s.js("m => ag.sun(m, P['s7'])", man)
    kucuk = json.loads(json.dumps(man))
    kucuk["parcalar"]["muzik"]["boyut"] -= 5000
    r1.al(s, kucuk)
    assert r1.sonuc("s7")["neden"] == "boyut"

    # şarkı başına 10 MB'ı aşan manifest istenmez
    buyuk = json.loads(json.dumps(man)) | {"id": "s8"}
    buyuk["parcalar"]["muzik"]["boyut"] = 11 * MB
    r1.al(s, buyuk)
    assert r1.sonuc("s8")["neden"] == "manifest"
    assert r1.js("() => ag.durum().gelen.length") == 0
    print("  ret: bozuk içerik (özet), sırası bozuk blok, manifestten büyük parça, 10 MB üstü manifest")


def relay(o: Oyuncu) -> None:
    p = o.js("""() => { const a = KIOP2P.ag({ ben: 'x', yolla() {}, yalnizRelay: true }); const es = a.baglan('y');
                       const p = es.pc.getConfiguration().iceTransportPolicy; a.kapat(); return p; }""")
    assert p == "relay", p
    print("  'IP'mi gizle': yalnizRelay → iceTransportPolicy relay (gerçek TURN'le bağlantı sınanmadı)")


def main() -> None:
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp(prefix="kio-p2p-"))
    ddir = tmp / "dublaj"
    print("P2P dosya aktarımı (gerçek WebRTC, yerel):")
    try:
        with Sunucu(ddir, {"KIO_P2P": "1"}), sync_playwright() as pw:
            with urllib.request.urlopen(urllib.request.Request(BASE + "oda", method="POST"), timeout=5) as rq:
                kod = json.loads(rq.read())["kod"]
            # mDNS gizlemesi kapalı: aynı makinedeki bağlamlar yerel IP adayıyla buluşsun. Yerel ağ erişimi denetimi
            # kapalı: route'la verilen sayfanın adres alanı bilinmiyor, Chromium 127.0.0.1'e WS'i engelliyor
            b = pw.chromium.launch(headless="--goster" not in sys.argv,
                                   args=["--disable-features=WebRtcHideLocalIpsWithMdns,LocalNetworkAccessChecks"])
            s = Oyuncu(b, kod, "Gönderen")
            r1, r2, r3 = (Oyuncu(b, kod, f"Alıcı{i}") for i in (1, 2, 3))
            t0 = time.time()
            aktarim(s, r1)
            kuyruk(s, [r1, r2, r3])
            surdurme(s, r1)
            iptal(s, r2)
            ret(s, r1)
            relay(r3)
            rtc = sum(o.js("T.rtcBayt") for o in (s, r1, r2, r3))
            ses = sum(o.js("Object.values(S).filter(x => x.durum === 'tamam').reduce((t, x) => t + x.boyut, 0)") for o in (r1, r2, r3))
            assert rtc < 200_000 and ses >= 18 * MB, (rtc, ses)
            gunluk = "".join(p.read_text(encoding="utf-8") for p in (ddir / "log").glob("*.log"))
            ses_dir = ddir / "ses"
            assert "/ses/" not in gunluk and (not ses_dir.exists() or not any(p.is_file() for p in ses_dir.rglob("*")))
            print(f"  sinyalde toplam {rtc / 1024:.0f} KB geçti (tamamlanan aktarım {ses / MB:.0f} MB); sunucuda ses dosyası ve ses ucu yok")
            hatalar = [h for o in (s, r1, r2, r3) for h in o.hatalar]
            assert not hatalar, hatalar
            print(f"  süre {time.time() - t0:.0f} sn")
            b.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("GEÇTİ")


if __name__ == "__main__":
    main()
