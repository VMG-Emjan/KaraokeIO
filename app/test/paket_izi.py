"""Paketteki Python'la gerçek bir ayırma yapar; yüklenen modülleri ve DLL'leri yazar. derle.py'deki ayıklama listesi
(AT_SITE) bu izle çıkarıldı; torch ya da demucs sürümü değişince yeniden alınır. Windows'ta çalışır.

    app/derleme/python/python.exe -I app/test/paket_izi.py app/derleme iz.json

Çıktıdaki "hiç yüklenmeyen" klasörler ayıklama adayıdır; ayıkladıktan sonra tools/test_uygulama.py --exe ile sınanır.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as W
import json
import os
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")       # -I, PYTHONIOENCODING'i yok sayar
KOK = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(KOK / "py"))
os.environ["TORCH_HOME"] = str(KOK / "modeller")
os.environ["KIO_ORTAK"] = str(KOK / "ortak")


def ayir_ve_latinle() -> None:
    import numpy as np
    from kio_app import ayir, kutuphane, medya, soz  # noqa: F401  (uygulamanın yüklediği her şey)

    t0 = time.time()
    print(ayir.cihaz())
    n = np.arange(44100 * 12)
    x = (np.stack([np.sin(n * 0.03), np.sin(n * 0.05)]) * 0.3).astype(np.float32)
    v, m = ayir.ayir(x)
    print(f"ayırma {time.time() - t0:.1f} sn, vokal + müzik ≈ özgün: {float(np.abs(v + m - x).mean()):.5f}")
    for t in ("Привет мир", "こんにちは世界", "你好", "안녕하세요"):
        print(" ", soz.latinle({"satirlar": [{"s": 0, "e": 1, "t": t}]})["satirlar"][0]["t"])


def dllar() -> list[str]:
    k32, ps = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    k32.GetCurrentProcess.restype = W.HANDLE
    ps.EnumProcessModules.argtypes = [W.HANDLE, ctypes.POINTER(W.HMODULE), W.DWORD, ctypes.POINTER(W.DWORD)]
    ps.GetModuleFileNameExW.argtypes = [W.HANDLE, W.HMODULE, W.LPWSTR, W.DWORD]
    h = k32.GetCurrentProcess()
    mods, n = (W.HMODULE * 4096)(), W.DWORD()
    ps.EnumProcessModules(h, mods, ctypes.sizeof(mods), ctypes.byref(n))
    out = []
    for i in range(n.value // ctypes.sizeof(W.HMODULE)):
        b = ctypes.create_unicode_buffer(1024)
        ps.GetModuleFileNameExW(h, mods[i], b, 1024)
        out.append(b.value)
    return sorted(out)


def yuklenmeyenler(moduller: set[str], derin: int = 3) -> list[str]:
    """site-packages'ta hiçbir modülü yüklenmeyen paket klasörleri (en üsttekiler, 5+ dosyalılar)."""
    site = KOK / "python" / "Lib" / "site-packages"
    out: list[str] = []
    klasorler = []
    for kok, alt, _ in os.walk(site):              # dist-info'lara girilmez: torch'un lisans klasörlerinde yol çok uzun
        alt[:] = [a for a in alt if a != "__pycache__" and not a.endswith("-info")]
        klasorler += [Path(kok) / a for a in alt]
    for d in sorted(klasorler):
        rel = d.relative_to(site).parts
        ad = ".".join(rel)
        if len(rel) > derin or any(ad.startswith(u + ".") for u in out):
            continue
        if any(m == ad or m.startswith(ad + ".") for m in moduller):
            continue
        if sum(1 for p in d.rglob("*") if p.is_file()) >= 5:
            out.append(ad)
    return out


def main() -> None:
    ayir_ve_latinle()
    moduller = set(sys.modules)
    iz = {"moduller": sorted(moduller), "dll": dllar(), "yuklenmeyen": yuklenmeyenler(moduller)}
    Path(sys.argv[2]).write_text(json.dumps(iz, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(moduller)} modül, {len(iz['dll'])} DLL; hiç yüklenmeyen klasör: {len(iz['yuklenmeyen'])}")


if __name__ == "__main__":
    main()
