#!/usr/bin/env python
"""Dublaj modunun uçtan uca sınaması: gerçek sunucu + Playwright ile iki sahte telefon.

    python tools/test_dublaj.py <herhangi bir hazır şarkı klasörü> [--video ID] [--shots klasör]
    python tools/test_dublaj.py --url https://karaoke.vmnotebook.cloud

Sınanan: giriş → link yapıştır → video iki telefonda gömülü → birlikte oynat
(öteki telefon da oynar, zaman yakın) → bölüm aç (öteki görür) → kendi bölümünü
kaydet (sahte mikrofon) → yükleme → öteki telefonda o bölümde video sesi
kısılır. Yerel sunucuda ayrıca ayrı ses: işçi uçları (belirteçsiz 401), iş
sırası, tools/ses_iscisi.py --yukle ile sahte vokal + müzik → telefonda video
sessiz, iki parça Web Audio'da, seslendirilmiş bölümde vokal kapanır, sonra açılır.
Altyazı: bozuk gövde 400; ses hazır video yeniden açılınca yalnız altyazı işi; yüklenen
altyazı ekranda doğru anda, "Altyazıyı kapat/aç", müzik videosunda soldaki sözler,
bölüm işaretli satırın boyanması, odanın "Sözleri gizle / göster" düğmesi.
Ayarlar (çark): "Başkalarının kayıtlarını duy: Hayır" → öteki telefon kaydı çalmaz; Türkçe harf yaması yüklenir.
Düzenleme: taşıma, Ctrl+Z, kenardan uzatma, Ctrl+tekerlek, Delete / Backspace, Ctrl + tıkla toplu seçim
(birlikte kaydırma ve silme, tek Ctrl+Z). "?" kısayollar, oyuncu / video sesi, profil fotoğrafı (girişte ve odada).
YouTube'a internet gerekir. Şarkı klasörü yalnız sunucuyu açmak için.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
PORT = 8566
VIDEO = "M7lc1UVf-VE"      # YouTube'un IFrame API örnek videosu: gömmeye açık
TOKEN = "sinama-belirteci"
ODA_BOS = 20               # sınamada boş oda bu kadar sn sonra kapanır (yayında 5 dk)


def isci_get(base: str, yol: str, token: str | None, isci: str = "", post: bool = False) -> tuple[int, dict | None, str]:
    """İşçi ucu; isci verilirse o kimlikle (ad = kimlik). Döner: kod, gövde, X-Isci-Durum."""
    h = {"Authorization": f"Bearer {token}"} if token else {}
    if isci:
        h |= {"X-Isci-Id": isci, "X-Isci-Ad": isci}
    req = urllib.request.Request(base + "isci" + yol, headers=h, data=b"{}" if post else None,
                                 method="POST" if post else "GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
            return r.status, json.loads(body) if body else None, r.headers.get("X-Isci-Durum", "")
    except urllib.error.HTTPError as e:
        return e.code, None, ""


def isci_post(base: str, yol: str, govde: dict, isci: str = "Yeni") -> int:
    req = urllib.request.Request(base + "isci" + yol, data=json.dumps(govde).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json",
                                          "X-Isci-Id": isci, "X-Isci-Ad": isci})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def sahte_parcalar(d: Path) -> tuple[Path, Path]:
    """vokal 880 Hz, müzik 220 Hz; 3 dakika."""
    out = []
    for ad, hz in (("vokal", 880), ("muzik", 220)):
        f = d / f"{ad}.wav"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"sine=frequency={hz}:duration=180", "-ac", "2", str(f)], check=True)
        out.append(f)
    return out[0], out[1]


def main() -> None:
    from playwright.sync_api import sync_playwright
    ap = argparse.ArgumentParser()
    ap.add_argument("song", type=Path, nargs="?", help=argparse.SUPPRESS)   # eski kullanım, artık gerekmez
    ap.add_argument("--video", default=VIDEO)
    ap.add_argument("--url", default=None, help="yayındaki sunucu (sunucu başlatılmaz)")
    ap.add_argument("--shots", type=Path, default=None)
    args = ap.parse_args()

    server = None
    if not args.url:
        env = os.environ | {"KIO_DUBLAJ_DIR": tempfile.mkdtemp(prefix="kio-dublaj-"), "KIO_ISCI_TOKEN": TOKEN,
                            "KIO_ODA_BOS": str(ODA_BOS)}
        server = subprocess.Popen([sys.executable, str(ROOT / "tools" / "party.py"), "--port", str(PORT),
                                   "--public", f"http://127.0.0.1:{PORT}/"], env=env, cwd=ROOT,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    base = (args.url.rstrip("/") if args.url else f"http://127.0.0.1:{PORT}") + "/dublaj/"
    ok = False
    try:
        with sync_playwright() as pw:
            pages, logs, browsers = [], [], []
            for name in ("Ali", "Ayşe"):          # her telefon ayrı tarayıcı: aynı tarayıcıda YouTube biri çizmiyor
                browser = pw.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
                                                   "--autoplay-policy=no-user-gesture-required"])
                browsers.append(browser)
                # 1180: orta sütun 2026-11-02'de %15 genişledi; 1280'de video büyüyüp iki görünmez tarayıcıda takılıyordu,
                # 1180'de oynatıcı eskisi gibi ~650 px
                ctx = browser.new_context(viewport={"width": 1180, "height": 900}, permissions=["microphone"])
                # Hukuki Uyum K5: kayıt öncesi tek seferlik bilgi bu sınamada okunmuş sayılır (ayrıca mik_bilgi() sınar)
                ctx.add_init_script("try { localStorage.setItem('kio-mik-bilgi', '2026-12-07'); } catch {}")
                p = ctx.new_page()
                logs.append([])
                p.on("pageerror", lambda e, L=logs[-1]: L.append(f"HATA: {e}"))
                for _ in range(60):
                    try:
                        p.goto(base, timeout=3000)
                        break
                    except Exception:
                        time.sleep(0.5)
                # giriş ekranı (2026-10-29): animasyon → profil kartı (ad, avatar, foto) → OYNA! → oda kur / koda katıl;
                # odaya gelince oda kendi giriş kartını atlar (bu sekmede profil seçildi)
                p.wait_for_selector("#login:not([hidden])")
                p.fill("#nick", name)
                if name == "Ayşe":                # girişte profil fotoğrafı (odaya bağlanınca yüklenir)
                    foto = Path(tempfile.mkdtemp(prefix="kio-foto-")) / "giris.png"
                    foto.write_bytes(png(200, 300))
                    p.set_input_files("#foto-in", str(foto))
                    p.wait_for_function("!!document.querySelector('#av-me img')", timeout=5000)
                # Hukuki Uyum K3: aydınlatma okunmadan OYNA! geçmez, band işaretlenir; "Okudum" sonrası küçük bağlantı kalır
                p.click("#login button.big")
                p.wait_for_function("document.querySelector('#aydin').classList.contains('isaret')", timeout=3000)
                assert p.is_hidden("#lobi"), "aydınlatma okunmadan lobiye geçildi"
                p.click("#aydin-ok")
                assert p.evaluate("localStorage.getItem('kio-aydinlatma')") == "2026-12-07"
                assert p.is_visible("#aydin .kisa a"), "Okudum'dan sonra gizlilik bağlantısı yok"
                p.click("#login button.big")
                p.wait_for_selector("#lobi:not([hidden])")
                assert name in p.inner_text("#ben-ad"), p.inner_text("#ben-ad")
                if name == "Ali":                 # Ali oda kurar, Ayşe kodu yazıp katılır
                    p.click("#kur")
                else:
                    p.fill("#kod", oda_kodu.lower().replace("-", ""))
                    assert p.input_value("#kod") == oda_kodu, p.input_value("#kod")   # yazarken K7Q-F3M biçimi
                    p.click("#katil button")
                p.wait_for_url("**/o/*/", timeout=10000)
                if name == "Ali":
                    oda_kodu = p.url.rstrip("/").rsplit("/", 1)[1]
                    oda_kodu = f"{oda_kodu[:3]}-{oda_kodu[3:]}"
                p.wait_for_selector("#s-room:not([hidden])")   # giriş kartı görünmeden odada
                if name == "Ayşe":
                    p.wait_for_function("kioDebug().foto", timeout=5000)
                pages.append(p)
            a, b = pages
            assert a.url == b.url, (a.url, b.url)
            for p in pages:
                p.wait_for_function(f"document.querySelector('#odakod').textContent === '{oda_kodu}'", timeout=5000)
            print(f"oda: Ali kurdu ({oda_kodu}), Ayşe kodla katıldı")
            a.fill("#link", f"https://youtu.be/{args.video}")
            a.click("#linkform button")
            for p in pages:
                p.wait_for_selector("#vbox iframe", timeout=20000)
                p.wait_for_function("document.querySelector('#vtitle').textContent !== 'Video yok'", timeout=10000)
            print("video:", a.inner_text("#vtitle"))
            # iki telefon da videoya bir kez dokunur (mobilde ilk oynatma kullanıcıdan gelmeli)
            for i, p in enumerate(pages):
                p.bring_to_front()
                for _ in range(8):            # oynatıcı yüklenene kadar dokunuş boşa gidebilir
                    p.wait_for_timeout(2500)
                    if p.evaluate("kioDebug().unlocked"):
                        break
                    box = p.locator("#vbox").bounding_box()
                    p.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                if not p.evaluate("kioDebug().unlocked"):
                    if args.shots:
                        args.shots.mkdir(parents=True, exist_ok=True)
                        p.screenshot(path=str(args.shots / f"0-acilmadi-{i}.png"))
                    raise AssertionError(f"telefon {i}: oynatıcı açılmadı {p.evaluate('kioDebug()')}")
            print("oynatıcı açıldı (ilk dokunuş)")
            for p in (a, b):                           # açan dokunuş videoyu oynatmış olabilir
                oynat(p, False)
            tb0 = b.evaluate("kioDebug().vt")
            assert a.inner_text("#fromstart") == "Baştan izle", a.inner_text("#fromstart")
            a.click("#fromstart")
            a.wait_for_function("document.querySelector('#play').textContent === '❚❚'", timeout=10000)
            a.wait_for_timeout(3000)
            ta, tb = a.evaluate("kioDebug().vt"), b.evaluate("kioDebug().vt")
            assert ta > 1.5 and b.inner_text("#play") == "▶" and abs(tb - tb0) < 0.3, \
                f"Çekim'de Ali oynatınca Ayşe'nin videosu da oynadı ({tb0:.1f} → {tb:.1f})"
            print(f"Çekim: oynatma cihaza özel: Ali 'Baştan izle' → Ali {ta:.1f} sn'de oynuyor, Ayşe yerinde ({tb:.1f} sn, duruk)")
            oynat(a, False)
            # Ali şu andan bölüm açar; Ayşe görür
            a.wait_for_timeout(300)
            lane = a.locator(f".lane[data-pid='{a.evaluate('kioDebug().pid')}']").bounding_box()
            tl = a.locator("#tl").bounding_box()
            x = tl["x"] + a.evaluate("parseFloat(document.querySelector('#phd').style.left)") + 16   # çizginin yanından (çizginin 8 px payı çizgiyi tutar)
            y = lane["y"] + lane["height"] / 2
            a.mouse.click(x + 200, y)                              # tek tıklama bölüm açmaz, kırmızı çizgiyi oraya getirir
            hedef = (x + 200 - tl["x"]) / a.evaluate("kioDebug().pxs")
            a.wait_for_function(f"Math.abs(kioDebug().vt - {hedef}) < 0.5", timeout=8000)
            assert abs(b.evaluate("kioDebug().vt") - hedef) > 2, "Çekim'de Ali'nin sarması Ayşe'yi de sardı"
            assert b.locator(".sec").count() == 0 and a.locator("#ghost").count() == 0, "tek tıklama bölüm açtı"
            print(f"çizelge: üst şeritte boş yere tıklama kırmızı çizgiyi {hedef:.1f} sn'ye getirdi (yalnız Ali'de; Çekim)")
            a.evaluate(f"document.querySelector('#seek').value = {(x - 16 - tl['x']) / a.evaluate('kioDebug().pxs')}; document.querySelector('#seek').dispatchEvent(new Event('change'))")
            a.wait_for_function(f"Math.abs(parseFloat(document.querySelector('#phd').style.left) - {x - 16 - tl['x']}) < 3", timeout=5000)
            a.mouse.move(x, y)                                     # sürükleyerek 4 sn'lik bölüm
            a.mouse.down()
            a.mouse.move(x + 4 * a.evaluate("kioDebug().pxs"), y, steps=6)
            a.mouse.up()
            b.wait_for_selector(".sec", timeout=5000)
            print("bölüm: tek tıklama açmadı; sürükleyince açıldı, öteki telefonda göründü")
            a.click(".sec")
            a.wait_for_selector("#secpanel:not([hidden]) [data-a=rec]")
            if args.shots:
                args.shots.mkdir(parents=True, exist_ok=True)
                a.screenshot(path=str(args.shots / "1-oda.png"))
            a.click("[data-a=rec]")
            a.wait_for_selector("#recov:not([hidden])", timeout=10000)
            if args.shots:
                a.wait_for_timeout(3500)
                a.screenshot(path=str(args.shots / "2-kayit.png"))
            b.wait_for_selector(".sec.took", timeout=40000)
            print("kayıt: yüklendi, öteki telefonda bölüm 'seslendirildi'")
            a.wait_for_function("!kioDebug().mic", timeout=10000)   # açık kalırsa Bluetooth kulaklık boğuk moda takılır
            print("kayıt: bitince mikrofon bırakıldı")
            # birlikte izle: bölüm içinde Ayşe'de video sesi kısılır, Ali'nin kaydı çalar
            title = b.evaluate("document.querySelector('.sec').title")
            a.wait_for_selector("#local", state="hidden", timeout=15000)
            s0 = a.evaluate("parseFloat(document.querySelector('.sec').style.left) / kioDebug().pxs")
            sar(b, max(0, s0 - 1.0))                   # Ayşe kendi cihazında izler
            b.wait_for_timeout(600)
            oynat(b)
            b.wait_for_function("kioDebug().vol === 12 && kioDebug().voices > 0", timeout=10000)
            print(f"izleme: Ayşe'de video sesi kısıldı, kayıt çalıyor ({title}), işaret: {b.inner_text('#cue')}")
            if args.shots:
                b.screenshot(path=str(args.shots / "3-izleme.png"))
            b.wait_for_function("kioDebug().vol === 100", timeout=15000)
            oynat(b, False)
            print("izleme: bölüm bitince video sesi geri geldi")
            odalar(a, b, base, args)
            if not args.url:
                ayri_ses(a, b, base, args)
                miks_final(a, b, args)
            if not args.url:          # yayında kendi IP'mizi 15 dk kilitlememek için yalnız yerelde
                yanlis_kod_kilidi(base)
            errs = [x for L in logs for x in L]
            assert not errs, errs
            ok = True
            for br in browsers:
                br.close()
    finally:
        if server:
            server.terminate()
            out = server.communicate(timeout=10)[0]
            if not ok:
                print("--- sunucu çıktısı ---\n" + out[-3000:])
    print("GEÇTİ" if ok else "KALDI")
    sys.exit(0 if ok else 1)


def sar(p, t: float) -> None:
    """Bu cihazda sar: Çekim'de oynatma cihaza özel, Hype / İndirme'de odaya gider."""
    p.evaluate(f"document.querySelector('#seek').value = {t}; document.querySelector('#seek').dispatchEvent(new Event('change'))")


def oynat(p, acik: bool = True) -> None:
    """Bu cihazda ▶ / ❚❚ (gerekirse basar) ve oynatıcının o hale geçmesini bekler. Oynatırken zamanın gerçekten ilerlediğine
    de bakar: YouTube arada yüklemede takılı kalabiliyor (❚❚ görünür, zaman durur); öyleyse bir kez daha durdurup oynatır."""
    if (p.inner_text("#play") == "▶") == acik:
        p.click("#play")
    p.wait_for_function(f"document.querySelector('#play').textContent === '{'❚❚' if acik else '▶'}'", timeout=10000)
    if not acik:
        return
    t0 = p.evaluate("kioDebug().vt")
    try:
        p.wait_for_function(f"kioDebug().vt > {t0 + 0.2}", timeout=4000)
    except Exception:
        p.click("#play"); p.wait_for_timeout(300); p.click("#play")
        p.wait_for_function(f"kioDebug().vt > {t0 + 0.2}", timeout=8000)


def http(url: str, method: str = "GET") -> tuple[int, str, str]:
    """→ (durum, son adres, gövde); yönlendirmeler izlenir."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method=method, data=b"" if method == "POST" else None),
                                    timeout=10) as r:
            return r.status, r.url, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, e.read().decode("utf-8", "replace")


