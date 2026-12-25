"""Yerel HTTP ucu. Yalnız 127.0.0.1; port işletim sisteminden (0); her istek X-KIO-Belirtec ister (KIO_BELIRTEC).
Electron ana süreci tek istemcidir: sayfa bu uca doğrudan erişmez, köprü (preload) ana süreç üzerinden sorar.

    GET  /durum                    cihaz (cuda / cpu), sürümler
    GET  /sarkilar                 kütüphane (canlı ilerlemeyle)
    GET  /sarki/<id>               tek şarkı
    POST /ekle      {yol}          dosyayı sıraya koy
    POST /iptal     {id}
    POST /sil       {id}
    POST /soz       {id, yol}      LRC / SRT / VTT dosyası
    POST /soz-sil   {id}
    POST /soz-sesten {id}          sözleri şarkının sesinden yaz (dok.py; sıraya girer)
    POST /disa      {id, klasor, bicim}   wav / m4a / flac
    POST /kapat                    işlemi bitir
Başlayınca stdout'a "PORT <n>" yazar.
"""
from __future__ import annotations

import hmac
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import ayir, dok, soz
from .kutuphane import Kutuphane

BELIRTEC = os.environ.get("KIO_BELIRTEC", "")
K: Kutuphane | None = None
SUNUCU: ThreadingHTTPServer | None = None


class Isleyici(BaseHTTPRequestHandler):
    def _cevap(self, kod: int, veri) -> None:
        govde = json.dumps(veri, ensure_ascii=False).encode()
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def _yetkili(self) -> bool:
        if BELIRTEC and hmac.compare_digest(self.headers.get("X-KIO-Belirtec", ""), BELIRTEC):
            return True
        self._cevap(403, {"hata": "belirteç"})
        return False

    def do_GET(self):
        if not self._yetkili():
            return
        try:
            if self.path == "/durum":
                return self._cevap(200, {**ayir.cihaz(), "python": sys.version.split()[0], "kutuphane": str(K.kok), "sesten": dok.model() is not None})
            if self.path == "/sarkilar":
                return self._cevap(200, K.liste())
            if self.path.startswith("/sarki/"):
                return self._cevap(200, K.bilgi(self.path.split("/")[2]))
            self._cevap(404, {"hata": "yok"})
        except (KeyError, FileNotFoundError):
            self._cevap(404, {"hata": "Şarkı bulunamadı."})

    def do_POST(self):
        if not self._yetkili():
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > 1 << 16:
                return self._cevap(413, {"hata": "büyük"})
            v = json.loads(self.rfile.read(n) or b"{}")
            yol = self.path
            if yol == "/ekle":
                return self._cevap(200, K.ekle(Path(v["yol"])))
            if yol == "/iptal":
                K.iptal(v["id"])
                return self._cevap(200, {"ok": True})
            if yol == "/sil":
                K.sil(v["id"])
                return self._cevap(200, {"ok": True})
            if yol == "/soz":
                return self._cevap(200, K.soz_dosyasi(v["id"], Path(v["yol"])))
            if yol == "/soz-sil":
                return self._cevap(200, K.soz_sil(v["id"]))
            if yol == "/soz-sesten":
                return self._cevap(200, K.soz_sesten(v["id"]))
            if yol == "/disa":
                return self._cevap(200, {"dosyalar": K.disa_aktar(v["id"], Path(v["klasor"]), v.get("bicim", "wav"))})
            if yol == "/kapat":
                self._cevap(200, {"ok": True})
                threading.Thread(target=SUNUCU.shutdown, daemon=True).start()
                return
            self._cevap(404, {"hata": "yok"})
        except (KeyError, FileNotFoundError):
            self._cevap(404, {"hata": "Şarkı bulunamadı."})
        except ValueError as e:
            self._cevap(400, {"hata": str(e)})
        except Exception as e:
            self._cevap(500, {"hata": f"{type(e).__name__}: {str(e)[:200]}"})

    def log_message(self, *a):
        pass


def main() -> None:
    global K, SUNUCU
    for akis in (sys.stdout, sys.stderr):        # -I PYTHONIOENCODING'i yok sayar; Windows'ta cp1252 Türkçe adda çöker
        akis.reconfigure(encoding="utf-8", errors="replace")
    if not BELIRTEC:
        sys.exit("KIO_BELIRTEC yok")
    # KIO_LRCLIB=0: LRCLIB'e hiç sorulmaz (sınamada ağ yok)
    K = Kutuphane(lrclib=(lambda *a: None) if os.environ.get("KIO_LRCLIB") == "0" else soz.lrclib)
    SUNUCU = ThreadingHTTPServer(("127.0.0.1", 0), Isleyici)
    print(f"PORT {SUNUCU.server_address[1]}", flush=True)
    SUNUCU.serve_forever()


if __name__ == "__main__":
    main()
