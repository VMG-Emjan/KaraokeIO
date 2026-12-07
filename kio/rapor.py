"""Rapor kaydı: odadaki uygunsuz içerik raporları yöneticilerin bakması için.

Oda klasörü oda kapanınca silindiğinden raporlar ayrı yerde durur:
<kok>/<YYYYMMDD-HHMMSS>-<KOD>-<id>/rapor.json (+ raporlandığı andaki kopya: foto.jpg ya da
kopya.<uzantı>; sohbet mesajının metni rapor.json'da "icerik"). 2026-11-23 (Hukuki Uyum K7):
profil (foto, ad) dışında sohbet mesajı, kayıt, altyazı ve emoji de raporlanır; modun verdiği
öğe kimliği ("oge") tekrar anahtarına girer, böylece aynı kişinin farklı mesajları ayrı raporlanır.
SAKLA_GUN sonra kopyalarıyla birlikte kendiliğinden silinir. IP yalnız bellekte, sıklık sınırı için;
dosyaya girmez. Raporun içeriği notlara ve günlüğe girmez (Güven, 2026-10-24).
Bakmak için: tools/raporlar.py. Ayrıntı: 06 Kararlar/KIO Raporlama ve Oylama Planı.md §3.5.
"""
from __future__ import annotations

import json
import secrets
import shutil
import time
from pathlib import Path

SAKLA_GUN = 30
SAATTE = 10           # IP başına saatte en çok rapor
HATA = {
    "tekrar": "Bunu zaten raporladın.",
    "sik": "Çok fazla rapor: biraz sonra yeniden dene.",
}


class Raporlar:
    def __init__(self, kok: Path):
        self.kok = Path(kok)
        self._ip: dict[str, list[float]] = {}
        self._yapilan: set[tuple] = set()        # (oda, kimden, hedef, tür, öğe): odada bir kez (bellekte)
        self.temizlendi = 0.0                    # son temizlik (time.time; sunucu saatte bir çağırır)

    def yaz(self, tur: str, oda: str, hedef: dict, kimden: dict, *, ip: str = "",
            foto: Path | None = None, dosya: Path | None = None, icerik: str | None = None,
            oge: str | None = None, an: float | None = None) -> tuple[str | None, str | None]:
        """Raporu yazar → (rapor id, None) ya da (None, hata kodu: HATA).
        hedef / kimden: {pid, ad}; foto: raporlanan fotoğrafın dosyası (varsa foto.jpg diye kopyalanır);
        dosya: raporlanan başka içerik (kayıt, emoji, altyazı; kopya.<uzantı>); icerik: metin (sohbet mesajı);
        oge: modun öğe kimliği (mesaj, bölüm ve kayıt, emoji). Aynı kişi aynı öğeyi odada bir kez raporlar."""
        an = time.time() if an is None else an
        k = (oda, kimden["pid"], hedef["pid"], tur, oge)
        if k in self._yapilan:
            return None, "tekrar"
        son = [t for t in self._ip.get(ip, []) if an - t < 3600]
        if len(son) >= SAATTE:
            return None, "sik"
        self._ip[ip] = son + [an]
        self._yapilan.add(k)
        rid = f"{time.strftime('%Y%m%d-%H%M%S', time.localtime(an))}-{oda}-{secrets.token_hex(3)}"
        d = self.kok / rid
        d.mkdir(parents=True, exist_ok=True)
        if foto and Path(foto).exists():
            shutil.copyfile(foto, d / "foto.jpg")
        kopya = None
        if dosya and Path(dosya).exists():
            kopya = "kopya" + Path(dosya).suffix.lower()
            shutil.copyfile(dosya, d / kopya)
        bilgi = {"tur": tur, "oda": oda, "at": round(an * 1000),
                 "hedef": {"pid": hedef["pid"], "ad": hedef.get("ad", "")},
                 "kimden": {"pid": kimden["pid"], "ad": kimden.get("ad", "")},
                 "foto": (d / "foto.jpg").exists(), "sonuc": None}
        if oge is not None:
            bilgi["oge"] = oge
        if kopya:
            bilgi["dosya"] = kopya
        if icerik is not None:
            bilgi["icerik"] = icerik[:1000]
        (d / "rapor.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1), encoding="utf-8")
        return rid, None

    def sonuc_yaz(self, rid: str, sonuc: str) -> None:
        """Oylamanın sonucu ("gecti" / "dustu") rapora eklenir."""
        f = self.kok / rid / "rapor.json"
        if f.exists():
            d = json.loads(f.read_text(encoding="utf-8"))
            d["sonuc"] = sonuc
            f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")

    def liste(self) -> list[dict]:
        """En yeni en üstte: [{id, ...rapor.json}]."""
        out = []
        for d in sorted(self.kok.glob("*/rapor.json"), reverse=True):
            try:
                out.append({"id": d.parent.name, **json.loads(d.read_text(encoding="utf-8"))})
            except (OSError, ValueError):
                continue
        return out

    def temizle(self, an: float | None = None) -> int:
        """SAKLA_GUN'den eski raporları siler → silinen sayısı."""
        an = time.time() if an is None else an
        self.temizlendi, n = time.time(), 0
        for d in self.kok.glob("*"):
            f = d / "rapor.json"
            try:
                at = json.loads(f.read_text(encoding="utf-8"))["at"] / 1000
            except (OSError, ValueError, KeyError):
                at = d.stat().st_mtime
            if an - at > SAKLA_GUN * 86400:
                shutil.rmtree(d, ignore_errors=True)
                n += 1
        return n
