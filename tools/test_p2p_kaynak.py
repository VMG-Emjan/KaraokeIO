#!/usr/bin/env python
"""P2P alternatif kaynak, kopma ve güvenlik (masaüstü uygulaması Aşama 2.6 + 2.7; kio/modes/dublaj/sarki.py,
static/p2p.js kaynakDegis / engel, index.html'in P2P kolu).

    python tools/test_p2p_kaynak.py [--goster]   # yerel sunucu (KIO_P2P=1, dönüş süresi 3 sn) + 4 oda sayfası, ~90 sn

Gerçek oda sayfaları Chromium'da (biri telefon kimliğiyle), gerçek WebRTC; şarkılar ffmpeg'le üretilen 120 sn'lik AAC.
Aktarım sınamada yavaşlatılır (kioSinama.yavas: gönderende blok başına bekleme). TURN taklit Cloudflare'den
(gizli dosyalar geçici klasörde sahte). Bakılanlar:
- Geç katılan önce çalan şarkıyı alır, sonra sıranın başını; çözünce o andan (ortak konumdan) katılır.
- Ekleyen sayfayı kapatınca yarım aktarım başka oyuncudan (telefon değil, masaüstü) kaldığı bloktan sürer, özet tutar;
  dönüş süresi dolunca yalnız ekleyende olan şarkı sıradan düşer (sohbete satır), dağıtılmış olan kalır.
- WS kısa kopup dönünce P2P aktarım aynı bağlantıyla sürer, kaynak değişmez.
- Sayfa yenilenince sunucu o oyuncunun hazırlığını ve verebildiklerini sıfırlar; ekleyen yenilediyse kaynak başkasına geçer.
- Sıradan çıkarılan şarkının aktarımı iki uçta da durur, herkesin belleğinden gider.
- Kodlu ses bütçesi aşılınca şarkı alınmaz ("bellek"), ekleme reddedilir; bütçe açılınca alınır.
- Atılan oyuncu: TURN kimliği iptal, sayfası yeniden bağlanmaz, aynı kimlikle giremez, ötekiler onunla P2P'yi kapatır.
- Oda kapanınca sayfalar odadan çıkar, kalanların TURN kimliği iptal.
- Bayrak kapalıyken atma ucu yok (404).
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_p2p_oda  # noqa: E402
import test_sinyal  # noqa: E402
from test_p2p_oda import INIT, ffmpeg  # noqa: E402

PORT, CF_PORT = 8595, 8596          # öteki sınamalarla (8591) aynı anda koşabilsin
BASE = f"http://127.0.0.1:{PORT}/dublaj/"
test_sinyal.PORT, test_sinyal.BASE, test_p2p_oda.BASE = PORT, BASE, BASE
Sunucu = test_sinyal.Sunucu

ALI, AYSE, CAN, TEL = "a1" * 16, "b2" * 16, "c3" * 16, "e5" * 16
SURE = 120                # sn: sahte şarkı (ortak oynatma sınama boyunca sürsün)
DONUS = 3                 # sn: KIO_P2P_DONUS (gerçekte 60)
YAVAS = 25                # ms: gönderende blok başına bekleme (~180 blok → ~4,5 sn)
ESIK = 30                 # ms: geç katılanın ortak konuma uzaklığı
TELEFON = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36"


class Cloudflare:
    """Taklit Cloudflare Realtime TURN (iş parçacığında): kimlik üretir, iptalleri kaydeder."""

    def __init__(self):
        self.uretilen: list[str] = []
        self.iptal: list[str] = []
        cf = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                if self.path.endswith("/generate-ice-servers"):
                    ad = f"kullanici{len(cf.uretilen) + 1}"
                    cf.uretilen.append(ad)
                    govde = json.dumps({"iceServers": [{"urls": ["stun:127.0.0.1:3478"]}, {
                        "urls": ["turn:127.0.0.1:3478?transport=udp"], "username": ad, "credential": "parola"}]}).encode()
                    self.send_response(201)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(govde)))
                    self.end_headers()
                    self.wfile.write(govde)
                else:
                    cf.iptal.append(self.path.split("/credentials/")[1].split("/")[0])
                    self.send_response(204)
                    self.end_headers()

            def log_message(self, *_):
                pass

        self.sunucu = ThreadingHTTPServer(("127.0.0.1", CF_PORT), H)
        threading.Thread(target=self.sunucu.serve_forever, daemon=True).start()

    def kapat(self):
        self.sunucu.shutdown()


class Sayfa(test_p2p_oda.Sayfa):
    """Oda sayfası (test_p2p_oda.Sayfa gibi); telefon kimliği ve 120 sn'lik şarkı."""

    def __init__(self, b, kod: str, ad: str, pid: str, ses: dict[str, bytes], ua: str | None = None):
        self.ad, self.pid, self.gelen, self.hatalar = ad, pid, [], []
        self.ctx = b.new_context(viewport={"width": 1280, "height": 860}, **({"user_agent": ua} if ua else {}))
        self.ctx.add_init_script(INIT % (pid, ad))
        for parca in ("muzik", "vokal"):
            self.ctx.route(f"**/sinama/{parca}.m4a", (lambda v: lambda r: r.fulfill(body=v, content_type="audio/mp4"))(ses[parca]))
        self.ctx.route("**/*", lambda r: r.abort() if any(
            h in r.request.url for h in ("youtube.com", "ytimg.com", "youtube-nocookie.com", "googlevideo")) else r.fallback())
        self.page = self.ctx.new_page()
        self.page.on("pageerror", lambda e: self.hatalar.append(str(e)))
        self.page.on("websocket", lambda w: w.on("framereceived", self._ileti))
        self.page.goto(f"{BASE}o/{kod}/")
        self.hazir_bekle()

    def hazir_bekle(self) -> None:
        self.page.wait_for_function("() => typeof window.kioSarkiEkle === 'function' && window.kioDebug().pid", timeout=20000)

    def ekle(self, ad: str) -> str:
        return self.js("""async (ad) => { const al = async p => (await fetch('sinama/' + p + '.m4a')).arrayBuffer();
            return kioSarkiEkle({ ad, sure: %d, soz: false, muzik: await al('muzik'), vokal: await al('vokal') }); }""" % SURE, ad)

    def gelen_is(self, sid: str) -> dict | None:
        return next((x for x in self.p2p()["ag"]["gelen"] if x["id"] == sid), None)

    def gunluk(self, tur: str, **k) -> list[dict]:
        return [x for x in self.p2p()["gunluk"] if x["tur"] == tur and all(x.get(a) == b for a, b in k.items())]

    def kaynak(self, sid: str) -> str | None:
        return ((self.son().get("p2p") or {}).get("sarkilar", {}).get(sid) or {}).get("kaynak")

    def hype(self) -> None:
        self.yolla({"t": "asama", "yon": "ileri"})
        self.bekle("() => kioDebug().asama === 1", 5)

    def katildi(self, sid: str) -> float:
        """Çözülüp ortak oynatmaya katıldı → konumun hedefe uzaklığı (ms)."""
        self.bekle("id => { const p = kioDebug().p2p; return p.cozulen === id && p.oyn && p.oyn.ps === 1 && p.oyn.konum > 1; }", 20, sid)
        self.uyu(0.6)
        d = self.p2p()
        return (d["oyn"]["konum"] - d["hedef"]) * 1000