def odalar(a, b, base: str, args) -> None:
    """İkinci oda yalıtımı, yanlış kod, kodun yazılışı, boş odanın kapanması."""
    kod1 = a.url.rstrip("/").rsplit("/", 1)[1]
    d = json.loads(http(f"{base}durum")[2])          # gönderim öncesi denetim: kodsuz, yalnız sayılar
    assert d["oda"] >= 1 and d["oyuncu"] >= 2 and kod1 not in json.dumps(d), d
    durum, son, _ = http(f"{base}o/{kod1[:3].lower()}-{kod1[3:].lower()}")
    assert durum == 200 and son.endswith(f"/o/{kod1}/"), (durum, son)
    durum, son, _ = http(f"{base}o/AAAAAA/")
    assert son.split("?")[0].endswith("/dublaj/") and "yok=AAAAAA" in son, son   # yok → giriş ekranı
    assert http(f"{base}oda/AAAAAA")[0] == 404
    durum, _, govde = http(f"{base}oda", "POST")
    assert durum == 200, (durum, govde)
    kod2 = json.loads(govde)["kod"]
    assert kod2 != kod1 and len(kod2) == 6
    # Ayşe ikinci odaya da girer (aynı tarayıcı, yeni sekme): orada video ve bölüm yok, ilk oda yerinde
    c = b.context.new_page()
    c.goto(f"{base}o/{kod2}/")
    c.click("#login button.big")
    c.wait_for_selector("#s-room:not([hidden])")
    c.wait_for_function(f"document.querySelector('#odakod').textContent === '{kod2[:3]}-{kod2[3:]}'", timeout=5000)
    c.wait_for_timeout(800)
    mik_bilgi(c)
    assert c.inner_text("#vtitle") == "Video yok" and c.locator(".sec").count() == 0, "ikinci oda ilkini gördü"
    assert c.evaluate("kioDebug().pid") == b.evaluate("kioDebug().pid"), "kimlik odadan odaya değişti"
    assert a.inner_text("#vtitle") != "Video yok" and a.locator(".sec").count() >= 1, "ilk oda bozuldu"
    assert json.loads(http(f"{base}oda/{kod2}")[2])["oyuncu"] == 1
    c.close()                                  # ikinci odada kimse kalmadı → ODA_BOS sn sonra kapanır
    if args.url:                               # yayında 5 dk beklenmez; oda kendiliğinden kapanır
        print(f"odalar: ikinci oda ({kod2}) ayrı, kimlik aynı; küçük harf + tire yönlendi; yanlış kod 404")
        return
    t0 = time.time()
    while http(f"{base}oda/{kod2}")[0] != 404:
        assert time.time() - t0 < ODA_BOS + 40, "boş oda kapanmadı"
        time.sleep(2)
    assert http(f"{base}oda/{kod1}")[0] == 200, "dolu oda kapandı"
    print(f"odalar: ikinci oda ({kod2}) ayrı, kimlik aynı; küçük harf + tire yönlendi; yanlış kod 404;"
          f" boş oda {time.time() - t0:.0f} sn'de kapandı, dolu oda açık")


