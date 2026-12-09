#!/usr/bin/env python
"""P2P şarkıda "⬇ Dublajı indir (mp3)" ve "🎧 Birlikte dinle" (oda sahibi üretir, P2P ile gönderir; sunucu mp3'ü görmez).

    python tools/test_p2p_final.py [--goster]   # yerel sunucu (KIO_P2P=1) + 3 gerçek oda sayfası, ~1 dk

Üç oda sayfası (Ali oda sahibi, Ayşe, Can); P2P şarkı ffmpeg'le üretilen sahte müzik (440 Hz) + vokal (660 Hz), Ali'nin
2–6 sn bölümüne 300 Hz kayıt. Bakılanlar:
- Sahibi olmayan (Ayşe) "Dublajı indir"e basar: sunucu isteği tutar, Ali'nin sayfası mp3'ü üretir (lamejs), P2P ile Ayşe'ye
  gelir, tarayıcı indirmesi başlar; indirilen dosyanın SHA-256'sı sunucudaki kayıtla (manifest) aynı.
- Sunucuda mp3 dosyası yok (final/ klasörü, takes dışı), kayıt `p2p: true`, url `p2p:<n>`.
- Ses doğru: aynı girdiyle sunucudaki final.py'nin ürettiğiyle bant bant (440 / 300 / 660 Hz) 1 dB içinde aynı; bölüm içinde
  vokal (660) kapalı, kayıt (300) açık; süre şarkı kadar.
- Oda sahibi kendi basınca da iner (yerelden).
- Birlikte dinle: Can ve Ayşe düğmeye basar, dinle sayfası odanın üstünde açılır, aynı oturuma girerler, mp3 P2P'den gelir,
  ortak oynatma çalışır (Can ▶, Ayşe'de de çalıyor).
- Sahte istek: sahibi olmayan ya da istek yokken `final_p2p` yok sayılır.
- Oda sahibi odada yokken istek reddedilir (düğme takılı kalmaz).
Gerçek ses çıkışı (hoparlör) ölçülmez; mp3 dosyası çözülüp çözümlenir.
"""
from __future__ import annotations

import base64
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import test_p2p_oda as T  # noqa: E402
from test_p2p_oda import ALI, AYSE, CAN, HILE, BASE, Sunucu, Sayfa, Hileci, SES, SURE, sesler, ilk_sarki  # noqa: E402
from kio.modes.dublaj import final  # noqa: E402

SR = 44100
BANTLAR = {"muzik": 440, "kayit": 300, "vokal": 660}
PENCERELER = {"basta": (0.5, 1.5), "bolumde": (3.0, 5.0), "sonra": (8.0, 9.0), "son": (30.0, 31.0)}
TOL_DB = 1.0


def coz(yol: Path) -> np.ndarray:
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(ham, dtype=np.float32)


def bant(x: np.ndarray, t0: float, t1: float) -> dict[str, float]:
    """Pencerede her sinüsün genliği (Hann pencereli FFT, tepe çevresi)."""
    p = x[int(t0 * SR):int(t1 * SR)] * np.hanning(int((t1 - t0) * SR))
    s = np.abs(np.fft.rfft(p)) / (len(p) / 4)
    f = np.fft.rfftfreq(len(p), 1 / SR)
    return {ad: float(s[(f > hz - 6) & (f < hz + 6)].max()) for ad, hz in BANTLAR.items()}


def db(a: float, b: float) -> float:
    return 20 * np.log10(max(a, 1e-9) / max(b, 1e-9))


def cerceve(sayfa: Sayfa):
    """Odanın üstündeki dinle iframe'i (adres yüklenince)."""
    for _ in range(100):
        f = next((f for f in sayfa.page.frames if "/dinle/" in f.url), None)
        if f:
            return f
        sayfa.uyu(0.1)
    raise AssertionError(f"{sayfa.ad}: dinle çerçevesi yok")


def indir(sayfa: Sayfa, dosya: Path, sure: float = 60) -> None:
    try:
        with sayfa.page.expect_download(timeout=sure * 1000) as d:
            sayfa.page.click('[data-fp="indir"]', timeout=sure * 1000)
    except Exception:
        son = sayfa.son()
        dugme = sayfa.js("() => { const d = document.querySelector('[data-fp=indir]'); return d && [d.disabled, d.textContent.trim()]; }")
        sohbet = [m["text"] for _, m in sayfa.gelen if m.get("t") == "chat"][-4:]
        print("  [tanı]", sayfa.ad, "final=", son.get("final"), "istek=", bool(son.get("final_istek")),
              "finaller=", [f["n"] for f in son["finaller"]], "düğme=", dugme, "hatalar=", sayfa.hatalar, "sohbet=", sohbet)
        raise
    d.value.save_as(dosya)


