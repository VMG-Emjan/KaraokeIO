"""Kütüphane ve iş sırası. Her şarkı <kütüphane>/<kimlik>/ klasöründe:
    bilgi.json   ad, sanatçı, süre, kaynak dosyanın adı (yolu değil), durum
    vokal.flac, muzik.flac   kayıpsız (dışa aktarma için)
    vokal.m4a (64k mono), muzik.m4a (128k stereo)   çalma ve Aşama 2'de P2P
    kapak.jpg    dosyada gömülü kapak varsa
    soz.json     sözler (varsa; LRCLIB, kullanıcının dosyası ya da şarkının sesinden: dok.py)
    video.webm   dosya videoysa odada gösterilecek sessiz 480p kopya (en çok 10 dk'lık şarkıda)
Kaynak dosya kopyalanmaz. Ayırma tek tek yapılır (GPU / CPU'yu bir iş kullanır), kalanlar sırada bekler.
"""
from __future__ import annotations

import json
import shutil
import threading
import time
import traceback
from pathlib import Path

from . import ayir, dok, medya, soz, yollar

PARCALAR = ("vokal", "muzik")


class Kutuphane:
    def __init__(self, kok: Path | None = None, lrclib=soz.lrclib, sesten=dok.yaz):
        self.kok = kok or yollar.kutuphane()
        self.lrclib = lrclib
        self.sesten = sesten
        self.isler: dict[str, dict] = {}      # kimlik → canlı iş durumu (sırada / ayrılıyor / kodlanıyor / sözler)
        self.sira: list[tuple[str, Path, dict]] = []   # kimlik, kaynak dosya, medya.bilgi (yalniz_video, yalniz_soz: ses zaten hazır)
        self.kosul = threading.Condition()
        self.dosya = threading.RLock()        # bilgi.json: Windows okunan dosyanın üstüne yazdırmaz (ekran listeyi saniyede bir okur)
        threading.Thread(target=self._dongu, daemon=True).start()

    # ---- kütüphane ----
    def klasor(self, kid: str) -> Path:
        if not (len(kid) == 16 and all(c in "0123456789abcdef" for c in kid)):
            raise KeyError(kid)
        return self.kok / kid

    def bilgi(self, kid: str) -> dict:
        with self.dosya:
            b = json.loads((self.klasor(kid) / "bilgi.json").read_text(encoding="utf-8"))
        canli = self.isler.get(kid)
        if canli:
            b.update(canli)
        return b

    def _bilgi_yaz(self, kid: str, **guncelle) -> dict:
        yol = self.klasor(kid) / "bilgi.json"
        with self.dosya:
            b = json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else {}
            b.update(guncelle)
            gecici = yol.with_suffix(".tmp")
            gecici.write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")
            for kalan in range(40, -1, -1):          # başka program (virüs tarayıcı) dosyayı tutuyorsa en çok 2 sn beklenir
                try:
                    gecici.replace(yol)
                    break
                except PermissionError:
                    if not kalan:
                        raise
                    time.sleep(0.05)
        return b

    def liste(self) -> list[dict]:
        out = []
        for k in self.kok.iterdir():
            if (k / "bilgi.json").exists():
                try:
                    out.append(self.bilgi(k.name))
                except (OSError, ValueError, KeyError):
                    continue
        return sorted(out, key=lambda b: b.get("eklendi", 0), reverse=True)

    def sil(self, kid: str) -> None:
        self.iptal(kid)
        shutil.rmtree(self.klasor(kid), ignore_errors=True)

    # ---- iş sırası ----
    def ekle(self, yol: Path) -> dict:
        """Dosyayı sıraya koyar. Aynı dosya daha önce ayrıldıysa yeniden ayrılmaz."""
        yol = Path(yol)
        if not yol.is_file():
            raise ValueError("Dosya bulunamadı.")
        if yol.suffix.lower() not in medya.UZANTILAR:
            raise ValueError("Bu dosya türü desteklenmiyor. Ses ya da video dosyası seç (mp3, wav, flac, m4a, mp4…).")
        b = medya.bilgi(yol)
        if not b["ses"]:
            raise ValueError("Dosyada ses yok.")
        if b["sure"] > medya.EN_COK_SN:
            raise ValueError("Dosya 20 dakikadan uzun.")
        kid = medya.kimlik(yol)
        k = self.klasor(kid)
        if (k / "bilgi.json").exists():
            mevcut = self.bilgi(kid)
            if mevcut.get("durum") == "hazir" and self._video_gerek(kid, b):   # görüntüsü alınmadan ayrılmış: yalnız görüntü
                self._siraya(kid, yol, {**b, "yalniz_video": True})
                return self.bilgi(kid)
            if mevcut.get("durum") in ("hazir", "sirada", "ayriliyor", "kodlaniyor"):
                return mevcut
        k.mkdir(parents=True, exist_ok=True)
        kapak = medya.kapak_al(yol, k / "kapak.jpg") if b["kapak"] else False
        ad = b["ad"] or yol.stem
        self._bilgi_yaz(kid, id=kid, ad=ad, sanatci=b["sanatci"], album=b["album"], sure=round(b["sure"], 2),
                        dosya=yol.name, kapak=kapak, soz=None, durum="sirada", hata=None, eklendi=time.time())
        self._siraya(kid, yol, b)
        return self.bilgi(kid)

    def _siraya(self, kid: str, yol: Path, b: dict) -> None:
        with self.kosul:
            self.isler[kid] = {"durum": "sirada", "yuzde": 0, "kalan_sn": None}
            self.sira.append((kid, yol, b))
            self.kosul.notify()

    def _video_gerek(self, kid: str, b: dict) -> bool:
        return bool(b["video"]) and b["sure"] <= medya.VIDEO_EN_COK_SN and not (self.klasor(kid) / "video.webm").exists()

    def _video(self, kid: str, yol: Path, b: dict, canli: dict) -> None:
        """Görüntünün oda kopyası. Yapılamaması şarkıyı bozmaz: odada bugünkü gibi kapak ve sözler görünür."""
        if self._video_gerek(kid, b):
            var = medya.video_yap(yol, self.klasor(kid) / "video.webm", b["sure"], b["ses_bas"], b["piksel"], lambda: canli.get("iptal", False))
            self._bilgi_yaz(kid, video=var)

    def iptal(self, kid: str) -> None:
        with self.kosul:
            hazirdi = any(k == kid and (b.get("yalniz_video") or b.get("yalniz_soz")) for k, _, b in self.sira)
            self.sira = [x for x in self.sira if x[0] != kid]
            if kid in self.isler:
                self.isler[kid]["iptal"] = True
                if self.isler[kid]["durum"] == "sirada":
                    self.isler.pop(kid)
                    if not hazirdi:                  # sırada yalnız görüntüsü ya da sözleri bekleyen şarkı hazır kalır
                        self._bilgi_yaz(kid, durum="iptal")

    def _dongu(self) -> None:
        while True:
            with self.kosul:
                while not self.sira:
                    self.kosul.wait()
                kid, yol, b = self.sira.pop(0)
            self._isle(kid, yol, b)

    def _isle(self, kid: str, yol: Path, kaynak: dict) -> None:
        canli = self.isler.get(kid)
        if canli is None:
            return
        k = self.klasor(kid)
        if kaynak.get("yalniz_video") or kaynak.get("yalniz_soz"):
            try:
                if kaynak.get("yalniz_soz"):
                    self._sesten(kid, canli)
                else:
                    canli.update(durum="kodlaniyor", yuzde=95)
                    self._video(kid, yol, kaynak, canli)
            except Exception:
                traceback.print_exc()
            self.isler.pop(kid, None)
            return
        try:
            canli.update(durum="ayriliyor", yuzde=0)
            x = medya.coz(yol)

            def ilerleme(oran, kalan):
                canli.update(yuzde=round(oran * 95), kalan_sn=None if kalan is None else round(kalan))
            vokal, muzik = ayir.ayir(x, ilerleme, lambda: canli.get("iptal", False))
            canli.update(durum="kodlaniyor", yuzde=95, kalan_sn=None)
            for ad, sinyal, kanal in (("vokal", vokal, 1), ("muzik", muzik, 2)):
                medya.yaz(sinyal, k / f"{ad}.flac", "flac", 2)
                medya.yaz(sinyal, k / f"{ad}.m4a", "m4a", kanal)
            self._video(kid, yol, kaynak, canli)
            b = self.bilgi(kid)
            sz = self.lrclib(b.get("sanatci", ""), b.get("ad", ""), float(b.get("sure") or 0))
            if sz and not (k / "soz.json").exists():
                self._soz_yaz(kid, soz.latinle(sz))
            if not (k / "soz.json").exists():
                try:
                    self._sesten(kid, canli)             # iptal yalnız sözleri bırakır: şarkı ayrıldı, hazır
                except Exception:
                    traceback.print_exc()
            self.isler.pop(kid, None)
            self._bilgi_yaz(kid, durum="hazir", hata=None)
        except ayir.Iptal:
            self.isler.pop(kid, None)
            for ad in PARCALAR:
                for uz in ("flac", "m4a"):
                    (k / f"{ad}.{uz}").unlink(missing_ok=True)
            self._bilgi_yaz(kid, durum="iptal")
        except Exception as e:
            self.isler.pop(kid, None)
            traceback.print_exc()
            self._bilgi_yaz(kid, durum="hata", hata=f"{type(e).__name__}: {str(e)[:200]}")

    # ---- sözler ve dışa aktarma ----
    def _soz_yaz(self, kid: str, d: dict) -> None:
        (self.klasor(kid) / "soz.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        self._bilgi_yaz(kid, soz=d.get("kaynak"))

    def _sesten(self, kid: str, canli: dict) -> None:
        """Sözleri vokalden yazar (dok.py). Olmazsa şarkı sözsüz kalır."""
        canli.update(durum="sozler", yuzde=0, kalan_sn=None)
        k = self.klasor(kid)
        d = self.sesten(k / "vokal.m4a", float(self.bilgi(kid).get("sure") or 0), lambda y: canli.update(yuzde=y), lambda: canli.get("iptal", False))
        if (k / "bilgi.json").exists() and not (k / "soz.json").exists():       # bu arada silinmiş ya da dosyadan eklenmiş olabilir
            if d:
                self._soz_yaz(kid, d)
            elif not canli.get("iptal"):
                self._bilgi_yaz(kid, sozsuz=True)

    def soz_sesten(self, kid: str) -> dict:
        """Hazır şarkının sözlerini sesinden yazmayı sıraya koyar (eskiden ayrılmış şarkılar)."""
        b = self.bilgi(kid)
        if b.get("durum") == "hazir" and not b.get("soz"):
            if dok.model() is None:
                raise ValueError("Sözleri sesten yazma bu kurulumda yok.")
            self._bilgi_yaz(kid, sozsuz=False)
            self._siraya(kid, self.klasor(kid) / "vokal.m4a", {"yalniz_soz": True})
        return self.bilgi(kid)

    def soz_dosyasi(self, kid: str, yol: Path) -> dict:
        d = soz.latinle(soz.dosyadan(Path(yol)))
        self._soz_yaz(kid, d)
        return self.bilgi(kid)

    def soz_sil(self, kid: str) -> dict:
        (self.klasor(kid) / "soz.json").unlink(missing_ok=True)
        self._bilgi_yaz(kid, soz=None)
        return self.bilgi(kid)

    def disa_aktar(self, kid: str, hedef: Path, bicim: str) -> list[str]:
        if bicim not in ("wav", "m4a", "flac"):
            raise ValueError("biçim")
        b = self.bilgi(kid)
        if b.get("durum") != "hazir":
            raise ValueError("Şarkı henüz hazır değil.")
        hedef = Path(hedef)
        hedef.mkdir(parents=True, exist_ok=True)
        temel = "".join(c for c in b["ad"] if c not in '<>:"/\\|?*').strip() or kid
        out = []
        for ad, etiket in (("vokal", "Vokal"), ("muzik", "Müzik")):
            f = hedef / f"{temel} - {etiket}.{bicim}"
            medya.donustur(self.klasor(kid) / f"{ad}.flac", f, bicim)
            out.append(str(f))
        return out
