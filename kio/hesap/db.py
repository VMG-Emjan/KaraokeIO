"""Hesap deposu: SQLite, tek dosya (`hesap.db`), oda verisinden ayrı klasörde.

Tablolar: hesap, onay (koşullar ve ticari ileti; sürüm ve zaman), oturum, olay, belirtec (doğrulama, sıfırlama,
e-posta değiştirme), iys (İYS'ye işlenecek ticari ileti onayı kuyruğu).

Kurallar:
- Oturum ve bağlantı belirteçlerinin kendisi saklanmaz, yalnız SHA-256 özeti. Bağlantılar tek kullanımlıktır.
- Hiçbir tabloda IP yok (Değişmez #34: IP yalnız erişim günlüğünde). Oturumda yalnız kısaltılmış cihaz adı durur.
- Silinen hesap hemen kapanır (`silinme`), verisi SILME_GUN sonra bakımda gider. Onay kayıtları ispat için
  ONAY_YIL boyunca kalır: hesap satırı silinirken e-posta onay satırına yazılır (yoksa kayıt kimseye bağlanamaz).
- Bütün süreler sureler.py'de. Zaman parametresi (`an`) sınamalar için dışarıdan verilebilir.
"""
from __future__ import annotations

import hashlib
import re
import secrets
import sqlite3
import time
from pathlib import Path

from . import sureler as S

SEMA = """
CREATE TABLE IF NOT EXISTS hesap (
  id TEXT PRIMARY KEY, eposta TEXT NOT NULL UNIQUE, parola TEXT NOT NULL, ad TEXT NOT NULL, av INTEGER NOT NULL DEFAULT 0,
  dil TEXT NOT NULL DEFAULT 'tr', olusturma REAL NOT NULL, dogrulandi REAL, silinme REAL);
CREATE TABLE IF NOT EXISTS onay (
  id INTEGER PRIMARY KEY, hesap TEXT NOT NULL, tur TEXT NOT NULL, surum TEXT NOT NULL, zaman REAL NOT NULL,
  bitis REAL, eposta TEXT);
CREATE INDEX IF NOT EXISTS onay_hesap ON onay (hesap, tur);
CREATE TABLE IF NOT EXISTS oturum (
  ozet TEXT PRIMARY KEY, hesap TEXT NOT NULL, cihaz TEXT NOT NULL, olusturma REAL NOT NULL, son REAL NOT NULL);
CREATE INDEX IF NOT EXISTS oturum_hesap ON oturum (hesap);
CREATE TABLE IF NOT EXISTS olay (id INTEGER PRIMARY KEY, hesap TEXT NOT NULL, tur TEXT NOT NULL, zaman REAL NOT NULL);
CREATE INDEX IF NOT EXISTS olay_hesap ON olay (hesap);
CREATE TABLE IF NOT EXISTS belirtec (
  ozet TEXT PRIMARY KEY, hesap TEXT NOT NULL, tur TEXT NOT NULL, veri TEXT, bitis REAL NOT NULL);
CREATE TABLE IF NOT EXISTS iys (
  id INTEGER PRIMARY KEY, eposta TEXT NOT NULL, durum TEXT NOT NULL, zaman REAL NOT NULL, islendi REAL);
"""
ONAY_TUR = ("kosullar", "ticari")
BELIRTEC_TUR = ("dogrula", "sifirla", "eposta")
_EPOSTA = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s.]+$")


def ozet(belirtec: str) -> str:
    return hashlib.sha256(str(belirtec).encode()).hexdigest()


def eposta_norm(s) -> str | None:
    """Baştaki ve sondaki boşluk atılır, küçük harfe çevrilir; biçimi tutmuyorsa None."""
    s = str(s or "").strip().lower()
    return s if len(s) <= 254 and _EPOSTA.match(s) else None


