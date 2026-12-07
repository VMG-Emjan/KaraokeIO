#!/usr/bin/env python
"""P2P şarkı odada: sıra, hazırlık, açılış ve eşzamanlama (masaüstü uygulaması Aşama 2.4 + 2.5;
kio/modes/dublaj/sarki.py, static/ses-oynatici.js, index.html'in P2P kolu).

    python tools/test_p2p_oda.py [--goster]   # yerel sunucu (KIO_P2P=1, KIO_HAZIR_SURE=4) + 3 oda sayfası + 1 hileci, ~40 sn

Gerçek oda sayfası (index.html) üç Chromium bağlamında; şarkılar ffmpeg'le üretilen kısa AAC .m4a (müzik 128k stereo,
vokal 64k mono, 40 sn), ekleyenin sayfasına sınama kancasıyla (window.kioSarkiEkle) verilir, ötekilere gerçek WebRTC
ile gider. Dördüncü bağlam "hileci": sayfasız, elle WS iletisi yollar (hazır olmaz, sahte durum dener). YouTube'a
istek gitmez (engellenir; P2P şarkıda YouTube oynatıcısı kurulmamalı). Bakılanlar:
- Boş odada ilk şarkı açılışa girer; herkes bekliyor → iniyor → indi → cozuldu → hazir olunca süre dolmadan açılır.
- Kapak var, YouTube oynatıcısı yok; sıra kartında YouTube kapağı istenmez.
- Hype'ta ortak oynatma: üç oynatıcının konumu (aynı mutlak ana göre) başlangıçta ve ~20 sn sonra 30 ms içinde;
  yapay kaymada 20 ms dokunulmaz, 70 ms 3 ölçümde, 200 ms hemen yeniden başlar; kayıt (vt0) çalar, vokal kayıtlı
  bölümde kısılır, odanın müzik düzeyi oynatıcıya geçer; duraklatınca herkes aynı konumda durur.
- Sıra: başa geçen şarkı önceden alınır (ön yükleme, D7), çalan çözülü kalır (D4); 👍 ile sıra değişince eskisi bırakılır,
  yenisi alınır; sahte "hazır", basamak atlama, sıradakinde çözme reddedilir; süre (4 sn) dolunca hazır olanlarla açılır.
- Sınırlar: kişi başına 3, 10 dk, 20 MB, bozuk manifest, yalnız ekleyen çıkarır.
- Bayrak kapalıyken: durumda p2p yok, ses-oynatici.js 404, sarki_ekle yok sayılır.
- İnceleme düzeltmeleri (2026-12-03): ham WS ile süre NaN / Infinity / 1e999 reddedilir; değişiklik getirmeyen
  p2p_merhaba yayın tetiklemez; hazirlik seli kovada kesilir, bağlantı açık kalır; bayrak açıkken kalıcı P2P veri
  (açılış, sıradaki, çalan) bayrak kapatılıp sunucu yeniden başlayınca odayı kilitlemez (YouTube linki açılır);
  KIO_P2P_SINAMA yokken sayfada kioSinama / kioSarkiEkle yok, durumda p2p.sinama yok.
Gerçek ses çıkışı (hoparlör) ölçülmez: konumlar oynatıcının kendi hesabıdır (getOutputTimestamp, yoksa currentTime).
"""
from __future__ import annotations

import asyncio
import base64
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_sinyal import BASE, Sunucu  # noqa: E402

ALI, AYSE, CAN, HILE = "a1" * 16, "b2" * 16, "c3" * 16, "d4" * 16
SURE = 40                 # sn: sahte şarkı
HAZIR_SURE = 4            # sn: KIO_HAZIR_SURE (gerçekte 20)
ESIK = 30                 # ms: D2 "dokunma" eşiği; cihazlar arası fark bunun içinde olmalı
INIT = """try { localStorage.setItem('kio-dub-pid', '%s'); localStorage.setItem('kio-dub-name', '%s'); localStorage.setItem('kio-dub-av', '1');
  sessionStorage.setItem('kio-dub-giris', '1'); localStorage.setItem('kio-aydinlatma', '2026-11-23'); localStorage.setItem('kio-mik-bilgi', '2026-11-23'); } catch (e) {}"""


def ffmpeg(cikis: Path, *args: str) -> bytes:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args, str(cikis)], check=True)
    return cikis.read_bytes()


