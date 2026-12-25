"""Masaüstü uygulamasının yerel Python işlemi (app/py/kio_app) sınaması. Ağ gerekmez, GPU gerekmez.

    python tools/test_uygulama.py            # uç (HTTP) + sözler
    python tools/test_uygulama.py --arayuz   # ayrıca Electron ekranı (Playwright, app/test/arayuz.test.js)
    python tools/test_uygulama.py --oda      # ayrıca uygulama köprüsü: yerel sunucu (KIO_P2P=1), Electron oda penceresi,
                                             # Playwright tarayıcısı P2P ile alır (app/test/oda.test.js); --yalniz-oda: yalnız bu
    python tools/test_uygulama.py --exe <KaraokeIO.exe> --arayuz --oda
                                             # paketlenmiş uygulama: uç onun Python'u, ffmpeg'i ve modeliyle; Electron
                                             # sınamaları o exe ile (PATH'te yalnız Windows klasörleri)

Uygulamanın kendi ortamını kullanır (app/.venv-app; yoksa KIO_APP_PY). Kurulum: app/py/requirements.txt.
Sınama şunlara bakar:
- belirteçsiz ve yanlış belirteçli istek 403; uç yalnız 127.0.0.1'de
- etiket, kapak, şarkı kimliği (SHA-256'nın ilk 16 hanesi), aynı dosya ikinci kez ayrılmaz
- 12 sn'lik sentetik ses CPU'da ayrılır; vokal.m4a mono, muzik.m4a stereo, süreler tutar; vokal + müzik ≈ özgün
- iptal, hata (ses yok / desteklenmeyen tür), silme
- LRC / SRT dosyasından söz, LRCLIB eşleşmesi (sahte sorguyla), Latin harfleri (Değişmez #1)
- dışa aktarma (wav, flac, m4a)
- sözleri sesten yazma (Whisper; yalnız model varsa, paketlenmiş uygulamada zorunlu; --yalniz-soz): Windows'un konuşma
  sesiyle dosyaya yazılmış üç cümle, hoparlörden çalınmaz
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
APP = KOK / "app"
PY = os.environ.get("KIO_APP_PY") or str(APP / ".venv-app" / "Scripts" / "python.exe")
KOD = APP / "py"                     # kio_app'in klasörü
ORTAK = KOK                          # kio/ ortak kodun kökü
EK_ORTAM: dict[str, str] = {}        # paketlenmiş uygulamada ffmpeg ve model yolu
EXE = sys.argv[sys.argv.index("--exe") + 1] if "--exe" in sys.argv else ""
if EXE:                              # Electron'un main.js'te verdiği ortamın aynısı (yanOrtam)
    _KAYNAK = Path(EXE).resolve().parent / "resources"
    PY, KOD, ORTAK = str(_KAYNAK / "python" / "python.exe"), _KAYNAK / "py", _KAYNAK / "ortak"
    EK_ORTAM = {"KIO_FFMPEG": str(_KAYNAK / "ffmpeg" / "ffmpeg.exe"), "TORCH_HOME": str(_KAYNAK / "modeller")}
HATALAR: list[str] = []


def bak(kosul: bool, ad: str) -> None:
    print(("  ✓ " if kosul else "  ✗ ") + ad)
    if not kosul:
        HATALAR.append(ad)


def ff(*args: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True)


def ornekler(d: Path) -> dict:
    """12 sn'lik iki tonlu ses: etiketli ve kapaklı mp3, sessiz video (ses yok), metin dosyası, LRC, SRT."""
    ff("-f", "lavfi", "-i", "sine=f=220:d=12", "-f", "lavfi", "-i", "sine=f=660:d=12",
       "-filter_complex", "[0][1]amix=inputs=2,aformat=channel_layouts=stereo", "-ar", "44100", str(d / "ham.wav"))
    ff("-f", "lavfi", "-i", "color=c=orange:s=300x300:d=1", "-frames:v", "1", str(d / "kapak.png"))
    ff("-i", str(d / "ham.wav"), "-i", str(d / "kapak.png"), "-map", "0:a", "-map", "1:v", "-c:a", "libmp3lame", "-b:a", "192k",
       "-c:v", "mjpeg", "-disposition:v", "attached_pic", "-metadata", "title=Deneme Şarkı", "-metadata", "artist=KIO Sınama",
       "-id3v2_version", "3", str(d / "sarki.mp3"))
    ff("-f", "lavfi", "-i", "color=c=blue:s=160x120:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(d / "sessiz.mp4"))
    (d / "notlar.txt").write_text("ses değil", encoding="utf-8")
    (d / "sozler.lrc").write_text("".join(f"[00:{i:02d}.00]satır {i}\n" for i in range(0, 12)), encoding="utf-8")
    (d / "sozler.srt").write_text("1\n00:00:01,000 --> 00:00:03,500\n<i>birinci</i> satır\n\n2\n00:00:04,000 --> 00:00:06,000\nikinci satır\n",
                                  encoding="utf-8")
    return {k: d / v for k, v in {"mp3": "sarki.mp3", "video": "sessiz.mp4", "txt": "notlar.txt", "lrc": "sozler.lrc", "srt": "sozler.srt"}.items()}


class Uc:
    def __init__(self, kutuphane: Path, whisper: str = "0"):
        self.belirtec = secrets.token_hex(24)
        ortam = {**os.environ, "KIO_BELIRTEC": self.belirtec, "KIO_KUTUPHANE": str(kutuphane), "KIO_ORTAK": str(ORTAK),
                 "KIO_LRCLIB": "0", "PYTHONIOENCODING": "utf-8", **EK_ORTAM}
        if whisper is not None:
            ortam["KIO_WHISPER"] = whisper
        kod = f"import sys, runpy; sys.path.insert(0, {str(KOD)!r}); runpy.run_module('kio_app', run_name='__main__')"
        self.p = subprocess.Popen([PY, "-I", "-c", kod], env=ortam, stdout=subprocess.PIPE, text=True)
        satir = self.p.stdout.readline()
        assert satir.startswith("PORT "), satir
        self.port = int(satir.split()[1])

    def istek(self, yol: str, govde=None, belirtec: str | None = None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{yol}", method="GET" if govde is None else "POST",
                                     data=None if govde is None else json.dumps(govde).encode(),
                                     headers={"X-KIO-Belirtec": self.belirtec if belirtec is None else belirtec,
                                              "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def bekle(self, kid: str, sure: float = 240) -> dict:
        son = time.time() + sure
        while time.time() < son:
            _, b = self.istek(f"/sarki/{kid}")
            if b.get("durum") in ("hazir", "hata", "iptal"):
                return b
            time.sleep(0.5)
        return b

    def kapat(self):
        self.istek("/kapat", {})
        try:
            self.p.wait(5)
        except subprocess.TimeoutExpired:
            self.p.kill()


def sure_kanal(f: Path) -> tuple[float, int]:
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=channels", "-of", "json", str(f)],
                       capture_output=True, text=True, check=True)
    d = json.loads(p.stdout)
    return float(d["format"]["duration"]), int(d["streams"][0]["channels"])


def goruntu(f: Path) -> list:
    """[kodek, en, boy, kare hızı, ses var mı]"""
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,avg_frame_rate", "-of", "json", str(f)],
                       capture_output=True, text=True)
    A = json.loads(p.stdout or "{}").get("streams") or []
    v = next((x for x in A if x["codec_type"] == "video"), None)
    return [v["codec_name"], v["width"], v["height"], round(eval(v["avg_frame_rate"])), any(x["codec_type"] == "audio" for x in A)] if v else []


def uc_sinamasi(d: Path, o: dict) -> None:
    print("Yerel uç")
    kut = d / "kutuphane"
    uc = Uc(kut)
    try:
        bak(uc.istek("/durum", belirtec="")[0] == 403, "belirteçsiz istek 403")
        bak(uc.istek("/durum", belirtec="yanlis")[0] == 403, "yanlış belirteç 403")
        k, durum = uc.istek("/durum")
        bak(k == 200 and durum["cihaz"] in ("cpu", "cuda") and Path(durum["kutuphane"]) == kut, f"durum: {durum.get('cihaz')}, torch {durum.get('torch')}")

        k, h = uc.istek("/ekle", {"yol": str(o["txt"])})
        bak(k == 400 and "desteklenmiyor" in h.get("hata", ""), "metin dosyası reddedilir")
        k, h = uc.istek("/ekle", {"yol": str(o["video"])})
        bak(k == 400 and "ses yok" in h.get("hata", ""), "sessiz video reddedilir")
        k, h = uc.istek("/ekle", {"yol": str(d / "yok.mp3")})
        bak(k == 400, "olmayan dosya 400")

        t0 = time.time()
        k, b = uc.istek("/ekle", {"yol": str(o["mp3"])})
        bak(k == 200 and len(b["id"]) == 16 and b["ad"] == "Deneme Şarkı" and b["sanatci"] == "KIO Sınama" and b["kapak"],
            f"etiketler ve kapak okundu ({b.get('ad')!r}, {b.get('sanatci')!r})")
        import hashlib
        bak(b["id"] == hashlib.sha256(o["mp3"].read_bytes()).hexdigest()[:16], "kimlik = SHA-256'nın ilk 16 hanesi")
        kid = b["id"]
        sonuc = uc.bekle(kid)
        bak(sonuc.get("durum") == "hazir", f"ayrıldı ({time.time() - t0:.1f} sn, durum {sonuc.get('durum')}, {sonuc.get('hata')})")
        k_dir = kut / kid
        for ad, kanal in (("vokal", 1), ("muzik", 2)):
            s, c = sure_kanal(k_dir / f"{ad}.m4a")
            bak(abs(s - 12) < 0.2 and c == kanal, f"{ad}.m4a {s:.2f} sn, {c} kanal")
            s, c = sure_kanal(k_dir / f"{ad}.flac")
            bak(abs(s - 12) < 0.05 and c == 2, f"{ad}.flac {s:.2f} sn, {c} kanal")
        bak((k_dir / "kapak.jpg").stat().st_size > 0, "kapak.jpg yazıldı")
        bak(not any(f.suffix in (".mp3", ".wav", ".mp4") for f in k_dir.iterdir()), "kaynak dosya kütüphaneye kopyalanmaz")

        # vokal + müzik ≈ özgün (ayırma sesi kaybetmez): flac'ları topla, özgünle karşılaştır
        def oku(f):
            p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "2", "-ar", "44100", "-"], capture_output=True, check=True)
            import array
            a = array.array("f"); a.frombytes(p.stdout); return a
        oz, vo, mu = oku(o["mp3"]), oku(k_dir / "vokal.flac"), oku(k_dir / "muzik.flac")
        n = min(len(oz), len(vo), len(mu))
        hata = sum((oz[i] - vo[i] - mu[i]) ** 2 for i in range(0, n, 7)) / max(1e-12, sum(oz[i] ** 2 for i in range(0, n, 7)))
        bak(hata < 0.01, f"vokal + müzik ≈ özgün (göreli hata {hata:.4f})")

        k, b2 = uc.istek("/ekle", {"yol": str(o["mp3"])})
        bak(k == 200 and b2["durum"] == "hazir" and b2["id"] == kid, "aynı dosya ikinci kez ayrılmaz")
        k, liste = uc.istek("/sarkilar")
        bak(k == 200 and [x["id"] for x in liste] == [kid], "kütüphane listesi")

        # başka biçimler: sesli video (sesi ayrılır, görüntüsünden sessiz 480p kopya) ve flac
        ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=50:d=8", "-f", "lavfi", "-i", "sine=f=440:d=8", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(d / "klip.mp4"))
        ff("-f", "lavfi", "-i", "sine=f=550:d=8", "-ac", "2", "-ar", "48000", "-c:a", "flac", str(d / "parca.flac"))
        for ad in ("klip.mp4", "parca.flac"):
            k, b = uc.istek("/ekle", {"yol": str(d / ad)})
            s = uc.bekle(b["id"]) if k == 200 else b
            ok = s.get("durum") == "hazir" and abs(sure_kanal(kut / b["id"] / "muzik.m4a")[0] - 8) < 0.2
            bak(ok and not any(f.suffix == ".mp4" for f in (kut / b["id"]).iterdir()), f"{ad} ayrıldı (kaynak kopyalanmaz)")
            gor = kut / b["id"] / "video.webm"
            if ad == "klip.mp4":
                bak(s.get("video") is True and goruntu(gor) == ["vp9", 854, 480, 30, False], f"görüntünün oda kopyası: {goruntu(gor)}")
                gor.unlink()                             # görüntüsü alınmadan ayrılmış eski şarkı: yeniden eklenince yalnız görüntü hazırlanır
                onceki = (kut / b["id"] / "vokal.flac").stat().st_mtime_ns
                ilk = uc.istek("/ekle", {"yol": str(d / ad)})[1]
                s = uc.bekle(b["id"])
                bak(ilk["durum"] != "hazir" and s["durum"] == "hazir" and gor.exists() and (kut / b["id"] / "vokal.flac").stat().st_mtime_ns == onceki,
                    "eski şarkı yeniden eklenince görüntüsü geldi, ses yeniden ayrılmadı")
                bak(uc.istek("/ekle", {"yol": str(d / ad)})[1]["durum"] == "hazir", "görüntüsü olan şarkı yeniden işlenmez")
            else:
                bak(not gor.exists() and not s.get("video"), "ses dosyasında görüntü yok")
            uc.istek("/sil", {"id": b["id"]})

        k, b = uc.istek("/soz", {"id": kid, "yol": str(o["lrc"])})
        sz = json.loads((k_dir / "soz.json").read_text(encoding="utf-8"))
        bak(k == 200 and b["soz"] == "dosya" and len(sz["satirlar"]) == 12 and sz["satirlar"][3]["t"] == "satır 3", "LRC dosyasından söz")
        k, b = uc.istek("/soz", {"id": kid, "yol": str(o["srt"])})
        sz = json.loads((k_dir / "soz.json").read_text(encoding="utf-8"))
        bak(k == 200 and [x["t"] for x in sz["satirlar"]] == ["birinci satır", "ikinci satır"], "SRT dosyasından söz (biçim atılır)")
        k, h = uc.istek("/soz", {"id": kid, "yol": str(o["txt"])})
        bak(k == 400, "zamanlı satırı olmayan söz dosyası 400")
        k, b = uc.istek("/soz-sil", {"id": kid})
        bak(k == 200 and b["soz"] is None and not (k_dir / "soz.json").exists(), "sözler kaldırılır")

        for bicim in ("wav", "flac", "m4a"):
            k, v = uc.istek("/disa", {"id": kid, "klasor": str(d / "disa"), "bicim": bicim})
            ok = k == 200 and len(v["dosyalar"]) == 2 and all(Path(f).exists() and abs(sure_kanal(Path(f))[0] - 12) < 0.2 for f in v["dosyalar"])
            bak(ok, f"dışa aktarma {bicim}: {[Path(f).name for f in v.get('dosyalar', [])]}")
        k, h = uc.istek("/disa", {"id": kid, "klasor": str(d / "disa"), "bicim": "exe"})
        bak(k == 400, "bilinmeyen biçim 400")
        bak(uc.istek("/sarki/../../etc")[0] == 404 and uc.istek("/sil", {"id": "../x"})[0] == 404, "kimlik biçimi denetlenir")

        # iptal: 60 sn'lik dosya ekle, ayrılırken iptal et
        ff("-f", "lavfi", "-i", "sine=f=330:d=60", "-ac", "2", "-ar", "44100", str(d / "uzun.wav"))
        k, b = uc.istek("/ekle", {"yol": str(d / "uzun.wav")})
        uid = b["id"]
        son = time.time() + 90                       # ilk parça bitince yüzde ve kalan süre gelir
        ara = {}
        while time.time() < son and not (ara.get("durum") == "ayriliyor" and ara.get("yuzde")):
            time.sleep(0.2)
            ara = uc.istek(f"/sarki/{uid}")[1]
        uc.istek("/iptal", {"id": uid})
        b = uc.bekle(uid, 60)
        bak(b.get("durum") == "iptal" and not (kut / uid / "muzik.m4a").exists(),
            f"iptal (o anda %{ara.get('yuzde')}, kalan {ara.get('kalan_sn')} sn)")
        bak(ara.get("kalan_sn") is not None, "ayrılırken kalan süre bildirilir")
        k, _ = uc.istek("/sil", {"id": uid})
        bak(k == 200 and not (kut / uid).exists(), "silme")
    finally:
        uc.kapat()
    bak(uc.p.poll() is not None, "uç /kapat ile kapanır")


