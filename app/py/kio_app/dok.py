"""Sözler şarkının sesinden (Whisper "small", bu bilgisayarda): etiketle LRCLIB'de bulunamayan şarkılar için.
İndirilmiş MP4'lerde sanatçı etiketi çoğu zaman boş, LRCLIB'e hiç sorulmuyor (2026-12-25). Ses hiçbir yere gitmez.

Ayrı işlemde çalışır (python -m kio_app.dok <vokal>): iptalde öldürülür, belleği (~1 GB) iş bitince geri verir ve
torch'un OpenMP'siyle aynı işleme girmez. Çıktısı satır satır JSON: önce {"dil"}, sonra Whisper parçaları.
Ölçüm (2026-12-25, i7 / 16 iş parçacığı, CPU int8): 45 sn'lik Türkçe şarkı ~40 sn, birkaç kelime yanlış.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import medya, soz, yollar

SESLI_EN_AZ = 3.0         # sn; vokalde bundan az ses varsa çalışmaz (enstrümantalde söz uydurur; ses_iscisi.py ile aynı)
_ONCELIK = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)


def model() -> Path | None:
    """Model klasörü. KIO_WHISPER: başka klasör ya da "0" (kapalı; sınamalar). Yoksa söz sesten yazılmaz, şarkı bozulmaz."""
    k = os.environ.get("KIO_WHISPER")
    if k == "0" or not (k or os.environ.get("TORCH_HOME")):
        return None
    p = Path(k) if k else Path(os.environ["TORCH_HOME"]) / "whisper-small"
    return p if (p / "model.bin").exists() and importlib.util.find_spec("faster_whisper") else None


def sesli_araliklar(f: Path) -> list[tuple[float, float]]:
    """Vokalde ses olan aralıklar (tools/ses_iscisi.py ile aynı kural)."""
    cikti = medya._calistir([yollar.ffmpeg(), "-hide_banner", "-nostats", "-i", str(f), "-af", "silencedetect=noise=-38dB:d=0.4",
                             "-f", "null", "-"]).stderr.decode("utf-8", "replace")
    sure = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", cikti)
    son = int(sure[1]) * 3600 + int(sure[2]) * 60 + float(sure[3]) if sure else 1e9
    out, t, sessiz = [], 0.0, False
    for m in re.finditer(r"silence_(start|end): (-?\d+(?:\.\d+)?)", cikti):
        x, sessiz = float(m[2]), m[1] == "start"
        if not sessiz:
            t = x
        elif x > t:
            out.append((round(t, 2), round(x, 2)))
    if not sessiz and son > t:
        out.append((round(t, 2), round(son, 2)))
    return out


def yaz(vokal: Path, sure: float, ilerleme=lambda yuzde: None, iptal=lambda: False) -> dict | None:
    """Vokal → söz gövdesi (soz.json biçimi, Latin harfli). Model yok, vokal boş, iptal ya da hata: None."""
    if model() is None:
        return None
    sesli = sesli_araliklar(vokal)
    if sum(b - a for a, b in sesli) < SESLI_EN_AZ:
        return None
    kod = f"import sys, runpy; sys.path.insert(0, {str(Path(__file__).resolve().parents[1])!r}); runpy.run_module('kio_app.dok', run_name='__main__')"
    p = subprocess.Popen([sys.executable, "-I", "-c", kod, str(vokal)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, creationflags=medya._GIZLE | _ONCELIK)

    def gozle():                              # satırlar ~30 sn'lik pencereyle gelir: iptal onları beklemesin
        while p.poll() is None:
            if iptal():
                p.kill()
            time.sleep(0.2)
    threading.Thread(target=gozle, daemon=True).start()
    dil, parcalar = "", []
    with p.stdout:
        for satir in p.stdout:
            try:
                x = json.loads(satir)
            except ValueError:                # öldürülürken yarım kalan satır
                continue
            if "dil" in x:
                dil = x["dil"]
            else:
                parcalar.append(x)
                ilerleme(min(99, round(100 * x["end"] / sure)) if sure else 0)
    if p.wait() != 0 or iptal():
        return None
    d = soz.A().whisper_cevir({"detected_language": dil, "segments": parcalar}, True, sesli)
    return soz.latinle(d) if d["satirlar"] else None


def _isci(vokal: str) -> None:
    import types
    for ad in ("av", "huggingface_hub"):      # gerekmez: ses dizi olarak verilir, model yerel klasörde (av, GPL FFmpeg taşır; pakette yok)
        sys.modules[ad] = types.ModuleType(ad)
    import numpy as np
    from faster_whisper import WhisperModel
    ham = medya._calistir([yollar.ffmpeg(), "-v", "error", "-i", vokal, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]).stdout
    m = WhisperModel(str(model()), device="cpu", compute_type="int8", cpu_threads=max(2, min(8, (os.cpu_count() or 4) // 2)))
    parcalar, b = m.transcribe(np.frombuffer(ham, dtype=np.float32), condition_on_previous_text=False, vad_filter=False)
    print(json.dumps({"dil": b.language}), flush=True)
    for g in parcalar:
        print(json.dumps({"start": g.start, "end": g.end, "text": g.text, "avg_logprob": g.avg_logprob,
                          "compression_ratio": g.compression_ratio}), flush=True)


if __name__ == "__main__":
    _isci(sys.argv[1])
