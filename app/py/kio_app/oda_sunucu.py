"""Ev odası: Dublaj odası sitesiz, oyunculardan birinin kendi bilgisayarında (2026-12-25; KIO Oda ve P2P Tasarımı "Ev odası").

Electron (app/ev.js) "Oda kur"da bu işlemi başlatır:
    python -m kio_app.oda_sunucu
        KIO_ORTAK        kio/ paketinin kökü (oda sunucusunun kodu: kio/party, kio/modes)
        KIO_ODA_VERI     odanın geçici klasörü; açılışta ve kapanışta silinir (yalnız bu işlem yazar)
        KIO_CLOUDFLARED  cloudflared.exe
        KIO_FFMPEG       ffmpeg.exe (kayıtlar mp3'e çevrilir)
        KIO_EV_TUNELSIZ  "1": tünel açılmaz, dış adres http://localhost:<port> (yalnız sınama)

Sunucu yalnız 127.0.0.1'de, boş bir portta dinler; dışarıdan erişim Cloudflare'in hesapsız geçici tünelinden gelir
(güvenlik duvarı ya da modem ayarı gerekmez, adres her açılışta değişir). Durum stdout'a satır satır JSON yazılır:
    {"durum": "tunel"} → {"durum": "hazir", "yerel": ..., "adres": ..., "disari": bool} ya da {"durum": "hata", "neden": ...}
    {"durum": "koptu"}   (tünel sonradan kapandı)
stdin kapanınca (uygulama kapandı, çöktü) işlem biter. Tünel bir Windows iş nesnesine bağlıdır: bu işlem nasıl biterse
bitsin tünel de kapanır, bilgisayar internete açık kalmaz.

Site sayfaları değiştirilmeden kullanılır; yalnız verilirken uyarlanır (uyarla): bağlantı kopyalama dış adresi verir, "sunucumuz"
diyen bilgilendirme yerine bu odanın gerçek durumu yazar, Gizlilik / Koşullar yerine EV_BILGI sayfası gelir. Tünelden gelen
kişi oda kuramaz, yönetim ve işçi uçlarına ulaşamaz.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

ODA_BOS = 6 * 3600            # sn: bağlı kimse kalmayan oda bu kadar açık kalır (sitede 5 dk); uygulama kapanınca zaten silinir
TUNEL_BEKLE = 45              # sn: tünel adresi ve ilk bağlantı
TUNEL_ADRES = re.compile(r"https://[a-z0-9]+(?:-[a-z0-9]+)+\.trycloudflare\.com")

BAND = "Bu oda KaraokeIO'nun sitesinde değil, odayı kuran kişinin bilgisayarında açık. Takma adın, istersen fotoğrafın ve ses kayıtların o bilgisayara gider ve odadakilere görünür; oda kapanınca silinir."
BAND_EN = "This room is not on the KaraokeIO site: it runs on the computer of the person who opened the room. Your nickname, optional photo and voice recordings go to that computer and are visible to the room; they are deleted when the room closes."
KOSUL, KOSUL_EN = "Yalnız paylaşma hakkın olan şarkı, görüntü ve fotoğrafları ekle.", "Add only songs, video and photos you have the right to share."
# Sitenin sunucusunu, 30 günlük rapor saklamayı ve yöneticileri anlatan cümleler: sitedeki metin → ev odasında doğrusu, İngilizcesi
METIN = (
    ("Fotoğrafın odadakilere görünür. Raporlanırsa incelenmek üzere 30 gün saklanır.", "Fotoğrafın odadakilere görünür, oda kapanınca silinir.",
     "Your photo is visible to the people in the room and is deleted when the room closes."),
    ("🎙️ Kaydın sunucuya yüklenir.", "🎙️ Kaydın odayı açan kişinin bilgisayarına yüklenir.", "🎙️ Your take is uploaded to the computer of the person who opened the room."),
    ("Odadakiler kaydını dinleyebilir ve final mp3'ü indirebilir. Oda kapanınca kayıt sunucudan silinir. Raporlanırsa kopyası incelenmek üzere 30 gün saklanır.",
     "Odadakiler kaydını dinleyebilir ve final mp3'ü indirebilir. Oda kapanınca kayıt o bilgisayardan silinir.",
     "People in the room can listen to your take and download the final mp3. When the room closes, your take is deleted from that computer."),
    ("Rapor yöneticilere gelir; oylama odada yarıdan fazlası ve en az 2 Evet ile geçer.",
     "Rapor yalnız odayı açan kişinin bilgisayarında durur, oda kapanınca silinir; oylama odada yarıdan fazlası ve en az 2 Evet ile geçer.",
     "Reports stay only on the computer of the person who opened the room and are deleted when it closes; a vote passes with more than half of the room and at least 2 Yes."),
    ("Odayı kuran kodu ya da bağlantıyı paylaşır, ötekiler kodla katılır. Odada kimse kalmayınca oda birkaç dakika sonra kapanır.",
     "Odayı kuran oda kodunu paylaşır, ötekiler onunla katılır. Kuran KaraokeIO'yu kapatınca oda da kapanır.",
     "The person who opened the room shares the room code and the others join with it. The room closes when they close KaraokeIO."),
)

EV_BILGI = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bu oda hakkında · KaraokeIO</title><link rel="stylesheet" href="font/font.css"><link rel="stylesheet" href="/kio.css">
<style>body{padding:16px}main{width:min(100%,720px);margin:0 auto 40px;display:grid;gap:16px}.card{padding:18px 20px}
h1{margin:0 0 10px;font:400 26px/1.2 var(--f-display)}li{margin:0 0 8px;line-height:1.5}ul{margin:0;padding-left:22px}</style></head><body><main>
<section class="card"><h1>Bu oda hakkında</h1><ul>
<li>Oda KaraokeIO'nun sitesinde değil, odayı kuran kişinin (ev sahibi) bilgisayarında çalışıyor. KaraokeIO'yu geliştirenler bu odayı ve içindekileri görmez.</li>
<li>Takma adın, fotoğrafın, ses kayıtların, mesajların, yüklediğin altyazı ve raporlar ev sahibinin bilgisayarına gider; ad, fotoğraf, kayıt ve mesajlar odadakilere görünür. IP adresin ve bağlantı günlüğü de oda açıkken o bilgisayarda durur.</li>
<li>Ev sahibi odayı ya da uygulamayı kapatınca bunlar onun bilgisayarından silinir. İndirilen mp3'ler indirenin cihazında kalır.</li>
<li>Oda bağlantısı Cloudflare'in geçici tünelinden (trycloudflare.com) geçer: Cloudflare IP adresini ve bu trafiği işler.</li>
<li>Şarkılar ve görüntüleri oyuncular arasında doğrudan (WebRTC) gider; odadakiler birbirinin IP adresini görebilir. Bağlantı kurmak için Cloudflare'in STUN sunucusuna sorulur.</li>
<li>Odada YouTube videosu açılırsa tarayıcın YouTube'a (Google) bağlanır.</li>
<li>Yalnız paylaşma hakkın olan şarkı, görüntü ve fotoğrafları ekle.</li></ul></section>
<section class="card" lang="en"><h1>About this room</h1><ul>
<li>This room is not on the KaraokeIO site: it runs on the computer of the person who opened the room (the host). The KaraokeIO developers cannot see the room or its content.</li>
<li>Your nickname, photo, voice recordings, messages, uploaded subtitles and reports go to the host's computer; name, photo, recordings and messages are visible to the room. Your IP address and a connection log are also kept there while the room is open.</li>
<li>They are deleted from the host's computer when the host closes the room or the app. Downloaded mp3 files stay with whoever downloaded them.</li>
<li>The room link goes through a temporary Cloudflare tunnel (trycloudflare.com): Cloudflare processes your IP address and this traffic.</li>
<li>Songs and their video go directly between players (WebRTC), who can see each other's IP address. Cloudflare's STUN server is asked to set up the connection.</li>
<li>If a YouTube video is opened in the room, your browser connects to YouTube (Google).</li>
<li>Add only songs, video and photos you have the right to share.</li></ul></section>
</main></body></html>
"""


