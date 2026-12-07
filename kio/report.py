"""report.json — şarkının ne kadar iyi çıktığını ölçen sayılar.

Amaç gözle bakmadan hatayı bulmak: vokal kanalında ses olup da hiçbir kelimenin
kapsamadığı yerler Whisper'ın kaçırdığı yerlerdir (Ezhel'in 25 saniyesi,
Eminem'in iki boşluğu böyle çıkardı). Sıfır süreli kelimeler Whisper'ın
ipucunu kopyaladığı yerlerdir (Gotye ve Eminem'in sonu).

Sayılar kıyas içindir, mutlak doğruluk değildir: vokal kanalında nefes,
arka vokal ve sızan enstrüman da "sesli" sayılır, kapsama %100 olmaz.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .align import FRAME, _norm, voiced_frames

WORD_PAD = 0.25     # kelime sınırları dar; ünsüzler ve uzayan hece için pay (s)
GAP_MERGE = 0.5     # arası bundan kısa kapsanmamış parçalar tek boşluk (s)
GAP_MIN = 2.0       # rapora düşen en kısa kapsanmamış sesli bölge (s)
ZERO_LEN = 0.02     # bundan kısa kelime "sıfır süreli" sayılır (s)
LANG_SURE = 0.5     # otomatik dil tespitinde bundan düşük güven "belirsiz"


def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """True dizilerinin [başlangıç, bitiş) kare aralıkları."""
    edges = np.diff(np.concatenate([[0], mask.astype(np.int8), [0]]))
    return list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)))


def uncovered(voiced: np.ndarray, words: list[dict]) -> tuple[np.ndarray, list[dict]]:
    """Kelimelerin kapsadığı kareler ve GAP_MIN'den uzun kapsanmamış sesli bölgeler."""
    covered = np.zeros_like(voiced)
    for w in words:
        a = max(0, int((w["start"] - WORD_PAD) / FRAME))
        b = min(len(voiced), int((w["end"] + WORD_PAD) / FRAME) + 1)
        covered[a:b] = True

    gaps: list[list[int]] = []
    for a, b in _runs(voiced & ~covered):
        if gaps and (a - gaps[-1][1]) * FRAME < GAP_MERGE:
            gaps[-1][1] = b
        else:
            gaps.append([a, b])
    regions = []
    for a, b in gaps:
        voiced_s = float(voiced[a:b].sum() * FRAME)
        if voiced_s >= GAP_MIN:
            regions.append({"start": round(a * FRAME, 2), "end": round(b * FRAME, 2),
                            "voiced": round(voiced_s, 2)})
    return covered, regions


