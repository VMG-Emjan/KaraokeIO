"""Etiketsiz sözde solistleri ses tınısından tahmin eder (ECAPA + kümeleme).

Sıra: elle yazılmış singers.json > sözdeki [Ad] etiketleri > bu modül. LRCLIB
sözlerinde etiket olmadığı için yeni şarkılarda çoğu zaman bu yol çalışır.

Her satır (≥1 sn) için vokal kanalından ECAPA ses parmak izi çıkarılır,
2–4 küme denenir. Ölçülen (satır başına, bilinen atamayla):

    şarkı                 gerçek  seçilen  uyum
    Love The Way You Lie     2       2     %99
    Herr Mannelig            2       2     %100
    Fight Kulüp              4       4     %100
    maNga Dursun Zaman       2       3     %87
    Gotye                    2       -     (ayrışma zayıf, tek solist sayıldı)
    Lose Yourself, Şebnem    1       -     doğru
    Hamood Habibi (meme)     1       -     doğru (küme en az 4 satır kuralıyla)

Kısa, tekrarlı meme kliplerinde aynı söz öbeği (ör. "ya ahmad hamdi") aynı
parmak izini verir ve 2-3 satırlık sahte bir "solist" kümesi oluşur. Gerçek
ikinci şarkıcılar en az 5-6 satır söylüyor (Herr Mannelig 6, Göksel 5), bu
yüzden her küme en az MIN_CLUSTER_LINES satır olmalı.

Parmak izi kişiyi değil ses tarzını ayırıyor: Shallow'da Gaga kıtada göğüs
sesiyle, nakaratta haykırarak söylüyor ve ikisi ayrı "solist" çıkıyordu
(3 solist, gerçek 2). Perde özelliği denendi, işe yaramadı: Gaga kıtayı
Cooper'la aynı perdede söylüyor, perde kıtayı nakarattan ayırıyor. Bu yüzden
başlıkta açıkça birden çok sanatçı varsa ("A, B - Şarkı", "A - Şarkı ft B")
solist sayısı o sayıyla sınırlanır.

Ayrışma (silhouette) zayıfsa ya da bir küme çok küçükse tahmin yapılmaz:
yanlış solist renklendirmesi, hiç renklendirmemekten kötü. Tahmin
singers.json'a "auto": true, "method": "ses" ile yazılır ve raporda görünür.
"""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import re

import numpy as np

from .singers import FILENAME, soloist

MIN_LINE = 1.0       # bundan kısa satırın parmak izi güvenilmez (s)
MIN_LINES = 12       # bundan az satırda kümeleme anlamsız (maymun klibi 6 satır)
MIN_SILHOUETTE = 0.23
MIN_SHARE = 0.10     # en küçük küme satırların en az bu kadarı olmalı
MIN_CLUSTER_LINES = 4  # 2-3 satırlık küme tekrarlanan söz öbeğidir, kişi değil
MAX_SINGERS = 4
VERSION = 2          # kural değişince eski tahminler yeniden hesaplanır
MODEL_DIR = Path.home() / ".cache" / "karaokeio" / "ecapa"


ARTIST_SEP = re.compile(r"\s*(?:,|&|\s[x×]\s|\svs\.?\s)\s*", re.IGNORECASE)
FEAT = re.compile(r"[\(\[]?\b(?:feat\.?|ft\.?|featuring)\s+([^\)\]\-]+)", re.IGNORECASE)


def credited_singers(title: str) -> int | None:
    """Başlıkta adı geçen sanatçı sayısı; açıkça 2+ değilse None (sınır yok).

    "Lady Gaga, Bradley Cooper - Shallow" → 2, "Eminem - LTWYL ft Rihanna" → 2.
    Ayraçsız isim listesi ("Killa Hakan  Ceza  Ezhel - Fight Kulüp") sayılamaz,
    gruplar da tek ad: ikisinde de sınır konmaz."""
    if " - " not in title:
        return None
    artists = title.split(" - ", 1)[0]
    feats = [m.group(1) for m in FEAT.finditer(title)]
    artists = FEAT.sub("", artists)
    names = [n for n in ARTIST_SEP.split(artists) if n.strip()]
    for f in feats:
        # "feat Kimbra Official Music Video": ayraçsa böl, değilse tek ad
        names += [n for n in ARTIST_SEP.split(f) if n.strip()][:3] or [f]
    return len(names) if len(names) >= 2 else None