def bildir(**d) -> None:
    print(json.dumps(d, ensure_ascii=False), flush=True)


# ---- sayfaların ev odasına uyarlanması ----
BAND_ESKI = "<p>KaraokeIO'da takma adın, istersen fotoğrafın ve ses kayıtların odadakilerle paylaşılır; oda kapanınca sunucudan silinir. Sunucumuz Türkiye dışında. Video oynatıcı YouTube'dan (Google) gelir.</p>"
KOSUL_ESKI = re.compile(r"<p>Oynayarak <a href=\"[./]*kosullar\"[^>]*>Kullanım Koşulları</a>'nı kabul edersin\.</p>")
KOSUL_BAG = re.compile(r" · <a href=\"[./]*kosullar\"[^>]*>Kullanım Koşulları</a>")
KOSUL_AYAR = re.compile(r"<div class=\"ay\"><a class=\"ayar-bag\" href=\"[./]*kosullar\"[^>]*>Kullanım Koşulları</a></div>")
DIL_BAS = "window.KIO_EN = (() => {\n  const S = {\n"


def _tek(metin: str, eski: str, yeni: str, adet: int = 1) -> str:
    if metin.count(eski) != adet:
        raise RuntimeError(f"Oda sayfası değişmiş, ev odasına uyarlanamadı: {eski[:60]!r} {metin.count(eski)} kez (beklenen {adet})")
    return metin.replace(eski, yeni)