def miks_final(a, b, args) -> None:
    """Ses düzeyi (bu cihaz): 🎤 🎵 üstüne gelince sağa açılan sürgü, fare çekilince kapanır; müzik %40 yalnız o cihazda.
    Bölümler: Çekim ("🎚️ Çıkacak videonun sesi" kartı: odanın miksi, açıkken önizleme; gösterge tıklaması) → herkes Hazır
    → Hype (video dublajla; 💬 📜 🎤 🎵 kişisel, altyazı / sözler kapalı başlar; tepki o an seslendirene +10; özel emoji
    yükleme) → herkes Devam → İndirme (kişi kartı, ▶ Dinle yalnız bu cihazda, bölüm / kişi / dublaj mp3'ü; seviyeler
    tarifteki gibi: sahte vokal 880 Hz / müzik 220 Hz); Geri dön yalnız o kişi."""
    import numpy as np
    assert a.evaluate("kioDebug().takes.length") >= 1, "seslendirilmiş bölüm yok"
    assert a.evaluate("!document.querySelector('#miks-btn, #miks')"), "miks paneli hâlâ sayfada"
    sur = "document.querySelector('.sesac[data-sesac=muzik] .sur').getBoundingClientRect().width"
    assert b.evaluate(sur) < 1, "sürgü baştan açık"
    b.hover(".sesac[data-sesac=muzik] [data-ses=muzik]")
    b.wait_for_function(f"{sur} > 140", timeout=3000)
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
        b.screenshot(path=str(args.shots / "4-ses-surgu.png"))
    b.evaluate("(r => { r.value = 40; r.dispatchEvent(new Event('input', { bubbles: true })); })"
               "(document.querySelector('[data-sev=muzik]'))")
    b.mouse.move(5, 5)
    b.wait_for_function(f"{sur} < 1", timeout=3000)
    print("ses düzeyi: 🎵 üstüne gelince sürgü sağa açıldı, fare çekilince kapandı")
    for p in (a, b):
        p.click("#fromstart")
    b.wait_for_function("kioDebug().music === 0.4", timeout=15000)
    a.wait_for_function("kioDebug().music === 1", timeout=5000)
    for p in (a, b):
        oynat(p, False)
    print("ses düzeyi: Ayşe müziği %40 yaptı, yalnız onun cihazında (Ali'de %100)")

    # Çekim: "🎚️ Çıkacak videonun sesi" kartı (odanın miksi, herkes için); açıkken bu cihazda da böyle çalar
    def surgu(p, k: str, deger: int) -> None:
        p.evaluate(f"(() => {{ const r = document.querySelector('#miksart [data-mk={k}]'); r.value = {deger};"
                   " r.dispatchEvent(new Event('input', {bubbles: true})); r.dispatchEvent(new Event('change', {bubbles: true})); })()")

    b.click("#miksart [data-mk-ac]")
    b.wait_for_selector("#miksart .fp-acilir.acik [data-mk=muzik]", timeout=5000)
    surgu(b, "muzik", 50)
    surgu(b, "vokal", 30)
    a.wait_for_function("kioDebug().miks.muzik === 0.5 && kioDebug().miks.vokal === 0.3", timeout=5000)
    surgu(b, "kayit", 0)
    a.wait_for_function("kioDebug().miks.kayit === 0", timeout=5000)
    surgu(b, "kayit", 100)
    a.wait_for_function("kioDebug().miks.kayit === 1", timeout=5000)
    print("çekim miksi: Ayşe kayıtları %0 yaptı → Ali'de de %0 (0 değeri gidiyor), sonra %100")
    for p in (a, b):
        p.click("#fromstart")
    b.wait_for_function("kioDebug().music === 0.2", timeout=15000)
    a.wait_for_function("kioDebug().music === 0.5", timeout=5000)
    print("çekim miksi: Ayşe kartta müziği %50, vokali %30 yaptı (Ali'de de aynı tarif); duyulan = kişisel × genel:"
          " Ayşe %40 × %50 = %20, Ali %100 × %50 = %50")
    for p in (a, b):
        oynat(p, False)
    kisi_sesi(a, b)
    b.click("#miksart [data-mk-ac]")

    # gösterge: sol tık (basılı tutmadan) tıklanan yere sarar, öteki cihazda da
    kutu = a.locator("#seek").bounding_box()
    hedef = a.evaluate("+document.querySelector('#seek').max") * 0.3
    a.mouse.click(kutu["x"] + kutu["width"] * 0.3, kutu["y"] + kutu["height"] / 2)
    a.wait_for_function(f"Math.abs(kioDebug().vt - {hedef}) < 3", timeout=8000)
    assert abs(b.evaluate("kioDebug().vt") - hedef) > 10, "Çekim'de Ali'nin sarması Ayşe'yi de sardı"
    print(f"gösterge: tıklanan yere ({hedef:.0f} sn) sardı, yalnız Ali'de (Çekim)")
    assert a.evaluate("getComputedStyle(document.querySelector('.ptitle')).caretColor") in ("rgba(0, 0, 0, 0)", "transparent")
    # Hype'a geçiş: sohbetin altındaki kartta herkes Hazır
    hz = "document.querySelector('#hz-not').textContent"
    a.click("#hazir-btn")
    b.wait_for_function(f"{hz}.startsWith('1/2 hazır')", timeout=5000)
    assert a.evaluate("kioDebug().asama") == 0, "tek kişi hazırken Hype açıldı"
    b.click("#hazir-btn")
    a.wait_for_function("kioDebug().gecisAnim", timeout=15000)       # 2026-10-29: mikrofonlar X olur, "HYPE!"
    for p in (a, b):
        p.wait_for_function("kioDebug().asama === 1 && !document.querySelector('#hypepanel').hidden", timeout=15000)
    assert a.evaluate("getComputedStyle(document.querySelector('#tl-scroll')).display") == "none", "Hype'ta çizelge görünüyor"
    a.wait_for_function("!kioDebug().gecisAnim", timeout=3000)
    assert a.evaluate("!document.querySelector('#hz-geri').hidden"), "Hype'ta '← Çekime dön' geçiş kartında yok"
    assert not a.locator("#hypepanel .fp-ust [data-hp=geri]").count(), "'← Çekime dön' hâlâ Hype başlığında"
    assert a.locator("#podyum .pd").count() == 3 and a.evaluate("kioDebug().podyum") == [], a.evaluate("kioDebug().podyum")
    print("hype'a geçiş: Ali hazır (1/2), Ayşe de hazır → mikrofon animasyonu, ikisi de Hype bölümünde, çizelge gizli; "
          "'← Çekime dön' Devam'ın altında; podyum boş")
    for p in (a, b):                                       # Hype ortak oynatmayla başlar: baştan, duruk
        p.wait_for_function("kioDebug().vt < 1 && document.querySelector('#play').textContent === '▶'"
                            " && document.querySelector('#fromstart').textContent === 'Baştan birlikte izle'", timeout=10000)
    print("hype: ortak oynatma: ikisi de 0:00'da, duruk ('Baştan birlikte izle')")

    # Hype: video dublajla izlenir; sağ üstteki tepki o an çalan seslendirilmiş bölümün sahibine puan.
    # Çekim'deki 💬 📜 🎤 🎵 burada da (altyazı / sözler kapalı başlar, 🎤 🎵 odanın miksinden; değiştiren yalnız kendisi)
    b.wait_for_function("kioDebug().altyaziAcik === false && kioDebug().lyrics === 0", timeout=3000)
    sira = b.evaluate("[...document.querySelectorAll('#sesrow [data-ses]')].map(x => x.dataset.ses).join(',')")
    assert sira == "altyazi,sozler,vokal,muzik" and b.evaluate("getComputedStyle(document.querySelector('#sesrow')).display") != "none", sira
    assert not b.locator("#hypepanel .hp-oy, #hypepanel .hp-kanka").count(), "Hype'ta oylama kapsülü hâlâ var"
    assert b.evaluate("!document.querySelector('#miksart').hidden"), "Hype'ta 'Çıkacak videonun sesi' kartı yok"
    b.click("#sesrow [data-ses=altyazi]")
    b.wait_for_function("kioDebug().altyaziAcik === true", timeout=3000)
    b.click("#sesrow [data-ses=altyazi]")
    b.wait_for_function("kioDebug().altyaziAcik === false", timeout=3000)
    assert b.evaluate("+document.querySelector('[data-sev=muzik]').value") == 100, "Hype'ta kişisel 🎵 %100'den başlamadı"
    b.evaluate("(r => { r.value = 20; r.dispatchEvent(new Event('input', { bubbles: true })); })(document.querySelector('[data-sev=muzik]'))")
    print("hype: 💬 📜 🎤 🎵 burada da; altyazı / sözler kapalı başladı, 💬 açıp kapadı; kişisel 🎵 %100'den başladı")
    s0 = a.evaluate("parseFloat(document.querySelector('.sec.took').style.left) / kioDebug().pxs")
    sar(a, max(0, s0 - 0.6))
    a.wait_for_timeout(500)
    if a.inner_text("#play") == "▶":
        a.click("#play")
    b.wait_for_function(f"document.querySelector('#play').textContent === '❚❚' && Math.abs(kioDebug().vt - {max(0, s0 - 0.6)}) < 2", timeout=10000)
    print("hype: Ali sarıp oynattı → Ayşe'de de aynı yerden oynadı (Hype'ta oynatma ortak)")
    b.wait_for_function("kioDebug().music === 0.1", timeout=10000)
    a.wait_for_function("kioDebug().music === 0.5", timeout=5000)
    print("hype: video dublajla oynadı; Ayşe 🎵'yu kendine %20 yaptı → %20 × genel %50 = %10; Ali odanın düzeyiyle (%50)")
    b.wait_for_function("document.querySelector('#hp-simdi').textContent.includes('Ali')", timeout=10000)
    b.click("#react [data-e='🔥']")
    a.wait_for_function("document.querySelector('#toast').textContent.includes('+10 puan')", timeout=5000)
    for p in (a, b):                                       # podyum Hype puanına göre: Ali 1. sırada (ortadaki)
        p.wait_for_function("kioDebug().podyum.length === 1 && kioDebug().podyum[0] === 'Ali'"
                            " && document.querySelector('#podyum .pd.s1 .ad').textContent === 'Ali'", timeout=5000)
    if args.shots:
        b.screenshot(path=str(args.shots / "14-hype.png"))
    print("hype: Ali'nin bölümü çalarken Ayşe 🔥 attı → Ali +10, podyumda 1. sırada (iki cihazda)")
    assert "🎤" not in a.inner_text("#react"), "tepkilerde 🎤 hâlâ var"
    dosya = Path(tempfile.mkdtemp(prefix="kio-emoji-")) / "emoji.png"
    dosya.write_bytes(png(120, 60))
    b.set_input_files("#emoji-in", str(dosya))
    b.wait_for_function("!!document.querySelector('#react .ozel img')", timeout=8000)
    a.wait_for_function("kioDebug().emojiler === 1", timeout=5000)
    assert not a.locator("#react .ozel").count(), "özel emoji başkasının tepkilerinde de çıktı"
    b.click("#react .ozel")
    a.wait_for_function("!!document.querySelector('#floaters img')", timeout=5000)
    if args.shots:
        b.screenshot(path=str(args.shots / "14b-tepki.png"))
    print("tepki: 🎤 yok; Ayşe '+' ile resim yükledi → yalnız Ayşe'nin tepkilerinde; Ayşe basınca resim Ali'nin videosunda da uçtu")
    a.click("#play")
    b.wait_for_function("document.querySelector('#play').textContent === '▶'", timeout=10000)

    # İndirme'ye geçiş: herkes Devam
    a.click("#hazir-btn")
    b.wait_for_function(f"{hz}.startsWith('1/2 hazır')", timeout=5000)
    b.click("#hazir-btn")
    for p in (a, b):
        p.wait_for_function("kioDebug().asama === 2 && !!document.querySelector('#finpanel .fp-kisi')", timeout=10000)
    assert not b.locator("#finpanel .fp-dub").count(), "üstteki 🎬 Dublaj satırı hâlâ var"
    print("indirme'ye geçiş: ikisi de Devam → İndirme bölümü")
    pa = a.evaluate("kioDebug().pid")
    kisi = f"#finpanel .fp-kisi[data-kisi='{pa}']"          # her kişi ayrı kart, kendi oku
    assert b.locator("#finpanel .fp-kisi").count() == 1 and "Ali" in b.inner_text(kisi), b.inner_text("#finpanel")
    b.click(f"{kisi} [data-fp=liste]")
    b.wait_for_function(f"document.querySelector(\"{kisi} .fp-acilir.acik\") && document.querySelectorAll(\"{kisi} .fp-zaman\").length >= 1", timeout=3000)
    if args.shots:
        b.wait_for_timeout(400)
        b.screenshot(path=str(args.shots / "15-indirme.png"))
    b.click(f"{kisi} .fp-zsatir [data-fp=dinle-bolum]")   # ▶ Dinle (İndir'in solunda): yalnız bu cihazda, videoyla
    b.wait_for_function("kioDebug().mode === 'local' && kioDebug().voices >= 0", timeout=8000)
    assert a.evaluate("kioDebug().mode") == "sync", "bölüm Dinle'si öteki cihazı da çaldı"
    b.click("#local-stop")
    b.wait_for_function("kioDebug().mode === 'sync'", timeout=5000)
    b.click(f"{kisi} [data-fp=dinle-kisi]")
    b.wait_for_function("kioDebug().mode === 'local'", timeout=8000)
    b.click("#local-stop")
    print("indirme: bölümün ve kişinin ▶ Dinle'si yalnız Ayşe'nin cihazında videoyla çaldı (Vazgeç ile durdu)")

    def sure(dosya: Path) -> float:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dosya)],
                                    capture_output=True, text=True, check=True).stdout)

    d0 = Path(tempfile.mkdtemp(prefix="kio-indir-"))
    beklenen = []
    for z in b.locator(f"{kisi} .fp-zaman").all():
        m = z.inner_text().split("–")
        beklenen.append(sum(float(q) * 60 ** i for i, q in enumerate(reversed(m[1].strip().split()[0].split(":"))))
                        - sum(float(q) * 60 ** i for i, q in enumerate(reversed(m[0].strip().split(":")))))
    with b.expect_download(timeout=30000) as ind:
        b.click(f"{kisi} .fp-zsatir a")
    ind.value.save_as(d0 / "bolum.mp3")
    assert ind.value.suggested_filename.startswith("Ali-"), ind.value.suggested_filename
    assert abs(sure(d0 / "bolum.mp3") - beklenen[0]) < 0.25, (sure(d0 / "bolum.mp3"), beklenen[0])
    with b.expect_download(timeout=30000) as ind:
        b.click(f"{kisi} a[href*='indir/kisi/']")
    ind.value.save_as(d0 / "hepsi.mp3")
    hedef = sum(beklenen) + 0.5 * (len(beklenen) - 1)
    assert abs(sure(d0 / "hepsi.mp3") - hedef) < 0.3 * len(beklenen), (sure(d0 / "hepsi.mp3"), hedef)
    assert http(b.url.split("#")[0] + "indir/bolum/999999")[0] == 404
    print(f"indir: bölüm mp3'ü {sure(d0 / 'bolum.mp3'):.1f} sn (bölüm {beklenen[0]:.1f} sn), 'Hepsini indir' {sure(d0 / 'hepsi.mp3'):.1f} sn"
          f" ({len(beklenen)} bölüm birleşik, {ind.value.suggested_filename}); olmayan bölüm 404")
    with b.expect_download(timeout=120000) as indirilen:   # en alttaki tek İndir: dublajın mp3'ü (oda miksiyle)
        b.click("#finpanel [data-fp=indir]")
    indirilen.value.save_as(d0 / "final.mp3")
    raw = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(d0 / "final.mp3"), "-f", "f32le",
                          "-ac", "2", "-ar", "44100", "-"], check=True, capture_output=True).stdout
    sol = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)[:, 0]

    def genlik(hz_: float, t0: float = 0.2, t1: float = 0.9) -> float:   # ilk bölümden önce
        x = sol[int(t0 * 44100):int(t1 * 44100)]
        return 2 * abs(np.dot(x, np.exp(-2j * np.pi * hz_ * np.arange(len(x)) / 44100))) / len(x) / (0.125 * 0.7071)

    kisma = b.evaluate("kioDebug().finalKisma") or 0     # toplam tepeyi aşarsa final hepsini kısar
    k = 10 ** (kisma / 20)
    mz, vk = genlik(220) / k, genlik(880) / k
    print(f"dublajı indir: mp3 {len(sol) / 44100:.0f} sn, tepe kısması {kisma} dB; ilk bölümden önce müzik {mz:.2f}, vokal {vk:.2f} (tarif 0.50 / 0.30)")
    assert abs(mz - 0.5) < 0.06 and abs(vk - 0.3) < 0.06, (mz, vk)
    # Geri: yalnız dönen kişi döner; "Devam" ile beklemeden geri gelir
    a.click("#finpanel [data-fp=geri]")
    a.wait_for_function("kioDebug().asama === 1 && !document.querySelector('#hazirkart').hidden", timeout=5000)
    assert b.evaluate("kioDebug().asama") == 2, "Ali dönünce Ayşe de döndü"
    assert a.inner_text("#hazir-btn").startswith("Devam"), a.inner_text("#hazir-btn")
    a.click("#hazir-btn")
    a.wait_for_function("kioDebug().asama === 2", timeout=5000)
    print("geri dön: yalnız Ali Hype'a döndü (Ayşe İndirme'de kaldı); 'Devam → İndirme' ile beklemeden geri geçti")
    srt = Path(tempfile.mkdtemp(prefix="kio-srt-")) / "alt.srt"
    srt.write_text("1\n00:00:01,000 --> 00:00:03,000\nMerhaba <i>dünya</i>\n\n2\n00:00:04,000 --> 00:00:06,500\nİkinci satır\n", encoding="utf-8")
    a.click("#ayar-btn")
    a.wait_for_selector("#ayarlar [data-altyazi-yukle]", timeout=5000)
    a.set_input_files("#altyazi-in", str(srt))
    b.wait_for_function("kioDebug().alt === 2", timeout=10000)
    a.keyboard.press("Escape")
    print("altyazı: Ali çarktan .srt yükledi (2 satır) → Ayşe'de de bu videonun altyazısı oldu")
    # Hukuki Uyum K9: oda klasöründe durur, ayrı ses deposuna (bütün odalar) yazılmaz
    vid = args.video
    assert a.evaluate(f"fetch('oda-altyazi/{vid}.json').then(r => r.status)") == 200
    depo = a.evaluate(f"fetch('ses/{vid}/altyazi.json').then(r => r.ok ? r.json() : null).then(d => d && d.satirlar.length)")
    assert depo != 2, f"yüklenen altyazı ses deposuna yazıldı ({depo} satır)"   # depoda işçinin altyazısı kalır
    print(f"altyazı: yüklenen dosya yalnız bu odada (oda-altyazi/); ses deposunda işçinin altyazısı yerinde ({depo} satır)")


def mik_bilgi(c) -> None:
    """Hukuki Uyum K5: ilk kayıttan önce tek seferlik bilgi; Tamam'dan sonra bu cihazda yeniden çıkmaz."""
    # evaluate Promise'ı bekler; bilgi Tamam'a basılana dek çözülmez → sonuç pencereye yazılır, beklenmez
    c.evaluate("() => { localStorage.removeItem('kio-mik-bilgi'); window._mb = null; kioMikBilgi().then(() => { window._mb = 'tamam'; }); }")
    c.wait_for_selector(".mikbilgi .card", timeout=3000)
    assert "sunucuya yüklenir" in c.inner_text(".mikbilgi"), c.inner_text(".mikbilgi")
    c.click(".mikbilgi button")
    c.wait_for_function("window._mb === 'tamam'", timeout=3000)
    assert c.evaluate("localStorage.getItem('kio-mik-bilgi')") == "2026-12-07"
    c.evaluate("() => { kioMikBilgi(); }")
    assert c.locator(".mikbilgi").count() == 0, "mikrofon bilgisi ikinci kez çıktı"
    print("mikrofon bilgisi: ilk kayıttan önce bir kez, Tamam sonrası bu cihazda yeniden çıkmıyor")


