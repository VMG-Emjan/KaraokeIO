#!/usr/bin/env python
"""P2P şarkının görüntüsü odada (2026-12-25; KIO Oda ve P2P Tasarımı "Şarkının görüntüsü"): sarki.py manifest "video",
static/p2p.js görüntü aktarımı, index.html p2pVideo*.

    python tools/test_p2p_video.py [--goster]   # yerel sunucu (KIO_P2P=1) + 3 oda sayfası, ~45 sn

Şarkılar test_p2p_oda.py'deki gibi sahte; görüntü ffmpeg'le üretilen 40 sn'lik VP9 WebM. Bakılanlar:
- Bozuk ya da 20 MB'ı aşan görüntü bilgisi reddedilir; doğrusu durumda dağıtılır.
- Yavaş hatta şarkı görüntüyü beklemeden açılır; o arada kapak durur, görüntü gelince kapak saydamlaşır.
- Gönderen sesi bitirmeden kimseye görüntü yollamaz (ses öncelikli).
- Ortak oynatmada görüntü şarkıdan en çok ESIK kadar kayar; sarınca, duraklatınca izler; <video> hep sessiz.
- Ekleyen gidince geç katılan görüntüyü onu almış oyuncudan alır.
- Çalınamayan görüntüde ve görüntüsüz şarkıda kapak kalır; sayfa hatası yok; sunucuda ses ya da görüntü dosyası yok.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_p2p_oda import ALI, AYSE, CAN, SURE, Sayfa, ffmpeg, sesler  # noqa: E402
from test_sinyal import BASE, KOK, Sunucu  # noqa: E402

sys.path.insert(0, str(KOK))
from kio.modes.dublaj import sarki  # noqa: E402

ESIK = 0.10               # sn: görüntü ile duyulan ses arasındaki en büyük kayma (Masaüstü Uygulama Planı, Aşama 4)
DONUS = 3


def manifest_birim() -> None:
    p = {"muzik": {"boyut": 5, "sha256": "a" * 64}, "vokal": {"boyut": 5, "sha256": "b" * 64}}
    v = {"boyut": 9, "sha256": "c" * 64}
    m, h = sarki.manifest({"sure": 10, "parcalar": p, "video": {**v, "fazla": 1}})
    assert not h and m == {"sure": 10.0, "parcalar": p, "video": v}, (m, h)
    assert sarki.manifest({"sure": 10, "parcalar": p})[0] == {"sure": 10.0, "parcalar": p}
    for kotu in ("x", [], {}, {**v, "boyut": 0}, {**v, "boyut": True}, {**v, "boyut": sarki.PARCA_EN_COK + 1}, {**v, "sha256": "C" * 64}, {**v, "sha256": None}):
        assert sarki.manifest({"sure": 10, "parcalar": p, "video": kotu})[1], kotu
    print("  manifest: görüntü isteğe bağlı; bozuk ve 20 MB'tan büyük görüntü bilgisi reddedilir")


class Oyuncu(Sayfa):
    def __init__(self, b, kod, ad, pid, ses, yasak):
        super().__init__(b, kod, ad, pid, ses, yasak)
        self.ctx.route("**/sinama/video.webm", lambda r: r.fulfill(body=ses["video"], content_type="video/webm"))

    def ekle_video(self, ad: str, bozuk: bool = False) -> str:
        return self.js("""async ([ad, sure, bozuk]) => { const al = async p => (await fetch('sinama/' + p)).arrayBuffer();
            const video = bozuk ? new Uint8Array(5000).fill(7).buffer : await al('video.webm');
            return kioSarkiEkle({ ad, sure, soz: false, muzik: await al('muzik.m4a'), vokal: await al('vokal.m4a'), video }); }""", [ad, SURE, bozuk])

    def gor(self) -> dict:
        return self.p2p()["goruntu"]


def acildi(o: Oyuncu, sid: str) -> None:
    o.bekle("id => { const p = kioDebug().p2p; return p.video === id && p.cozulen === id; }", 15, sid)


def gelsin(o: Oyuncu, sid: str, sure: float = 20) -> None:
    o.bekle("id => { const g = kioDebug().p2p.goruntu; return g.id === id && g.gorunur && g.en > 0; }", sure, sid)


def kaymalar(uc: list[Oyuncu], sn: float) -> float:
    """sn boyunca 100 ms'de bir ölçülen en büyük |görüntü − duyulan ses| (üç sayfada)."""
    for o in uc:
        o.js("""() => { window.KAY = []; clearInterval(window.KT); window.KT = setInterval(() => { const p = kioDebug().p2p;
            KAY.push(p.goruntu.caliyor ? Math.abs(p.goruntu.fark) : 9); }, 100); }""")
    uc[0].uyu(sn)
    return max(o.js("() => { clearInterval(KT); return KAY.length > 5 ? Math.max(...KAY) : 99; }") for o in uc)