def main() -> None:
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp(prefix="kio-p2p-final-"))
    ddir = tmp / "dublaj"
    SES.update(sesler(tmp))
    if "--en" in sys.argv:                                   # İngilizce arayüz: yeni metinlerin çevirisi eksik mi
        T.INIT += " try { localStorage.setItem('kio-dil', 'en'); } catch (e) {}"
    print("P2P şarkıda dublaj mp3'ü ve birlikte dinle:")
    t_basla = time.time()
    try:
        with Sunucu(ddir, {"KIO_P2P": "1", "KIO_HAZIR_SURE": str(T.HAZIR_SURE)}), sync_playwright() as pw:
            with urllib.request.urlopen(urllib.request.Request(BASE + "oda", method="POST"), timeout=5) as rq:
                kod = json.loads(rq.read())["kod"]
            b = pw.chromium.launch(headless="--goster" not in sys.argv, args=[
                "--autoplay-policy=no-user-gesture-required", "--disable-features=WebRtcHideLocalIpsWithMdns,LocalNetworkAccessChecks"])
            yasak: list[str] = []
            ali = Sayfa(b, kod, "Ali", ALI, SES, yasak)       # ilk giren: oda sahibi
            ayse, can = (Sayfa(b, kod, ad, pid, SES, yasak) for ad, pid in (("Ayşe", AYSE), ("Can", CAN)))
            uc = [ali, ayse, can]
            ilk_sarki(ali, ayse, can)
            assert ali.js("() => kioDebug().sahip") and not ayse.js("() => kioDebug().sahip")

            # kayıt: Ali 2–6 sn bölümüne 4 sn'lik kayıt (300 Hz, vt0 = 2)
            ali.yolla({"t": "sec_add", "s": 2, "e": 6})
            sid = ali.durum_bekle(lambda m: m["sections"])["sections"][0]["id"]
            assert ali.js("""async ([sid, pid, b]) => { const kod = location.pathname.split('/o/')[1].split('/')[0];
                const an = JSON.parse(localStorage.getItem('kio-dub-anahtar') || '{}')[kod];
                const body = Uint8Array.from(atob(b), c => c.charCodeAt(0));
                const r = await fetch(`upload/${sid}/${pid}`, { method: 'POST', headers: { 'Content-Type': 'audio/wav', 'X-Anahtar': an, 'X-Offset': '2' }, body });
                return r.ok; }""", [sid, ALI, base64.b64encode(SES["kayit"]).decode()])
            for o in uc:
                o.bekle("() => kioDebug().takes.length === 1", 5)
            for _ in range(2):                                 # Çekim → Hype → İndirme
                for o in uc:
                    o.yolla({"t": "asama", "yon": "ileri"})
                ali.uyu(0.4)
            for o in uc:
                o.bekle("() => kioDebug().asama === 2", 8)
                o.bekle("() => { const d = document.querySelector('[data-fp=\"indir\"]'); return d && !d.disabled; }", 5)
            print("  İndirme ekranında düğme P2P şarkıda açık (daha önce pasifti)")

            if "--png" in sys.argv:
                kok = Path(sys.argv[sys.argv.index("--png") + 1]); kok.mkdir(parents=True, exist_ok=True)
                ayse.uyu(2.5); ayse.page.screenshot(path=str(kok / "indirme-paneli.png"))
            # 0) final henüz yokken "Birlikte dinle": önce oda sahibi finali hazırlar (#1), sonra dinleme açılır
            can.page.click('[data-fp="birlikte"]')
            can.page.wait_for_selector("#dinle-kat iframe", timeout=40000)
            f0 = cerceve(can)
            f0.wait_for_function("() => window.dnDebug && !document.querySelector('[data-k=\"oturum\"]').hidden", timeout=15000)
            assert "Final #1" in f0.text_content("[data-k=baslik]"), f0.text_content("[data-k=baslik]")
            can.page.click("#dinle-kapat")
            assert can.page.locator("#dinle-kat").is_hidden() and not can.page.locator("#dinle-kat iframe").count()
            print("  final yokken 'Birlikte dinle': oda sahibi hazırladı (#1), dinleme kendiliğinden açıldı")

            # 1) sahibi olmayan Ayşe indirir
            t0 = time.perf_counter()
            mp3_ayse = tmp / "ayse.mp3"
            indir(ayse, mp3_ayse)
            sn1 = time.perf_counter() - t0
            st = ayse.durum_bekle(lambda m: m["finaller"] and not m.get("final") and not m.get("final_istek"))
            f1 = st["finaller"][-1]
            assert f1["p2p"] is True and f1["url"] == "p2p:2" and f1["kaynak"] == ALI and f1["n"] == 2, f1
            ham = mp3_ayse.read_bytes()
            assert hashlib.sha256(ham).hexdigest() == f1["man"]["parcalar"]["final"]["sha256"], "indirilen dosya manifestle aynı değil"
            assert len(ham) == f1["man"]["parcalar"]["final"]["boyut"] and (ham[:3] == b"ID3" or ham[:2] in (b"\xff\xfb", b"\xff\xf3")), ham[:4]
            assert abs(f1["saniye"] - SURE) < 0.1 and f1["kayit"] == 1, f1
            assert ali.sohbet("Dublajın mp3'ü hazır") and ali.sohbet("oda sahibi Ali hazırlıyor"), "duyurular"
            sunucudaki = [p for p in ddir.rglob("*") if p.is_file() and p.suffix in (".mp3", ".m4a", ".wav") and "takes" not in p.parts]
            assert not sunucudaki, sunucudaki
            print(f"  Ayşe (oda sahibi değil) indirdi: {len(ham) // 1024} KB, {sn1:.1f} sn; SHA-256 manifestle aynı; sunucuda mp3 / ses dosyası yok")

            if "--en" in sys.argv:
                eks = [x for x in ayse.js("KIO_EN.eksik()") if not any(k in x for k in ("Ayşe", "Ali", "Can", "Sınama", "Herkes hazır"))]
                assert not eks, f"İngilizcede çevrilmemiş: {eks}"
                print("  İngilizce arayüz: İndirme panelinde çevrilmemiş metin yok")
            # 2) ses doğruluğu: sunucudaki final.py ile aynı girdiyle karşılaştır
            ref = tmp / "ref.mp3"
            (tmp / "kayit.wav").write_bytes(SES["kayit"])
            final.olustur(tmp / "muzik.m4a", tmp / "vokal.m4a",
                          [{"dosya": tmp / "kayit.wav", "s": 2.0, "e": 6.0, "bas": 2.0, "pid": ALI}], final.tarif({}), ref)
            x, r = coz(mp3_ayse), coz(ref)
            assert abs(len(x) - len(r)) / SR < 0.2 and abs(len(x) / SR - SURE) < 0.3, (len(x) / SR, len(r) / SR)
            for ad, (a, z) in PENCERELER.items():
                gx, gr = bant(x, a, z), bant(r, a, z)
                if "--dbg" in sys.argv:
                    print("   ", ad, {k: round(v, 4) for k, v in gx.items()}, {k: round(v, 4) for k, v in gr.items()})
                for k in BANTLAR:
                    if max(gx[k], gr[k]) < 0.01:                 # ikisinde de yok: aynı
                        continue
                    assert abs(db(gx[k], gr[k])) <= TOL_DB, (ad, k, gx, gr)
                if ad == "bolumde":
                    assert gx["kayit"] > 0.05 and gx["vokal"] < 0.01 and gx["muzik"] > 0.05, gx      # vokal kapalı, kayıt açık
                if ad == "basta":
                    assert gx["vokal"] > 0.05 and gx["kayit"] < 0.01, gx
            print(f"  ses: 440 / 300 / 660 Hz bantları final.py ile ≤ {TOL_DB} dB içinde aynı; bölümde vokal kapalı, kayıt açık; süre {len(x) / SR:.1f} sn")

            # 3) oda sahibi kendi basar
            mp3_ali = tmp / "ali.mp3"
            indir(ali, mp3_ali)
            st = ali.durum_bekle(lambda m: len(m["finaller"]) == 3 and not m.get("final"))
            assert st["finaller"][-1]["n"] == 3 and mp3_ali.stat().st_size > 10000
            print("  oda sahibi (Ali) kendi basınca da iner (#3)")

            # 4) birlikte dinle (Can açar, Ayşe katılır)
            can.page.click('[data-fp="birlikte"]')
            can.page.wait_for_selector("#dinle-kat iframe", timeout=5000)
            fc = cerceve(can)
            fc.wait_for_function("() => window.dnDebug && document.querySelector('[data-k=\"oturum\"]') && !document.querySelector('[data-k=\"oturum\"]').hidden", timeout=15000)
            assert "Final #3" in fc.text_content("[data-k=baslik]"), fc.text_content("[data-k=baslik]")
            ayse.page.click('[data-fp="birlikte"]')
            ayse.page.wait_for_selector("#dinle-kat iframe", timeout=5000)
            fa = cerceve(ayse)
            fa.wait_for_function("() => window.dnDebug && !document.querySelector('[data-k=\"oturum\"]').hidden", timeout=15000)
            assert "Final #3" in fa.text_content("[data-k=baslik]")
            for o, fr in ((can, fc), (ayse, fa)):
                fr.click("[data-k=katil]")
            fc.click("[data-k=oynat]")
            for o, fr in ((can, fc), (ayse, fa)):
                try:
                    fr.wait_for_function("() => { const d = dnDebug.durum(); return d.calan && d.an > 0.3; }", timeout=15000)
                    assert "indirilemedi" not in fr.text_content("[data-k=calma]")
                except Exception:
                    g = [x for x in o.js("() => kioDebug().p2p.gunluk") if str(x["tur"]).startswith("final")]
                    print("  [tanı]", o.ad, "calma=", fr.text_content("[data-k=calma]"), "günlük=", g[-6:], "hatalar=", o.hatalar)
                    raise
            for o in (can, ayse):                                # mp3 gerçekten P2P ile bellekte (Can ve Ayşe oda sahibi değil)
                boyutlar = o.js("() => kioDebug().p2p.final")
                assert boyutlar and any(v > 10000 for v in boyutlar.values()), boyutlar
            if "--png" in sys.argv:
                kok = Path(sys.argv[sys.argv.index("--png") + 1])
                can.page.screenshot(path=str(kok / "birlikte-dinle.png"))
            an_c, an_a = (fr.evaluate("() => dnDebug.durum().an") for fr in (fc, fa))
            assert abs(an_c - an_a) < 1.0, (an_c, an_a)
            print(f"  birlikte dinle: iki oyuncu aynı final #3'te, mp3 P2P'den geldi, ortak oynatma çalıyor (Can {an_c:.1f} sn, Ayşe {an_a:.1f} sn)")
            for o in (can, ayse):
                o.page.click("#dinle-kapat")
                assert o.page.locator("#dinle-kat").is_hidden()

            # 5) sahte iletiler
            h = Hileci(b, kod)
            h.yolla({"t": "final_p2p", "n": 4, "man": {"id": f"final:{ali.js('() => kioDebug().p2p.video')}:4", "parcalar": {"final": {"boyut": 10, "sha256": "0" * 64}}}, "saniye": 5})
            ali.uyu(0.5)
            assert len(ali.son()["finaller"]) == 3, "istek yokken kayıt kabul edildi"
            print("  sahte final_p2p (istek yokken, sahibi olmayan) yok sayıldı")

            # 6) oda sahibi odada yokken: odada en uzun süredir bağlı olan (Ayşe, Can'dan önce girdi) hazırlar, Can ondan alır
            ali.ctx.close()
            can.durum_bekle(lambda m: not [p for p in m["players"] if p["pid"] == ALI and p["online"]], 15)
            mp3_can = tmp / "can.mp3"
            indir(can, mp3_can)
            st = can.durum_bekle(lambda m: m["finaller"] and m["finaller"][-1]["n"] == 4 and not m.get("final") and not m.get("final_istek"))
            f4 = st["finaller"][-1]
            assert f4["p2p"] is True and f4["kaynak"] == AYSE and f4["n"] == 4, f4
            assert hashlib.sha256(mp3_can.read_bytes()).hexdigest() == f4["man"]["parcalar"]["final"]["sha256"], "indirilen dosya manifestle aynı değil"
            assert can.sohbet("oda sahibi odada değil, Ayşe hazırlıyor"), "duyuru"
            print("  oda sahibi çıkınca odada en uzun süredir bağlı olan (Ayşe) mp3'ü hazırladı (#4), Can ondan indirdi; SHA-256 manifestle aynı")

            hatalar = [e for o in (ayse, can) for e in o.hatalar]
            assert not hatalar, hatalar
            b.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"  süre {time.time() - t_basla:.0f} sn")
    print("GEÇTİ")


if __name__ == "__main__":
    main()