class Depo:
    def __init__(self, yol: Path):
        Path(yol).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(yol))
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SEMA)

    def kapat_db(self) -> None:
        self.db.close()

    def _bir(self, sql: str, *p):
        return self.db.execute(sql, p).fetchone()

    def _hep(self, sql: str, *p) -> list:
        return self.db.execute(sql, p).fetchall()

    # --- hesap -----------------------------------------------------------------
    def hesap(self, hid: str):
        return self._bir("SELECT * FROM hesap WHERE id = ?", hid)

    def hesap_bul(self, eposta: str):
        return self._bir("SELECT * FROM hesap WHERE eposta = ?", eposta)

    def hesap_ekle(self, eposta: str, parola_ozet: str, ad: str, dil: str, kosul_surum: str, ticari: bool,
                   an: float | None = None) -> str:
        """Doğrulanmamış hesap ve onay kayıtları. Koşullar onayı şart; ticari ileti onayı isteğe bağlı."""
        an = time.time() if an is None else an
        hid = secrets.token_hex(8)
        with self.db:
            self.db.execute("INSERT INTO hesap (id, eposta, parola, ad, dil, olusturma) VALUES (?, ?, ?, ?, ?, ?)",
                            (hid, eposta, parola_ozet, ad, dil, an))
            self.db.execute("INSERT INTO onay (hesap, tur, surum, zaman) VALUES (?, 'kosullar', ?, ?)", (hid, kosul_surum, an))
            if ticari:
                self.db.execute("INSERT INTO onay (hesap, tur, surum, zaman) VALUES (?, 'ticari', ?, ?)", (hid, kosul_surum, an))
            self.db.execute("INSERT INTO olay (hesap, tur, zaman) VALUES (?, 'kayit', ?)", (hid, an))
        return hid

    def dogrula(self, hid: str, an: float | None = None) -> None:
        """E-posta doğrulandı. Ticari ileti onayı varsa İYS kuyruğuna şimdi girer (doğrulanmamış adres işlenmez)."""
        an = time.time() if an is None else an
        with self.db:
            self.db.execute("UPDATE hesap SET dogrulandi = ? WHERE id = ? AND dogrulandi IS NULL", (an, hid))
            if self.onay_var(hid, "ticari"):
                self.db.execute("INSERT INTO iys (eposta, durum, zaman) VALUES (?, 'ONAY', ?)", (self.hesap(hid)["eposta"], an))
            self.db.execute("INSERT INTO olay (hesap, tur, zaman) VALUES (?, 'dogrulama', ?)", (hid, an))

    def parola_yaz(self, hid: str, parola_ozet: str) -> None:
        with self.db:
            self.db.execute("UPDATE hesap SET parola = ? WHERE id = ?", (parola_ozet, hid))

    def profil_yaz(self, hid: str, ad: str | None = None, av: int | None = None, dil: str | None = None) -> None:
        with self.db:
            for alan, deger in (("ad", ad), ("av", av), ("dil", dil)):
                if deger is not None:
                    self.db.execute(f"UPDATE hesap SET {alan} = ? WHERE id = ?", (deger, hid))

    def eposta_yaz(self, hid: str, yeni: str, an: float | None = None) -> None:
        """E-posta değişir; ticari ileti onayı varsa İYS'de eski adres RET, yeni adres ONAY olur."""
        an = time.time() if an is None else an
        with self.db:
            eski = self.hesap(hid)["eposta"]
            self.db.execute("UPDATE hesap SET eposta = ? WHERE id = ?", (yeni, hid))
            if self.onay_var(hid, "ticari"):
                self.db.execute("INSERT INTO iys (eposta, durum, zaman) VALUES (?, 'RET', ?)", (eski, an))
                self.db.execute("INSERT INTO iys (eposta, durum, zaman) VALUES (?, 'ONAY', ?)", (yeni, an))

    def kapat(self, hid: str, an: float | None = None) -> None:
        """Hesabı sil isteği: hesap hemen kapanır (giriş yok, oturumlar ve bağlantılar düşer), onaylar biter;
        veri SILME_GUN sonra bakımda silinir."""
        an = time.time() if an is None else an
        with self.db:
            if self.onay_var(hid, "ticari"):
                self.db.execute("INSERT INTO iys (eposta, durum, zaman) VALUES (?, 'RET', ?)", (self.hesap(hid)["eposta"], an))
            self.db.execute("UPDATE hesap SET silinme = ? WHERE id = ? AND silinme IS NULL", (an, hid))
            self.db.execute("UPDATE onay SET bitis = ? WHERE hesap = ? AND bitis IS NULL", (an, hid))
            self.db.execute("DELETE FROM oturum WHERE hesap = ?", (hid,))
            self.db.execute("DELETE FROM belirtec WHERE hesap = ?", (hid,))
            self.db.execute("INSERT INTO olay (hesap, tur, zaman) VALUES (?, 'sil', ?)", (hid, an))

    # --- onay ------------------------------------------------------------------
    def onay_var(self, hid: str, tur: str) -> str | None:
        """Geçerli onayın sürümü; onay yoksa ya da geri alındıysa None."""
        r = self._bir("SELECT surum FROM onay WHERE hesap = ? AND tur = ? AND bitis IS NULL ORDER BY id DESC LIMIT 1", hid, tur)
        return r["surum"] if r else None

    def onay_ver(self, hid: str, tur: str, surum: str, an: float | None = None) -> None:
        """Yeni onay; aynı türün önceki geçerli kaydı biter (koşulların yeni sürümü). Ticari onay İYS kuyruğuna girer."""
        an = time.time() if an is None else an
        with self.db:
            vardi = self.onay_var(hid, tur)
            self.db.execute("UPDATE onay SET bitis = ? WHERE hesap = ? AND tur = ? AND bitis IS NULL", (an, hid, tur))
            self.db.execute("INSERT INTO onay (hesap, tur, surum, zaman) VALUES (?, ?, ?, ?)", (hid, tur, surum, an))
            h = self.hesap(hid)
            if tur == "ticari" and not vardi and h["dogrulandi"]:
                self.db.execute("INSERT INTO iys (eposta, durum, zaman) VALUES (?, 'ONAY', ?)", (h["eposta"], an))

    def onay_geri(self, hid: str, tur: str, an: float | None = None) -> bool:
        """Onayı geri alır (ticari ileti: İYS kuyruğuna RET). Geçerli onay yoksa False."""
        an = time.time() if an is None else an
        with self.db:
            if not self.onay_var(hid, tur):
                return False
            self.db.execute("UPDATE onay SET bitis = ? WHERE hesap = ? AND tur = ? AND bitis IS NULL", (an, hid, tur))
            h = self.hesap(hid)
            if tur == "ticari" and h["dogrulandi"]:
                self.db.execute("INSERT INTO iys (eposta, durum, zaman) VALUES (?, 'RET', ?)", (h["eposta"], an))
        return True

    # --- İYS kuyruğu (gönderim Aşama 4'te) ----------------------------------------
    def iys_bekleyen(self) -> list:
        return self._hep("SELECT * FROM iys WHERE islendi IS NULL ORDER BY id")

    def iys_islendi(self, kimlik: int, an: float | None = None) -> None:
        with self.db:
            self.db.execute("UPDATE iys SET islendi = ? WHERE id = ?", (time.time() if an is None else an, kimlik))

    # --- oturum ----------------------------------------------------------------
    def oturum_ac(self, hid: str, cihaz: str, an: float | None = None) -> str:
        an = time.time() if an is None else an
        belirtec = secrets.token_urlsafe(32)
        with self.db:
            self.db.execute("INSERT INTO oturum (ozet, hesap, cihaz, olusturma, son) VALUES (?, ?, ?, ?, ?)",
                            (ozet(belirtec), hid, cihaz[:40], an, an))
        return belirtec

    def oturum_bul(self, belirtec: str, an: float | None = None):
        """Geçerli oturumun hesabı; oturum yoksa, eskimişse ya da hesap kapalıysa None. Son görülme seyrek yazılır."""
        an = time.time() if an is None else an
        o = self._bir("SELECT * FROM oturum WHERE ozet = ?", ozet(belirtec)) if belirtec else None
        if not o:
            return None
        if an - o["son"] > S.OTURUM_GUN * S.GUN:
            self.oturum_kapat(belirtec)
            return None
        h = self.hesap(o["hesap"])
        if not h or h["silinme"]:
            return None
        if an - o["son"] > S.OTURUM_YENILE:
            with self.db:
                self.db.execute("UPDATE oturum SET son = ? WHERE ozet = ?", (an, o["ozet"]))
        return h

    def oturum_kapat(self, belirtec: str) -> None:
        with self.db:
            self.db.execute("DELETE FROM oturum WHERE ozet = ?", (ozet(belirtec),))

    def otekileri_kapat(self, hid: str, belirtec: str | None) -> int:
        """Bu oturum dışındakileri kapatır (belirteç yoksa hepsini) → kapanan sayısı."""
        with self.db:
            c = self.db.execute("DELETE FROM oturum WHERE hesap = ? AND ozet != ?", (hid, ozet(belirtec) if belirtec else ""))
        return c.rowcount

    def oturumlar(self, hid: str, belirtec: str | None = None) -> list[dict]:
        bu = ozet(belirtec) if belirtec else ""
        return [{"id": o["ozet"][:8], "cihaz": o["cihaz"], "olusturma": o["olusturma"], "son": o["son"], "bu": o["ozet"] == bu}
                for o in self._hep("SELECT * FROM oturum WHERE hesap = ? ORDER BY son DESC", hid)]

    # --- bağlantı belirteçleri ---------------------------------------------------
    def belirtec_ver(self, hid: str, tur: str, saat: float, veri: str | None = None, an: float | None = None) -> str:
        """Tek kullanımlık bağlantı belirteci; aynı türün önceki bağlantısı geçersiz olur."""
        an = time.time() if an is None else an
        belirtec = secrets.token_urlsafe(32)
        with self.db:
            self.db.execute("DELETE FROM belirtec WHERE hesap = ? AND tur = ?", (hid, tur))
            self.db.execute("INSERT INTO belirtec (ozet, hesap, tur, veri, bitis) VALUES (?, ?, ?, ?, ?)",
                            (ozet(belirtec), hid, tur, veri, an + saat * 3600))
        return belirtec

    def belirtec_kullan(self, belirtec: str, tur: str, an: float | None = None):
        """Bağlantıyı tüketir → {hesap, veri} satırı; yoksa, türü tutmuyorsa ya da süresi dolduysa None."""
        an = time.time() if an is None else an
        with self.db:
            r = self._bir("SELECT * FROM belirtec WHERE ozet = ? AND tur = ?", ozet(belirtec), tur) if belirtec else None
            if not r:
                return None
            self.db.execute("DELETE FROM belirtec WHERE ozet = ?", (r["ozet"],))
        h = self.hesap(r["hesap"])
        return r if r["bitis"] >= an and h and not h["silinme"] else None

    # --- olay, dışa aktarma ------------------------------------------------------
    def olay(self, hid: str, tur: str, an: float | None = None) -> None:
        with self.db:
            self.db.execute("INSERT INTO olay (hesap, tur, zaman) VALUES (?, ?, ?)", (hid, tur, time.time() if an is None else an))

    def disari(self, hid: str) -> dict:
        """Hesabın bütün verisi (KVKK m.11: "verilerimi indir"). Parola özeti ve belirteç özetleri verilmez."""
        h = self.hesap(hid)
        return {
            "hesap": {k: h[k] for k in ("eposta", "ad", "av", "dil", "olusturma", "dogrulandi")},
            "onaylar": [{k: o[k] for k in ("tur", "surum", "zaman", "bitis")}
                        for o in self._hep("SELECT * FROM onay WHERE hesap = ? ORDER BY id", hid)],
            "oturumlar": [{k: o[k] for k in ("cihaz", "olusturma", "son")}
                          for o in self._hep("SELECT * FROM oturum WHERE hesap = ? ORDER BY son DESC", hid)],
            "olaylar": [{k: o[k] for k in ("tur", "zaman")} for o in self._hep("SELECT * FROM olay WHERE hesap = ? ORDER BY id", hid)],
        }

    # --- bakım -------------------------------------------------------------------
    def _sil(self, h, an: float, iz: bool) -> None:
        """Hesabın bütün satırları. iz: onay kayıtları ispat için kalır, e-posta onay satırına yazılır."""
        hid = h["id"]
        if iz:
            self.db.execute("UPDATE onay SET bitis = COALESCE(bitis, ?), eposta = ? WHERE hesap = ?", (an, h["eposta"], hid))
        else:
            self.db.execute("DELETE FROM onay WHERE hesap = ?", (hid,))
        for tablo in ("oturum", "belirtec", "olay"):
            self.db.execute(f"DELETE FROM {tablo} WHERE hesap = ?", (hid,))
        self.db.execute("DELETE FROM hesap WHERE id = ?", (hid,))

    def bakim(self, an: float | None = None) -> dict:
        """Süresi dolanları siler → sayılar. Saatte bir ve açılışta çağrılır (server.py)."""
        an = time.time() if an is None else an
        n = {}
        with self.db:
            silinen = self._hep("SELECT * FROM hesap WHERE silinme IS NOT NULL AND silinme < ?", an - S.SILME_GUN * S.GUN)
            for h in silinen:
                self._sil(h, an, iz=True)
            dogrulanmayan = self._hep("SELECT * FROM hesap WHERE dogrulandi IS NULL AND silinme IS NULL AND olusturma < ?",
                                      an - S.DOGRULANMAMIS_GUN * S.GUN)
            for h in dogrulanmayan:
                self._sil(h, an, iz=False)
            n["hesap"], n["dogrulanmamis"] = len(silinen), len(dogrulanmayan)
            for ad, sql, sinir in (
                    ("olay", "DELETE FROM olay WHERE zaman < ?", an - S.OLAY_GUN * S.GUN),
                    ("oturum", "DELETE FROM oturum WHERE son < ?", an - S.OTURUM_GUN * S.GUN),
                    ("belirtec", "DELETE FROM belirtec WHERE bitis < ?", an),
                    ("onay", "DELETE FROM onay WHERE bitis IS NOT NULL AND bitis < ?", an - S.ONAY_YIL * 365 * S.GUN),
                    ("iys", "DELETE FROM iys WHERE islendi IS NOT NULL AND islendi < ?", an - S.IYS_ISLENEN_GUN * S.GUN)):
                n[ad] = self.db.execute(sql, (sinir,)).rowcount
        return n