def sesler(tmp: Path) -> dict[str, bytes]:
    return {
        "muzik": ffmpeg(tmp / "muzik.m4a", "-f", "lavfi", "-i", f"sine=frequency=440:duration={SURE}", "-ac", "2", "-c:a", "aac", "-b:a", "128k"),
        "vokal": ffmpeg(tmp / "vokal.m4a", "-f", "lavfi", "-i", f"sine=frequency=660:duration={SURE}", "-ac", "1", "-c:a", "aac", "-b:a", "64k"),
        "kayit": ffmpeg(tmp / "kayit.wav", "-f", "lavfi", "-i", "sine=frequency=300:duration=4", "-ac", "1"),
    }


class Sayfa:
    """Bir oyuncunun oda sayfası; gelen WS iletileri (durum, sohbet, ret) Python tarafında birikir."""

    def __init__(self, b, kod: str, ad: str, pid: str, ses: dict[str, bytes], yasak: list[str]):
        self.ad, self.pid, self.gelen, self.hatalar = ad, pid, [], []
        self.ctx = b.new_context(viewport={"width": 1280, "height": 860})
        self.ctx.add_init_script(INIT % (pid, ad))
        def ver(veri: bytes):
            return lambda r: r.fulfill(body=veri, content_type="audio/mp4")
        for parca in ("muzik", "vokal"):
            self.ctx.route(f"**/sinama/{parca}.m4a", ver(ses[parca]))
        self.ctx.route("**/*", lambda r: (yasak.append(r.request.url), r.abort()) if any(
            h in r.request.url for h in ("youtube.com", "ytimg.com", "youtube-nocookie.com", "googlevideo")) else r.fallback())
        self.page = self.ctx.new_page()
        self.page.on("pageerror", lambda e: self.hatalar.append(str(e)))
        self.page.on("websocket", lambda w: w.on("framereceived", self._ileti))
        self.page.goto(f"{BASE}o/{kod}/")
        self.page.wait_for_function("() => typeof window.kioSarkiEkle === 'function' && window.kioDebug().pid", timeout=20000)

    def _ileti(self, veri) -> None:
        try:
            self.gelen.append((time.perf_counter(), json.loads(veri)))
        except (TypeError, ValueError):
            pass

    def uyu(self, sn: float) -> None:
        """Beklerken Playwright olayları (WS çerçeveleri) işlensin: time.sleep işlemez."""
        if sn > 0:
            self.page.wait_for_timeout(sn * 1000)

    def js(self, kod: str, arg=None):
        return self.page.evaluate(kod, arg)

    def p2p(self) -> dict:
        return self.js("() => kioDebug().p2p")

    def yolla(self, m: dict) -> None:
        self.js("m => kioSinama.yolla(m)", m)

    def bekle(self, kosul: str, sure: float = 15, arg=None) -> None:
        self.page.wait_for_function(kosul, arg=arg, timeout=sure * 1000, polling=50)

    def durum_bekle(self, kosul, sure: float = 5) -> dict:
        """Gelen son durum kosul(m) olana dek (WS çerçeveleri yalnız Playwright beklerken işlenir)."""
        son = time.perf_counter() + sure
        while time.perf_counter() < son:
            if self.durumlar() and kosul(self.son()):
                return self.son()
            self.uyu(0.05)
        raise AssertionError(f"{self.ad}: beklenen durum gelmedi")

    def durumlar(self) -> list[dict]:
        return [m for _, m in self.gelen if m.get("t") == "state"]

    def son(self) -> dict:
        return self.durumlar()[-1]

    def sohbet(self, parca: str) -> float | None:
        return next((m["at"] / 1000 for _, m in self.gelen if m.get("t") == "chat" and parca in m.get("text", "")), None)

    def ekle(self, ad: str) -> str:
        return self.js("""async (ad) => { const al = async p => (await fetch('sinama/' + p + '.m4a')).arrayBuffer();
            return kioSarkiEkle({ ad, sure: %d, soz: false, muzik: await al('muzik'), vokal: await al('vokal') }); }""" % SURE, ad)


