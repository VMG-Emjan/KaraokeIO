"""Raporlama ve oylama: modlardan bağımsız çekirdek (aiohttp'siz, saf mantık).

Odada yönetici yok; uygunsuz davranana oda oylamayla yaptırım uygular. Masa bir
odanın oylama durumudur: cezalar (kalıcı, state.json'a girer), süren tek oylama
ve kötüye kullanma sınırları (bellekte). Mod adaptörü cezanın ne demek olduğunu
uygular (çalmaz, finale girmez, yayından düşer); çekirdek yalnız kimin neye
karar verdiğini bilir.

Kurallar (Güven, 2026-10-24): hedef hariç bağlı oyuncuların yarısından fazlası
ve en az 2 Evet, 60 sn; açanın oyu Evet sayılır; odada aynı anda tek oylama;
cezalar oda boyunca, kaldırmak da oylamayla. 2 kişilik odada oylama açılmaz
("benim için" seçenekleri istemcide). Kimin ne oy verdiği yayına girmez.
Ayrıntı: 06 Kararlar/KIO Raporlama ve Oylama Planı.md.
"""
from __future__ import annotations

import os
import time

SURE = float(os.environ.get("KIO_OYLAMA_SURE") or 60)   # oylama süresi (sn; sınama kısaltır)
EN_AZ_EVET = 2        # seçmen az olsa da geçmek için en az bu kadar Evet
ACMA_ARA = 120.0      # kişi bu kadar sn'de en çok bir oylama açar
DUSEN_BEKLE = 180.0   # düşen öneri (aynı tür, aynı hedef, aynı yön) bu kadar sn yeniden açılmaz
TURLER = ("sustur", "cikar", "foto", "ad", "sira")   # sustur: kayıtlar + sohbet; cikar: bölüm finalden; foto / ad: profil;
                                                  # sira: şarkı sıradan (geçince mod cezayı hemen geri alır)
HATA = {
    "tur": "Bilinmeyen oylama.",
    "suruyor": "Önce şu oylama bitsin.",
    "kendi": "Kendin için oylama açamazsın.",
    "zaten": "Bu ceza zaten uygulanıyor.",
    "yok": "Kaldırılacak bir ceza yok.",
    "sik": "Biraz bekle: kişi 2 dakikada bir oylama açabilir.",
    "bekle": "Bu öneri az önce düştü; birkaç dakika sonra yeniden açılabilir.",
    "az": "Oylama için odada en az 3 kişi gerekir; \"benim için\" seçeneklerini kullan.",
}


