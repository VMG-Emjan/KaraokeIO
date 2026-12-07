"""Hesap uçları (/hesap/api/...): kayıt, doğrulama, giriş, çıkış, parola sıfırlama, e-posta değiştirme, profil,
verilerimi indir, hesabı sil, oturumlar, ticari ileti onayı. Aşama 1: arayüz yok (sayfalar Aşama 2'de).

Güvenlik (KIO Ticari Hazırlık Devri H7; thread kararları 2026-11-09, plan onayı 4.1 a):
- Oturum: rastgele belirteç çerezde (`kio_oturum`; HttpOnly, Secure, SameSite=Lax, Path=/), DB'de yalnız özeti.
- Yazan her istekte özel başlık (`X-KIO: 1`) ve Origin denetimi (CSRF): başka siteden gelen form bu başlığı koyamaz.
- Kayıt, giriş ve sıfırlama bir e-postanın kayıtlı olup olmadığını söylemez: yanıt ve harcanan süre iki durumda
  aynıdır (parola özeti her durumda hesaplanır, e-posta arka planda gönderilir).
- Hatalı girişte e-posta ve IP başına sınır; e-posta gönderiminde alıcı başına sınır (başkasının kutusu doldurulamaz).
  Sayaçlar bellekte durur, IP dosyaya ya da veritabanına yazılmaz (Değişmez #34).
- Bağlantıdaki belirteç sorgu dizesindedir (erişim günlüğü sorgu dizesini yazmaz) ve sunucuya gövdede gelir.

Bağlantıların adresi KIO_SITE'tan (tools/party.py --public) alınır; yoksa isteğin kendi adresinden (yalnız yerelde).
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

from aiohttp import web

from . import eposta, parola, sureler as S
from .db import Depo, eposta_norm

CEREZ = "kio_oturum"
BAGLANTI_HATA = "Bağlantı geçersiz ya da süresi dolmuş."
KOSULLAR = Path(__file__).resolve().parent.parent / "modes" / "dublaj" / "static" / "kosullar.html"


def kosul_surumu() -> str:
    """Kullanım Koşulları'nın geçerli sürümü: tek kaynağı koşullar sayfasıdır (#surum; Değişmez #34)."""
    try:
        m = re.search(r'id="surum">([^<]+)<', KOSULLAR.read_text(encoding="utf-8"))
    except OSError:
        m = None
    return m.group(1).strip() if m else "?"


def istek_ip(request: web.Request) -> str:
    """Caddy'nin eklediği son X-Forwarded-For değeri istemcinin IP'sidir (kio/modes/dublaj/odalar.py ile aynı kural)."""
    xff = request.headers.get("X-Forwarded-For", "")
    return xff.split(",")[-1].strip() if xff else (request.remote or "?")


def cihaz_adi(request: web.Request) -> str:
    """Oturum listesi için kısaltılmış cihaz adı ("Chrome · Windows"); tam User-Agent ve IP saklanmaz."""
    ua = request.headers.get("User-Agent", "")
    tarayici = next((ad for iz, ad in (("Edg", "Edge"), ("OPR", "Opera"), ("Firefox", "Firefox"), ("Chrome", "Chrome"),
                                       ("Safari", "Safari")) if iz in ua), None)
    sistem = next((ad for iz, ad in (("Android", "Android"), ("iPhone", "iOS"), ("iPad", "iOS"), ("Windows", "Windows"),
                                     ("Mac OS X", "macOS"), ("Linux", "Linux")) if iz in ua), None)
    return " · ".join(x for x in (tarayici, sistem) if x) or "Bilinmeyen cihaz"