def yanlis_kod_kilidi(base: str) -> None:
    durumlar = [http(f"{base}oda/BBBBB{c}")[0] for c in "23456789ABCD"]
    assert 429 in durumlar and set(durumlar[:durumlar.index(429)]) == {404}, durumlar   # önceki adımlar da sayıldı
    print(f"yanlış kod: {durumlar.index(429) + 1}. denemede kilit (429)")


def ayri_ses(a, b, base: str, args) -> None:
    """Ayrı ses: işçi uçları + yükleme + telefonda sessiz video, vokal kapısı."""
    assert isci_get(base, "/is?bekle=0", None)[0] == 401, "belirteçsiz işçi ucu açık"
    assert isci_get(base, "/is?bekle=0", "yanlis")[0] == 401, "yanlış belirteç kabul edildi"
    # devralma: önce Güven bağlanır (aktif), sonra Emircan başlar → Emircan devralır, iş ona gider
    assert isci_get(base, "/asama/AAAAAAAAAAA", TOKEN, "Guven", post=True)[0] == 200   # iş almadan bağlanır
    time.sleep(0.05)
    kod, j, durum = isci_get(base, "/is?bekle=2", TOKEN, "Emircan")
    assert kod == 200 and j["vid"] == args.video and durum == "aktif", f"devralan işi almadı: {kod} {j} {durum}"
    kod, j, durum = isci_get(base, "/is?bekle=0", TOKEN, "Guven")
    assert kod == 204 and durum == "beklemede", f"eski işçi beklemeye düşmedi: {kod} {durum}"
    b.wait_for_function("document.querySelector('#sesrow').textContent.includes('hazırlanıyor (Emircan)')", timeout=5000)
    print("devralma: sonra başlayan Emircan devraldı, iş ona gitti; Güven beklemede; telefonda 'hazırlanıyor (Emircan)'")
    assert isci_get(base, "/cikis", TOKEN, "Emircan", post=True)[0] == 200
    kod, _, durum = isci_get(base, "/is?bekle=0", TOKEN, "Guven")
    assert durum == "aktif", f"aktif çıkınca bekleyen devralmadı: {durum}"
    b.wait_for_function("document.querySelector('#log').textContent.includes('Sesi artık Guven hazırlıyor')", timeout=5000)
    print("devralma: Emircan kapanınca Güven hemen devraldı, odaya duyuruldu")
    d = Path(tempfile.mkdtemp(prefix="kio-ses-"))
    vokal, muzik = sahte_parcalar(d)
    subprocess.run([sys.executable, str(ROOT / "tools" / "ses_iscisi.py"), "--sunucu", base.removesuffix("/dublaj/"),
                    "--yukle", args.video, "--vokal", str(vokal), "--muzik", str(muzik)],
                   env=os.environ | {"KIO_ISCI_TOKEN": TOKEN}, check=True, cwd=ROOT)
    for p in (a, b):
        p.wait_for_function("kioDebug().stems", timeout=20000)
    print("ayrı ses: yüklendi, iki telefon da vokal + müziği çözdü")
    if args.shots:
        b.screenshot(path=str(args.shots / "4-ayri-ses.png"))
    s0 = a.evaluate("parseFloat(document.querySelector('.sec').style.left) / kioDebug().pxs")
    sar(b, max(0, s0 - 1.5))                     # Ayşe kendi cihazında
    b.wait_for_timeout(600)
    oynat(b)
    b.wait_for_function("kioDebug().stemRun && kioDebug().vol === 0 && kioDebug().vocal === 1 && kioDebug().miks.vokal === 1", timeout=10000)
    print("ayrı ses: video sessiz, ayrı ses çalıyor; kartta orijinal vokal varsayılan %100")
    assert b.evaluate("[...document.querySelectorAll('#sesrow [data-ses]')].map(x => x.dataset.ses).join(',')") == "vokal,muzik" or \
        b.evaluate("[...document.querySelectorAll('#sesrow [data-ses]')].map(x => x.dataset.ses).join(',')").endswith("vokal,muzik")
    sur_ = lambda k, v: b.evaluate(f"(r => {{ r.value = {v}; r.dispatchEvent(new Event('input', {{ bubbles: true }})); }})(document.querySelector('[data-sev={k}]'))")
    # 🎤 🎵: tıkla %0, bir daha tıkla eski düzey (sürgüyle verilen düzey korunur)
    sur_("vokal", 40)
    b.click("[data-ses=vokal]")
    b.wait_for_function("kioDebug().vokalSev === 0 && document.querySelector('[data-ses=vokal]').getAttribute('aria-pressed') === 'false'", timeout=3000)
    b.click("[data-ses=vokal]")
    b.wait_for_function("kioDebug().vokalSev === 40 && document.querySelector('[data-ses=vokal]').getAttribute('aria-pressed') === 'true'", timeout=3000)
    sur_("vokal", 100)
    b.click("[data-ses=muzik]")
    b.wait_for_function("kioDebug().music === 0 && kioDebug().muzikSev === 0", timeout=3000)
    b.click("[data-ses=muzik]")
    b.wait_for_function("kioDebug().music === 1 && kioDebug().muzikSev === 100", timeout=3000)
    print("ayrı ses: 🎤 🎵'ya tıklayınca %0, bir daha tıklayınca eski düzey (%40 korundu)")
    b.click("#miksart [data-mk-ac]")
    try:
        b.wait_for_selector("#miksart .fp-acilir.acik [data-mk=vokal]", timeout=5000)
    except Exception:
        print("TANI", b.evaluate("({kart: kioDebug().miksKart, stems: kioDebug().stems, gizli: document.querySelector('#miksart').hidden, html: document.querySelector('#miksart').innerHTML.slice(0, 600)})"))
        raise
    assert b.evaluate("+document.querySelector('#miksart [data-mk=vokal]').value") == 100, "kartta vokal %100'den başlamadı"
    kart_vokal = lambda v: b.evaluate(f"(() => {{ const r = document.querySelector('#miksart [data-mk=vokal]'); r.value = {v};"
                                      " r.dispatchEvent(new Event('input', {bubbles: true})); r.dispatchEvent(new Event('change', {bubbles: true})); })()")
    kart_vokal(0)
    a.wait_for_function("kioDebug().miks.vokal === 0", timeout=5000)
    sar(b, max(0, s0 - 1.5))                       # bölümden önce: kişisel %100 × genel %0 → duyulmaz
    try:                                           # vocal, ses çalmıyorken null (sarma anı); 0.4 sn: bölüm kenarı kapısı karışmasın
        b.wait_for_function(f"kioDebug().stemRun && kioDebug().vt < {s0 - 0.4} && kioDebug().vocal === 0", timeout=5000)
    except Exception:
        print("TANI", s0, b.evaluate("({vocal: kioDebug().vocal, vt: kioDebug().vt, stemRun: kioDebug().stemRun, miks: kioDebug().miks, vokalSev: kioDebug().vokalSev})"))
        raise AssertionError("genel vokal %0 iken kişisel %100 vokali açtı") from None
    kart_vokal(100)
    a.wait_for_function("kioDebug().miks.vokal === 1", timeout=5000)
    b.click("#miksart [data-mk-ac]")
    sar(b, max(0, s0 - 1.5))                       # bölümden önceye yeniden: bölüm dışında açık, bölümde kapanır
    b.wait_for_function("kioDebug().vocal === 1", timeout=5000)
    print("ayrı ses: kişisel %100 ama kartta vokal %0 → duyulmadı; kart %100 → bölüm öncesi vokal açık")
    b.wait_for_function("kioDebug().vocal === 0 && kioDebug().voices > 0", timeout=10000)
    print("ayrı ses: seslendirilmiş bölümde vokal kapandı, kayıt çalıyor")
    b.wait_for_function("kioDebug().vocal === 1", timeout=15000)
    print("ayrı ses: bölüm bitince vokal geri geldi")
    sur_("muzik", 0)
    b.wait_for_function("kioDebug().music === 0 && document.querySelector('[data-ses=muzik]').getAttribute('aria-pressed') === 'false'", timeout=5000)
    sur_("muzik", 100)
    b.wait_for_function("kioDebug().music === 1", timeout=5000)
    print("ayrı ses: müzik sürgüsü %0 müziği kesti (düğme çizgili), %100 geri getirdi")
    oynat(b, False)
    b.wait_for_function("!kioDebug().stemRun", timeout=10000)
    print("ayrı ses: durdurunca ses de durdu")
    altyazi(a, b, base, args)