@lru_cache(maxsize=1)
def _encoder():
    import torch
    from speechbrain.inference.speaker import EncoderClassifier
    from speechbrain.utils.fetching import LocalStrategy

    device = "cuda" if torch.cuda.is_available() else "cpu"
    # İnmişse yerel klasörden yükle: Hugging Face'e sorulmaz (ağ sorununda takılmasın)
    source = (str(MODEL_DIR) if (MODEL_DIR / "hyperparams.yaml").exists()
              else "speechbrain/spkrec-ecapa-voxceleb")
    # Windows'ta sembolik bağ izni olmadığı için dosyalar kopyalanır
    return EncoderClassifier.from_hparams(source=source,
                                          savedir=str(MODEL_DIR), run_opts={"device": device},
                                          local_strategy=LocalStrategy.COPY)


def _embed(vocals: Path, spans: list[tuple[float, float]]) -> np.ndarray:
    import librosa
    import torch

    y, _ = librosa.load(str(vocals), sr=16000, mono=True)
    enc = _encoder()
    out = []
    for a, b in spans:
        seg = torch.tensor(y[int(a * 16000):int(b * 16000)]).unsqueeze(0).to(enc.device)
        with torch.no_grad():
            e = enc.encode_batch(seg).squeeze().cpu().numpy()
        out.append(e / np.linalg.norm(e))
    return np.array(out)


def _choose(X: np.ndarray, max_k: int = MAX_SINGERS) -> tuple[np.ndarray | None, dict]:
    from sklearn.cluster import AgglomerativeClustering
    from sklearn.metrics import silhouette_score

    tried = {}
    best = None
    for k in range(2, max_k + 1):
        lab = AgglomerativeClustering(n_clusters=k, metric="cosine",
                                      linkage="average").fit_predict(X)
        sil = float(silhouette_score(X, lab, metric="cosine"))
        smallest = int(np.bincount(lab).min())
        share = smallest / len(lab)
        tried[k] = {"silhouette": round(sil, 3), "min_share": round(share, 3),
                    "min_lines": smallest}
        if (share >= MIN_SHARE and smallest >= MIN_CLUSTER_LINES and sil >= MIN_SILHOUETTE
                and (best is None or sil > best[0])):
            best = (sil, k, lab)
    return (best[2] if best else None), {"tried": tried, "chosen": best[1] if best else 1}


def from_voices(song_dir: Path, lines: list[dict], vocals: Path, duration: float,
                title: str = "") -> dict | None:
    """Satırlardan kadro tahmini; güvenilir değilse None. Sonuç önbelleğe alınır."""
    credited = credited_singers(title)
    max_k = min(MAX_SINGERS, credited) if credited else MAX_SINGERS
    spans = [(ln["start"], ln["end"]) for ln in lines if ln["end"] - ln["start"] >= MIN_LINE]
    key = hashlib.sha1(json.dumps([VERSION, max_k, spans]).encode()).hexdigest()[:12]
    path = song_dir / FILENAME
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        if old.get("method") == "ses" and old.get("base_sha") == key:
            return old if old.get("singers") else None

    info = {"auto": True, "method": "ses", "base_sha": key, "lines": len(spans),
            "credited": credited}
    if len(spans) < MIN_LINES:
        info.update(singers=[], parts=[], reason=f"{len(spans)} satır, kümeleme için az")
        path.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        return None

    labels, report = _choose(_embed(vocals, spans), max_k)
    info.update(report)
    if labels is None:
        info.update(singers=[], parts=[], reason="ayrışma zayıf, tek solist sayıldı")
        path.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        return None

    # ilk duyulan küme Solist 1
    order: list[int] = []
    for lab in labels:
        if lab not in order:
            order.append(int(lab))
    sid = {lab: f"s{i + 1}" for i, lab in enumerate(order)}
    tagged = [(a, b, sid[int(lab)]) for (a, b), lab in zip(spans, labels)]

    parts: list[dict] = []
    for i, (a, b, s) in enumerate(tagged):
        if parts and parts[-1]["singers"] == [s]:
            continue
        if parts:
            cut = round((tagged[i - 1][1] + a) / 2, 2)
            parts[-1]["end"] = cut
        parts.append({"start": parts[-1]["end"] if parts else 0.0, "end": None, "singers": [s]})
    parts[-1]["end"] = round(max(duration, tagged[-1][1]), 2)

    info.update(singers=[soloist(i + 1, look="sesten tahmin") for i in range(len(order))],
                parts=parts)
    path.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return info