class Hileci:
    """Sayfası olmayan oyuncu: sunucuya doğrudan WS iletisi yollar (sahte hazırlık, sınırlar)."""

    def __init__(self, b, kod: str):
        self.ctx = b.new_context()
        self.page = self.ctx.new_page()
        self.page.goto(BASE + "durum")
        self.page.evaluate("""([url, pid]) => new Promise(ok => { window.H = []; const ws = window.HW = new WebSocket(url);
            ws.onmessage = e => { const m = JSON.parse(e.data); H.push(m); if (m.t === 'welcome') ok(); };
            ws.onopen = () => ws.send(JSON.stringify({ t: 'hello', pid, name: 'Hileci', av: 0 })); })""",
                           [BASE.replace("http", "ws") + f"o/{kod}/ws", HILE])

    def yolla(self, m: dict) -> None:
        self.page.evaluate("m => HW.send(JSON.stringify(m))", m)

    def cevap(self, t: str, kosul: str = "true", sure: float = 3) -> dict:
        """Son yollamadan sonra gelen ilk t türü ileti (kosul: m üzerinde JS ifadesi)."""
        self.page.wait_for_function(f"() => H.slice(window.HI || 0).some(m => m.t === '{t}' && ({kosul}))", timeout=sure * 1000)
        m = self.page.evaluate(f"() => H.slice(window.HI || 0).find(m => m.t === '{t}' && ({kosul}))")
        self.page.evaluate("() => { window.HI = H.length; }")
        return m

    def imlec(self) -> None:
        self.page.evaluate("() => { window.HI = H.length; }")


def dizi(sayfa: Sayfa, sid: str, pid: str) -> list[str]:
    """Durum yayınlarında bir oyuncunun bir şarkıdaki hazırlık durumları (ardışık tekrarsız)."""
    out: list[str] = []
    for m in sayfa.durumlar():
        d = ((m.get("p2p") or {}).get("hazirlik", {}).get(sid) or {}).get(pid)
        if d and (not out or out[-1] != d):
            out.append(d)
    return out


def zamanlar(oyuncular: list[Sayfa]) -> tuple[float, list[float], list[dict]]:
    """Üç oynatıcının konumu aynı mutlak ana çekilir (çalarken hız 1) → (yayılma ms, hedeften farklar ms, ham)."""
    ham = [o.p2p() for o in oyuncular]
    t = ham[0]["mutlak"]
    konum = [x["oyn"]["konum"] + (t - x["mutlak"]) / 1000 for x in ham]
    return (max(konum) - min(konum)) * 1000, [(x["oyn"]["konum"] - x["hedef"]) * 1000 for x in ham], ham


def ilk_sarki(ali: Sayfa, ayse: Sayfa, can: Sayfa) -> str:
    s1 = ali.ekle("Sınama Bir")
    for o in (ali, ayse, can):
        o.bekle("id => { const p = kioDebug().p2p; return p.video === id && p.cozulen === id && kioDebug().stems; }", 15, s1)
    t_bas, t_ac = ali.sohbet("⏳ Şarkı hazırlanıyor: Sınama Bir"), ali.sohbet("▶ Şarkı açıldı: Sınama Bir")
    assert t_bas and t_ac and t_ac - t_bas < HAZIR_SURE - 0.5, (t_bas, t_ac)
    assert "hazır değildi" not in next(m["text"] for _, m in ali.gelen if m.get("t") == "chat" and "▶ Şarkı açıldı" in m["text"])
    for kim in (AYSE, CAN):
        assert dizi(ali, s1, kim) == ["iniyor", "indi", "cozuldu", "hazir"], (kim, dizi(ali, s1, kim))
    assert dizi(ali, s1, ALI) == ["iniyor", "indi", "cozuldu", "hazir"], dizi(ali, s1, ALI)
    d = can.p2p()
    assert d["kapak"] and not d["yt"] and not can.js("!!document.querySelector('#vbox iframe')"), d
    print(f"  ilk şarkı: açılışta herkes bekliyor → iniyor → indi → cozuldu → hazir; {t_ac - t_bas:.1f} sn'de açıldı (süre dolmadan);"
          " kapak var, YouTube oynatıcısı yok")
    return s1