def sesler(tmp: Path) -> dict[str, bytes]:
    return {"muzik": ffmpeg(tmp / "muzik.m4a", "-f", "lavfi", "-i", f"sine=frequency=440:duration={SURE}", "-ac", "2", "-c:a", "aac", "-b:a", "128k"),
            "vokal": ffmpeg(tmp / "vokal.m4a", "-f", "lavfi", "-i", f"sine=frequency=660:duration={SURE}", "-ac", "1", "-c:a", "aac", "-b:a", "64k")}


def ilk_index(sayfa: Sayfa, kosul) -> int:
    """Sayfanın aldığı durum yayınlarında koşulun ilk tuttuğu sıra (yoksa çok büyük)."""
    return next((i for i, m in enumerate(sayfa.durumlar()) if m.get("p2p") and kosul(m["p2p"])), 10 ** 9)


def yonetim(yol: str) -> int:
    rq = urllib.request.Request(BASE + yol, method="POST", headers={"Authorization": "Bearer yonet"})
    try:
        with urllib.request.urlopen(rq, timeout=5) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def kurulum(b, kod: str, ses) -> tuple[Sayfa, Sayfa, list[str]]:
    """Telefon (Tel) ve Ali odada; Ali üç şarkı ekler (S1 çalar, S2 sıranın başı, S3 yalnız Ali'de); ikisi Hype'ta oynatır."""
    tel = Sayfa(b, kod, "Tel", TEL, ses, ua=TELEFON)
    ali = Sayfa(b, kod, "Ali", ALI, ses)
    assert tel.p2p()["mobil"] and not ali.p2p()["mobil"]
    s1 = ali.ekle("Bir")
    for o in (ali, tel):
        o.bekle("id => { const p = kioDebug().p2p; return p.video === id && p.cozulen === id; }", 15, s1)
    s2 = ali.ekle("İki")
    tel.bekle("id => kioDebug().p2p.durum[id] === 'indi'", 15, s2)
    s3 = ali.ekle("Üç")
    tel.bekle("id => kioDebug().p2p.sunabilir.includes(id)", 5, s2)
    for o in (ali, tel):                                     # Hype ilk kez herkes "hazır" deyince açılır
        o.yolla({"t": "asama", "yon": "ileri"})
    for o in (ali, tel):
        o.bekle("() => kioDebug().asama === 1", 5)
    ali.yolla({"t": "play", "vt": 0})
    for o in (ali, tel):
        o.bekle("() => kioDebug().p2p.oyn.ps === 1", 6)
    print("  kurulum: Ali (masaüstü) ve Tel (telefon) odada; S1 çalıyor (Hype), S2 sıranın başı (Tel'de de var), S3 yalnız Ali'de")
    return ali, tel, [s1, s2, s3]