def kod_on(adres: str) -> str:
    """Oda kodunun başı: tünelin adı (app/oda.js kodOn ile aynı kural). Kod: <kelime-kelime-…>-<ODA KODU>."""
    return adres.split("://", 1)[1].removesuffix(".trycloudflare.com").replace(":", "-")


def uyarla(kio: Path, adres: str) -> dict[str, tuple[str, str]]:
    """Yol deseni → (içerik, tür). Sitenin dosyalarına dokunulmaz; metin değişirse açılışta hata verir (sessizce yanlış bilgi
    göstermez)."""
    st = kio / "modes" / "dublaj" / "static"
    out, kalan = {}, {m[0] for m in METIN}
    for ad, yol in (("index.html", r"/dublaj/o/[^/]+/"), ("giris.html", r"/dublaj/")):
        t = _tek((st / ad).read_text(encoding="utf-8"), BAND_ESKI, f"<p>{BAND}</p>")
        t, n = KOSUL_ESKI.subn(f"<p>{KOSUL}</p>", t)
        if n != 1:
            raise RuntimeError(f"Oda sayfası değişmiş: koşullar cümlesi {n} kez ({ad})")
        t = KOSUL_AYAR.sub("", KOSUL_BAG.sub("", t))
        for eski, yeni, _ in METIN:
            kalan -= {eski} if eski in t else set()
            t = t.replace(eski, yeni)
        if ad == "index.html":
            t = _tek(t, "location.origin", json.dumps(adres))             # davet bağlantısı
            t = _tek(t, "<head>\n", f"<head>\n<script>window.KIO_EV={json.dumps(kod_on(adres))}</script>\n")   # 📋 oda kodu
        out[yol] = (t, "text/html")
    if kalan:
        raise RuntimeError(f"Oda sayfası değişmiş, ev odasına uyarlanamayan metin: {sorted(kalan)}")
    dil = (kio / "party" / "static" / "kio-dil.js").read_text(encoding="utf-8")
    ek = "".join(f"    {json.dumps(a, ensure_ascii=False)}: {json.dumps(b, ensure_ascii=False)},\n" for a, b in ((BAND, BAND_EN), (KOSUL, KOSUL_EN), *(m[1:] for m in METIN)))
    out[r"/kio-dil\.js"] = (_tek(dil, DIL_BAS, DIL_BAS + ek), "text/javascript")
    out[r"/dublaj/(?:gizlilik|kosullar)(?:\.en)?"] = (EV_BILGI, "text/html")
    return out


def bagla(app, kio: Path, port: int, adres: str) -> None:
    """Ara katman: uyarlanmış sayfalar ve tünelden gelenin sınırları."""
    from aiohttp import web
    sayfalar = [(re.compile(d), *v) for d, v in uyarla(kio, adres).items()]
    dis = adres.split("://", 1)[1]
    yerel = {f"127.0.0.1:{port}", f"localhost:{port}"} - {dis}

    @web.middleware
    async def ev(request, handler):
        if request.host not in yerel | {dis}:                       # başka adla gelen istek (DNS yeniden bağlama)
            raise web.HTTPForbidden(text="Bu adres bu odaya ait değil.")
        if request.host == dis:
            if request.path.startswith(("/dublaj/isci", "/dublaj/yonetim")):
                raise web.HTTPNotFound()
            if request.method == "POST" and request.path.rstrip("/") == "/dublaj/oda":
                raise web.HTTPForbidden(text="Burada yalnız ev sahibi oda kurabilir. Kendi odan için KaraokeIO uygulamasında \"Oda kur\"a bas.")
        if request.method in ("GET", "HEAD"):
            for desen, metin, tur in sayfalar:
                if desen.fullmatch(request.path):
                    if desen.pattern.startswith("/dublaj/o/"):       # oda açık mı (değilse sitedeki 404 / 429)
                        await handler(request)
                    return web.Response(text=metin, content_type=tur, headers={"Cache-Control": "no-store"})
        return await handler(request)

    app.middlewares.append(ev)