def esle(ali: Sayfa, ayse: Sayfa, can: Sayfa, s1: str) -> dict:
    uc = [ali, ayse, can]
    # kayıt: Ali Çekim'de 2–6 sn bölümünü alır, 4 sn'lik kayıt yükler (vt0 = 2)
    ali.yolla({"t": "sec_add", "s": 2, "e": 6})
    sid = ali.durum_bekle(lambda m: m["sections"])["sections"][0]["id"]
    ok = ali.js("""async ([sid, pid, b]) => { const kod = location.pathname.split('/o/')[1].split('/')[0];
        const an = JSON.parse(localStorage.getItem('kio-dub-anahtar') || '{}')[kod];
        const body = Uint8Array.from(atob(b), c => c.charCodeAt(0));
        const r = await fetch(`upload/${sid}/${pid}`, { method: 'POST', headers: { 'Content-Type': 'audio/wav', 'X-Anahtar': an, 'X-Offset': '2' }, body });
        return r.ok; }""", [sid, ALI, base64.b64encode(SES["kayit"]).decode()])
    assert ok
    for o in uc:
        o.bekle("() => kioDebug().takes.length === 1", 5)

    for o in uc:                                           # herkes Hype'a
        o.yolla({"t": "asama", "yon": "ileri"})
    for o in uc:
        o.bekle("() => kioDebug().asama === 1", 5)
    ali.yolla({"t": "miks", "k": "muzik", "v": 0.5})
    ali.yolla({"t": "play", "vt": 0})
    t0 = time.perf_counter()
    for o in uc:
        o.bekle("() => { const p = kioDebug().p2p.oyn; return p.ps === 1 && p.konum > 0.4; }", 6)
    yay0, fark0, ham = zamanlar(uc)
    assert all(abs(x["oyn"]["konum"] - x["hedef"]) < 0.5 for x in ham)
    assert yay0 <= ESIK and all(abs(f) <= ESIK for f in fark0), (yay0, fark0)
    cikis = ham[0]["cikis"]

    # kayıt ve vokal kapısı (2–6 sn): kayıt çalıyor, vokal kısık; müzik odanın düzeyinde (%50)
    ali.uyu(1.5 + 3.2 - (time.perf_counter() - t0))
    k = [o.js("() => ({ v: kioDebug().voices, run: kioDebug().p2p.run })") for o in uc]
    assert all(x["v"] == 1 and x["run"]["v"] == 0 and abs(x["run"]["m"] - 0.5) < 1e-6 for x in k), k

    # yapay kayma (Can): 20 ms dokunulmaz, 70 ms 3 ölçümde, 200 ms hemen yeniden başlar
    y0 = can.p2p()["oyn"]["yeniden"]
    can.js("() => kioSinama.kaydir(20)")
    ali.uyu(1.2)
    assert can.p2p()["oyn"]["yeniden"] == y0, "20 ms'de yeniden başladı"
    can.js("() => kioSinama.kaydir(-20)")
    ali.uyu(0.6)
    t = time.perf_counter()
    can.js("() => kioSinama.kaydir(70)")
    can.bekle(f"() => kioDebug().p2p.oyn.yeniden === {y0 + 1}", 3)
    t70 = time.perf_counter() - t
    yay70, fark70, _ = zamanlar(uc)
    ali.uyu(0.5)
    t = time.perf_counter()
    can.js("() => kioSinama.kaydir(200)")
    can.bekle(f"() => kioDebug().p2p.oyn.yeniden === {y0 + 2}", 3)
    t200 = time.perf_counter() - t
    ali.uyu(0.4)
    yay200, fark200, _ = zamanlar(uc)
    assert 0.45 <= t70 <= 1.6 and t200 <= 0.45 and yay70 <= ESIK and yay200 <= ESIK, (t70, t200, yay70, yay200)
    print(f"  yapay kayma: 20 ms dokunulmadı; 70 ms {t70 * 1000:.0f} ms'de (3 ölçüm), 200 ms {t200 * 1000:.0f} ms'de yeniden başladı;"
          f" sonra yayılma {yay70:.1f} / {yay200:.1f} ms")

    ali.uyu(1.5 + 8 - (time.perf_counter() - t0))            # bölümden sonra vokal geri gelir
    k = [o.js("() => ({ v: kioDebug().voices, run: kioDebug().p2p.run })") for o in uc]
    assert all(x["v"] == 0 and x["run"]["v"] > 0 for x in k), k
    ali.uyu(1.5 + 21 - (time.perf_counter() - t0))
    yay20, fark20, ham20 = zamanlar(uc)
    yeniden = [x["oyn"]["yeniden"] for x in ham20]
    assert yay20 <= ESIK and all(abs(f) <= ESIK for f in fark20) and yeniden == [0, 0, y0 + 2], (yay20, fark20, yeniden)
    print(f"  eşzamanlama: başlangıçta yayılma {yay0:.1f} ms (hedeften {', '.join(f'{f:+.1f}' for f in fark0)} ms), "
          f"~20 sn sonra {yay20:.1f} ms ({', '.join(f'{f:+.1f}' for f in fark20)}); kendiliğinden yeniden başlatma yok;"
          f" çıkış zamanı {'getOutputTimestamp' if cikis else 'yedek hesap (currentTime)'}")
    print("  kayıt (vt0 = 2 sn) 2–6 sn'de üç sayfada çaldı, vokal orada kısıldı, sonra açıldı; müzik odanın %50'sinde")

    ali.yolla({"t": "pause", "vt": ali.p2p()["oyn"]["konum"]})
    for o in uc:
        o.bekle("() => !kioDebug().p2p.oyn.caliyor", 3)
    ali.uyu(0.4)
    vt = next(m for _, m in reversed(ali.gelen) if m.get("t") == "playback")["playback"]["vt"]
    konum = [o.p2p()["oyn"]["konum"] for o in uc]
    assert all(abs(x - vt) < 0.01 for x in konum), (vt, konum)
    print(f"  duraklat: üçü {vt:.2f} sn'de durdu")
    return {"yay0": yay0, "yay20": yay20, "t70": t70, "t200": t200}