def akis(b, kod: str, ses: dict, yasak: list) -> list[Oyuncu]:
    ali, ayse = (Oyuncu(b, kod, ad, pid, ses, yasak) for ad, pid in (("Ali", ALI), ("Ayşe", AYSE)))
    can = Oyuncu(b, kod, "Can", CAN, ses, yasak)
    uc = [ali, ayse, can]
    ali.js("() => { kioSinama.yavas(4); }")                # blok başına 4 ms: görüntü sesten belirgin geç gelsin
    s1 = ali.ekle_video("Görüntülü Bir")
    for o in uc:
        acildi(o, s1)
    t_ac = time.perf_counter()
    gec = [o.gor() for o in (ayse, can)]
    assert not any(g["gorunur"] or g["elde"] for g in gec), gec
    assert ayse.js("() => !document.querySelector('#kapak').hidden && getComputedStyle(document.querySelector('.kp-sanat')).display !== 'none'")
    ali.js("() => { kioSinama.yavas(0); }")
    for o in uc:
        gelsin(o, s1)
    g = ayse.js("""() => { const v = document.querySelector('#p2p-video'); return { sessiz: v.muted, en: v.videoWidth,
        sanat: getComputedStyle(document.querySelector('.kp-sanat')).display, su: document.querySelector('#kp-su').textContent }; }""")
    assert g["sessiz"] and g["en"] == 320 and g["sanat"] == "none", g
    print(f"  şarkı görüntüyü beklemeden açıldı; görüntü {time.perf_counter() - t_ac:.1f} sn sonra üç sayfada da göründü (kapak kalktı, video sessiz)")

    gun = [x for x in ali.p2p()["gunluk"] if x["tur"] == "gonderim"]
    ilk_video = next(i for i, x in enumerate(gun) if x["parca"] == "video" and x["durum"] == "basladi")
    ses_bitti = [i for i, x in enumerate(gun) if x["parca"] == "vokal" and x["durum"] == "bitti"]
    video_bitti = [i for i, x in enumerate(gun) if x["parca"] == "video" and x["durum"] == "bitti"]
    assert len(ses_bitti) == 2 and min(ses_bitti) < ilk_video and min(video_bitti) > max(ses_bitti), gun
    print("  ses öncelikli: iki alıcının sesi bitmeden hiçbir görüntü tamamlanmadı")

    for o in uc:
        o.yolla({"t": "asama", "yon": "ileri"})
    for o in uc:
        o.bekle("() => kioDebug().asama === 1", 5)
    ali.yolla({"t": "play", "vt": 0})
    for o in uc:
        o.bekle("() => { const p = kioDebug().p2p; return p.oyn.konum > 1.5 && p.goruntu.caliyor; }", 8)
    k1 = kaymalar(uc, 5)
    ali.yolla({"t": "play", "vt": 25})                     # sarma
    for o in uc:
        o.bekle("() => { const p = kioDebug().p2p; return p.oyn.konum > 27.5 && p.goruntu.caliyor; }", 10)
    k2 = kaymalar(uc, 3)
    ali.yolla({"t": "pause", "vt": 10})
    for o in uc:
        o.bekle("() => { const g = kioDebug().p2p.goruntu; return !g.caliyor && Math.abs(g.fark) < 0.06 && Math.abs(g.t - 10) < 0.1; }", 5)
    assert k1 <= ESIK and k2 <= ESIK, (k1, k2)
    print(f"  görüntü şarkıyı izliyor: en büyük kayma çalarken {k1 * 1000:.0f} ms, sarınca {k2 * 1000:.0f} ms (sınır {ESIK * 1000:.0f}); duraklatınca aynı karede")

    can.ctx.close()
    ali.ctx.close()
    ayse.uyu(DONUS + 1.5)
    can = Oyuncu(b, kod, "Can", CAN, ses, yasak)
    can.page.mouse.click(5, 500)
    gelsin(can, s1, 25)
    kay = [x["kaynak"] for x in can.p2p()["gunluk"] if x["tur"] == "video-al"]
    assert kay == [AYSE], kay
    print("  ekleyen gittikten sonra katılan, görüntüyü onu almış oyuncudan aldı")
    return [ayse, can]


