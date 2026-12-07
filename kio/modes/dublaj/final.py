"""Dublaj finali: ayrı ses (müzik + orijinal vokal) ve bölüm kayıtları, odanın miks tarifiyle tek mp3.

Telefon önizlemesi (static/index.html, miks paneli açıkken) aynı kuralları Web
Audio'da uygular; ikisi aynı sesi vermeli:
- müzik × tarif["muzik"]
- orijinal vokal × tarif["vokal"]; tarif["bolum_vokal"] açıksa kaydı olan
  bölümlerde vokal kapanır (kenarlarda FADE)
- kayıt: dosyanın 0. örneği video zamanında vt0 + nudge_ms/1000; yalnız
  bölümün içinde [s, e] çalar, kenarlarda FADE; × tarif["kayit"] × tarif["kisi"][kayıt sahibi]
- toplam tepe PEAK'i aşarsa hepsi aynı oranda kısılır (önizlemede yok; raporda yazar)
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

SR = 44100
FADE = 0.02                 # sn; tarayıcıdaki kayıt girişi (linearRamp 20 ms) ile aynı
PEAK = 0.97
EN_COK = 1.5                # sürgü %0–150
VARSAYILAN = {"muzik": 1.0, "vokal": 1.0, "kayit": 1.0, "kisi": {}, "bolum_vokal": True}
FF = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]


def seviye(x, varsayilan: float = 1.0) -> float:
    try:
        return round(min(EN_COK, max(0.0, float(x))), 2)
    except (TypeError, ValueError):
        return varsayilan


def tarif(m: dict | None) -> dict:
    """Saklanan tarif → eksiksiz, sınırları denetlenmiş tarif."""
    m = m or {}
    t = {k: seviye(m.get(k, v), v) for k, v in VARSAYILAN.items() if k in ("muzik", "vokal", "kayit")}
    t["kisi"] = {str(p): seviye(g) for p, g in (m.get("kisi") or {}).items()}
    t["bolum_vokal"] = m.get("bolum_vokal", True) is not False
    return t


def _coz(path: Path, kanal: int) -> np.ndarray:
    """Ses dosyası → (kanal, örnek) float32, SR'de."""
    raw = subprocess.run([*FF, "-i", str(path), "-f", "f32le", "-ac", str(kanal), "-ar", str(SR), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, kanal).T.copy()


def _kenar(n: int) -> np.ndarray:
    return np.linspace(0.0, 1.0, max(1, n), dtype=np.float32)


def olustur(muzik: Path, vokal: Path, kayitlar: list[dict], t: dict, out: Path) -> dict:
    """kayitlar: {"dosya", "s", "e", "bas", "pid"}; bas = kaydın 0. örneğinin video zamanı (sn)."""
    t = tarif(t)
    total = _coz(muzik, 2)
    n = total.shape[1]
    total *= t["muzik"]
    r = int(FADE * SR)

    if t["vokal"] > 0:
        voc = _coz(vokal, 2)[:, :n]
        env = np.full(voc.shape[1], t["vokal"], dtype=np.float32)
        if t["bolum_vokal"]:
            maske = np.zeros(voc.shape[1], dtype=np.float32)      # 1 = vokal kapalı
            for k in kayitlar:
                a, b = int(round(k["s"] * SR)), int(round(k["e"] * SR))
                a, b = max(0, a), min(len(maske), b)
                if b <= a:
                    continue
                maske[a:b] = 1.0
                ia = max(0, a - r)
                maske[ia:a] = np.maximum(maske[ia:a], _kenar(a - ia))
                ib = min(len(maske), b + r)
                maske[b:ib] = np.maximum(maske[b:ib], _kenar(ib - b)[::-1])
            env *= 1.0 - maske
        total[:, :voc.shape[1]] += voc * env
        del voc

    for k in kayitlar:
        g = t["kayit"] * t["kisi"].get(k["pid"], 1.0)
        if g <= 0:
            continue
        y = _coz(Path(k["dosya"]), 1)[0]
        a, b = max(k["s"], k["bas"]), min(k["e"], k["bas"] + len(y) / SR)
        ia, ib = int(round(a * SR)), min(n, int(round(b * SR)))
        if ib <= ia:
            continue
        src = int(round((a - k["bas"]) * SR))
        seg = y[src:src + (ib - ia)] * g
        ib = ia + len(seg)
        f = min(r, len(seg) // 2)
        if f:
            seg[:f] *= _kenar(f)
            seg[-f:] *= _kenar(f)[::-1]
        total[:, ia:ib] += seg

    peak = float(np.abs(total).max()) if n else 0.0
    kisma = PEAK / peak if peak > PEAK else 1.0
    if kisma < 1.0:
        total *= kisma
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([*FF, "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "libmp3lame", "-q:a", "2", str(out)],
                   input=np.ascontiguousarray(total.T).astype(np.float32).tobytes(), check=True)
    return {"saniye": round(n / SR, 1), "kayit": len(kayitlar),
            "kisma_db": round(20 * np.log10(kisma), 1) if kisma < 1.0 else 0.0, "tarif": t}