class Sinir:
    """Bellekte kayan pencere sayacı: anahtar başına `pencere` saniyede en çok `en_cok`."""

    def __init__(self, en_cok: int, pencere: float):
        self.en_cok, self.pencere, self.k = en_cok, pencere, {}

    def dolu(self, anahtar: str, an: float) -> bool:
        L = [t for t in self.k.get(anahtar, ()) if an - t < self.pencere]
        if L:
            self.k[anahtar] = L
        else:
            self.k.pop(anahtar, None)
        return len(L) >= self.en_cok

    def ekle(self, anahtar: str, an: float) -> None:
        if len(self.k) > 20000:                     # bellek sınırı: en kötü durumda sayaçlar sıfırlanır
            self.k.clear()
        self.k.setdefault(anahtar, []).append(an)

    def sil(self, anahtar: str) -> None:
        self.k.pop(anahtar, None)


def hata(durum: int, metin: str) -> web.Response:
    return web.json_response({"ok": False, "hata": metin}, status=durum, headers={"Cache-Control": "no-store"})


class Dur(Exception):
    """İstek burada biter: yanıtı taşır (uçlar `raise Dur(hata(...))` der)."""

    def __init__(self, yanit: web.Response):
        self.yanit = yanit


def make_app(klasor: Path, site: str | None = None, surucu=None) -> web.Application:
    """klasor: hesap verisinin kalıcı klasörü (hesap.db; dosya sürücüsünde eposta/). site: bağlantıların kökü."""
    klasor = Path(klasor)
    depo = Depo(klasor / "hesap.db")
    posta = surucu or eposta.sec(klasor, os.environ.get("KIO_HESAP_EPOSTA") or "dosya",
                                 os.environ.get("KIO_HESAP_GIZLI"), os.environ.get("KIO_HESAP_GONDEREN") or "")
    site = (site or "").rstrip("/") or None
    surum = kosul_surumu()
    giris_ep, giris_ip = Sinir(5, 900), Sinir(20, 900)          # hatalı giriş: e-posta başına 5, IP başına 20 (15 dk)
    istek_sinir = Sinir(10, 3600)                               # kayıt, sıfırlama, e-posta değiştirme: IP başına saatte 10
    alici_sinir = Sinir(3, 3600)                                # aynı adrese saatte en çok 3 e-posta
    gorevler: set[asyncio.Task] = set()
    ozet_kilit: list[asyncio.Semaphore] = []

    # --- yardımcılar ---------------------------------------------------------------
    def kok(request: web.Request) -> str:
        return site or f"{request.headers.get('X-Forwarded-Proto', request.scheme)}://{request.host}"

    def guvenli(request: web.Request) -> bool:
        """Çerezde Secure: her zaman; tek istisna yerelde düz HTTP (sınama)."""
        if request.headers.get("X-Forwarded-Proto", request.scheme) == "https":
            return True
        return request.host.split(":")[0] not in ("127.0.0.1", "localhost")

    def cerez_yaz(yanit: web.Response, request: web.Request, belirtec: str) -> None:
        yanit.set_cookie(CEREZ, belirtec, max_age=int(S.OTURUM_GUN * S.GUN), httponly=True, secure=guvenli(request),
                         samesite="Lax", path="/")

    def cerez_sil(yanit: web.Response, request: web.Request) -> None:
        yanit.del_cookie(CEREZ, path="/", httponly=True, secure=guvenli(request), samesite="Lax")

    def tamam(**ek) -> web.Response:
        return web.json_response({"ok": True, **ek}, headers={"Cache-Control": "no-store"})

    async def govde(request: web.Request) -> dict:
        try:
            v = await request.json()
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
            v = None
        if not isinstance(v, dict):
            raise Dur(hata(400, "İstek okunamadı."))
        return v

    def oturum(request: web.Request):
        """Giriş yapmış hesap ve oturum belirteci; yoksa 401."""
        belirtec = request.cookies.get(CEREZ, "")
        h = depo.oturum_bul(belirtec) if belirtec else None
        if not h:
            raise Dur(hata(401, "Giriş yapmalısın."))
        return h, belirtec

    async def ozetle(p: str) -> str:
        async with ozet_kilit[0]:
            return await asyncio.get_running_loop().run_in_executor(None, parola.ozet, p)

    async def parola_dogru(ozet_: str | None, p: str) -> bool:
        async with ozet_kilit[0]:
            return await asyncio.get_running_loop().run_in_executor(None, parola.dogru, ozet_, p)

    def posta_at(kime: str, tur: str, dil: str, **alanlar) -> None:
        """E-postayı arka planda gönderir (yanıt süresi gönderime bağlı olmasın). Alıcı sınırı dolduysa sessizce atlanır."""
        an = time.time()
        if alici_sinir.dolu(kime, an):
            return
        alici_sinir.ekle(kime, an)
        konu, metin = eposta.hazirla(tur, dil, **alanlar)
        g = asyncio.ensure_future(posta.gonder(kime, konu, metin))
        gorevler.add(g)
        g.add_done_callback(gorevler.discard)

    def tarih(an: float) -> str:
        return time.strftime("%d.%m.%Y", time.gmtime(an))

    def gorunum(h, belirtec: str | None = None) -> dict:
        return {"eposta": h["eposta"], "ad": h["ad"], "av": h["av"], "dil": h["dil"], "olusturma": h["olusturma"],
                "ticari": bool(depo.onay_var(h["id"], "ticari")), "kosul_guncel": depo.onay_var(h["id"], "kosullar") == surum}

    def ad_temiz(ad) -> str:
        return (str(ad or "").strip()[:10]) or "Oyuncu"

    def ip_siniri(request: web.Request) -> None:
        ip, an = istek_ip(request), time.time()
        if istek_sinir.dolu(ip, an):
            raise Dur(hata(429, "Çok fazla deneme. Biraz sonra yeniden dene."))
        istek_sinir.ekle(ip, an)

    def dogrulama_gonder(request: web.Request, h) -> None:
        b = depo.belirtec_ver(h["id"], "dogrula", S.DOGRULAMA_SAAT)
        posta_at(h["eposta"], "dogrula", h["dil"], bag=f"{kok(request)}/hesap/dogrula?b={b}")

    # --- ara katman: CSRF, hata yanıtı, önbellek ---------------------------------------
    @web.middleware
    async def koruma(request: web.Request, handler):
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            if request.headers.get("X-KIO") != "1":
                return hata(403, "İstek reddedildi.")
            kaynak = request.headers.get("Origin")
            if kaynak:
                izinli = {request.host} | ({urlsplit(site).netloc} if site else set())
                if urlsplit(kaynak).netloc not in izinli:
                    return hata(403, "İstek reddedildi.")
        try:
            yanit = await handler(request)
        except Dur as d:
            return d.yanit
        yanit.headers.setdefault("Cache-Control", "no-store")
        return yanit

    app = web.Application(client_max_size=64 * 1024, middlewares=[koruma])

    # --- kayıt ve doğrulama ---------------------------------------------------------------
    async def kayit(request: web.Request) -> web.Response:
        v = await govde(request)
        ep, par = eposta_norm(v.get("eposta")), v.get("parola")
        if not ep:
            return hata(400, "Geçerli bir e-posta adresi yaz.")
        if not parola.uygun(par):
            return hata(400, f"Parola en az {parola.EN_AZ} karakter olmalı.")
        if v.get("kosullar") is not True:
            return hata(400, "Devam etmek için Kullanım Koşulları'nı kabul etmelisin.")
        ip_siniri(request)
        oz = await ozetle(par)                       # hesap varsa da hesaplanır: süre kayıtlı olup olmadığını ele vermez
        h = depo.hesap_bul(ep)
        if h is None:
            hid = depo.hesap_ekle(ep, oz, ad_temiz(v.get("ad")), "en" if v.get("dil") == "en" else "tr", surum, v.get("ticari") is True)
            dogrulama_gonder(request, depo.hesap(hid))
        elif h["silinme"]:
            posta_at(ep, "kapali", h["dil"], tarih=tarih(h["silinme"] + S.SILME_GUN * S.GUN))
        elif h["dogrulandi"]:
            posta_at(ep, "zaten", h["dil"], bag=f"{kok(request)}/hesap/")
        else:
            dogrulama_gonder(request, h)
        return tamam()                               # her durumda aynı yanıt

    async def dogrula(request: web.Request) -> web.Response:
        r = depo.belirtec_kullan(str((await govde(request)).get("b") or ""), "dogrula")
        if not r:
            return hata(400, BAGLANTI_HATA)
        depo.dogrula(r["hesap"])
        h = depo.hesap(r["hesap"])
        belirtec = depo.oturum_ac(h["id"], cihaz_adi(request))
        yanit = tamam(hesap=gorunum(h))
        cerez_yaz(yanit, request, belirtec)
        return yanit

    # --- giriş, çıkış -----------------------------------------------------------------------
    async def giris(request: web.Request) -> web.Response:
        v = await govde(request)
        ep, par, ip, an = eposta_norm(v.get("eposta")), v.get("parola"), istek_ip(request), time.time()
        if not ep or not isinstance(par, str) or not par:
            return hata(400, "E-posta ve parola gerekli.")
        if giris_ip.dolu(ip, an) or giris_ep.dolu(ep, an):
            return hata(429, "Çok fazla hatalı deneme. 15 dakika sonra yeniden dene.")
        h = depo.hesap_bul(ep)
        acik = h is not None and not h["silinme"]
        if not await parola_dogru(h["parola"] if acik else None, par[:parola.EN_COK]):
            giris_ip.ekle(ip, an)
            giris_ep.ekle(ep, an)
            if acik:
                depo.olay(h["id"], "giris_hata")
            return hata(401, "E-posta ya da parola yanlış.")
        if not h["dogrulandi"]:                      # parolayı bilen hesabın sahibidir: bağlantı yeniden gider
            dogrulama_gonder(request, h)
            return hata(403, "Önce e-postanı doğrula. Bağlantıyı yeniden gönderdik.")
        giris_ep.sil(ep)
        if parola.eskimis(h["parola"]):
            depo.parola_yaz(h["id"], await ozetle(par))
        belirtec = depo.oturum_ac(h["id"], cihaz_adi(request))
        depo.olay(h["id"], "giris")
        yanit = tamam(hesap=gorunum(h))
        cerez_yaz(yanit, request, belirtec)
        return yanit

    async def cikis(request: web.Request) -> web.Response:
        belirtec = request.cookies.get(CEREZ, "")
        if belirtec:
            h = depo.oturum_bul(belirtec)
            depo.oturum_kapat(belirtec)
            if h:
                depo.olay(h["id"], "cikis")
        yanit = tamam()
        cerez_sil(yanit, request)
        return yanit

    async def ben(request: web.Request) -> web.Response:
        h, _ = oturum(request)
        return tamam(hesap=gorunum(h))

    # --- parola ---------------------------------------------------------------------------
    async def sifre_iste(request: web.Request) -> web.Response:
        ep = eposta_norm((await govde(request)).get("eposta"))
        if not ep:
            return hata(400, "Geçerli bir e-posta adresi yaz.")
        ip_siniri(request)
        h = depo.hesap_bul(ep)
        if h and not h["silinme"]:
            if h["dogrulandi"]:
                b = depo.belirtec_ver(h["id"], "sifirla", S.SIFIRLAMA_SAAT)
                posta_at(ep, "sifirla", h["dil"], bag=f"{kok(request)}/hesap/sifirla?b={b}")
                depo.olay(h["id"], "sifre_iste")
            else:
                dogrulama_gonder(request, h)
        return tamam()                               # hesap olsa da olmasa da aynı yanıt

    async def sifre_yenile(request: web.Request) -> web.Response:
        v = await govde(request)
        if not parola.uygun(v.get("parola")):
            return hata(400, f"Parola en az {parola.EN_AZ} karakter olmalı.")
        r = depo.belirtec_kullan(str(v.get("b") or ""), "sifirla")
        if not r:
            return hata(400, BAGLANTI_HATA)
        h = depo.hesap(r["hesap"])
        depo.parola_yaz(h["id"], await ozetle(v["parola"]))
        depo.otekileri_kapat(h["id"], None)          # bütün oturumlar düşer
        depo.olay(h["id"], "parola")
        giris_ep.sil(h["eposta"])
        posta_at(h["eposta"], "parola_degisti", h["dil"], bag=f"{kok(request)}/hesap/sifirla")
        return tamam()

    async def parola_degis(request: web.Request) -> web.Response:
        h, belirtec = oturum(request)
        v = await govde(request)
        if not parola.uygun(v.get("yeni")):
            return hata(400, f"Parola en az {parola.EN_AZ} karakter olmalı.")
        await parola_sor(request, h, v.get("eski"))
        depo.parola_yaz(h["id"], await ozetle(v["yeni"]))
        depo.otekileri_kapat(h["id"], belirtec)
        depo.olay(h["id"], "parola")
        posta_at(h["eposta"], "parola_degisti", h["dil"], bag=f"{kok(request)}/hesap/sifirla")
        return tamam()

    async def parola_sor(request: web.Request, h, p) -> None:
        """Giriş yapmışken hassas işlemden önce parola yeniden sorulur; yanlışı hatalı giriş sayılır."""
        an = time.time()
        if giris_ep.dolu(h["eposta"], an):
            raise Dur(hata(429, "Çok fazla hatalı deneme. 15 dakika sonra yeniden dene."))
        if not isinstance(p, str) or not await parola_dogru(h["parola"], p[:parola.EN_COK]):
            giris_ep.ekle(h["eposta"], an)
            raise Dur(hata(401, "Parola yanlış."))

    # --- e-posta değiştirme -----------------------------------------------------------------
    async def eposta_degis(request: web.Request) -> web.Response:
        h, _ = oturum(request)
        v = await govde(request)
        yeni = eposta_norm(v.get("eposta"))
        if not yeni or yeni == h["eposta"]:
            return hata(400, "Geçerli, yeni bir e-posta adresi yaz.")
        ip_siniri(request)
        await parola_sor(request, h, v.get("parola"))
        if depo.hesap_bul(yeni):                     # adres başkasında: yanıt aynı, o adrese "zaten hesap var" gider
            posta_at(yeni, "zaten", h["dil"], bag=f"{kok(request)}/hesap/")
        else:
            b = depo.belirtec_ver(h["id"], "eposta", S.DOGRULAMA_SAAT, veri=yeni)
            posta_at(yeni, "eposta_yeni", h["dil"], bag=f"{kok(request)}/hesap/eposta?b={b}")
        posta_at(h["eposta"], "eposta_eski", h["dil"], bag=f"{kok(request)}/hesap/sifirla")
        return tamam()

    async def eposta_dogrula(request: web.Request) -> web.Response:
        r = depo.belirtec_kullan(str((await govde(request)).get("b") or ""), "eposta")
        if not r or not r["veri"] or depo.hesap_bul(r["veri"]):
            return hata(400, BAGLANTI_HATA)
        depo.eposta_yaz(r["hesap"], r["veri"])
        depo.olay(r["hesap"], "eposta")
        return tamam()

    # --- profil, veriler, silme ---------------------------------------------------------------
    async def profil(request: web.Request) -> web.Response:
        h, _ = oturum(request)
        v = await govde(request)
        av = v.get("av")
        depo.profil_yaz(h["id"], ad=ad_temiz(v["ad"]) if "ad" in v else None,
                        av=av % 6 if isinstance(av, int) and not isinstance(av, bool) else None,
                        dil=v["dil"] if v.get("dil") in ("tr", "en") else None)
        return tamam(hesap=gorunum(depo.hesap(h["id"])))

    async def indir(request: web.Request) -> web.Response:
        h, _ = oturum(request)
        depo.olay(h["id"], "indir")
        return web.Response(text=json.dumps(depo.disari(h["id"]), ensure_ascii=False, indent=1),
                            content_type="application/json",
                            headers={"Content-Disposition": 'attachment; filename="karaokeio-verilerim.json"', "Cache-Control": "no-store"})

    async def sil(request: web.Request) -> web.Response:
        h, _ = oturum(request)
        await parola_sor(request, h, (await govde(request)).get("parola"))
        depo.kapat(h["id"])
        posta_at(h["eposta"], "silindi", h["dil"], tarih=tarih(time.time() + S.SILME_GUN * S.GUN))
        yanit = tamam(silinme_gun=S.SILME_GUN)
        cerez_sil(yanit, request)
        return yanit

    # --- onaylar, oturumlar ---------------------------------------------------------------------
    async def ticari(request: web.Request) -> web.Response:
        h, _ = oturum(request)
        onay = (await govde(request)).get("onay")
        if not isinstance(onay, bool):
            return hata(400, "İstek okunamadı.")
        if onay and not depo.onay_var(h["id"], "ticari"):
            depo.onay_ver(h["id"], "ticari", surum)
            depo.olay(h["id"], "ticari_onay")
        elif not onay and depo.onay_geri(h["id"], "ticari"):
            depo.olay(h["id"], "ticari_geri")
        return tamam(hesap=gorunum(h))

    async def kosullar(request: web.Request) -> web.Response:
        """Koşullar değişince girişte yeniden onay (H3): kabul edilen sürüm ve zaman yazılır."""
        h, _ = oturum(request)
        if (await govde(request)).get("kabul") is not True:
            return hata(400, "Devam etmek için Kullanım Koşulları'nı kabul etmelisin.")
        if depo.onay_var(h["id"], "kosullar") != surum:
            depo.onay_ver(h["id"], "kosullar", surum)
        return tamam(hesap=gorunum(h))

    async def oturumlar(request: web.Request) -> web.Response:
        h, belirtec = oturum(request)
        return tamam(oturumlar=depo.oturumlar(h["id"], belirtec))

    async def otekilerden_cik(request: web.Request) -> web.Response:
        h, belirtec = oturum(request)
        return tamam(kapanan=depo.otekileri_kapat(h["id"], belirtec))

    # --- bakım ------------------------------------------------------------------------------------
    async def bakim() -> None:
        while True:
            try:
                depo.bakim()
            except Exception:
                pass
            await asyncio.sleep(3600)

    async def basla(_: web.Application) -> None:
        ozet_kilit.append(asyncio.Semaphore(2))      # argon2 64 MB ister: aynı anda en çok iki özet
        gorevler.add(asyncio.ensure_future(bakim()))

    async def bitir(_: web.Application) -> None:
        for g in list(gorevler):
            g.cancel()
        depo.kapat_db()

    async def bosalt() -> None:
        """Sınama: arka plandaki e-posta gönderimleri bitsin."""
        bekleyen = [g for g in gorevler if g.get_coro().__name__ != "bakim"]
        if bekleyen:
            await asyncio.gather(*bekleyen, return_exceptions=True)

    app["kio_hesap_depo"], app["kio_hesap_bosalt"], app["kio_hesap_sinirlar"] = depo, bosalt, (giris_ep, giris_ip, istek_sinir, alici_sinir)
    app.on_startup.append(basla)
    app.on_cleanup.append(bitir)
    for yol, uc in (("kayit", kayit), ("dogrula", dogrula), ("giris", giris), ("cikis", cikis), ("sifre-iste", sifre_iste),
                    ("sifre-yenile", sifre_yenile), ("parola", parola_degis), ("eposta", eposta_degis),
                    ("eposta-dogrula", eposta_dogrula), ("profil", profil), ("sil", sil), ("ticari", ticari),
                    ("kosullar", kosullar), ("oturumlar/otekiler", otekilerden_cik)):
        app.router.add_post(f"/api/{yol}", uc)
    app.router.add_get("/api/ben", ben)
    app.router.add_get("/api/indir", indir)
    app.router.add_get("/api/oturumlar", oturumlar)
    return app