def sira_ve_acilis(ali: Sayfa, ayse: Sayfa, can: Sayfa, b, kod: str, s1: str) -> None:
    uc = [ali, ayse, can]
    s2 = ayse.ekle("Sınama İki")
    for o in (ali, can):                                    # sıranın başı: önceden alınır, çözülmez (D4, D7)
        o.bekle("id => kioDebug().p2p.durum[id] === 'indi'", 10, s2)
    d = ali.p2p()
    assert d["cozulen"] == s1 and d["durum"][s2] == "indi" and s2 in d["yerel"], d
    assert ali.durum_bekle(lambda m: s2 in m["p2p"]["sarkilar"])["p2p"]["sarkilar"][s2]["kaynak"] == AYSE
    s3 = can.ekle("Sınama Üç")
    m = ali.durum_bekle(lambda m: any(x["vid"] == s3 for x in m["sira"]["liste"]))
    assert m["p2p"]["dagit"] == [s1, s2] and s3 not in m["p2p"]["sarkilar"], m["p2p"]
    print("  sıradaki şarkı önceden alındı (indi, çözülmedi; çalan çözülü); sıradaki ikinci şarkı dağıtılmadı")

    sira_id = next(x["id"] for x in m["sira"]["liste"] if x["vid"] == s3)
    ali.yolla({"t": "sira_oy", "id": sira_id, "evet": True})   # 👍: Can'ın şarkısı başa geçer
    ali.bekle("([a, b]) => { const p = kioDebug().p2p; return p.durum[b] === 'indi' && !p.yerel.includes(a); }", 10, [s2, s3])
    ayse.bekle("id => kioDebug().p2p.durum[id] === 'indi'", 10, s3)
    assert ayse.p2p()["yerel"].count(s2) == 1
    print("  👍 ile sıra değişti: eski baş bırakıldı (ekleyende kaldı), yeni baş alındı")

    h = Hileci(b, kod)
    h.imlec()
    h.yolla({"t": "hazirlik", "id": s3, "durum": "hazir"})                      # basamak atlama
    assert h.cevap("hazirlik_ret")["durum"] == "bekliyor"
    for durum in ("iniyor", "indi"):
        h.yolla({"t": "hazirlik", "id": s3, "durum": durum})
    h.imlec()
    h.yolla({"t": "hazirlik", "id": s3, "durum": "cozuldu"})                    # sıradakinde çözme yok (D4)
    assert h.cevap("hazirlik_ret")["durum"] == "indi"
    h.yolla({"t": "hazirlik", "id": s3, "durum": "bekliyor"})
    h.imlec()
    h.yolla({"t": "hazirlik", "id": s1, "durum": "cozuldu"})                    # çalan şarkıda da basamak atlanmaz
    assert h.cevap("hazirlik_ret")["durum"] == "bekliyor"
    print("  sahte durum reddedildi: bekliyor → hazir, sıradakinde cozuldu, çalanda indi'siz cozuldu")

    h.imlec()                                                                   # sınırlar
    tamam = {"sure": 30, "parcalar": {p: {"boyut": 1000, "sha256": "a" * 64} for p in ("muzik", "vokal")}}
    for man, parca in (({**tamam, "sure": 601}, "en çok 10 dakika"),
                       ({**tamam, "parcalar": {**tamam["parcalar"], "vokal": {"boyut": 21 << 20, "sha256": "a" * 64}}}, "en çok 20 MB"),
                       ({**tamam, "parcalar": {"muzik": tamam["parcalar"]["muzik"]}}, "bozuk"),
                       ({**tamam, "parcalar": {**tamam["parcalar"], "muzik": {"boyut": 1000, "sha256": "xyz"}}}, "bozuk")):
        h.yolla({"t": "sarki_ekle", "man": man, "ad": "x", "istek": "h1"})
        assert parca in h.cevap("error")["text"], parca
    h.yolla({"t": "sira_cikar", "id": sira_id})
    assert "yalnız ekleyen" in h.cevap("error")["text"]
    s5, s6 = ayse.ekle("Beş"), ayse.ekle("Altı")
    try:
        ayse.ekle("Yedi")
        raise AssertionError("dördüncü şarkı eklendi")
    except Exception as e:                                   # noqa: BLE001 (sayfadan gelen hata)
        assert "En çok 3 şarkı" in str(e), e
    m = ayse.durum_bekle(lambda m: any(x["vid"] == s6 for x in m["sira"]["liste"]))
    ayse.yolla({"t": "sira_cikar", "id": next(x["id"] for x in m["sira"]["liste"] if x["vid"] == s6)})
    ali.durum_bekle(lambda m: all(x["vid"] != s6 for x in m["sira"]["liste"]))
    print("  sınırlar: 10 dk, 20 MB, bozuk manifest, yalnız ekleyen çıkarır, kişi başına 3")

    # ⏭: herkes İndirme'de basar; hileci hazır olmaz → süre (4 sn) dolunca hazır olanlarla açılır
    for o in uc:
        o.yolla({"t": "asama", "yon": "ileri"})
    for _ in range(2):
        h.yolla({"t": "asama", "yon": "ileri"})
    for o in uc:
        o.bekle("() => kioDebug().asama === 2", 5)
    for o in uc:
        o.yolla({"t": "sira_gec", "evet": True})
    h.imlec()
    h.yolla({"t": "sira_gec", "evet": True})
    ali.bekle("() => !!document.querySelector('#kapak:not([hidden]) #kp-durum:not([hidden])')", 5)
    h.yolla({"t": "hazirlik", "id": s3, "durum": "hazir"})                      # açılan şarkıda sahte hazır
    assert h.cevap("hazirlik_ret", "m.durum === 'bekliyor'")
    for o in uc:
        o.bekle("id => kioDebug().p2p.durum[id] === 'hazir'", 5, s3)
    durum = ali.durum_bekle(lambda m: m["p2p"]["acilis"])
    assert durum["video"]["id"] == s1 and durum["p2p"]["dagit"][0] == s3
    for o in uc:
        o.bekle("id => { const p = kioDebug().p2p; return p.video === id && p.cozulen === id && kioDebug().stems; }", HAZIR_SURE + 4, s3)
    t_bas, t_ac = ali.sohbet("⏳ Şarkı hazırlanıyor: Sınama Üç"), ali.sohbet("▶ Şarkı açıldı: Sınama Üç")
    acildi = next(m["text"] for _, m in ali.gelen if m.get("t") == "chat" and "▶ Şarkı açıldı: Sınama Üç" in m["text"])
    assert HAZIR_SURE - 0.5 <= t_ac - t_bas <= HAZIR_SURE + 2 and "1 kişi hazır değildi" in acildi, (t_ac - t_bas, acildi)
    ali.durum_bekle(lambda m: m["p2p"]["dagit"] == [s3, s2])
    ali.bekle("id => !kioDebug().p2p.yerel.includes(id)", 3, s1)                # biten şarkı bellekten gitti
    ali.bekle("id => kioDebug().p2p.durum[id] === 'indi'", 10, s2)                # yeni baş yeniden alındı
    print(f"  ⏭: hazır olmayan (hileci) varken {t_ac - t_bas:.1f} sn sonra hazır olanlarla açıldı; biten şarkı bellekten gitti,"
          " sıranın yeni başı yeniden alındı")