def altyazi(a, b, base: str, args) -> None:
    """YouTube altyazısı yerine işçi uçlarından sahte altyazı (müzik videosu sayılır)."""
    assert isci_post(base, f"/altyazi/{args.video}", {"satirlar": "x"}) == 400, "bozuk altyazı kabul edildi"
    a.fill("#link", f"https://youtu.be/{args.video}")     # ses hazır, altyazı hiç sorulmamış → yalnız altyazı işi
    a.click("#linkform button")
    kod, j, durum = isci_get(base, "/is?bekle=5", TOKEN, "Yeni")
    assert kod == 200 and j["is"] == "altyazi" and j["vid"] == args.video, f"altyazı işi gelmedi: {kod} {j} {durum}"
    satirlar = [{"s": round(i * 2 + i // 6 * 4 + 0.1, 2), "e": round(i * 2 + i // 6 * 4 + 1.9, 2), "t": f"Satır {i}"}
                for i in range(30)]          # her 6 satırda bir kıta arası
    assert isci_post(base, f"/altyazi/{args.video}", {"v": 1, "kaynak": "youtube_auto", "dil": "tr",
                                                      "muzik": True, "satirlar": satirlar}) == 200
    b.wait_for_function("kioDebug().lyrics === 30", timeout=10000)
    sec = b.evaluate("kioDebug().lyricSec")
    assert sec >= 1, "bölüm işaretli satır boyanmadı"
    print(f"altyazı: yalnız altyazı işi geldi, yüklendi; solda 30 satır söz, {sec} satır Ali'nin renginde")
    sira = b.evaluate("[...document.querySelectorAll('#sesrow [data-ses]')].map(x => x.dataset.ses).join(',')")
    assert sira == "altyazi,sozler,vokal,muzik", sira
    print("çekim: 💬 📜 solda, 🎤 🎵 sağda")
    sar(b, 10.6)
    b.wait_for_function("kioDebug().sub === 'Satır 5'", timeout=10000)
    print("altyazı: 0:10.6'da ekranda 'Satır 5'")
    b.click("[data-ses=altyazi]")
    b.wait_for_function("kioDebug().sub === null", timeout=5000)
    b.click("[data-ses=altyazi]")
    b.wait_for_function("kioDebug().sub === 'Satır 5'", timeout=5000)
    print("altyazı: 'Altyazıyı kapat' gizledi, 'Altyazıyı aç' geri getirdi")
    sol = "parseFloat(getComputedStyle(document.querySelector('#s-room')).gridTemplateColumns)"
    b.click("[data-ses=sozler]")                         # bu cihaz: yalnız Ayşe'de kapanır
    genislik = [b.evaluate(sol)]
    for _ in range(5):
        b.wait_for_timeout(90)
        genislik.append(b.evaluate(sol))
    b.wait_for_function("kioDebug().lyrics === 0", timeout=8000)
    a.wait_for_timeout(600)
    assert a.evaluate("kioDebug().lyrics") == 30, "📜 öteki telefonda da sözleri kapattı (kişisel olmalı)"
    ara = [g for g in genislik if 231 < g < 299]
    assert ara, f"sütunlar akarak değişmedi: {genislik}"
    print("sözler: sol sütun akarak daraldı: " + " → ".join(f"{g:.0f}" for g in genislik) + " px")
    b.click("[data-ses=sozler]")
    b.wait_for_function("kioDebug().lyrics === 30 && kioDebug().sozPref === 'goster'", timeout=8000)
    print("sözler: 📜 yalnız Ayşe'de paneli kapattı (Ali'de açık kaldı), tekrar basınca açtı")
    ayarlar(a, b, args)


def kisi_sesi(a, b) -> None:
    """Kart açıkken (Çekim): kişi sürgüsü (oda) Ali'nin kayıtlarını iki cihazda da %50 yapar; kişisel susturma (oyuncu
    listesi) ve 'Başkalarının kayıtlarını duy: Hayır' kart açık da olsa geçerli."""
    pa = a.evaluate("kioDebug().pid")
    s0 = a.evaluate(f"parseFloat(document.querySelector(\".lane[data-pid='{pa}'] .sec.took\").style.left) / kioDebug().pxs")

    def calsin() -> None:   # Çekim: iki cihaz da kendisi sarıp oynatır
        for p in (a, b):
            oynat(p, False)
            sar(p, max(0, s0 - 0.5))
        for p in (a, b):
            p.wait_for_function(f"Math.abs(kioDebug().vt - {max(0, s0 - 0.5)}) < 0.4", timeout=8000)
        for p in (a, b):
            oynat(p)

    def durdur() -> None:
        for p in (a, b):
            oynat(p, False)

    def kisisel(deger: int) -> None:
        b.evaluate(f"(r => {{ r.value = {deger}; r.dispatchEvent(new Event('input', {{ bubbles: true }})); }})"
                   f"(document.querySelector(\"[data-pvin='{pa}']\"))")

    kisisel(100)
    b.evaluate(f"(r => {{ r.value = 50; r.dispatchEvent(new Event('input', {{bubbles: true}})); r.dispatchEvent(new Event('change', {{bubbles: true}})); }})"
               f"(document.querySelector(\"#miksart [data-mk=kisi][data-p='{pa}']\"))")
    a.wait_for_function(f"kioDebug().miks.kisi['{pa}'] === 0.5", timeout=5000)
    calsin()
    for p in (a, b):
        try:
            p.wait_for_function("kioDebug().voices > 0 && kioDebug().gains.some(g => Math.abs(g - 0.5) < 0.05)", timeout=10000)
        except Exception:
            tani = "({vt: kioDebug().vt, voices: kioDebug().voices, gains: kioDebug().gains, miks: kioDebug().miks, pvol: kioDebug().pvol, kvol: kioDebug().kvol, kayitDuy: kioDebug().kayitDuy, asama: kioDebug().asama, mode: kioDebug().mode})"
            print("TANI s0", s0, "Ali", a.evaluate(tani), "Ayşe", b.evaluate(tani))
            raise
    print("kişi sesi: kartta Ali %50 → Çekim'de iki cihazda da Ali'nin kaydı %50 (mikrofon düzeyi gibi, herkeste)")
    kisisel(0)
    calsin()                                     # bölüm kısa olabilir (⏹ Durdur ile 1.4 sn): susturmayı çalarken ölç
    try:
        a.wait_for_function("kioDebug().gains.some(g => Math.abs(g - 0.5) < 0.05)", timeout=10000)   # bölüm çalıyor
        b.wait_for_function("kioDebug().gains.every(g => g < 0.02)", timeout=3000)    # Ayşe'de sessiz (ses yok ya da 0)
    except Exception:
        tani = "({vt: kioDebug().vt, voices: kioDebug().voices, gains: kioDebug().gains, pvol: kioDebug().pvol, mode: kioDebug().mode})"
        print("TANI susturma s0", s0, "Ali", a.evaluate(tani), "Ayşe", b.evaluate(tani))
        raise
    print("kişi sesi: Ayşe oyuncu listesinden Ali'yi susturdu → kart açık da olsa Ayşe'de sessiz, Ali'de %50")
    kisisel(100)
    durdur()
    b.click("#ayar-btn")
    b.click("#ayarlar [data-ayar=kayit_duy][data-v=false]")
    b.wait_for_function("kioDebug().kayitDuy === false", timeout=5000)
    b.keyboard.press("Escape")
    calsin()
    a.wait_for_function("kioDebug().voices > 0", timeout=10000)
    assert b.evaluate("kioDebug().voices") == 0, "kart açıkken 'Başkalarının kayıtlarını duy: Hayır' çalışmadı"
    print("kişi sesi: kart açıkken 'Başkalarının kayıtlarını duy: Hayır' → Ayşe Ali'nin kaydını duymadı")
    durdur()
    b.click("#ayar-btn")
    b.click("#ayarlar [data-ayar=kayit_duy][data-v=true]")
    b.wait_for_function("kioDebug().kayitDuy === true", timeout=5000)
    b.keyboard.press("Escape")
    b.evaluate(f"(r => {{ r.value = 100; r.dispatchEvent(new Event('input', {{bubbles: true}})); r.dispatchEvent(new Event('change', {{bubbles: true}})); }})"
               f"(document.querySelector(\"#miksart [data-mk=kisi][data-p='{pa}']\"))")
    a.wait_for_function(f"kioDebug().miks.kisi['{pa}'] === 1", timeout=5000)


def ayarlar(a, b, args) -> None:
    """Çark: oda ayarı 'Başkalarının kayıtlarını duy' ve Türkçe harf yaması."""
    yuklu = b.evaluate("document.fonts.load('17px \"KIO TR\"', 'şğİ').then(f => f.length)")
    assert yuklu >= 1, "Türkçe harf yaması (KIO TR) yüklenmedi"
    print("yazı tipi: ş ğ İ için KIO TR yaması yüklendi")
    a.click("#ayar-btn")
    a.wait_for_selector("#ayarlar:not([hidden]) [data-ayar=kayit_duy]")
    if args.shots:
        a.wait_for_timeout(400)
        a.screenshot(path=str(args.shots / "6-ayarlar.png"))
    a.click("#ayarlar [data-ayar=kayit_duy][data-v=false]")
    b.wait_for_function("kioDebug().kayitDuy === false", timeout=5000)
    s0 = a.evaluate("parseFloat(document.querySelector('.sec').style.left) / kioDebug().pxs")
    a.keyboard.press("Escape")
    a.wait_for_selector("#ayarlar", state="hidden", timeout=3000)
    sar(b, max(0, s0 - 0.8))
    b.wait_for_timeout(500)
    oynat(b)
    b.wait_for_function(f"kioDebug().vt > {s0 + 1.0}", timeout=10000)
    assert b.evaluate("kioDebug().voices") == 0, "ayar kapalıyken başkasının kaydı çaldı"
    print("ayarlar: 'Başkalarının kayıtlarını duy: Hayır' → öteki telefon Ali'nin kaydını çalmadı")
    oynat(b, False)
    a.wait_for_timeout(800)
    if args.shots:
        a.screenshot(path=str(args.shots / "7-durdu.png"))
    a.click("#ayar-btn")
    a.click("#ayarlar [data-ayar=kayit_duy][data-v=true]")
    b.wait_for_function("kioDebug().kayitDuy === true", timeout=5000)
    a.click("#ayar-btn")
    a.wait_for_selector("#ayarlar", state="hidden", timeout=3000)
    print("ayarlar: 'Evet' ile geri açıldı, çark kapandı")
    if args.shots:
        b.screenshot(path=str(args.shots / "5-altyazi.png"))
    tasima_geri(a, b, args)


def tasima_geri(a, b, args) -> None:
    """Bölümü yukarı / aşağı sürükleyip başka kişiye taşıma, oda izni, Ctrl+Z ile geri alma, panelde 'Sil'."""
    pa, pb = a.evaluate("kioDebug().pid"), b.evaluate("kioDebug().pid")
    sid = a.evaluate("document.querySelector('.sec.took').dataset.id")
    if a.inner_text("#play") != "▶":
        a.click("#play")
    sahip = f"(document.querySelector(\".sec[data-id='{sid}']\") || {{closest: () => null}}).closest('.lane')?.dataset.pid"

    def surukle(hedef: str) -> None:
        k = a.locator(f".sec[data-id='{sid}']").bounding_box()
        h = a.locator(f".lane[data-pid='{hedef}']").bounding_box()
        x, y, hy = k["x"] + k["width"] / 2, k["y"] + k["height"] / 2, h["y"] + h["height"] / 2
        a.mouse.move(x, y)
        a.mouse.down()
        a.mouse.move(x, (y + hy) / 2, steps=4)
        a.mouse.move(x, hy, steps=4)
        a.mouse.up()

    surukle(pb)
    b.wait_for_function(f"{sahip} === '{pb}'", timeout=5000)
    print("taşıma: Ali bölümünü Ayşe'nin şeridine sürükledi, öteki telefonda Ayşe'nin oldu")
    a.keyboard.press("Control+z")
    b.wait_for_function(f"{sahip} === '{pa}'", timeout=5000)
    print("geri al: Ctrl+Z ile bölüm Ali'ye döndü")
    a.click("#ayar-btn")
    a.click("#ayarlar [data-ayar=tasima][data-v=false]")
    b.wait_for_function("kioDebug().tasima === false", timeout=5000)
    a.keyboard.press("Escape")
    a.wait_for_selector("#ayarlar", state="hidden", timeout=3000)
    surukle(pb)
    a.wait_for_timeout(800)
    assert b.evaluate(sahip) == pa, "taşıma kapalıyken bölüm taşındı"
    print("taşıma: 'Bölüm taşıma: Hayır' iken sürüklenen bölüm yerinde kaldı")
    a.click("#ayar-btn")
    a.click("#ayarlar [data-ayar=tasima][data-v=true]")
    b.wait_for_function("kioDebug().tasima === true", timeout=5000)
    a.keyboard.press("Escape")
    a.click(f".sec[data-id='{sid}']")
    a.wait_for_selector("#secpanel:not([hidden]) [data-a=del]")
    assert a.evaluate("[...document.querySelector('#secpanel [data-a=del]').parentElement.children].map(x => x.textContent).join('|')") == "Sil|Kapat"
    assert "Kimin" not in a.inner_text("#secpanel"), "panelde hâlâ 'Kimin:' var"
    assert "Kayıt kaymışsa" not in a.inner_text("#secpanel"), "panelde hâlâ 'Kayıt kaymışsa' satırı var"
    if args.shots:
        a.wait_for_timeout(450)
        a.screenshot(path=str(args.shots / "8-panel.png"))
    a.click("#secpanel [data-a=del]")
    b.wait_for_function(f"!document.querySelector(\".sec[data-id='{sid}']\")", timeout=5000)
    a.keyboard.press("Control+z")
    b.wait_for_selector(f".sec.took[data-id='{sid}']", timeout=5000)
    durum = a.evaluate("Promise.all(kioDebug().takes.map(u => fetch(u).then(r => r.status)))")
    assert durum and all(s == 200 for s in durum), durum
    print("panel: 'Sil' Kapat'ın solunda, 'Kimin:' yok; silinen bölüm Ctrl+Z ile kaydıyla geri geldi")
    b.click(f".sec[data-id='{sid}']")                     # Ayşe, Ali'nin bölümünü açar
    b.wait_for_selector("#secpanel:not([hidden]) [data-a=listen]")
    assert "seslendirir" not in b.inner_text("#secpanel"), "'Bu bölümü … seslendirir' hâlâ var"
    b.click("#secpanel [data-a=close]")
    # uzatma: sağ kenarın 7 px dışından tutup 1.5 sn sağa çek
    pxs = a.evaluate("kioDebug().pxs")
    genislik = f"parseFloat(document.querySelector(\".sec[data-id='{sid}']\").style.width)"
    w0 = b.evaluate(genislik)
    # 2026-10-29: kayıt bölüm sonunda kendiliğinden durduğu için kırmızı çizgi tam bölümün sağ kenarında kalıyor ve kenarı
    # tutmayı o yakalıyor; önce çizgi başka yere (cetvelde 25. sn), bölüm de çizelgenin görünen alanının ortasına
    r = a.locator("#ruler").bounding_box()
    a.mouse.click(r["x"] + 25 * pxs, r["y"] + r["height"] / 2)   # cetvel kayan içeriğin parçası: x zaten kaydırmayı içerir
    a.wait_for_timeout(300)
    a.evaluate(f"document.querySelector(\".sec[data-id='{sid}']\").scrollIntoView({{inline: 'center', block: 'nearest'}})")
    a.wait_for_timeout(200)
    k = a.locator(f".sec[data-id='{sid}']").bounding_box()
    x, y = k["x"] + k["width"] + 7, k["y"] + k["height"] / 2
    a.mouse.move(x, y)
    assert a.evaluate("document.querySelector('#lanes').classList.contains('kenarda')"), "kenarda imleç ↔ olmadı"
    a.mouse.down()
    a.mouse.move(x + 1.5 * pxs, y, steps=5)
    a.mouse.up()
    b.wait_for_function(f"Math.abs({genislik} - {w0 + 1.5 * pxs}) < {0.3 * pxs}", timeout=5000)
    a.keyboard.press("Control+z")
    b.wait_for_function(f"Math.abs({genislik} - {w0}) < 1", timeout=5000)
    print("kenar: sağ kenarın 7 px dışından tutunca bölüm 1.5 sn uzadı (imleç ↔), Ctrl+Z ile geri")
    izinler_ileri(a, b, args, sid)
    kisayollar(a, b, args, sid)


def izinler_ileri(a, b, args, sid: str) -> None:
    """Çark → İzinler (Hayır: yalnız başkasının bölümünde yasak), Ctrl+Y ileri alma, kırmızı çizgiyi her yerinden sürükleme."""
    pa, pb = a.evaluate("kioDebug().pid"), b.evaluate("kioDebug().pid")
    sec = f".sec[data-id='{sid}']"
    sol = f"parseFloat(document.querySelector(\"{sec}\").style.left)"
    gen = f"parseFloat(document.querySelector(\"{sec}\").style.width)"
    sayi = "document.querySelectorAll('.sec').length"
    toast = "document.querySelector('#toast').textContent"
    pxs = a.evaluate("kioDebug().pxs")
    for p in (a, b):
        p.evaluate("document.querySelector('#tl-scroll').scrollLeft = 0")
    if a.inner_text("#play") != "▶":
        a.click("#play")

    def izin(k: str, deger: bool) -> None:
        a.click("#ayar-btn")
        a.click(f"#ayarlar [data-ayar={k}][data-v={'true' if deger else 'false'}]")
        b.wait_for_function(f"kioDebug().izinler.{k} === {'true' if deger else 'false'}", timeout=5000)
        a.keyboard.press("Escape")
        a.wait_for_selector("#ayarlar", state="hidden", timeout=3000)

    def surukle(p, x: float, y: float, dx: float) -> None:
        p.mouse.move(x, y); p.mouse.down(); p.mouse.move(x + dx, y, steps=5); p.mouse.up()

    def bos_yer(p, pid: str) -> tuple[float, float]:   # şeridin, bütün bölümlerin sağındaki boş yeri
        m = p.evaluate("Math.max(...[...document.querySelectorAll('.sec')].map(n => parseFloat(n.style.left) + parseFloat(n.style.width)))")
        p.evaluate(f"document.querySelector('#tl-scroll').scrollLeft = {max(0, m - 150)}")
        tl, ln = p.locator("#tl").bounding_box(), p.locator(f".lane[data-pid='{pid}']").bounding_box()
        return tl["x"] + m + pxs, ln["y"] + ln["height"] / 2

    # ↔️ Zamanda kaydırma: Hayır → Ayşe, Ali'nin bölümünü kaydıramaz, uzatamaz; Ali kendi bölümünü kaydırır
    izin("kaydirma", False)
    x0, w0 = a.evaluate(sol), a.evaluate(gen)
    k = b.locator(sec).bounding_box()
    surukle(b, k["x"] + k["width"] / 2, k["y"] + k["height"] / 2, 1.5 * pxs)
    b.wait_for_function(f"{toast}.includes('zamanda kaydırma kapalı')", timeout=5000)
    surukle(b, k["x"] + k["width"] + 5, k["y"] + k["height"] / 2, 1.5 * pxs)
    a.wait_for_timeout(800)
    assert abs(a.evaluate(sol) - x0) < 1 and abs(a.evaluate(gen) - w0) < 1, "izin kapalıyken başkasının bölümü kaydı / uzadı"
    k = a.locator(sec).bounding_box()
    surukle(a, k["x"] + k["width"] / 2, k["y"] + k["height"] / 2, 1.5 * pxs)
    b.wait_for_function(f"Math.abs({sol} - {x0 + 1.5 * pxs}) < {0.3 * pxs}", timeout=5000)
    print("izin: 'Zamanda kaydırma: Hayır' → Ayşe Ali'nin bölümünü kaydıramadı / uzatamadı (uyarı), Ali kendi bölümünü kaydırdı")
    # Ctrl+Z / Ctrl+Y (kayıtlı bölüm: kaydı da kayar)
    v1 = b.evaluate(f"kioDebug().vt0['{sid}']")
    a.keyboard.press("Control+z")
    b.wait_for_function(f"Math.abs({sol} - {x0}) < 1", timeout=5000)
    a.keyboard.press("Control+y")
    b.wait_for_function(f"Math.abs({sol} - {x0 + 1.5 * pxs}) < {0.3 * pxs} && Math.abs(kioDebug().vt0['{sid}'] - {v1}) < 0.01", timeout=5000)
    a.click("#geri-al")
    b.wait_for_function(f"Math.abs({sol} - {x0}) < 1", timeout=5000)
    a.click("#ileri-al")
    b.wait_for_function(f"Math.abs({sol} - {x0 + 1.5 * pxs}) < {0.3 * pxs}", timeout=5000)
    a.keyboard.press("Control+z")
    b.wait_for_function(f"Math.abs({sol} - {x0}) < 1", timeout=5000)
    a.keyboard.press("Control+Shift+z")
    b.wait_for_function(f"Math.abs({sol} - {x0 + 1.5 * pxs}) < {0.3 * pxs}", timeout=5000)
    a.keyboard.press("Control+z")
    b.wait_for_function(f"Math.abs({sol} - {x0}) < 1 && Math.abs({gen} - {w0}) < 1", timeout=5000)
    a.keyboard.press("Control+y"); a.wait_for_timeout(300); a.keyboard.press("Control+y")   # ikinci: ileri alınacak yok
    a.wait_for_function(f"{toast}.includes('İleri alınacak bir şey yok')", timeout=5000)
    a.keyboard.press("Control+z")
    b.wait_for_function(f"Math.abs({sol} - {x0}) < 1", timeout=5000)
    print("ileri al: Ctrl+Z kaydırmayı geri aldı, Ctrl+Y (↷ ve Ctrl+Shift+Z de) yeniden yaptı, kaydı da birlikte kaydı")
    izin("kaydirma", True)

    # 🗑️ Silme: Hayır → Ayşe Ali'nin bölümünü silemez
    izin("silme", False)
    n = a.evaluate(sayi)
    b.click(sec, force=True)   # kırmızı çizgi üstündeyse çizgi alttaki bölümü seçer
    b.wait_for_selector("#secpanel:not([hidden]) [data-a=del]")
    b.click("#secpanel [data-a=del]")
    b.wait_for_function(f"{toast}.includes('silme kapalı')", timeout=5000)
    a.wait_for_timeout(800)
    assert a.evaluate(sayi) == n, "izin kapalıyken başkasının bölümü silindi"
    b.click("#secpanel [data-a=close]")
    # taşıyıp silmek de olmaz: Ayşe, Ali'nin kayıtlı bölümünü kendi şeridine alır (kişiye taşıma açık), yine silemez
    b.evaluate("document.querySelector('#toast').textContent = ''")
    k, h = b.locator(sec).bounding_box(), b.locator(f".lane[data-pid='{pb}']").bounding_box()
    x, y, hy = k["x"] + k["width"] / 2, k["y"] + k["height"] / 2, h["y"] + h["height"] / 2
    b.mouse.move(x, y); b.mouse.down(); b.mouse.move(x, (y + hy) / 2, steps=4); b.mouse.move(x, hy, steps=4); b.mouse.up()
    sahip = f"document.querySelector(\"{sec}\").closest('.lane').dataset.pid"
    a.wait_for_function(f"{sahip} === '{pb}'", timeout=5000)
    b.click(sec, position={"x": 6, "y": 10}, force=True)   # kırmızı çizgi üstündeyse çizgi alttaki bölümü seçer
    b.wait_for_selector("#secpanel:not([hidden]) [data-a=del]")
    b.click("#secpanel [data-a=del]")
    b.wait_for_function(f"{toast}.includes('silme kapalı')", timeout=5000)
    a.wait_for_timeout(800)
    assert a.evaluate(sayi) == n, "başkasının kayıtlı bölümü kendi şeridine taşınınca silinebildi"
    b.click("#secpanel [data-a=close]")
    b.keyboard.press("Control+z")
    a.wait_for_function(f"{sahip} === '{pa}'", timeout=5000)
    print("izin: 'Silme: Hayır' → Ayşe Ali'nin bölümünü silemedi (uyarı); kendi şeridine taşıyınca da silemedi (kayıt Ali'nin)")
    izin("silme", True)

    # ➕ Oluşturma: Hayır → Ayşe Ali'nin şeridine bölüm açamaz, kendi şeridine açar; Ctrl+Z / Ctrl+Y
    izin("olusturma", False)
    x, y = bos_yer(b, pa)
    surukle(b, x, y, 2 * pxs)
    b.wait_for_function(f"{toast}.includes('bölüm açma kapalı')", timeout=5000)
    a.wait_for_timeout(800)
    assert a.evaluate(sayi) == n, "izin kapalıyken başkasının şeridine bölüm açıldı"
    x, y = bos_yer(b, pb)
    surukle(b, x, y, 2 * pxs)
    a.wait_for_function(f"{sayi} === {n + 1}", timeout=5000)
    b.keyboard.press("Control+z")
    a.wait_for_function(f"{sayi} === {n}", timeout=5000)
    b.keyboard.press("Control+y")
    a.wait_for_function(f"{sayi} === {n + 1}", timeout=5000)
    b.keyboard.press("Control+z")
    a.wait_for_function(f"{sayi} === {n}", timeout=5000)
    print("izin: 'Oluşturma: Hayır' → Ayşe Ali'nin şeridine bölüm açamadı, kendi şeridine açtı; Ctrl+Z kaldırdı, Ctrl+Y geri getirdi")
    izin("olusturma", True)
    for p in (a, b):
        p.evaluate("document.querySelector('#tl-scroll').scrollLeft = 0")

    # kırmızı çizgi: şeridin ortasından tut, sürükle → gölgesi ve zamanı görünür, yazı seçilmez; bırakınca iki cihazda da sarar
    sar(a, 2)
    a.wait_for_function("Math.abs(kioDebug().vt - 2) < 0.5", timeout=8000)
    a.wait_for_function("Math.abs(parseFloat(document.querySelector('#phd').style.left) / kioDebug().pxs - 2) < 0.2", timeout=5000)
    c, ln = a.locator("#phd").bounding_box(), a.locator("#lanes").bounding_box()
    x, y = c["x"] + c["width"] / 2 + 4, ln["y"] + ln["height"] / 2   # çizginin 4 px yanı da tutar
    a.mouse.move(x, y); a.mouse.down(); a.mouse.move(x + 6 * pxs, y + 3, steps=6)
    assert a.evaluate("kioDebug().cizgi && !!document.querySelector('#phd-golge')"), "kırmızı çizgi şeridin ortasından tutulmadı"
    assert a.evaluate("String(getSelection())") == "", "sürüklerken yazı seçildi"
    assert a.evaluate("!document.querySelector('#ghost') && !document.querySelector('#kutu')"), "çizgi sürüklenirken bölüm / kutu çizildi"
    if args.shots:
        a.screenshot(path=str(args.shots / "8b-cizgi.png"))
    a.mouse.up()
    a.wait_for_function("Math.abs(kioDebug().vt - 8) < 1.0", timeout=8000)
    assert a.evaluate("!document.querySelector('#phd-golge') && !kioDebug().cizgi")
    ln = a.locator(f".lane[data-pid='{pb}']").bounding_box()      # alttaki (Ayşe'nin) şeritte boş yere tıklama
    a.mouse.click(ln["x"] + 3 * pxs + 4, ln["y"] + ln["height"] / 2)
    a.wait_for_function("Math.abs(kioDebug().vt - 3) < 0.6", timeout=8000)
    print("kırmızı çizgi: Ayşe'nin şeridinde boş yere tıklayınca 0:03'e geldi")
    print("kırmızı çizgi: şeridin ortasından tutulup 6 sn sürüklendi (gölgesi + zamanı, yazı seçilmedi), bırakınca 0:08'e sardı")


def kisayollar(a, b, args, sid: str) -> None:
    """Çizelgede ad yok; Ctrl+tekerlek; Delete / Backspace; '?' penceresi; oyuncu ve video sesi (bu cihaz)."""
    pa = a.evaluate("kioDebug().pid")
    assert a.evaluate("[...document.querySelectorAll('.lane-nm')].every(x => !x.textContent.trim() && x.querySelector('.av'))"), \
        "şerit başında ad var ya da portre yok"
    assert not any(n in a.inner_text("#lanes") for n in ("Ali", "Ayşe")), "bölümlerde ad yazıyor"
    print("çizelge: şerit başında yalnız portre, bölümlerde ad yok")
    p0 = a.evaluate("kioDebug().pxs")
    box = a.locator("#tl-scroll").bounding_box()
    a.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    a.keyboard.down("Control")
    a.mouse.wheel(0, -300)
    a.wait_for_timeout(300)
    p1 = a.evaluate("kioDebug().pxs")
    a.mouse.wheel(0, 300)
    a.wait_for_timeout(300)
    a.keyboard.up("Control")
    p2 = a.evaluate("kioDebug().pxs")
    assert p1 > p0 * 1.5 and abs(p2 - p0) < 0.5, f"Ctrl+tekerlek: {p0} → {p1} → {p2}"
    print(f"Ctrl+tekerlek: {p0:.1f} → {p1:.1f} → {p2:.1f} px/sn")
    secq = f".sec[data-id='{sid}']"
    for tus in ("Delete", "Backspace"):
        a.click(secq)
        a.wait_for_function(f"kioDebug().sel === {sid}", timeout=3000)
        a.keyboard.press(tus)
        b.wait_for_function(f"!document.querySelector(\"{secq}\")", timeout=5000)
        a.keyboard.press("Control+z")
        b.wait_for_selector(f".sec.took[data-id='{sid}']", timeout=5000)
    a.fill("#chat", "abc")                               # yazı kutusunda Backspace bölüm silmez
    a.click(secq)
    a.focus("#chat")
    a.keyboard.press("Backspace")
    a.wait_for_timeout(500)
    assert b.locator(secq).count() == 1 and a.input_value("#chat") == "ab", "yazı kutusunda Backspace bölüm sildi"
    a.fill("#chat", "")
    a.click("#secpanel [data-a=close]")
    print("Delete / Backspace: seçili bölüm silindi, Ctrl+Z ile geri; yazı kutusunda silmedi")
    a.click("#yardim-btn")
    a.wait_for_function("kioDebug().kisayol", timeout=3000)
    assert "Delete" in a.inner_text("#kisayollar") and "tekerlek" in a.inner_text("#kisayollar").lower()
    if args.shots:
        a.wait_for_timeout(350)                          # açılış animasyonu
        a.screenshot(path=str(args.shots / "9-kisayollar.png"))
    a.keyboard.press("Escape")
    a.wait_for_function("!kioDebug().kisayol", timeout=3000)
    a.keyboard.press("?")
    a.wait_for_function("kioDebug().kisayol", timeout=3000)
    a.mouse.click(5, 5)                                  # pencerenin dışı (açılır açılmaz)
    a.wait_for_function("!kioDebug().kisayol", timeout=3000)
    print("kısayollar: '?' düğmesi ve tuşu açtı, Esc ve dışarı tıklama kapattı")
    # Ayşe: Ali'nin kayıtlarını %50, video sesini %40 yapar (yalnız kendi cihazında)
    b.click(f"#players [data-pv='{pa}']")
    b.wait_for_selector(f"#players .pvol.acik[data-pid='{pa}']")
    b.evaluate(f"(r => {{ r.value = 50; r.dispatchEvent(new Event('input', {{ bubbles: true }})); }})"
               f"(document.querySelector(\"[data-pvin='{pa}']\"))")
    b.click("#vvol-btn")
    b.evaluate("(r => { r.value = 40; r.dispatchEvent(new Event('input', { bubbles: true })); })(document.querySelector('#vvol-in'))")
    assert b.evaluate(f"kioDebug().pvol['{pa}']") == 0.5 and b.evaluate("kioDebug().vvol") == 40
    assert a.evaluate(f"kioDebug().pvol['{pa}']") is None, "ses ayarı öteki telefona geçti"
    s0 = a.evaluate(f"parseFloat(document.querySelector(\"{secq}\").style.left) / kioDebug().pxs")
    for p in (a, b):
        oynat(p, False)
        sar(p, max(0, s0 - 0.8))
    a.wait_for_timeout(500)
    for p in (a, b):
        oynat(p)
    b.wait_for_function("kioDebug().gains.some(g => Math.abs(g - 0.5) < 0.05)", timeout=10000)
    b.wait_for_function("kioDebug().out === 0.4", timeout=5000)
    a.wait_for_function("kioDebug().voices > 0 && kioDebug().gains.every(g => g > 0.9)", timeout=5000)
    for p in (a, b):
        oynat(p, False)
    if args.shots:
        b.screenshot(path=str(args.shots / "10-ses.png"))
    print("ses: Ayşe'de Ali'nin kaydı %50, ayrı ses %40 çaldı; Ali'nin cihazında %100 (ayar cihaza özel)")
    toplu_secim(a, b, args)
    profil(a, b, args)


def toplu_secim(a, b, args) -> None:
    """Ctrl + tıkla toplu seçim: birlikte kaydırma ve silme, ikisi de tek Ctrl+Z ile geri."""
    pa = a.evaluate("kioDebug().pid")
    a.evaluate("document.querySelector('#tl-scroll').scrollLeft = 0")
    pxs = a.evaluate("kioDebug().pxs")
    once = set(a.evaluate("[...document.querySelectorAll('.sec')].map(x => x.dataset.id)"))
    for t in (12, 18):                                   # Ali iki yeni bölüm açar
        tl, lane = a.locator("#tl").bounding_box(), a.locator(f".lane[data-pid='{pa}']").bounding_box()
        x, y = tl["x"] + t * pxs, lane["y"] + lane["height"] / 2
        a.mouse.move(x, y); a.mouse.down(); a.mouse.move(x + 3 * pxs, y, steps=5); a.mouse.up()
        a.wait_for_timeout(400)
    b.wait_for_function(f"document.querySelectorAll('.sec').length === {len(once) + 2}", timeout=5000)
    yeni = sorted(set(a.evaluate("[...document.querySelectorAll('.sec')].map(x => x.dataset.id)")) - once, key=int)
    q = [f".sec[data-id='{i}']" for i in yeni]
    sol = lambda p, s: p.evaluate(f"parseFloat(document.querySelector(\"{s}\").style.left)")
    a.click(q[0])
    a.click(q[1], modifiers=["Control"])
    assert sorted(map(str, a.evaluate("kioDebug().secili"))) == sorted(yeni), a.evaluate("kioDebug().secili")
    a.wait_for_selector("#secpanel:not([hidden])")
    assert "2 bölüm seçili" in a.inner_text("#secpanel"), a.inner_text("#secpanel")
    if args.shots:
        a.wait_for_timeout(450)
        a.screenshot(path=str(args.shots / "11-toplu.png"))
    l0 = [sol(b, s) for s in q]
    k = a.locator(q[0]).bounding_box()
    x, y = k["x"] + k["width"] / 2, k["y"] + k["height"] / 2
    a.mouse.move(x, y); a.mouse.down(); a.mouse.move(x + 2 * pxs, y, steps=5); a.mouse.up()
    b.wait_for_function(" && ".join(f"Math.abs(parseFloat(document.querySelector(\"{s}\").style.left) - {l + 2 * pxs}) < {0.3 * pxs}"
                                    for s, l in zip(q, l0)), timeout=5000)
    a.keyboard.press("Control+z")
    b.wait_for_function(" && ".join(f"Math.abs(parseFloat(document.querySelector(\"{s}\").style.left) - {l}) < 1"
                                    for s, l in zip(q, l0)), timeout=5000)
    print("toplu seçim: Ctrl + tıkla ile 2 bölüm, birini sürükleyince ikisi de 2 sn kaydı, tek Ctrl+Z ile ikisi de geri")
    assert sorted(map(str, a.evaluate("kioDebug().secili"))) == sorted(yeni), "kaydırınca seçim bozuldu"
    a.keyboard.press("Delete")
    b.wait_for_function(" && ".join(f"!document.querySelector(\"{s}\")" for s in q), timeout=5000)
    a.keyboard.press("Control+z")
    b.wait_for_function(" && ".join(f"!!document.querySelector(\"{s}\")" for s in q), timeout=5000)
    print("toplu seçim: Delete ikisini birden sildi, tek Ctrl+Z ikisini birden geri getirdi")
    a.click(q[0])
    a.click(q[1], modifiers=["Control"])
    a.click(q[1], modifiers=["Control"])                 # yeniden Ctrl + tıkla: seçimden çıkar
    assert list(map(str, a.evaluate("kioDebug().secili"))) == [yeni[0]], a.evaluate("kioDebug().secili")
    a.click("#secpanel [data-a=close]")
    print("toplu seçim: seçili bölüme yeniden Ctrl + tıkla seçimden çıkardı")
    # Ctrl + boş yerde sürükle: seçim kutusu iki bölümü de kapsar
    k0, k1 = a.locator(q[0]).bounding_box(), a.locator(q[1]).bounding_box()
    a.keyboard.down("Control")
    a.mouse.move(k0["x"] - 12, k0["y"] - 1)
    a.mouse.down()
    a.mouse.move(k1["x"] + k1["width"] + 12, k1["y"] + k1["height"] - 4, steps=6)
    assert a.evaluate("!!document.querySelector('#kutu')"), "seçim kutusu çizilmedi"
    if args.shots:
        a.screenshot(path=str(args.shots / "11b-kutu.png"))
    a.mouse.up()
    a.keyboard.up("Control")
    assert sorted(map(str, a.evaluate("kioDebug().secili"))) == sorted(yeni), a.evaluate("kioDebug().secili")
    assert a.evaluate("!document.querySelector('#kutu')") and "2 bölüm seçili" in a.inner_text("#secpanel")
    assert b.locator(".sec").count() == len(once) + 2, "kutu çizerken bölüm açıldı"
    a.click("#secpanel [data-a=close]")
    print("seçim kutusu: Ctrl + boş yerde sürükleyince kutu çıktı, değdiği 2 bölüm seçildi, yeni bölüm açılmadı")
    kopyala_ad(a, b, args, q, len(once) + 2)


def kopyala_ad(a, b, args, q: list[str], n: int) -> None:
    """Ctrl+C / Ctrl+V: seçili bölümler kırmızı çizgiye, aradaki boşluk korunarak; tek Ctrl+Z. Çift tıkla: bölüme ad."""
    pxs = a.evaluate("kioDebug().pxs")
    s0, s1 = (a.evaluate(f"parseFloat(document.querySelector(\"{x}\").style.left)") / pxs for x in q)
    a.evaluate("document.querySelector('#seek').value = 30; document.querySelector('#seek').dispatchEvent(new Event('change'))")
    a.wait_for_function("Math.abs(kioDebug().vt - 30) < 0.3", timeout=8000)
    a.click(q[0])
    a.click(q[1], modifiers=["Control"])
    a.keyboard.press("Control+c")
    assert a.evaluate("kioDebug().pano") == 2
    # imleç Ayşe'nin şeridinde 0:40'ta: oraya ve Ayşe'ye (kopyalananların hepsi Ali'nin)
    pb = b.evaluate("kioDebug().pid")
    # orta panel 2026-10-29'da daraldı: 0:40 görünen alanın dışında kalmasın diye çizelge 0:20'den başlasın
    a.evaluate("document.querySelector('#tl-scroll').scrollLeft = 20 * kioDebug().pxs")
    a.wait_for_timeout(150)
    tl, lane = a.locator("#tl").bounding_box(), a.locator(f".lane[data-pid='{pb}']").bounding_box()
    a.mouse.move(tl["x"] + 40 * pxs, lane["y"] + lane["height"] / 2)
    a.keyboard.press("Control+v")
    b.wait_for_function(f"document.querySelectorAll(\".lane[data-pid='{pb}'] .sec\").length === 2", timeout=5000)
    sollar = sorted(b.evaluate(f"[...document.querySelectorAll(\".lane[data-pid='{pb}'] .sec\")].map(x => parseFloat(x.style.left) / kioDebug().pxs)"))
    assert abs(sollar[0] - 40) < 0.15 and abs(sollar[1] - (40 + s1 - s0)) < 0.15, sollar
    a.keyboard.press("Control+z")
    b.wait_for_function(f"document.querySelectorAll('.sec').length === {n}", timeout=5000)
    print("kopyala: imleç Ayşe'nin şeridinde 0:40'tayken Ctrl+V → 0:40'a, Ayşe'nin şeridine; Ctrl+Z kaldırdı")
    a.mouse.move(5, 5)                                   # imleç çizelgede değil: kırmızı çizgiye (0:30)
    a.keyboard.press("Control+v")
    b.wait_for_function(f"document.querySelectorAll('.sec').length === {n + 2}", timeout=5000)
    sollar = sorted(b.evaluate("[...document.querySelectorAll('.sec')].map(x => parseFloat(x.style.left) / kioDebug().pxs)"))
    for hedef in (30, 30 + s1 - s0):
        assert any(abs(x - hedef) < 0.15 for x in sollar), f"{hedef:.1f} sn'de yapıştırılan yok: {sollar}"
    a.wait_for_function("kioDebug().secili.length === 2 && kioDebug().secili.every(i => i > 0)", timeout=3000)
    yapisan = a.evaluate("kioDebug().secili")
    assert not set(map(str, yapisan)) & set(q), "yapıştırınca eski bölümler seçili kaldı"
    print(f"kopyala: imleç çizelge dışındayken Ctrl+V kırmızı çizgiye (0:30) yapıştırdı, aradaki {s1 - s0:.1f} sn korundu, yapıştırılanlar seçili")
    a.keyboard.press("Control+z")
    b.wait_for_function(f"document.querySelectorAll('.sec').length === {n}", timeout=5000)
    print("kopyala: tek Ctrl+Z yapıştırılan 2 bölümü birlikte kaldırdı")
    a.click(q[0])                                        # Ctrl+X: kes (kopyala + sil), Ctrl+V ile başka yere
    a.click(q[1], modifiers=["Control"])
    a.keyboard.press("Control+x")
    b.wait_for_function(f"document.querySelectorAll('.sec').length === {n - 2}", timeout=5000)
    assert a.evaluate("kioDebug().pano") == 2
    a.mouse.move(5, 5)
    a.keyboard.press("Control+v")
    b.wait_for_function(f"document.querySelectorAll('.sec').length === {n}", timeout=5000)
    assert not any(b.locator(x).count() for x in q), "kesilen bölümler yerinde duruyor"
    a.keyboard.press("Control+z")                        # yapıştırmayı geri al
    b.wait_for_function(f"document.querySelectorAll('.sec').length === {n - 2}", timeout=5000)
    a.keyboard.press("Control+z")                        # kesmeyi geri al: eski yerlerine
    b.wait_for_function(" && ".join(f"!!document.querySelector(\"{x}\")" for x in q), timeout=5000)
    print("kes: Ctrl+X 2 bölümü kaldırdı, Ctrl+V 0:30'a koydu; iki Ctrl+Z ile ikisi de eski yerinde")
    a.dblclick(q[0])
    a.wait_for_function("document.activeElement && document.activeElement.classList.contains('adin')", timeout=3000)
    a.keyboard.type("Hoca'nın repliği")
    a.keyboard.press("Enter")
    lb = f"document.querySelector(\"{q[0]} .lb\").textContent"
    b.wait_for_function(f"{lb} === \"Hoca'nın repliği\"", timeout=5000)
    a.keyboard.press("Control+z")
    b.wait_for_function(f"{lb} === ''", timeout=5000)
    a.dblclick(q[0])
    a.keyboard.type("Hoca'nın repliği")
    a.keyboard.press("Enter")
    b.wait_for_function(f"{lb} === \"Hoca'nın repliği\"", timeout=5000)
    if args.shots:
        a.wait_for_timeout(450)
        a.screenshot(path=str(args.shots / "11c-ad.png"))
    a.click("#secpanel [data-a=close]")
    print("ad: çift tıkla → yaz → Enter, öteki telefonda kutucukta göründü; Ctrl+Z adı geri aldı")
    duzenle_kayit(a, b, args, q)


def duzenle_kayit(a, b, args, q: list[str]) -> None:
    """Kayıtlı bölüm taşınınca kaydı da kayar; Ctrl+T ile böl; kaydın sesi yalnız bu cihazda; ⏹ Durdur ile bölüm kısalır."""
    pxs = a.evaluate("kioDebug().pxs")
    a.evaluate("document.querySelector('#tl-scroll').scrollLeft = 0")
    sid = a.evaluate("document.querySelector('.sec.took').dataset.id")
    took = f".sec[data-id='{sid}']"
    v0 = b.evaluate(f"kioDebug().vt0['{sid}']")
    k = a.locator(took).bounding_box()
    x, y = k["x"] + k["width"] / 2, k["y"] + k["height"] / 2
    a.mouse.move(x, y); a.mouse.down(); a.mouse.move(x + 1.5 * pxs, y, steps=5); a.mouse.up()
    b.wait_for_function(f"Math.abs(kioDebug().vt0['{sid}'] - {v0 + 1.5}) < 0.15", timeout=5000)
    a.keyboard.press("Control+z")
    b.wait_for_function(f"Math.abs(kioDebug().vt0['{sid}'] - {v0}) < 0.01", timeout=5000)
    print("taşıma: kayıtlı bölüm 1.5 sn kaydırılınca kaydı da kaydı (vt0 +1.5); Ctrl+Z ikisini de geri aldı")
    s0 = a.evaluate(f"parseFloat(document.querySelector(\"{took}\").style.left) / kioDebug().pxs")
    s1 = s0 + a.evaluate(f"parseFloat(document.querySelector(\"{took}\").style.width) / kioDebug().pxs")
    n = b.evaluate("document.querySelectorAll('.sec.took').length")
    a.evaluate(f"document.querySelector('#seek').value = {(s0 + s1) / 2}; document.querySelector('#seek').dispatchEvent(new Event('change'))")
    a.wait_for_function(f"Math.abs(kioDebug().vt - {(s0 + s1) / 2}) < 0.3", timeout=8000)
    a.wait_for_function(f"Math.abs(parseFloat(document.querySelector('#phd').style.left) / kioDebug().pxs - {(s0 + s1) / 2}) < 0.2", timeout=5000)
    a.mouse.click(*cizgi_ustu(a, took))                    # kırmızı çizgiye sürüklemeden tıklama altındaki bölümü seçer
    a.wait_for_function(f"kioDebug().sel === {sid}", timeout=3000)
    a.mouse.move(5, 5)
    a.keyboard.press("Control+t")
    b.wait_for_function(f"document.querySelectorAll('.sec.took').length === {n + 1}", timeout=5000)
    a.keyboard.press("Control+z")
    b.wait_for_function(f"document.querySelectorAll('.sec.took').length === {n}", timeout=5000)
    print(f"böl: Ctrl+T kayıtlı bölümü kırmızı çizgiden ({(s0 + s1) / 2:.1f} sn) ikiye böldü, iki parça da kayıtlı; Ctrl+Z birleştirdi"
          " (bölüm, üstündeki kırmızı çizgiye tıklanarak seçildi)")
    a.click(took, position={"x": 6, "y": 10})
    a.wait_for_selector("#secpanel [data-kv]", timeout=5000)
    a.evaluate(f"(r => {{ r.value = 50; r.dispatchEvent(new Event('input', {{ bubbles: true }})); }})(document.querySelector('[data-kv=\"{sid}\"]'))")
    assert a.evaluate(f"kioDebug().kvol['{sid}']") == 0.5 and b.evaluate(f"kioDebug().kvol['{sid}']") is None
    a.evaluate(f"(r => {{ r.value = 100; r.dispatchEvent(new Event('input', {{ bubbles: true }})); }})(document.querySelector('[data-kv=\"{sid}\"]'))")
    a.click("#secpanel [data-a=close]")
    print("kayıt sesi: Ali panelden bu kaydı %50 yaptı, yalnız kendinde (Ayşe'de yok)")
    # Gürültü engelleme (çark → Bu cihaz): RNNoise dosyaları sunucudan, Ali bu kaydı RNNoise ile alır
    oda = a.url.split("#")[0]
    for ad, tur in (("workletProcessor.js", "javascript"), ("rnnoise_simd.wasm", "application/wasm"), ("rnnoise.wasm", "application/wasm")):
        with urllib.request.urlopen(oda + "rnnoise/" + ad, timeout=10) as r:
            assert r.status == 200 and tur in r.headers["Content-Type"], (ad, r.headers["Content-Type"])
    assert http(oda + "rnnoise/baska.js")[0] == 404
    a.click("#ayar-btn")
    a.click("#ayarlar [data-ayar=gurultu][data-v=rnnoise]")
    a.wait_for_function("kioDebug().gurultu === 'rnnoise'", timeout=3000)
    a.keyboard.press("Escape")
    # ⏹ Durdur: Ali q[0]'ı (3 sn) kaydeder, 1.3 sn sonra durdurur → bölüm kısalır
    q0 = q[0]
    t0 = a.evaluate(f"parseFloat(document.querySelector(\"{q0}\").style.left) / kioDebug().pxs")
    a.click(q0)
    a.wait_for_selector("#secpanel [data-a=rec]", timeout=5000)
    a.click("#secpanel [data-a=rec]")
    a.wait_for_selector("#local-dur:not([hidden])", timeout=10000)
    a.wait_for_function(f"kioDebug().vt > {t0 + 1.3}", timeout=15000)
    assert a.evaluate("kioDebug().rnnoise && kioDebug().mic"), "kayıt RNNoise zinciriyle alınmıyor"
    if a.evaluate("kioDebug().stems && kioDebug().miks.vokal > 0"):   # 2026-10-29: kaydettiğin bölümde orijinal vokal kısılmaz
        assert a.evaluate("kioDebug().vocal") > 0, f"kayıt sırasında kendi bölümünde vokal kısıldı: {a.evaluate('kioDebug().vocal')}"
        print(f"kayıt: kendi bölümünde orijinal vokal duyuluyor (%{round(a.evaluate('kioDebug().vocal') * 100)}), ona uyarak kaydedilir")
    a.click("#local-dur")
    b.wait_for_function(f"document.querySelector(\"{q0}.took\") && parseFloat(document.querySelector(\"{q0}\").style.width) / kioDebug().pxs < 2.4", timeout=40000)
    a.wait_for_function("!kioDebug().mic && !kioDebug().rnnoise && kioDebug().mode === 'sync'", timeout=10000)
    sure = b.evaluate(f"parseFloat(document.querySelector(\"{q0}\").style.width) / kioDebug().pxs")
    print(f"durdur: Ali 3 sn'lik bölümü RNNoise ile kaydederken ⏹ Durdur'a bastı → bölüm {sure:.1f} sn'ye kısaldı, kayıt yüklendi,"
          " mikrofon ve RNNoise zinciri bırakıldı; RNNoise dosyaları sunucudan doğru türle (başka dosya 404)")
    # kayıt da geri alınır: Ctrl+Z kaydı kaldırır, Ctrl+Y aynı kaydı geri getirir (yeniden kaydetmek eskisini silmez)
    url = a.evaluate("kioDebug().takes.slice()")
    a.keyboard.press("Control+z")
    b.wait_for_function(f"!document.querySelector(\"{q0}.took\")", timeout=5000)
    a.keyboard.press("Control+y")
    b.wait_for_function(f"!!document.querySelector(\"{q0}.took\")", timeout=5000)
    try:                                         # Ali'ye yayın Ayşe'den birkaç ms sonra gelebilir: onda da bekle
        a.wait_for_function(f"JSON.stringify(kioDebug().takes.slice().sort()) === {json.dumps(json.dumps(sorted(url), separators=(',', ':')))}", timeout=5000)
    except Exception:
        raise AssertionError(f"ileri alınan kayıt aynı kayıt değil: önce {sorted(url)}, şimdi {sorted(a.evaluate('kioDebug().takes.slice()'))}")
    print("kayıt: Ctrl+Z yeni kaydı kaldırdı, Ctrl+Y aynı kaydı geri getirdi")
    # başkasının bölümüne kayıt yüklenemez (sunucu denetler)
    pb, pa = b.evaluate("kioDebug().pid"), a.evaluate("kioDebug().pid")
    for kim, anahtar in ((pb, anahtari(b)), (pa, "yanlis"), (pa, "")):   # Ayşe kendi anahtarıyla; Ali'nin kimliğiyle anahtarsız
        istek = urllib.request.Request(oda + f"upload/{sid}/{kim}", data=b"sahte", method="POST",
                                       headers={"Content-Type": "audio/webm", "X-Anahtar": anahtar})
        try:
            urllib.request.urlopen(istek, timeout=10)
            raise AssertionError(f"izinsiz kayıt yüklendi ({kim[:6]})")
        except urllib.error.HTTPError as e:
            assert e.code == 403, e.code
    print("kayıt: Ayşe, Ali'nin bölümüne kayıt yükleyemedi; Ali'nin kimliğiyle anahtarsız / yanlış anahtarla da olmadı (403)")


def anahtari(p) -> str:
    """Sayfanın bu odadaki gizli oyuncu anahtarı (localStorage)."""
    return p.evaluate("(JSON.parse(localStorage.getItem('kio-dub-anahtar') || '{}'))[location.pathname.split('/o/')[1].split('/')[0]] || ''")


def cizgi_ustu(p, q: str) -> tuple[float, float]:
    """Kırmızı çizginin, q bölümünün ortasından geçtiği nokta (ekran)."""
    c, k = p.locator("#phd").bounding_box(), p.locator(q).bounding_box()
    return c["x"] + c["width"] / 2, k["y"] + k["height"] / 2


def png(w: int, h: int) -> bytes:
    """Sınama için düz renkli, yatay bir PNG (Pillow gerekmez)."""
    import struct
    import zlib
    satir = b"\x00" + bytes([230, 80, 60]) * w
    blok = lambda tur, veri: struct.pack(">I", len(veri)) + tur + veri + struct.pack(">I", zlib.crc32(tur + veri))
    return (b"\x89PNG\r\n\x1a\n" + blok(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + blok(b"IDAT", zlib.compress(satir * h)) + blok(b"IEND", b""))


def profil(a, b, args) -> None:
    """Profil fotoğrafı: odada kendi portrene tıkla → fotoğraf seç → öteki telefonda görünür; çizgi avatara dönüş."""
    base = a.url.split("#")[0]
    pb = b.evaluate("kioDebug().pid")
    istek = urllib.request.Request(f"{base}foto/{pb}", data=b"bu bir resim degil", method="POST", headers={"X-Anahtar": anahtari(b)})
    try:
        urllib.request.urlopen(istek, timeout=5)
        raise AssertionError("JPEG olmayan fotoğraf kabul edildi")
    except urllib.error.HTTPError as e:
        assert e.code == 400, e.code
    istek = urllib.request.Request(f"{base}foto/{pb}", data=b"x", method="DELETE")
    try:
        urllib.request.urlopen(istek, timeout=5)
        raise AssertionError("anahtarsız fotoğraf silindi")
    except urllib.error.HTTPError as e:
        assert e.code == 403, e.code
    resim = f"document.querySelector(\".lane[data-pid='{pb}'] .lane-nm img\")"
    hazir = f"{resim} && {resim}.complete && {resim}.naturalWidth === 128"
    a.wait_for_function(hazir, timeout=8000)             # girişte seçilen (200×300 PNG → 128 px JPEG)
    assert a.evaluate("!!document.querySelector('#players .plw img')"), "puan listesinde fotoğraf yok"
    print("profil: JPEG olmayan 400; Ayşe'nin girişte seçtiği fotoğraf Ali'de şeritte ve listede")
    b.click("#players .avsar")
    b.wait_for_function("kioDebug().profil", timeout=3000)
    b.click("#profil [data-foto=kaldir]")
    a.wait_for_function(f"!{resim}", timeout=5000)
    svg0 = a.evaluate(f"document.querySelector(\".lane[data-pid='{pb}'] .lane-nm svg\").innerHTML")
    dosya = Path(tempfile.mkdtemp(prefix="kio-foto-")) / "oda.png"
    dosya.write_bytes(png(300, 200))
    b.set_input_files("#foto-in", str(dosya))
    a.wait_for_function(hazir, timeout=8000)
    if args.shots:
        b.screenshot(path=str(args.shots / "12-profil.png"))
        a.screenshot(path=str(args.shots / "13-foto-oteki.png"))
    print("profil: odada kendi portrene tıkla → 'Çizgi avatar' kaldırdı, yeni fotoğraf seçildi, Ali'de göründü")
    b.click("#profil [data-av='1']")                     # ok: çizgi avatara döner, avatar değişir
    a.wait_for_function(f"!{resim} && document.querySelector(\".lane[data-pid='{pb}'] .lane-nm svg\").innerHTML !== {json.dumps(svg0)}",
                        timeout=5000)
    b.keyboard.press("Escape")
    b.wait_for_function("!kioDebug().profil", timeout=3000)
    print("profil: ok ile çizgi avatara dönüldü ve avatar değişti (Ali'de de), Esc kapattı")


if __name__ == "__main__":
    main()