def gec_katilan(b, kod: str, ses, s1: str, s2: str) -> Sayfa:
    ayse = Sayfa(b, kod, "Ayşe", AYSE, ses)
    ayse.hype()
    fark = ayse.katildi(s1)
    ayse.bekle("id => kioDebug().p2p.durum[id] === 'indi'", 15, s2)
    i_s1 = ilk_index(ayse, lambda p: (p["hazirlik"].get(s1) or {}).get(AYSE) == "indi")
    i_s2 = ilk_index(ayse, lambda p: (p["hazirlik"].get(s2) or {}).get(AYSE) == "iniyor")
    al = [x["id"] for x in ayse.gunluk("al")]
    assert al[:2] == [s1, s2] and i_s1 < i_s2 < 10 ** 9, (al, i_s1, i_s2)
    assert abs(fark) <= ESIK, fark
    assert ayse.kaynak(s1) == ALI
    print(f"  geç katılan (Ayşe): önce çalan şarkıyı aldı, sonra sıranın başını; çözünce ortak konumdan katıldı ({fark:+.1f} ms)")
    return ayse


def ekleyen_gider(b, kod: str, ses, ali: Sayfa, tel: Sayfa, ayse: Sayfa, s: list[str]) -> Sayfa:
    s1, s2, s3 = s
    ali.js("ms => kioSinama.yavas(ms)", YAVAS)
    ayse.js("ms => kioSinama.yavas(ms)", YAVAS)
    can = Sayfa(b, kod, "Can", CAN, ses)
    can.hype()
    can.bekle("""id => { const x = kioDebug().p2p.ag.gelen.find(g => g.id === id);
        return x && x.alinan > 0.15 * x.toplam && x.alinan < 0.4 * x.toplam; }""", 15, s1)
    yarim = can.gelen_is(s1)
    assert yarim["kaynak"] == ALI, yarim
    ali.ctx.close()                                       # ekleyen sayfayı kapattı
    t0 = time.perf_counter()
    can.bekle("id => kioDebug().p2p.yerel.includes(id)", 20, s1)
    d = can.p2p()
    assert not d["hata"] and d["durum"][s1] in ("indi", "cozuldu", "hazir"), d["hata"]
    degis = can.gunluk("kaynak", id=s1)
    assert degis and degis[0]["eski"] == ALI and degis[0]["yeni"] == AYSE, degis      # telefon (Tel, önce almıştı) değil
    surdu = [x for x in ayse.gunluk("gonderim", id=s1, pid=CAN) if x["durum"] == "basladi"]
    assert surdu and surdu[0]["parca"] == "muzik" and surdu[0]["bas"] > 0, surdu        # kaldığı bloktan
    fark = can.katildi(s1)
    assert abs(fark) <= ESIK, fark
    print(f"  ekleyen (Ali) sayfayı kapattı: Can'ın yarım aktarımı ({100 * yarim['alinan'] / yarim['toplam']:.0f}%) Ayşe'den"
          f" (telefon değil) {surdu[0]['bas']}. bloktan sürdü, {time.perf_counter() - t0:.1f} sn'de bitti, özet tuttu;"
          f" Can ortak konumdan katıldı ({fark:+.1f} ms)")

    can.durum_bekle(lambda m: all(x["vid"] != s3 for x in m["sira"]["liste"]), DONUS + 4)
    assert can.sohbet('"Üç" sıradan düştü') and any(x["vid"] == s2 for x in can.son()["sira"]["liste"])
    can.bekle("pid => kioDebug().p2p.gunluk.some(x => x.tur === 'birak' && x.pid === pid)", 3, ALI)
    print(f"  dönüş süresi ({DONUS} sn) dolunca: yalnız Ali'de olan S3 sıradan düştü (sohbete satır), dağıtılmış S2 kaldı;"
          " herkese 'Ali ile P2P'yi kapat' gitti")
    return can