def bayraksiz(ddir: Path) -> None:
    import aiohttp
    from test_dinleme import Ist

    async def akis():
        async with aiohttp.ClientSession() as s:
            async with s.post(BASE + "oda") as r:
                kod = (await r.json())["kod"]
            async with s.get(BASE + f"o/{kod}/ses-oynatici.js") as r:
                assert r.status == 404
            k = Ist("Ali", ALI)
            await k.bagla(s, BASE, kod)
            _, m = await k.bekle("state")
            assert "p2p" not in m
            await k.yolla({"t": "sarki_ekle", "man": {"sure": 30, "parcalar": {}}, "ad": "x", "istek": "1"})
            await k.hic({"sarki_eklendi", "error"}, 0.6)
            await k.kapat()

    with Sunucu(ddir, {}):
        asyncio.run(akis())
    print("  bayrak kapalı: durumda p2p yok, ses-oynatici.js 404, sarki_ekle yok sayıldı")


MAN = {"sure": 30, "parcalar": {p: {"boyut": 1000, "sha256": "a" * 64} for p in ("muzik", "vokal")}}
YT = "dQw4w9WgXcQ"


async def p2p_doldur() -> tuple[str, str]:
    """Bayrak açık (KIO_HAZIR_SURE=3): oda 1'de çalan + sıradaki P2P şarkı, oda 2'de açılışta bekleyen. Arada: NaN reddi,
    değişmeyen merhabada yayın yok, hazirlik seli kovada. → (oda 1, oda 2)"""
    import aiohttp
    from test_dinleme import Ist
    async with aiohttp.ClientSession() as s:
        kodlar = []
        for _ in range(2):
            async with s.post(BASE + "oda") as r:
                kodlar.append((await r.json())["kod"])
        k1, k2 = kodlar
        a = Ist("Ali", ALI)
        await a.bagla(s, BASE, k1)
        _, m = await a.bekle("state")
        assert m["p2p"].get("sinama") is None, m["p2p"]
        parcalar = json.dumps(MAN["parcalar"])
        for ham in ("NaN", "Infinity", "-Infinity", "1e999"):        # json.loads kabul eder; JSON.stringify yollayamaz
            await a.ws.send_str('{"t":"sarki_ekle","man":{"sure":%s,"parcalar":%s},"ad":"x","istek":"n"}' % (ham, parcalar))
            _, m = await a.bekle("error", lambda m: m.get("istek") == "n")
            assert "bozuk" in m["text"], (ham, m)
        await a.hic({"sarki_eklendi", "state"}, 0.3)

        await a.yolla({"t": "p2p_merhaba", "sayfa": "s1", "mobil": False})
        await a.yolla({"t": "p2p_merhaba", "sayfa": "s1", "mobil": False})
        await a.hic({"state"}, 0.5)                                    # değişiklik yok: yayın yok
        await a.yolla({"t": "p2p_merhaba", "sayfa": "s1", "mobil": True})
        await a.bekle("state")                                         # cihaz türü değişti: yayın

        await a.yolla({"t": "sarki_ekle", "man": MAN, "ad": "Bir", "istek": "1"})
        await a.bekle("sarki_eklendi")
        _, m = await a.bekle("state", lambda m: (m.get("video") or {}).get("p2p"), 6)   # süre dolunca hazır olmadan açıldı
        await a.yolla({"t": "sarki_ekle", "man": MAN, "ad": "İki", "istek": "2"})
        _, e = await a.bekle("sarki_eklendi")
        await a.bekle("state", lambda m: e["id"] in m["p2p"]["dagit"])

        a.atla()                                                       # hazirlik seli: bekliyor ↔ hata, her biri yayın
        for i in range(300):
            await a.yolla({"t": "hazirlik", "id": e["id"], "durum": "hata" if i % 2 == 0 else "bekliyor"})
        await asyncio.sleep(0.8)
        yayin = sum(1 for _, m in a.gelen[a.i:] if m.get("t") == "state")
        assert 50 <= yayin < 120, yayin
        await asyncio.sleep(1.0)
        a.atla()
        await a.yolla({"t": "hazirlik", "id": e["id"], "durum": "iniyor"})
        await a.bekle("state", lambda m: m["p2p"]["hazirlik"].get(e["id"], {}).get(ALI) == "iniyor")
        assert not a.ws.closed
        print(f"  ham WS: süre NaN / Infinity / -Infinity / 1e999 reddedildi; aynı p2p_merhaba yayın tetiklemedi;"
              f" 300 hazirlik iletisinin {yayin}'i yayına döndü, kalanı düştü, bağlantı açık")

        b = Ist("Ayşe", AYSE)
        await b.bagla(s, BASE, k2)
        await b.yolla({"t": "sarki_ekle", "man": MAN, "ad": "Üç", "istek": "3"})
        await b.bekle("state", lambda m: (m.get("p2p") or {}).get("acilis"))
        await a.kapat()
        await b.kapat()
    return k1, k2