# ---- tünel ----
class Is:
    """Windows iş nesnesi (KILL_ON_JOB_CLOSE): bu işlem biterse (çökse, zorla kapatılsa da) bağlanan işlem de kapanır."""

    def __init__(self):
        self.h = None
        if sys.platform != "win32":
            return
        import ctypes
        from ctypes import wintypes as w

        class Temel(ctypes.Structure):
            _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("bayrak", w.DWORD), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t),
                        ("e", w.DWORD), ("f", ctypes.c_size_t), ("g", w.DWORD), ("h", w.DWORD)]

        class Genis(ctypes.Structure):
            _fields_ = [("temel", Temel), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]
        self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k.CreateJobObjectW.restype = w.HANDLE
        self.k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
        self.k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
        self.k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        self.h = self.k.CreateJobObjectW(None, None)
        g = Genis()
        g.temel.bayrak = 0x2000
        if not self.h or not self.k.SetInformationJobObject(self.h, 9, ctypes.byref(g), ctypes.sizeof(g)):
            raise OSError(ctypes.get_last_error(), "iş nesnesi kurulamadı")

    def ekle(self, p: subprocess.Popen) -> None:
        if self.h and not self.k.AssignProcessToJobObject(self.h, int(p._handle)):
            p.kill()
            raise OSError("tünel iş nesnesine bağlanamadı")