def ws_kopar(ayse: Sayfa, can: Sayfa, s2: str) -> None:
    can.bekle("id => { const x = kioDebug().p2p.ag.gelen.find(g => g.id === id); return x && x.alinan > 0.1 * x.toplam; }", 15, s2)
    assert can.gelen_is(s2)["kaynak"] == AYSE
    acik = len(can.gunluk("baglanti", pid=AYSE, durum="kanal-acik"))
    n = len(can.durumlar())
    ayse.js("() => kioSinama.wsKopar()")                         # Ayşe'nin WS'i kısa kopar (sayfa ve P2P açık)
    ayse.bekle("() => kioSinama.ws() === 1 && !!kioDebug().pid", 8)
    can.bekle("id => kioDebug().p2p.yerel.includes(id)", 20, s2)
    d = can.p2p()
    assert not d["hata"], d["hata"]
    assert not can.gunluk("kaynak", id=s2) and not can.gunluk("birak", pid=AYSE), (can.gunluk("kaynak", id=s2), can.gunluk("birak", pid=AYSE))
    assert len(can.gunluk("baglanti", pid=AYSE, durum="kanal-acik")) == acik      # aynı bağlantı sürdü
    kaynaklar = {((m.get("p2p") or {}).get("sarkilar", {}).get(s2) or {}).get("kaynak") for m in can.durumlar()[n:]} - {None}
    assert kaynaklar == {AYSE}, kaynaklar
    print("  Ayşe'nin WS'i kısa koptu, döndü: Can'a aktarım aynı P2P bağlantısıyla sürdü, kaynak hep Ayşe (telefona geçmedi)")


def yenile(ayse: Sayfa, can: Sayfa, tel: Sayfa, s1: str, s2: str) -> str:
    ayse.js("ms => kioSinama.yavas(ms)", 0)
    s4 = ayse.ekle("Dört")
    m = can.durum_bekle(lambda m: any(x["vid"] == s4 for x in m["sira"]["liste"]))
    sid4 = next(x["id"] for x in m["sira"]["liste"] if x["vid"] == s4)
    for o in (can, tel):                                     # 👍: S4 başa geçer, S2 (ekleyeni gitti) yetim
        o.yolla({"t": "sira_oy", "id": sid4, "evet": True})
    for o in (can, tel):
        o.bekle("id => kioDebug().p2p.durum[id] === 'indi'", 15, s4)
    for o in (can, tel):
        assert s2 in o.p2p()["yerel"], o.ad                 # ekleyeni gitmiş sıradaki şarkı elde kalır
    assert can.kaynak(s4) == AYSE
    can.js("ms => kioSinama.yavas(ms)", YAVAS)
    n = len(can.durumlar())
    eski_sayfa = ayse.p2p()["sayfa"]
    ayse.page.reload()
    ayse.hazir_bekle()
    assert ayse.p2p()["sayfa"] != eski_sayfa and not ayse.p2p()["yerel"]
    m = can.durum_bekle(lambda m: m["p2p"]["sarkilar"].get(s4, {}).get("kaynak") == CAN, 8)
    sonra = can.durumlar()[n:]
    assert any(AYSE not in (x["p2p"]["hazirlik"].get(s1) or {}) for x in sonra), "hazırlık sıfırlanmadı"
    assert m["p2p"]["sarkilar"][s1]["kaynak"] == CAN                                     # telefon değil
    ayse.bekle("id => kioDebug().p2p.durum[id] === 'indi' || kioDebug().p2p.durum[id] === 'hazir'", 20, s1)
    print("  Ayşe sayfayı yeniledi: sunucu hazırlığını ve verebildiklerini sıfırladı; eklediği S4'ün ve S1'in kaynağı Can oldu,"
          " Ayşe S1'i Can'dan yeniden aldı; ekleyeni gitmiş S2 Can ve Tel'de kaldı")
    return s4


