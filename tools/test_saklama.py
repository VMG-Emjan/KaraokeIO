#!/usr/bin/env python
"""Saklama kurallarının sınaması (2026-11-09 kararları). Ağ, şarkı ve tarayıcı gerekmez.

    python tools/test_saklama.py

Sınanan:
- Ses deposu (kio/modes/dublaj/ses.py temizle): açık odada geçmeyen videonun sesi, altyazısı, çevirileri ve iş kayıtları
  silinir; işlenen video beklenir, iş bitince silinir; kullanılan video kalır.
- Oda kapanınca (server.py ses_temizle): odanın videosunun ses klasörü gider, başka açık odanın videosu kalır.
- Ayrılmış ses ve altyazı (server.py ses_vid, Hukuki Uyum M1): yalnız /o/<KOD>/ses/... altından ve video odanın listesinde
  ya da sırasındaysa verilir; kök /ses/... ve başka odanın videosu 404; işçi ucu belirteç ister.
- Erişim günlüğü (server.py erisim_gunlugu): her istek gün dosyasına bir satır (zaman, IP, yöntem, yol, sonuç), sorgu
  dizesi ve başlık yazılmaz; LOG_GUN'den eski dosya bakımda silinir.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from aiohttp.test_utils import TestClient, TestServer  # noqa: E402

from kio.modes.dublaj import odalar as O, server as S  # noqa: E402
from kio.modes.dublaj.ses import Ses  # noqa: E402

A, B, C = "AAAAAAAAAAA", "BBBBBBBBBBB", "CCCCCCCCCCC"


def ses_deposu() -> None:
    kok = Path(tempfile.mkdtemp(prefix="kio-saklama-"))
    s = Ses(kok)
    for v in (A, B, C):
        (s.klasor(v)).mkdir(parents=True)
        for ad in ("vokal.m4a", "muzik.m4a", "altyazi.json", "altyazi.tr.json"):
            (s.klasor(v) / ad).write_bytes(b"x")
    s.isler = {A: {"durum": "hazir"}, B: {"durum": "isleniyor", "kira": time.time()}, C: {"durum": "hazir"}}
    s.alt = {A: {"durum": "var"}, C: {"durum": "var"}}
    s.ceviri = {f"{A}|tr": {"durum": "var"}, f"{C}|tr": {"durum": "var"}}
    s.kaydet()
    silinen = s.temizle({C})
    assert silinen == [A], silinen
    assert not s.klasor(A).exists() and s.klasor(B).exists() and s.klasor(C).exists()
    assert A not in s.isler and A not in s.alt and f"{A}|tr" not in s.ceviri
    assert json.loads((s.root / "isler.json").read_text(encoding="utf-8")).keys() == {B, C}, "silme diske yazılmadı"
    print("ses deposu: kullanılmayan video (ses, altyazı, çeviri, iş kaydı) silindi; kullanılan kaldı; işlenen beklendi")
    s.isler[B] = {"durum": "hazir"}
    assert s.temizle(set()) == [B, C]
    assert not any(p.is_dir() for p in s.root.iterdir()), list(s.root.iterdir())
    print("ses deposu: iş bitince işlenen video da silindi; hiç oda yokken depo boş")


async def sunucu() -> None:
    kok = Path(tempfile.mkdtemp(prefix="kio-saklama-sunucu-"))
    eski = (O.BOS_KAPAT, S.LOG_GUN)
    O.BOS_KAPAT = 0
    try:
        app = S.make_app(kok)
        async with TestClient(TestServer(app)) as c:
            r = await c.post("/oda")
            kod1 = (await r.json())["kod"]
            r = await c.post("/oda")
            kod2 = (await r.json())["kod"]
            assert (await c.get("/oda/ZZZZZ2?gizli=deger")).status == 404
            # iki odaya birer video; ikisinin de sesi depoda
            odalar = app["kio_odalar"]
            for kod, vid in ((kod1, A), (kod2, B)):
                odalar.acik[kod].videos[vid] = {"title": vid, "sections": [], "takes": {}}
                d = kok / "ses" / vid
                d.mkdir(parents=True, exist_ok=True)
                (d / "vokal.m4a").write_bytes(b"x")
                (d / "altyazi.json").write_text("{}", encoding="utf-8")
            # M1 (2026-11-23): ayrılmış ses ve altyazı yalnız oda koduyla ve odanın videosuysa; kökten ve işçi ucundan belirteçsiz yok
            for yol in ("vokal.m4a", "altyazi.json"):
                r = await c.get(f"/o/{kod1}/ses/{A}/{yol}")
                assert r.status == 200 and r.headers["Cache-Control"].startswith("private"), (yol, r.status, r.headers.get("Cache-Control"))
                assert (await c.get(f"/ses/{A}/{yol}")).status == 404, f"kök /ses/ hâlâ veriyor: {yol}"
                assert (await c.get(f"/o/{kod1}/ses/{B}/{yol}")).status == 404, f"başka odanın videosu verildi: {yol}"
                assert (await c.get(f"/isci/ses/{A}/{yol}")).status in (401, 404), f"işçi ucu belirteçsiz verdi: {yol}"
            odalar.acik[kod1].sira.append({"id": 1, "vid": B, "title": B, "kim": "x", "at": 0, "oy": []})
            assert (await c.get(f"/o/{kod1}/ses/{B}/vokal.m4a")).status == 200, "sıradaki videonun sesi verilmedi"
            odalar.acik[kod1].sira.clear()
            print("ayrılmış ses: yalnız oda koduyla ve odanın videosu (ya da sırası) için; kök adres ve başka odanın videosu 404")
            # birinci oda kapanır (kimse bağlı değil, bekleme 0): onun videosunun sesi gider, ötekinin kalır
            odalar.acik[kod2].sockets[object()] = None          # ikinci odada biri bağlı
            odalar.bos_since[kod1] = 0
            assert kod1 in odalar.kapat()
            app["kio_ses_temizle"]()
            assert not (kok / "ses" / A).exists() and (kok / "ses" / B).exists()
            print(f"oda kapanınca: {kod1}'in videosunun sesi silindi; açık {kod2}'nin videosu yerinde")
        # günlük
        gunler = sorted((kok / "log").glob("*.log"))
        assert len(gunler) == 1, gunler
        satirlar = gunler[0].read_text(encoding="utf-8").splitlines()
        parca = [x.split("\t") for x in satirlar]
        assert all(len(p) == 5 for p in parca), satirlar
        assert ["POST", "/oda", "200"] == parca[0][2:], parca[0]
        assert any(p[2:] == ["GET", "/oda/ZZZZZ2", "404"] for p in parca), parca
        assert "gizli" not in gunler[0].read_text(encoding="utf-8"), "sorgu dizesi günlüğe girdi"
        assert parca[0][1] in ("127.0.0.1", "::1"), parca[0]
        print(f"günlük: {len(satirlar)} satır, biçim zaman / IP / yöntem / yol / sonuç; sorgu dizesi yok")
        # süresi dolan gün dosyası bakımda silinir
        eski_gun = kok / "log" / "2000-01-01.log"
        eski_gun.write_text("x\n", encoding="utf-8")
        app2 = S.make_app(kok)
        app2["kio_gunluk_temizle"]()
        assert not eski_gun.exists() and gunler[0].exists()
        print(f"günlük: {S.LOG_GUN} günden eski dosya silindi, bugünkü kaldı")
    finally:
        O.BOS_KAPAT, S.LOG_GUN = eski


def main() -> None:
    ses_deposu()
    asyncio.run(sunucu())
    print("GEÇTİ")


if __name__ == "__main__":
    main()