SOZ_KODU = r"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, sys.argv[1])
from kio_app import soz
lrc = "".join(f"[00:{i:02d}.00]line {i}\n" for i in range(0, 50, 5))
def sahte(yol, **p):
    if yol == "get":
        return {"syncedLyrics": lrc, "duration": 61} if p["track_name"] == "Tam" else None
    return [{"syncedLyrics": lrc, "duration": 90}, {"syncedLyrics": lrc, "duration": 59.5}]
out = {
  "tam": bool(soz.lrclib("A", "Tam", 60, sorgu=sahte)),
  "arama": bool(soz.lrclib("A", "Baska", 60, sorgu=sahte)),
  "sure_tutmaz": soz.lrclib("A", "Baska", 200, sorgu=sahte) is None,
  "etiketsiz": soz.lrclib("", "Tam", 60, sorgu=sahte) is None,
  "kisa": soz.lrclib("A", "Tam", 60, sorgu=lambda y, **p: {"syncedLyrics": "[00:01.00]probe", "duration": 60} if y == "get"
                     else [{"syncedLyrics": "[00:01.00]probe", "duration": 60}]) is None,
  "bozuk_cevap": soz.lrclib("A", "Baska", 60, sorgu=lambda y, **p: None if y == "get" else {"hata": 1}) is None,
}
d = soz.latinle({"satirlar": [{"s": 0, "e": 2, "t": "Привет мир"}]})
out["latin_ru"] = d["satirlar"][0]
d = soz.latinle({"satirlar": [{"s": 0, "e": 2, "t": "こんにちは世界"}]})
out["latin_ja"] = d["satirlar"][0]
print(json.dumps(out, ensure_ascii=False))
"""


def soz_sinamasi() -> None:
    print("Sözler (LRCLIB sahte sorguyla, Latin harfleri)")
    p = subprocess.run([PY, "-I", "-c", SOZ_KODU, str(KOD)], capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "KIO_ORTAK": str(ORTAK), "PYTHONIOENCODING": "utf-8"})
    if p.returncode:
        bak(False, "söz kodu çalıştı: " + p.stderr[-400:])
        return
    o = json.loads(p.stdout.strip().splitlines()[-1])
    bak(o["tam"], "LRCLIB 'get' eşleşmesi (süre ±3 sn)")
    bak(o["arama"], "LRCLIB 'search': süresi en yakın kayıt")
    bak(o["sure_tutmaz"], "süre tutmazsa söz yok")
    bak(o["etiketsiz"], "etiket yoksa LRCLIB'e sorulmaz")
    bak(o["kisa"], "tek satırlık kayıt elenir")
    bak(o["bozuk_cevap"], "LRCLIB'den beklenmedik cevap çökertmez")
    bak(o["latin_ru"]["t"].isascii() and o["latin_ru"].get("o") == "Привет мир", f"Rusça Latin harfleriyle: {o['latin_ru']['t']!r}")
    bak(o["latin_ja"]["t"].isascii() and o["latin_ja"].get("o") == "こんにちは世界", f"Japonca Latin harfleriyle: {o['latin_ja']['t']!r}")


YARIS_KODU = r"""
import sys, tempfile, threading, time, json
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from kio_app.kutuphane import Kutuphane
kok = Path(tempfile.mkdtemp(prefix="kio-yaris-")); kid = "0123456789abcdef"; (kok / kid).mkdir()
K = Kutuphane(kok, lrclib=lambda *a: None, sesten=lambda *a: None)
K._bilgi_yaz(kid, id=kid, durum="hazir", ekleme=0, eklendi=1)
hata, son, sayi = [], time.time() + 60, [0, 0]
surer = lambda: time.time() < son and min(sayi) < 150 and len(hata) < 1000      # süreye değil sayıya bağlı: yoğun bilgisayarda da aynı sınama
def yazan(alan):
    n = 0
    while surer():
        n += 1
        try: K._bilgi_yaz(kid, **{alan: n}); sayi[0] += 1
        except Exception as e: hata.append(f"yazma {type(e).__name__}")
    return n