def siradan_cik(ayse: Sayfa, can: Sayfa, tel: Sayfa, s1: str, s2: str, s4: str) -> None:
    ayse.bekle("id => { const x = kioDebug().p2p.ag.gelen.find(g => g.id === id); return x && x.alinan > 0; }", 20, s4)
    ayse.js("b => kioSinama.butce(b)", ayse.p2p()["kullanilan"] - ayse.gelen_is(s4)["toplam"] + 1000)   # 2.7 bütçe: yalnız S1 sığar
    sid4 = next(x["id"] for x in ayse.son()["sira"]["liste"] if x["vid"] == s4)
    ayse.yolla({"t": "sira_cikar", "id": sid4})
    t0 = time.perf_counter()
    can.bekle("() => kioDebug().p2p.ag.giden === 0 && kioDebug().p2p.ag.kuyruk === 0", 3)
    ayse.bekle("id => !kioDebug().p2p.ag.gelen.some(g => g.id === id) && !kioDebug().p2p.yerel.includes(id)", 3, s4)
    for o in (can, tel):
        o.bekle("id => !kioDebug().p2p.yerel.includes(id)", 3, s4)
    assert [x for x in can.gunluk("gonderim", id=s4, pid=AYSE) if x["durum"] == "durdu"]
    print(f"  sıradan çıkarılan S4: aktarım iki uçta {time.perf_counter() - t0:.1f} sn içinde durdu, herkesin belleğinden gitti")

    ayse.bekle("id => kioDebug().p2p.hata[id] === 'bellek'", 5, s2)            # sıranın başı artık S2: bütçeye sığmaz
    ayse.durum_bekle(lambda m: (m["p2p"]["hazirlik"].get(s2) or {}).get(AYSE) == "hata")
    try:
        ayse.ekle("Beş")
        raise AssertionError("bütçe aşılınca şarkı eklendi")
    except Exception as e:                                   # noqa: BLE001 (sayfadan gelen hata)
        assert "bellek" in str(e), e
    can.js("ms => kioSinama.yavas(ms)", 0)
    ayse.js("b => kioSinama.butce(b)", 64 << 20)
    ayse.bekle("id => kioDebug().p2p.durum[id] === 'indi'", 15, s2)
    assert ayse.kaynak(s2) == CAN
    print("  bellek bütçesi: sıranın başı (S2) alınmadı ('bellek', sunucuya hata), ekleme reddedildi; bütçe açılınca Can'dan alındı")


def atma(b, kod: str, cf: Cloudflare, ayse: Sayfa, can: Sayfa, tel: Sayfa) -> None:
    ad = tel.js("""async () => { const k = JSON.parse(localStorage.getItem('kio-dub-anahtar') || '{}')[location.pathname.split('/o/')[1].split('/')[0]];
        const r = await KIOP2P.turnAl('turn', kioDebug().pid, k); return (r.iceServers.find(s => s.username) || {}).username; }""")
    assert ad and ad not in cf.iptal, (ad, cf.iptal)
    for o in (ayse, can):                                   # Tel ile açık bir P2P bağlantısı olsun
        o.js("pid => kioSinama.baglan(pid)", TEL)
        o.bekle("pid => kioDebug().p2p.ag.esler.some(e => e.pid === pid && e.kanal === 'open')", 10, TEL)
    assert yonetim(f"yonetim/oda/{kod}/at/{TEL}") == 200
    t0 = time.perf_counter()
    for _ in range(30):
        if ad in cf.iptal:
            break
        time.sleep(0.1)
    assert ad in cf.iptal, cf.iptal
    t_iptal = time.perf_counter() - t0
    for o in (ayse, can):
        o.bekle("pid => { const p = kioDebug().p2p; return p.ag.engel.includes(pid) && !p.ag.esler.some(e => e.pid === pid); }", 3, TEL)
    tel.page.wait_for_function("() => kioSinama.ws() === 3", timeout=3000)
    tel.uyu(2.5)                                            # yeniden bağlanma 1,5 sn sonra olurdu
    d = tel.p2p()
    assert tel.js("() => kioSinama.ws()") == 3 and d["atildi"] and not d["yerel"] and d["ag"] is None, d
    assert can.sohbet("Tel odadan çıkarıldı")
    m = tel.js("""([url, pid]) => new Promise(ok => {        // aynı kimlik ve anahtarla yeniden girmeyi dener
        const an = JSON.parse(localStorage.getItem('kio-dub-anahtar') || '{}')[location.pathname.split('/o/')[1].split('/')[0]];
        const ws = new WebSocket(url);
        ws.onmessage = e => { const m = JSON.parse(e.data); if (m.t === 'error' || m.t === 'welcome') ok({ t: m.t, text: m.text || '' }); };
        ws.onopen = () => ws.send(JSON.stringify({ t: 'hello', pid, name: 'Tel', av: 0, anahtar: an })); })""",
               [BASE.replace("http", "ws") + f"o/{kod}/ws", TEL])
    assert m["t"] == "error" and "çıkarıldın" in m["text"], m
    print(f"  Tel atıldı: TURN kimliği iptal (atma yanıtından {t_iptal:.1f} sn sonra), Ayşe ve Can onunla P2P'yi kapattı (engel),"
          " Tel'in sayfası yeniden bağlanmadı ve belleği boşaldı, aynı kimlikle giremedi")