def write_report(song_dir: Path, *, title: str, duration: float, lyrics: dict,
                 lines: list[dict], vocals: Path, align_rep: dict | None,
                 source_lines: int, cast: dict | None, has_video: bool,
                 source: list[list[str]] | None = None,
                 size: tuple[int, int], romanized: bool, repaired: dict | None = None) -> dict:
    sung = [w for line in lines for w in line["words"]]
    # vokaliz yer tutucusu ("a~a~a~~") söylenen bölgeyi kapsar ama kelime değildir
    words = [w for w in sung if not w.get("vocalise")]
    voiced = voiced_frames(vocals)
    covered, gaps = uncovered(voiced, sung)
    voiced_s = float(voiced.sum() * FRAME)

    # Onarımın "sızıntı" dediği boşluklar (dinlenince söz çıkmayan, vokal kanalına
    # sızmış enstrüman) ayrı sayılır; kapsama bir de onlar hariç hesaplanır
    bleed = (repaired or {}).get("bleed", [])
    bleed_mask = np.zeros_like(voiced)
    for b in bleed:
        bleed_mask[int(b["start"] / FRAME):int(b["end"] / FRAME) + 1] = True
    # Sadece "Ah! Oh! haha" duyulan boşluklar: ses var, söz yok (gülme, nida)
    nonverbal_mask = np.zeros_like(voiced)
    for b in (repaired or {}).get("nonverbal", []):
        nonverbal_mask[int(b["start"] / FRAME):int(b["end"] / FRAME) + 1] = True
    for g in gaps:
        a, b = int(g["start"] / FRAME), int(g["end"] / FRAME)
        g["kind"] = ("sızıntı" if bleed_mask[a:b].mean() > 0.5
                     else "nida" if nonverbal_mask[a:b].mean() > 0.5 else "söz eksik olabilir")
    real_voiced = voiced & ~bleed_mask
    real_s = float(real_voiced.sum() * FRAME)

    report = {
        "title": title,
        "duration": round(duration, 2),
        "video": {"has_video": has_video, "width": size[0], "height": size[1]},
        "language": lyrics.get("language"),
        "language_probability": lyrics.get("language_probability"),
        "romanized": romanized,
        "words": len(words),
        "lines": len(lines),
        "voiced_seconds": round(voiced_s, 1),
        "coverage": round(float((voiced & covered).sum() * FRAME) / voiced_s, 3) if voiced_s else None,
        "coverage_without_bleed": (round(float((real_voiced & covered).sum() * FRAME) / real_s, 3)
                                   if real_s else None),
        "uncovered": gaps,
        "uncovered_seconds": round(sum(g["voiced"] for g in gaps), 1),
        "bleed_seconds": round(sum(g["voiced"] for g in gaps if g["kind"] == "sızıntı"), 1),
        "nonverbal_seconds": round(sum(g["voiced"] for g in gaps if g["kind"] == "nida"), 1),
        "zero_length_words": sum(1 for w in words if w["end"] - w["start"] < ZERO_LEN),
        "edits": lyrics.get("edits", []),
        "repair": {k: (repaired or {}).get(k, []) for k in ("edits", "flagged", "bleed", "nonverbal")},
        "singers": len(cast["singers"]) if cast else 0,
        "singers_auto": bool(cast and cast.get("auto")),
        # nereden geldi: elle yazılmış, sözdeki [Ad] etiketleri ya da ses tınısı tahmini
        "singers_method": (None if not cast else cast.get("method")
                           or ("etiket" if cast.get("auto") else "elle")),
    }
    if align_rep is not None:
        # Sitede aynen tekrar yazılmış satırlar (maNga'da ilk 4 satır sonda
        # tekrar ediyor) hizalamada kopyalardan birine düşer; diğeri "duyulmadı"
        # görünürdü. Aynı metinli satırlardan biri duyulduysa hepsi duyulmuş sayılır.
        texts = [" ".join(_norm(w) for w in line) for line in (source or [])]
        unheard = set(align_rep["unheard_lines"])
        heard_texts = {t for i, t in enumerate(texts) if i not in unheard}
        missing = [i for i in sorted(unheard) if texts and texts[i] not in heard_texts]
        heard = source_lines - (len(missing) if texts else len(unheard))
        report["source"] = {
            "lines": source_lines,
            "lines_heard": heard,
            "matched_words": align_rep["matched"],
            "filled_words": align_rep["filled"],
            "extra_words": align_rep["extra"],
            "misheard_words": align_rep["misheard"],
            "unheard_lines": missing if texts else align_rep["unheard_lines"],
            "placed_lines": align_rep["placed_lines"],
        }

    (song_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                          encoding="utf-8")
    return report


def summary(report: dict) -> str:
    cov = report["coverage"]
    prob = report["language_probability"]
    # %50 altı güvende Whisper'ın seçtiği dil çoğu zaman yanlış (videoplayback %39
    # "ja" dedi, çıktı anlamsız); tek başına düzeltilemiyor, en azından görünsün
    unsure = prob is not None and prob < LANG_SURE
    parts = [f"dil {report['language']}" + (f" (%{prob * 100:.0f}" + (", BELİRSİZ)" if unsure else ")")
                                            if prob is not None else ""),
             f"{report['words']} kelime",
             f"kapsama %{cov * 100:.0f}" if cov is not None else "kapsama -",
             f"{len(report['uncovered'])} boşluk ({report['uncovered_seconds']:.0f} sn"
             + (f", {report['bleed_seconds']:.0f} sn sızıntı" if report.get("bleed_seconds") else "")
             + (f", {report['nonverbal_seconds']:.0f} sn nida" if report.get("nonverbal_seconds") else "")
             + ")"]
    rp = report.get("repair", {})
    if rp.get("edits") or rp.get("flagged"):
        parts.append(f"onarım {len(rp['edits'])} düzeltme / {len(rp['flagged'])} işaret")
    if report["zero_length_words"]:
        parts.append(f"{report['zero_length_words']} sıfır süreli kelime")
    if "source" in report:
        src = report["source"]
        parts.append(f"kaynak satır {src['lines_heard']}/{src['lines']} duyuldu")
    if report.get("singers"):
        parts.append(f"{report['singers']} solist ({report.get('singers_method')})")
    return " · ".join(parts)