def gerek(secmen: int) -> int:
    """Geçmek için gereken Evet: seçmenlerin yarısından fazlası, en az EN_AZ_EVET."""
    return max(secmen // 2 + 1, EN_AZ_EVET)


class Oylama:
    """Tek oylama. hedef: modun anahtarı (pid ya da bölüm anahtarı); kisiler: oy veremeyen hedef kişi(ler)."""

    def __init__(self, tur: str, hedef: str, acan: str, secmenler: set[str], *,
                 kaldir: bool = False, kisiler: set[str] | frozenset = frozenset(), an: float | None = None):
        self.tur, self.hedef, self.kaldir, self.acan = tur, hedef, kaldir, acan
        self.kisiler = set(kisiler)
        self.secmenler = set(secmenler)            # açıldığı an bağlı olanlar, hedef hariç; sonradan giren yok
        self.gerek = gerek(len(self.secmenler))
        self.bas = time.time() if an is None else an
        self.bitis = self.bas + SURE
        self.oylar: dict[str, bool] = {acan: True}
        self.cikan: set[str] = set()              # oy vermeden ya da verip çıkan: oyu düşer, eşik aynı kalır

    @property
    def anahtar(self) -> tuple[str, str, bool]:
        return self.tur, self.hedef, self.kaldir

    def evet(self) -> int:
        return sum(1 for v in self.oylar.values() if v)

    def hayir(self) -> int:
        return sum(1 for v in self.oylar.values() if not v)

    def oy(self, pid: str, evet: bool) -> bool:
        """Seçmenin oyu (bitene kadar değiştirebilir). Seçmen değilse False."""
        if pid not in self.secmenler or pid in self.cikan:
            return False
        self.oylar[pid] = bool(evet)
        return True

    def cikti(self, pid: str) -> None:
        if pid in self.secmenler:
            self.cikan.add(pid)
            self.oylar.pop(pid, None)

    def sonuc(self, an: float | None = None) -> str | None:
        """"gecti", "dustu" ya da None (sürüyor)."""
        if self.evet() >= self.gerek:
            return "gecti"
        olasi = len(self.secmenler - self.cikan) - self.hayir()   # Evet diyebilecek en çok kişi
        if olasi < self.gerek or (time.time() if an is None else an) >= self.bitis:
            return "dustu"
        return None

    def view(self, pid: str | None = None) -> dict:
        """Yayına giden hali: yalnız sayılar; kimin ne dediği yok (pid kendi oyunu görür)."""
        secmen = pid in self.secmenler and pid not in self.cikan
        return {"tur": self.tur, "hedef": self.hedef, "kaldir": self.kaldir,
                "evet": self.evet(), "hayir": self.hayir(), "secmen": len(self.secmenler), "gerek": self.gerek,
                "bitis": round(self.bitis * 1000), "hedefim": pid in self.kisiler,
                "benim": {"secmen": secmen, "oy": self.oylar.get(pid) if secmen else None}}


class Cezalar:
    """Uygulanan cezalar: tür → hedef anahtarları. dict'e çevrilir, dict'ten kurulur (state.json)."""

    def __init__(self, d: dict | None = None):
        self.k: dict[str, set[str]] = {t: set(map(str, (d or {}).get(t, []))) for t in TURLER}

    def var(self, tur: str, hedef: str) -> bool:
        return str(hedef) in self.k.get(tur, ())

    def uygula(self, tur: str, hedef: str, kaldir: bool = False) -> None:
        (self.k[tur].discard if kaldir else self.k[tur].add)(str(hedef))

    def dict(self) -> dict:
        return {t: sorted(h) for t, h in self.k.items() if h}


class Masa:
    """Bir odanın oylama masası: cezalar + süren tek oylama + sınırlar."""

    def __init__(self, cezalar: dict | None = None):
        self.cezalar = Cezalar(cezalar)
        self.aktif: Oylama | None = None
        self.son: Oylama | None = None                   # en son biten oylama (sonucu duyurmak için)
        self.son_acma: dict[str, float] = {}             # pid → son oylama açtığı an
        self.dusen: dict[tuple[str, str, bool], float] = {}   # öneri → yeniden açılabileceği an

    def ac(self, tur: str, hedef: str, acan: str, bagli: set[str], *, kisiler: set[str],
           kaldir: bool = False, an: float | None = None) -> tuple[Oylama | None, str | None]:
        """Oylama açar → (oylama, None) ya da (None, hata kodu: HATA). bagli: şu an bağlı oyuncular."""
        an = time.time() if an is None else an
        hedef = str(hedef)
        if tur not in TURLER:
            return None, "tur"
        if self.aktif:
            return None, "suruyor"
        if acan in kisiler:
            return None, "kendi"
        if self.cezalar.var(tur, hedef) != kaldir:
            return None, "yok" if kaldir else "zaten"
        if an - self.son_acma.get(acan, -1e18) < ACMA_ARA:
            return None, "sik"
        if an < self.dusen.get((tur, hedef, kaldir), -1e18):
            return None, "bekle"
        secmenler = set(bagli) - set(kisiler)
        if acan not in secmenler or gerek(len(secmenler)) > len(secmenler):
            return None, "az"
        self.aktif = Oylama(tur, hedef, acan, secmenler, kaldir=kaldir, kisiler=kisiler, an=an)
        self.son_acma[acan] = an
        return self.aktif, None

    def oy(self, pid: str, evet: bool, an: float | None = None) -> tuple[bool, str | None]:
        """→ (oy sayıldı mı, bittiyse sonuç)."""
        if not self.aktif:
            return False, None
        sayildi = self.aktif.oy(pid, evet)
        return sayildi, self.bak(an)

    def cikti(self, pid: str, an: float | None = None) -> str | None:
        if self.aktif:
            self.aktif.cikti(pid)
        return self.bak(an)

    def bak(self, an: float | None = None) -> str | None:
        """Süren oylama bittiyse uygular / düşürür ve sonucu verir (son oylama `self.son`da)."""
        o = self.aktif
        if not o or not (s := o.sonuc(an)):
            return None
        self.son, self.aktif = o, None
        if s == "gecti":
            self.cezalar.uygula(o.tur, o.hedef, o.kaldir)
        else:
            self.dusen[o.anahtar] = (time.time() if an is None else an) + DUSEN_BEKLE
        return s

    def dusur(self) -> Oylama | None:
        """Süren oylamayı sonuçsuz kapatır (hedef odadan silindi, bölüm silindi). Bekleme yazılmaz."""
        o, self.aktif = self.aktif, None
        return o

    def view(self, pid: str | None = None) -> dict | None:
        return self.aktif.view(pid) if self.aktif else None