def sinama_kancasiz(kod: str) -> None:
    """KIO_P2P_SINAMA yokken gerçek sayfada sınama kancaları kurulmaz (P2P ağı kurulduğu halde)."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--disable-features=WebRtcHideLocalIpsWithMdns,LocalNetworkAccessChecks"])
        ctx = b.new_context()
        ctx.add_init_script(INIT % (CAN, "Can"))
        ctx.route("**/*", lambda r: r.abort() if any(h in r.request.url for h in ("youtube.com", "ytimg.com", "googlevideo"))
                  else r.fallback())
        page = ctx.new_page()
        page.goto(f"{BASE}o/{kod}/")
        page.wait_for_function("() => window.kioDebug && kioDebug().p2p && kioDebug().p2p.ag", timeout=20000)
        assert page.evaluate("() => typeof window.kioSinama === 'undefined' && typeof window.kioSarkiEkle === 'undefined'")
        b.close()
    print("  KIO_P2P_SINAMA yokken: P2P ağı kuruldu, kioSinama / kioSarkiEkle yok, durumda p2p.sinama yok")


def bayrak_gecisi(ddir: Path) -> None:
    """Bayrak açıkken P2P veri kalıcı; bayrak kapatılıp yeniden başlayınca oda kilitlenmez (Değişmez: bayraksız site aynı)."""
    import aiohttp
    from test_dinleme import Ist
    with Sunucu(ddir, {"KIO_P2P": "1", "KIO_HAZIR_SURE": "3", "KIO_P2P_SINAMA": ""}):
        k1, k2 = asyncio.run(p2p_doldur())
    durum = {k: json.loads((ddir / "odalar" / k / "state.json").read_text(encoding="utf-8")) for k in (k1, k2)}
    assert durum[k1]["current"].startswith("p2p-") and any(x.get("p2p") for x in durum[k1]["sira"]), durum[k1]
    assert durum[k2].get("acilis"), durum[k2]
    with Sunucu(ddir, {"KIO_P2P": "1", "KIO_P2P_SINAMA": ""}):        # kalıcı veriyle yeniden: sayfada kanca yok
        sinama_kancasiz(k1)

    async def kapali() -> None:
        async with aiohttp.ClientSession() as s:
            for k, kim in ((k1, ALI), (k2, AYSE)):
                x = Ist("X", kim)
                await x.bagla(s, BASE, k)
                _, m = await x.bekle("state")
                assert "p2p" not in m and m["video"] is None and not m["sira"]["liste"] and m["sira"]["calan_kim"] is None, m
                await x.yolla({"t": "sira_ekle", "url": f"https://youtu.be/{YT}"})
                await x.bekle("state", lambda m: (m.get("video") or {}).get("id") == YT, 5)
                await x.kapat()

    with Sunucu(ddir, {}):
        asyncio.run(kapali())
    for k in (k1, k2):
        d = json.loads((ddir / "odalar" / k / "state.json").read_text(encoding="utf-8"))
        assert "acilis" not in d and not any(x.get("p2p") for x in d["sira"]) and d["current"] == YT, d
    print("  bayrak kapatılıp yeniden başlayınca: açılış, sıradaki ve çalan P2P şarkı atıldı; iki odada YouTube linki açıldı")


SES: dict[str, bytes] = {}


def main() -> None:
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp(prefix="kio-p2p-oda-"))
    ddir = tmp / "dublaj"
    SES.update(sesler(tmp))
    print(f"P2P şarkı odada (müzik {len(SES['muzik']) // 1024} KB, vokal {len(SES['vokal']) // 1024} KB, {SURE} sn):")
    t_basla = time.time()
    try:
        with Sunucu(ddir, {"KIO_P2P": "1", "KIO_HAZIR_SURE": str(HAZIR_SURE)}), sync_playwright() as pw:
            with urllib.request.urlopen(urllib.request.Request(BASE + "oda", method="POST"), timeout=5) as rq:
                kod = json.loads(rq.read())["kod"]
            b = pw.chromium.launch(headless="--goster" not in sys.argv, args=[
                "--autoplay-policy=no-user-gesture-required", "--disable-features=WebRtcHideLocalIpsWithMdns,LocalNetworkAccessChecks"])
            yasak: list[str] = []
            ali, ayse, can = (Sayfa(b, kod, ad, pid, SES, yasak) for ad, pid in (("Ali", ALI), ("Ayşe", AYSE), ("Can", CAN)))
            s1 = ilk_sarki(ali, ayse, can)
            esle(ali, ayse, can, s1)
            sira_ve_acilis(ali, ayse, can, b, kod, s1)
            assert not [u for u in yasak if "iframe_api" not in u], yasak     # oynatıcı, kapak, video yok (API betiği sayfa açılışında)
            gunluk = "".join(p.read_text(encoding="utf-8") for p in (ddir / "log").glob("*.log"))
            assert "/ses/" not in gunluk and not any(p.is_file() for p in (ddir / "ses").rglob("*.m4a"))
            hatalar = [h for o in (ali, ayse, can) for h in o.hatalar]
            assert not hatalar, hatalar
            print("  YouTube'a yalnız sayfa açılışındaki API betiği istendi (oynatıcı, kapak resmi yok); sunucuda ses dosyası ve ses ucu yok")
            b.close()
        bayraksiz(tmp / "dublaj2")
        bayrak_gecisi(tmp / "dublaj3")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"  süre {time.time() - t_basla:.0f} sn")
    print("GEÇTİ")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.URLError as e:
        sys.exit(f"sunucuya ulaşılamadı: {e}")