class Tunel:
    def __init__(self, port: int, klasor: Path, is_: Is):
        bos = klasor / "tunel.yml"                      # kullanıcının ~/.cloudflared/config.yml'si geçici tüneli bozar
        bos.write_text("", encoding="utf-8")
        self.adres: str | None = None
        self.bagli = threading.Event()
        self.bitti = threading.Event()
        self.son: list[str] = []
        self.p = subprocess.Popen([os.environ["KIO_CLOUDFLARED"], "tunnel", "--config", str(bos), "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                                  errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        is_.ekle(self.p)
        threading.Thread(target=self._oku, daemon=True).start()

    def _oku(self) -> None:
        for satir in self.p.stderr:
            self.son = [*self.son[-20:], satir.strip()]
            if not self.adres and (m := TUNEL_ADRES.search(satir)) and "api.trycloudflare.com" not in m[0]:
                self.adres = m[0]
            if "Registered tunnel connection" in satir:
                self.bagli.set()
        self.bitti.set()

    def kapat(self) -> None:
        if self.p.poll() is None:
            self.p.kill()


async def tunel_ac(port: int, klasor: Path, is_: Is) -> Tunel:
    for deneme in (1, 2):
        t = Tunel(port, klasor, is_)
        for _ in range(TUNEL_BEKLE * 5):
            if (t.adres and t.bagli.is_set()) or t.bitti.is_set():
                break
            await asyncio.sleep(0.2)
        if t.adres and t.bagli.is_set() and not t.bitti.is_set():
            return t
        t.kapat()
        print("tünel açılamadı:", *t.son[-6:], sep="\n  ", file=sys.stderr, flush=True)
    raise RuntimeError("İnternet bağlantısı açılamadı. İnternetini denetle; bir güvenlik duvarı KaraokeIO'yu ya da cloudflared'i engelliyor olabilir.")


async def disaridan(adres: str) -> bool:
    """Bağlantı dışarıdan açılıyor mu. Yeni ad önce Cloudflare'in DNS'inde (1.1.1.1) beklenir: erken sorulursa bu bilgisayarın
    DNS'i "yok" cevabını bir süre saklar."""
    import aiohttp
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as s:
        for _ in range(20):
            try:
                async with s.get("https://1.1.1.1/dns-query", params={"name": adres.split("://")[1], "type": "A"}, headers={"accept": "application/dns-json"}) as r:
                    if (await r.json(content_type=None)).get("Answer"):
                        break
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
                break                                    # 1.1.1.1 kapalı ağ: doğrudan denenir
            await asyncio.sleep(1)
        for _ in range(10):
            try:
                async with s.get(adres + "/dublaj/") as r:
                    if r.status == 200:
                        return True
            except (aiohttp.ClientError, asyncio.TimeoutError):
                pass
            await asyncio.sleep(1.5)
    return False


# ---- işlem ----
def temizle(veri: Path) -> None:
    if veri.exists():
        shutil.rmtree(veri, ignore_errors=True)


def stdin_ayir() -> int:
    """stdin'in özel kopyası; işlemin asıl stdin'i boş aygıt olur. Windows'ta bir iş parçacığı stdin'i okurken kitaplık yüklenmesi
    (numpy) ve stdin'i miras alan ffmpeg o okuma bitene dek takılır."""
    fd = os.dup(0)
    bos = os.open(os.devnull, os.O_RDONLY)
    os.dup2(bos, 0)
    os.close(bos)
    return fd


async def calis(veri: Path, giris: int) -> None:
    from aiohttp import web

    from kio.party.server import check_ffmpeg, make_app
    import kio
    check_ffmpeg()
    dur = asyncio.Event()
    dongu = asyncio.get_running_loop()

    def stdin_bekle() -> None:
        try:
            while os.read(giris, 4096):
                pass
        except OSError:
            pass
        dongu.call_soon_threadsafe(dur.set)
    threading.Thread(target=stdin_bekle, daemon=True).start()

    import socket
    sok = socket.socket()
    sok.bind(("127.0.0.1", 0))
    port = sok.getsockname()[1]
    tunel, runner = None, None

    async def ac() -> None:
        nonlocal tunel, runner
        bildir(durum="tunel")
        if os.environ.get("KIO_EV_TUNELSIZ") == "1":
            adres = f"http://localhost:{port}"
        else:
            tunel = await tunel_ac(port, veri, Is())
            adres = tunel.adres
        app = make_app(veri)
        bagla(app, Path(kio.__file__).parent, port, adres)
        runner = web.AppRunner(app, access_log=None)
        await runner.setup()
        await web.SockSite(runner, sok).start()
        disari = True if tunel is None else await disaridan(adres)
        bildir(durum="hazir", yerel=f"http://127.0.0.1:{port}", adres=adres, disari=disari)
        while tunel is not None and not tunel.bitti.is_set():
            await asyncio.sleep(1)
        if tunel is not None:
            bildir(durum="koptu")

    is_, bek = asyncio.ensure_future(ac()), asyncio.ensure_future(dur.wait())
    try:
        await asyncio.wait({is_, bek}, return_when=asyncio.FIRST_COMPLETED)
        if is_.done() and is_.exception():
            raise is_.exception()
        await bek
    finally:
        is_.cancel()
        if tunel:
            tunel.kapat()
        if runner:
            try:
                await asyncio.wait_for(runner.cleanup(), 3)
            except asyncio.TimeoutError:
                pass


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    giris = stdin_ayir()
    os.environ.update(KIO_P2P="1", AIOHTTP_NOSENDFILE="1", KIO_ODA_BOS=os.environ.get("KIO_ODA_BOS") or str(ODA_BOS))
    for ad in ("KIO_YONETIM_TOKEN", "KIO_ISCI_TOKEN", "KIO_HESAP", "KIO_DUBLAJ_DIR"):      # sitenin ayarları ev odasında geçmez
        os.environ.pop(ad, None)
    if os.environ.get("KIO_FFMPEG"):
        os.environ["PATH"] = str(Path(os.environ["KIO_FFMPEG"]).parent) + os.pathsep + os.environ.get("PATH", "")
    sys.path.insert(0, os.environ["KIO_ORTAK"])
    veri = Path(os.environ["KIO_ODA_VERI"])
    temizle(veri)
    veri.mkdir(parents=True)
    try:
        asyncio.run(calis(veri, giris))
        return 0
    except (Exception, SystemExit) as e:
        import traceback
        traceback.print_exc()
        bildir(durum="hata", neden=str(e) or type(e).__name__)
        return 1
    finally:
        temizle(veri)


if __name__ == "__main__":
    sys.stdout.flush()
    kod = main()
    sys.stdout.flush()
    os._exit(kod)                 # stdin'i bekleyen iş parçacığı çıkışı tutmasın
