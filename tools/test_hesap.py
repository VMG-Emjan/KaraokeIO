#!/usr/bin/env python
"""Üyelik çekirdeğinin sınaması (kio/hesap; Aşama 1, arayüz yok). Ağ ve anahtar gerekmez: e-postalar dosyaya yazılır,
bağlantılar oradan okunur; sunucu sınamanın içinde çalışır. Gereken tek paket argon2-cffi.

    python tools/test_hesap.py

Sınanan: bayrak kapalıyken /hesap/ 404; CSRF (özel başlık, Origin); kayıt → doğrulama → giriş; çerez bayrakları;
kayıtlı ve kayıtsız e-postada aynı yanıt; hatalı deneme sınırı; tek kullanımlık ve süreli bağlantılar; parola
değiştirme ve sıfırlama (oturumlar düşer); e-posta değiştirme; oturum listesi ve "ötekilerden çık"; ticari ileti
onayı ve İYS kuyruğu; koşulların yeni sürümü; verilerimi indir; hesabı sil (hemen kapanır, süre dolunca veri gider,
onay kaydı ispat için kalır); doğrulanmamış hesabın temizlenmesi; veritabanında IP ve düz parola yok.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

import aiohttp                                                   # noqa: E402
from aiohttp import web                                          # noqa: E402
from aiohttp.test_utils import TestClient, TestServer            # noqa: E402

from kio.hesap import sureler as S                               # noqa: E402
from kio.hesap.server import CEREZ, kosul_surumu, make_app       # noqa: E402

H = {"X-KIO": "1"}
SITE = "https://ornek.test"
PAROLA, YENI = "dogru-parola-1", "yepyeni-parola-2"


def istemci(sunucu: TestServer, ua: str = "") -> TestClient:
    return TestClient(sunucu, cookie_jar=aiohttp.CookieJar(unsafe=True), headers={"User-Agent": ua} if ua else None)


async def bayrak(tmp: Path) -> None:
    from kio.party.server import make_app as site_app
    os.environ.pop("KIO_HESAP", None)
    async with istemci(TestServer(site_app(tmp / "dublaj-kapali"))) as c:
        assert (await c.get("/hesap/api/ben")).status == 404
        assert (await c.post("/hesap/api/kayit", json={}, headers=H)).status == 404
        assert (await c.get("/dublaj/durum")).status == 200
    os.environ |= {"KIO_HESAP": "1", "KIO_HESAP_DIR": str(tmp / "hesap-bayrak")}
    try:
        async with istemci(TestServer(site_app(tmp / "dublaj-acik"))) as c:
            assert (await c.get("/hesap/api/ben")).status == 401
            assert (await c.get("/dublaj/durum")).status == 200
    finally:
        os.environ.pop("KIO_HESAP", None)
        os.environ.pop("KIO_HESAP_DIR", None)
    print("bayrak: KIO_HESAP kapalıyken /hesap/ 404, açıkken bağlı; misafir yolu (/dublaj/) iki durumda da açık")


async def akis(tmp: Path) -> None:
    klasor = tmp / "hesap"
    alt = make_app(klasor, site=SITE)
    app = web.Application()
    app.add_subapp("/hesap/", alt)
    depo, bosalt, sinirlar = alt["kio_hesap_depo"], alt["kio_hesap_bosalt"], alt["kio_hesap_sinirlar"]
    surum = kosul_surumu()
    assert re.fullmatch(r"\d{4}-\d\d-\d\d", surum), surum

    def sifirla() -> None:                        # sınama tek IP'den çok istek atar: sayaçlar adımlar arasında sıfırlanır
        for s in sinirlar:
            s.k.clear()

    async def postalar(kime: str) -> list[dict]:
        await bosalt()
        return [m for m in (json.loads(f.read_text(encoding="utf-8")) for f in sorted((klasor / "eposta").glob("*.json")))
                if m["kime"] == kime]

    async def bag(kime: str, yol: str) -> str:
        m = (await postalar(kime))[-1]
        b = re.search(rf"{re.escape(SITE)}/hesap/{yol}\?b=([\w-]+)", m["metin"])
        assert b, m
        return b.group(1)

    sunucu = TestServer(app)
    async with istemci(sunucu, "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36") as c, \
            istemci(sunucu, "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Safari/604.1") as tel:

        async def post(yol: str, govde: dict, ist=c, baslik: dict | None = None):
            r = await ist.post(f"/hesap/api/{yol}", json=govde, headers=H if baslik is None else baslik)
            return r.status, (await r.json() if r.content_type == "application/json" else None), r

        async def ben(ist=c):
            r = await ist.get("/hesap/api/ben")
            return r.status, (await r.json()).get("hesap")

        # 1. CSRF: özel başlık ve Origin
        ali = "Ali@Ornek.test "
        kayit = {"eposta": ali, "parola": PAROLA, "ad": "Ali", "kosullar": True}
        assert (await post("kayit", kayit, baslik={}))[0] == 403
        assert (await post("kayit", kayit, baslik=H | {"Origin": "https://kotu.example"}))[0] == 403
        assert not await postalar("ali@ornek.test")
        print("CSRF: özel başlık yoksa ya da Origin başka siteyse 403")

        # 2. kayıt: doğrulama e-postası; kayıtlı adreste yanıt aynı
        for bozuk, parca in (({"eposta": "ali"}, "e-posta"), ({"parola": "kisa"}, "en az 8"), ({"kosullar": False}, "Kullanım Koşulları")):
            d, j, _ = await post("kayit", kayit | bozuk)
            assert d == 400 and parca in j["hata"], j
        d1, j1, _ = await post("kayit", kayit, baslik=H | {"Origin": SITE})
        assert (d1, j1) == (200, {"ok": True})
        ilk = await bag("ali@ornek.test", "dogrula")                 # adres küçük harfe çevrildi, boşluk atıldı
        d, j, _ = await post("giris", {"eposta": ali, "parola": PAROLA})
        assert d == 403 and "doğrula" in j["hata"]                   # doğru parola, doğrulanmamış: bağlantı yeniden gider
        ikinci = await bag("ali@ornek.test", "dogrula")
        assert ikinci != ilk and (await post("dogrula", {"b": ilk}))[0] == 400      # yeni bağlantı eskisini geçersiz kılar
        d, j, r = await post("dogrula", {"b": ikinci}, baslik=H | {"X-Forwarded-Proto": "https"})
        cerez = r.headers["Set-Cookie"]
        assert d == 200 and j["hesap"]["eposta"] == "ali@ornek.test" and j["hesap"]["kosul_guncel"]
        assert all(x in cerez for x in (f"{CEREZ}=", "HttpOnly", "Secure", "SameSite=Lax", "Path=/")), cerez
        assert (await post("dogrula", {"b": ikinci}))[0] == 400      # tek kullanımlık
        assert (await ben())[0] == 401                               # Secure çerez düz HTTP'de geri gitmez
        d2, j2, _ = await post("kayit", kayit | {"parola": "baska-bir-parola"})
        assert (d2, j2) == (d1, j1)                                   # kayıtlı adres: aynı yanıt
        m = (await postalar("ali@ornek.test"))[-1]
        assert "zaten" in m["konu"] and "?b=" not in m["metin"]
        assert (await post("giris", {"eposta": ali, "parola": "baska-bir-parola"}))[0] == 401   # parola da değişmedi
        print("kayıt ve doğrulama: bağlantı tek kullanımlık, yenisi eskisini geçersiz kılar; çerez HttpOnly, Secure, "
              "SameSite=Lax; kayıtlı adreste yanıt aynı, parola değişmez")

        # 3. giriş: yanlış parola ile kayıtsız adres aynı yanıt; hatalı deneme sınırı
        sifirla()
        y1 = await post("giris", {"eposta": ali, "parola": "yanlis-parola"})
        y2 = await post("giris", {"eposta": "yok@ornek.test", "parola": "yanlis-parola"})
        assert y1[:2] == y2[:2] and y1[0] == 401, (y1[:2], y2[:2])
        for adres in ("ali@ornek.test", "yok@ornek.test"):
            for _ in range(4):
                assert (await post("giris", {"eposta": adres, "parola": "yanlis-parola"}))[0] == 401
            assert (await post("giris", {"eposta": adres, "parola": PAROLA}))[0] == 429     # doğru parola da geçmez
        sifirla()
        d, j, _ = await post("giris", {"eposta": ali, "parola": PAROLA})
        assert d == 200 and (await ben()) == (200, j["hesap"]) and j["hesap"]["ad"] == "Ali" and not j["hesap"]["ticari"]
        print("giriş: yanlış parola ve kayıtsız adres aynı yanıt; 5 hatalı denemeden sonra iki adres de 15 dk kilitli")

        # 4. profil, oturumlar, ötekilerden çık
        d, j, _ = await post("profil", {"ad": "  Alican Uzun Ad  ", "av": 8, "dil": "en"})
        assert (j["hesap"]["ad"], j["hesap"]["av"], j["hesap"]["dil"]) == ("Alican Uzu", 2, "en")
        assert (await post("giris", {"eposta": ali, "parola": PAROLA}, ist=tel))[0] == 200
        L = (await (await c.get("/hesap/api/oturumlar")).json())["oturumlar"]
        # üç oturum: doğrulama bağlantısı (2. adım), bu giriş ve telefondaki giriş
        assert sorted(x["cihaz"] for x in L) == ["Chrome · Windows", "Chrome · Windows", "Safari · iOS"], L
        assert [x["bu"] for x in L].count(True) == 1 and next(x for x in L if x["bu"])["cihaz"] == "Chrome · Windows"
        assert (await post("oturumlar/otekiler", {}))[1]["kapanan"] == 2
        assert (await ben(tel))[0] == 401 and (await ben())[0] == 200
        print("oturumlar: cihaz adı kısaltılmış, 'ötekilerden çık' öteki oturumu kapatır")

        # 5. parola değiştirme (giriş yapmışken) ve sıfırlama (bağlantıyla)
        assert (await post("giris", {"eposta": ali, "parola": PAROLA}, ist=tel))[0] == 200
        assert (await post("parola", {"eski": "yanlis-parola", "yeni": YENI}))[0] == 401
        assert (await post("parola", {"eski": PAROLA, "yeni": YENI}))[0] == 200
        assert (await ben(tel))[0] == 401 and (await ben())[0] == 200
        assert "password was changed" in (await postalar("ali@ornek.test"))[-1]["konu"]     # hesabın dili İngilizce (4. adım)
        sifirla()
        s1 = await post("sifre-iste", {"eposta": "yok@ornek.test"})
        s2 = await post("sifre-iste", {"eposta": ali})
        assert s1[:2] == s2[:2] == (200, {"ok": True}) and not await postalar("yok@ornek.test")
        b = await bag("ali@ornek.test", "sifirla")
        assert (await post("sifre-yenile", {"b": b, "parola": "kisa"}))[0] == 400           # bağlantı harcanmadı
        assert (await post("sifre-yenile", {"b": b, "parola": PAROLA}))[0] == 200
        assert (await post("sifre-yenile", {"b": b, "parola": YENI}))[0] == 400            # tek kullanımlık
        assert (await ben())[0] == 401                                                    # bütün oturumlar düştü
        hid = depo.hesap_bul("ali@ornek.test")["id"]
        eski = depo.belirtec_ver(hid, "sifirla", S.SIFIRLAMA_SAAT, an=time.time() - 2 * 3600)
        assert (await post("sifre-yenile", {"b": eski, "parola": YENI}))[0] == 400         # süresi dolmuş
        assert (await post("giris", {"eposta": ali, "parola": YENI}))[0] == 401
        assert (await post("giris", {"eposta": ali, "parola": PAROLA}))[0] == 200
        print("parola: değişince öteki oturumlar, sıfırlanınca bütün oturumlar düşer; bağlantı 1 saat, tek kullanımlık; "
              "kayıtsız adrese e-posta gitmez, yanıt aynı")

        # 6. e-posta değiştirme
        sifirla()
        assert (await post("kayit", {"eposta": "dolu@ornek.test", "parola": PAROLA, "kosullar": True, "ticari": True}))[0] == 200
        assert (await post("dogrula", {"b": await bag("dolu@ornek.test", "dogrula")}, ist=tel))[0] == 200
        assert [x["eposta"] + ":" + x["durum"] for x in depo.iys_bekleyen()] == ["dolu@ornek.test:ONAY"]   # doğrulanınca İYS kuyruğu
        assert (await post("eposta", {"eposta": "yeni@ornek.test", "parola": "yanlis-parola"}))[0] == 401
        e1 = await post("eposta", {"eposta": "dolu@ornek.test", "parola": PAROLA})       # adres başkasında: yanıt aynı
        e2 = await post("eposta", {"eposta": "yeni@ornek.test", "parola": PAROLA})
        assert e1[:2] == e2[:2] == (200, {"ok": True})
        assert "?b=" not in (await postalar("dolu@ornek.test"))[-1]["metin"]
        assert len(await postalar("ali@ornek.test")) >= 1 and (await ben())[1]["eposta"] == "ali@ornek.test"
        assert (await post("eposta-dogrula", {"b": await bag("yeni@ornek.test", "eposta")}))[0] == 200
        assert (await ben())[1]["eposta"] == "yeni@ornek.test"
        assert (await post("giris", {"eposta": ali, "parola": PAROLA}, ist=tel))[0] == 401
        print("e-posta değiştirme: parola sorulur, yeni adres doğrulanınca geçerli olur, eski adrese bildirim gider; "
              "adres başkasındaysa yanıt aynı")

        # 7. ticari ileti onayı ve İYS kuyruğu; koşulların yeni sürümü
        n = len(depo.iys_bekleyen())
        assert (await post("ticari", {"onay": True}))[1]["hesap"]["ticari"] is True
        assert (await post("ticari", {"onay": True}))[1]["hesap"]["ticari"] is True       # ikinci kez: kuyruk büyümez
        assert (await post("ticari", {"onay": False}))[1]["hesap"]["ticari"] is False
        K = [(x["eposta"], x["durum"]) for x in depo.iys_bekleyen()[n:]]
        assert K == [("yeni@ornek.test", "ONAY"), ("yeni@ornek.test", "RET")], K
        depo.iys_islendi(depo.iys_bekleyen()[0]["id"])
        assert len(depo.iys_bekleyen()) == n + 1
        depo.onay_ver(hid, "kosullar", "2000-01-01")                  # eski sürümü kabul etmiş gibi
        assert (await ben())[1]["kosul_guncel"] is False
        assert (await post("kosullar", {"kabul": False}))[0] == 400
        assert (await post("kosullar", {"kabul": True}))[1]["hesap"]["kosul_guncel"] is True
        assert [o["surum"] for o in depo._hep("SELECT surum FROM onay WHERE hesap = ? AND tur = 'kosullar' ORDER BY id", hid)] \
            == [surum, "2000-01-01", surum]
        print("onaylar: ticari ileti onayı verilir ve geri alınır, İYS kuyruğuna ONAY / RET düşer; koşulların yeni sürümü "
              "yeniden onaylanır, eski kayıtlar durur")

        # 8. verilerimi indir; veritabanında IP ve düz parola yok
        r = await c.get("/hesap/api/indir")
        veri = json.loads(await r.text())
        assert r.status == 200 and "attachment" in r.headers["Content-Disposition"]
        assert veri["hesap"]["eposta"] == "yeni@ornek.test" and {o["tur"] for o in veri["onaylar"]} == {"kosullar", "ticari"}
        assert {"giris", "parola", "eposta", "kayit", "dogrulama"} <= {o["tur"] for o in veri["olaylar"]} and veri["oturumlar"]
        assert "parola" not in veri["hesap"] and "argon2" not in json.dumps(veri)
        dokum = json.dumps([[dict(x) for x in depo._hep(f"SELECT * FROM {t}")] for t in ("hesap", "onay", "oturum", "olay", "belirtec", "iys")])
        assert "127.0.0.1" not in dokum and PAROLA not in dokum and YENI not in dokum and "$argon2id$" in dokum
        assert c.session.cookie_jar.filter_cookies(sunucu.make_url("/"))[CEREZ].value not in dokum     # oturum belirteci de özetle
        print("verilerimi indir: hesap, onaylar, oturumlar, olaylar (parola özeti yok); veritabanında IP, düz parola ve "
              "oturum belirteci yok")

        # 9. hesabı sil: hemen kapanır; süre dolunca veri gider, onay kaydı ispat için kalır
        assert (await post("ticari", {"onay": True}))[0] == 200
        assert (await post("sil", {"parola": "yanlis-parola"}))[0] == 401
        d, j, r = await post("sil", {"parola": PAROLA})
        assert d == 200 and j["silinme_gun"] == S.SILME_GUN and (await ben())[0] == 401
        assert (await post("giris", {"eposta": "yeni@ornek.test", "parola": PAROLA}))[0] == 401
        assert depo.iys_bekleyen()[-1]["durum"] == "RET"                                   # ticari onay vardı: İYS'ye RET
        assert "account was closed" in (await postalar("yeni@ornek.test"))[-1]["metin"]     # hesabın dili İngilizce (4. adım)
        sifirla()
        assert (await post("kayit", {"eposta": "yeni@ornek.test", "parola": PAROLA, "kosullar": True}))[:2] == (200, {"ok": True})
        assert "?b=" not in (await postalar("yeni@ornek.test"))[-1]["metin"] and depo.hesap(hid)["silinme"]
        an = time.time()
        assert depo.bakim(an + (S.SILME_GUN - 1) * S.GUN)["hesap"] == 0 and depo.hesap(hid)
        assert depo.bakim(an + (S.SILME_GUN + 1) * S.GUN)["hesap"] == 1 and depo.hesap(hid) is None
        for t in ("oturum", "olay", "belirtec"):
            assert not depo._hep(f"SELECT * FROM {t} WHERE hesap = ?", hid), t
        iz = depo._hep("SELECT * FROM onay WHERE hesap = ?", hid)
        assert iz and all(o["eposta"] == "yeni@ornek.test" and o["bitis"] for o in iz)
        assert depo.bakim(an + (S.ONAY_YIL * 365 + S.SILME_GUN + 2) * S.GUN)["onay"] >= len(iz)
        assert not depo._hep("SELECT * FROM onay WHERE hesap = ?", hid)
        print(f"hesabı sil: hemen kapanır (giriş yok, aynı adresle kayıt açılmaz); {S.SILME_GUN} gün sonra veri gider; "
              f"onay kaydı {S.ONAY_YIL} yıl kalır, sonra o da gider")

        # 10. doğrulanmamış hesap; istek ve alıcı sınırı
        sifirla()
        assert (await post("kayit", {"eposta": "bekle@ornek.test", "parola": PAROLA, "kosullar": True}))[0] == 200
        bid = depo.hesap_bul("bekle@ornek.test")["id"]
        an = time.time()
        assert depo.bakim(an + (S.DOGRULANMAMIS_GUN - 1) * S.GUN)["dogrulanmamis"] == 0
        assert depo.bakim(an + (S.DOGRULANMAMIS_GUN + 1) * S.GUN)["dogrulanmamis"] == 1
        assert depo.hesap(bid) is None and not depo._hep("SELECT * FROM onay WHERE hesap = ?", bid)
        sifirla()
        for i in range(5):
            assert (await post("sifre-iste", {"eposta": "dolu@ornek.test"}))[0] == 200
        assert len([m for m in await postalar("dolu@ornek.test") if "?b=" in m["metin"] and "sifirla" in m["metin"]]) == 3
        for i in range(5):
            assert (await post("sifre-iste", {"eposta": f"kisi{i}@ornek.test"}))[0] == 200
        assert (await post("sifre-iste", {"eposta": "dolu@ornek.test"}))[0] == 429
        print(f"doğrulanmamış hesap {S.DOGRULANMAMIS_GUN} gün sonra silinir; aynı adrese saatte en çok 3 e-posta; "
              "aynı IP'den saatte en çok 10 istek")


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="kio-hesap-"))
    try:
        asyncio.run(bayrak(tmp))
        asyncio.run(akis(tmp))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("GEÇTİ")


if __name__ == "__main__":
    main()