def kapakta_kalan(b, kod: str, ses: dict, yasak: list) -> list[Oyuncu]:
    ali, ayse = (Oyuncu(b, kod, ad, pid, ses, yasak) for ad, pid in (("Ali", ALI), ("Ayşe", AYSE)))
    s1 = ali.ekle_video("Bozuk Görüntü", bozuk=True)
    for o in (ali, ayse):
        acildi(o, s1)
    ayse.bekle("() => kioDebug().p2p.goruntu.elde.length === 1", 10)
    ayse.uyu(1.5)
    for o in (ali, ayse):
        g = o.gor()
        assert not g["gorunur"] and g["id"] is None, g
    print("  çalınamayan görüntüde kapak kaldı, şarkı açıldı")
    return [ali, ayse]


def goruntusuz(b, kod: str, ses: dict, yasak: list) -> list[Oyuncu]:
    ali = Oyuncu(b, kod, "Ali", ALI, ses, yasak)
    s1 = ali.ekle("Yalnız Ses")
    acildi(ali, s1)
    ali.uyu(1)
    assert not ali.gor()["gorunur"] and ali.js("() => document.querySelector('#kp-su').textContent") == "Sözler yok"
    assert "video" not in ali.son()["p2p"]["sarkilar"][s1]["man"]
    print("  görüntüsüz şarkı eskisi gibi: kapak ve \"Sözler yok\"")
    return [ali]


def main() -> None:
    from playwright.sync_api import sync_playwright
    tmp = Path(tempfile.mkdtemp(prefix="kio-p2p-video-"))
    try:
        ses = sesler(tmp)
        ses["video"] = ffmpeg(tmp / "video.webm", "-f", "lavfi", "-i", f"testsrc2=s=320x240:r=25:d={SURE}", "-c:v", "libvpx-vp9", "-deadline", "realtime",
                              "-cpu-used", "8", "-b:v", "500k", "-g", "50", "-pix_fmt", "yuv420p")
        print(f"P2P şarkının görüntüsü (video {len(ses['video']) // 1024} KB, {SURE} sn):")
        manifest_birim()
        with Sunucu(tmp / "dublaj", {"KIO_P2P": "1", "KIO_HAZIR_SURE": "8", "KIO_P2P_DONUS": str(DONUS)}), sync_playwright() as pw:
            b = pw.chromium.launch(headless="--goster" not in sys.argv, args=[
                "--autoplay-policy=no-user-gesture-required", "--disable-features=WebRtcHideLocalIpsWithMdns,LocalNetworkAccessChecks"])
            yasak: list[str] = []
            for bolum in (akis, kapakta_kalan, goruntusuz):
                with urllib.request.urlopen(urllib.request.Request(BASE + "oda", method="POST"), timeout=5) as rq:
                    kod = json.loads(rq.read())["kod"]
                oyuncular = bolum(b, kod, ses, yasak)
                hatalar = [h for o in oyuncular for h in o.hatalar]
                assert not hatalar, hatalar
                for o in oyuncular:
                    o.ctx.close()
            b.close()
        assert not [p for p in (tmp / "dublaj").rglob("*") if p.suffix in (".webm", ".m4a", ".mp4")]
        print("  sayfa hatası yok; sunucuda ses ya da görüntü dosyası yok")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("GEÇTİ")


if __name__ == "__main__":
    main()