def okuyan():
    while surer():
        try:
            if len(K.liste()) != 1: hata.append("listeden kayboldu")
            sayi[1] += 1
        except Exception as e: hata.append(f"okuma {type(e).__name__}")
T = [threading.Thread(target=yazan, args=(a,)) for a in ("a", "b")] + [threading.Thread(target=okuyan) for _ in range(3)]
[t.start() for t in T]; [t.join() for t in T]
print(json.dumps({"hata": len(hata), "tur": sorted(set(hata)), "yazma": sayi[0], "okuma": sayi[1]}))
"""


def yaris_sinamasi() -> None:
    """Windows açık dosyanın üstüne yazdırmaz: ekran listeyi okurken bilgi.json yazılınca şarkı "Ayrılamadı" oluyordu (2026-12-25)."""
    p = subprocess.run([PY, "-I", "-c", YARIS_KODU, str(KOD)], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "KIO_ORTAK": str(ORTAK), **EK_ORTAM})
    o = json.loads(p.stdout.strip().splitlines()[-1]) if p.returncode == 0 else {"hata": p.stderr[-300:]}
    bak(o["hata"] == 0 and o["yazma"] >= 150 and o["okuma"] >= 150, f"şarkı bilgisi aynı anda yazılıp okunabiliyor {o}")


KONUSMA = ("The sun is shining over the river. We are walking home together. Tomorrow we will sing another song.",
           ("sun", "river", "walking", "home", "tomorrow", "sing", "song"))


def sesten_sinamasi(d: Path) -> None:
    print("Sözleri sesten yazma (Whisper)")
    kut = d / "kutuphane-soz"
    uc = Uc(kut, whisper=None)
    try:
        if not uc.istek("/durum")[1].get("sesten"):
            return bak(not EXE, "model yok, atlandı" if not EXE else "pakette Whisper modeli yok")
        ses = d / "konusma.wav"
        subprocess.run(["powershell", "-NoProfile", "-Command", "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                        f"$s.SelectVoiceByHints('NotSet', 'NotSet', 0, 'en-US'); $s.SetOutputToWaveFile('{ses}'); $s.Speak('{KONUSMA[0]}'); $s.Dispose()"], check=True)
        t0 = time.time()
        kid = uc.istek("/ekle", {"yol": str(ses)})[1]["id"]
        b = uc.bekle(kid, 150)
        yol = kut / kid / "soz.json"
        L = json.loads(yol.read_text(encoding="utf-8"))["satirlar"] if yol.exists() else []
        metin = " ".join(x["t"] for x in L).lower()
        var = [k for k in KONUSMA[1] if k in metin]
        bak(b["durum"] == "hazir" and b["soz"] == "whisper" and len(var) >= 5, f"etiketsiz dosyanın sözleri sesinden yazıldı ({time.time() - t0:.0f} sn, {len(var)}/{len(KONUSMA[1])} kelime, {len(L)} satır)")
        sure = b["sure"]
        bak(bool(L) and all(0 <= x["s"] < x["e"] <= sure + 0.5 for x in L), "satır zamanları şarkının içinde")
        uc.istek("/soz-sil", {"id": kid})
        ilk = uc.istek("/soz-sesten", {"id": kid})[1]["durum"]
        time.sleep(1.5)
        t0 = time.time()
        uc.istek("/iptal", {"id": kid})
        b = uc.bekle(kid, 30)
        bak(ilk != "hazir" and b["durum"] == "hazir" and not b.get("soz") and time.time() - t0 < 5 and (kut / kid / "vokal.m4a").exists(),
            f"yazarken iptal: şarkı hazır kaldı, sözsüz ({time.time() - t0:.1f} sn)")
    finally:
        uc.kapat()
    r = subprocess.run(["node", "test/soz.test.js", str(kut)], cwd=APP, env={**os.environ, **exe_ortam()})
    bak(r.returncode == 0, "düğme sınaması (app/test/soz.test.js)")


def kapanis_sinamasi() -> None:
    r = subprocess.run(["node", "test/kapanis.test.js"], cwd=APP, env={**os.environ, **exe_ortam()})
    bak(r.returncode == 0, "kapanış sınaması (app/test/kapanis.test.js)")


def oda_kutuphanesi(kut: Path) -> tuple[str, str]:
    """Sahte kütüphane: 20 sn'lik hazır şarkı (sözlü, görüntülü) ve 10 dk'dan uzun bir şarkı (bilgi.json'da 700 sn)."""
    hazir, uzun = "0123456789abcdef", "fedcba9876543210"
    for kid, ad, sure in ((hazir, "Oda Şarkısı", 20), (uzun, "Uzun Şarkı", 700)):
        k = kut / kid
        k.mkdir(parents=True)
        ff("-f", "lavfi", "-i", "sine=f=440:d=20", "-ac", "2", "-c:a", "aac", "-b:a", "128k", str(k / "muzik.m4a"))
        ff("-f", "lavfi", "-i", "sine=f=660:d=20", "-ac", "1", "-c:a", "aac", "-b:a", "64k", str(k / "vokal.m4a"))
        if kid == hazir:
            ff("-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=20", "-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "8", "-b:v", "300k",
               "-pix_fmt", "yuv420p", str(k / "video.webm"))
        (k / "bilgi.json").write_text(json.dumps({"id": kid, "ad": ad, "sanatci": "KIO Sınama", "album": "", "sure": sure,
                                                  "dosya": "gizli-kaynak.mp3", "kapak": False, "soz": "dosya", "durum": "hazir",
                                                  "hata": None, "video": kid == hazir, "eklendi": time.time()}, ensure_ascii=False), encoding="utf-8")
        (k / "soz.json").write_text(json.dumps({"kaynak": "dosya", "satirlar": [{"s": i * 4 + 1, "e": i * 4 + 3, "t": f"satır {i}"} for i in range(3)]},
                                               ensure_ascii=False), encoding="utf-8")
    return hazir, uzun


def chrome_yolu() -> str:
    """Alıcı tarayıcı: Playwright'ın indirdiği en yeni Chromium (Node ve Python Playwright'ın sürümü farklı olabilir)."""
    kok = Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright"
    adaylar = sorted(kok.glob("chromium-*/chrome-win*/chrome.exe"), key=lambda p: int(p.parts[-3].split("-")[1]))
    return str(adaylar[-1]) if adaylar else ""


def oda_sinamasi(d: Path, o: dict) -> None:
    """Uygulama köprüsü (app/oda.js): yerel sunucu KIO_P2P=1, Electron oda penceresi, Playwright tarayıcısı alıcı."""
    print("Uygulama köprüsü (oda penceresi, odayaSarki, P2P)")
    sys.path.insert(0, str(KOK / "tools"))
    from test_sinyal import BASE, PORT, Sunucu
    kut = d / "kutuphane-oda"
    hazir, uzun = oda_kutuphanesi(kut)
    ddir = d / "dublaj"
    with Sunucu(ddir, {"KIO_P2P": "1", "KIO_HAZIR_SURE": "4"}):
        with urllib.request.urlopen(urllib.request.Request(BASE + "oda", method="POST"), timeout=5) as r:
            kod = json.loads(r.read())["kod"]
        ortam = {**os.environ, "KIO_SITE": f"http://127.0.0.1:{PORT}", "KIO_TEST_IZINSIZ": f"http://localhost:{PORT}",
                 "KIO_KUTUPHANE": str(kut), "KIO_TEST_CHROME": chrome_yolu(), **exe_ortam()}
        r = subprocess.run(["node", "test/oda.test.js", kod, str(o["mp3"]), hazir, uzun], cwd=APP, env=ortam)
        bak(r.returncode == 0, "köprü sınaması (app/test/oda.test.js)")
    gunluk = "".join(p.read_text(encoding="utf-8") for p in (ddir / "log").glob("*.log"))
    bak("/ses/" not in gunluk and not any(p.suffix in (".m4a", ".webm") for p in ddir.rglob("*")), "sunucuda ses ve görüntü dosyası, ses ucu yok")


def ev_sinamasi(d: Path, tunel: bool) -> None:
    """Ev odası (app/ev.js, kio_app/oda_sunucu.py): iki ayrı uygulama, site yok; biri kurar, öteki bağlantıyla katılır."""
    print("Ev odası (iki uygulama" + (", gerçek Cloudflare tüneli)" if tunel else ", tünelsiz)"))
    (d / "ev").mkdir()
    hazir, _ = oda_kutuphanesi(d / "ev" / "kutA")
    shutil.copytree(d / "ev" / "kutA", d / "ev" / "kutB")
    ff("-f", "lavfi", "-i", "sine=f=300:d=4", "-ac", "1", str(d / "ev" / "kayit.wav"))
    r = subprocess.run(["node", "test/ev.test.js", str(d / "ev" / "kutA"), str(d / "ev" / "kutB"), hazir, str(d / "ev" / "kayit.wav"), *(["--tunel"] if tunel else [])],
                       cwd=APP, env={**os.environ, **exe_ortam()})
    bak(r.returncode == 0, f"ev odası sınaması (app/test/ev.test.js, çıkış {r.returncode})")


def exe_ortam() -> dict:
    return {"KIO_TEST_EXE": str(Path(EXE).resolve())} if EXE else {}


def main() -> int:
    if not Path(PY).exists():
        print(f"Uygulama ortamı yok: {PY} (app/py/requirements.txt ile kurulur)")
        return 2
    if EXE:
        print(f"Paketlenmiş uygulama: {EXE}")
    d = Path(tempfile.mkdtemp(prefix="kio-uygulama-"))
    try:
        o = ornekler(d)
        if "--yalniz-kapanis" in sys.argv:
            kapanis_sinamasi()
            return son()
        if "--yalniz-yaris" in sys.argv:
            yaris_sinamasi()
            return son()
        if "--yalniz-soz" in sys.argv:
            sesten_sinamasi(d)
            return son()
        if "--yalniz-ev" in sys.argv:
            ev_sinamasi(d, "--tunel" in sys.argv)
            return son()
        if "--yalniz-oda" in sys.argv:
            oda_sinamasi(d, o)
            return son()
        uc_sinamasi(d, o)
        soz_sinamasi()
        yaris_sinamasi()
        sesten_sinamasi(d)
        if "--arayuz" in sys.argv:
            print("Electron ekranı")
            r = subprocess.run(["node", "test/arayuz.test.js", str(o["mp3"]), str(o["lrc"])], cwd=APP, env={**os.environ, "KIO_WHISPER": "0", **exe_ortam()})
            bak(r.returncode == 0, "arayüz sınaması (app/test/arayuz.test.js)")
            kapanis_sinamasi()
        if "--oda" in sys.argv:
            oda_sinamasi(d, o)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return son()


def son() -> int:
    print("GEÇTİ" if not HATALAR else f"KALDI: {len(HATALAR)} madde")
    return 1 if HATALAR else 0


if __name__ == "__main__":
    sys.exit(main())