def oda_kapat(kod: str, cf: Cloudflare, ayse: Sayfa, can: Sayfa) -> None:
    once = len(cf.iptal)
    assert yonetim(f"yonetim/oda/{kod}/kapat") == 200
    for o in (ayse, can):
        o.page.wait_for_url(lambda u: "/o/" not in u, timeout=8000)
    for _ in range(30):
        if len(cf.iptal) >= once + 2:
            break
        time.sleep(0.1)
    assert len(cf.iptal) >= once + 2, cf.iptal
    print("  oda kapatıldı: sayfalar odadan çıktı (parçalar bellekten gitti), kalanların TURN kimliği iptal")


def bayraksiz(ddir: Path) -> None:
    with Sunucu(ddir, {}):
        with urllib.request.urlopen(urllib.request.Request(BASE + "oda", method="POST"), timeout=5) as r:
            kod = json.loads(r.read())["kod"]
        assert yonetim(f"yonetim/oda/{kod}/at/{ALI}") == 404          # odada olmayan oyuncu
    print("  bayrak kapalı: atma ucu bayraktan bağımsız (2026-12-07), olmayan oyuncuya 404; ayrıntı tools/test_atma.py")


def main() -> None:
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp(prefix="kio-p2p-kaynak-"))
    gizli = tmp / "turn-gizli"
    gizli.mkdir()
    (gizli / "anahtar_kimligi").write_text("sahte-kimlik", encoding="utf-8")
    (gizli / "belirtec").write_text("sahte-belirtec", encoding="utf-8")
    ses = sesler(tmp)
    print(f"P2P alternatif kaynak, kopma ve güvenlik (şarkı {SURE} sn, {(len(ses['muzik']) + len(ses['vokal'])) // 1024} KB):")
    t_basla = time.time()
    cf = Cloudflare()
    env = {"KIO_P2P": "1", "KIO_HAZIR_SURE": "4", "KIO_P2P_DONUS": str(DONUS), "KIO_TURN_GIZLI": str(gizli),
           "KIO_TURN_URL": f"http://127.0.0.1:{CF_PORT}/keys"}
    try:
        with Sunucu(tmp / "dublaj", env), sync_playwright() as pw:
            with urllib.request.urlopen(urllib.request.Request(BASE + "oda", method="POST"), timeout=5) as r:
                kod = json.loads(r.read())["kod"]
            b = pw.chromium.launch(headless="--goster" not in sys.argv, args=[
                "--autoplay-policy=no-user-gesture-required", "--disable-features=WebRtcHideLocalIpsWithMdns,LocalNetworkAccessChecks"])
            ali, tel, s = kurulum(b, kod, ses)
            ayse = gec_katilan(b, kod, ses, s[0], s[1])
            can = ekleyen_gider(b, kod, ses, ali, tel, ayse, s)
            ws_kopar(ayse, can, s[1])
            s4 = yenile(ayse, can, tel, s[0], s[1])
            siradan_cik(ayse, can, tel, s[0], s[1], s4)
            atma(b, kod, cf, ayse, can, tel)
            hatalar = [h for o in (ayse, can, tel) for h in o.hatalar]
            assert not hatalar, hatalar
            oda_kapat(kod, cf, ayse, can)
            b.close()
        bayraksiz(tmp / "dublaj2")
    finally:
        cf.kapat()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"  süre {time.time() - t_basla:.0f} sn")
    print("GEÇTİ")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.URLError as e:
        sys.exit(f"sunucuya ulaşılamadı: {e}")
