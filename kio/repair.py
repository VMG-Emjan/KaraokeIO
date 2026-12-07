"""Whisper'ın sessiz hatalarını bulup o pencereyi yeniden dinletir.

Tam şarkı dinlenince Whisper bazı yerlerde sessizce bozuluyor. Hepsini ilk
elle yakaladık, bunlar onların otomatik hali:

  boşluk     vokal kanalında ses var ama kelime yok (Ezhel'in 25 saniyesi)
  döngü      aynı satır üç ve daha çok kez art arda (Gotye'nin ilk nakaratı
             yerine "I was glad it was over" ×3)
  sıfır      süresi sıfır kelime yığını: Whisper sesin bittiği yerde ipucunu
             kopyalıyor (Gotye ve Eminem'in sonu)
  duyulmadı  kaynak satırı hiç eşleşmedi, hizalama sadece tahminle yerleştirdi

Onarım: pencere kısa parçalar halinde yeniden dinlenir; ipucu olarak şarkının
tamamı değil, o bölgede beklenen satırlar verilir (elle yaptığımız buydu).
Yeni sonuç ancak puanı eskisinden yüksekse kabul edilir. Kabul edilmezse
eski kelimeler kalır ve pencere işaretlenir; kelime uydurulmaz, elle
yayılmaz. İpucusuz dinlemede hiçbir şey çıkmayan boşluk "sızıntı" sayılır:
vokal kanalına sızmış enstrüman (maNga'nın gitarı gibi), söz eksiği değil.

Sonuç lyrics.repair.json'da önbelleğe alınır. lyrics.json (Whisper'ın ham
çıktısı) hiç değişmez.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

import numpy as np

from . import align
from .align import FRAME, _norm, _sim, voiced_frames
from .report import uncovered
from .transcribe import listen, load_model

FILENAME = "lyrics.repair.json"
VERSION = 14

PAD = 0.75           # pencerenin iki yanına katılan bağlam (s)
MERGE = 1.5          # arası bundan kısa pencereler birleşir (s)
MAX_WINDOW = 20.0    # bundan uzun pencere parçalanır: 38 sn'lik pencerede Whisper
CHUNK = 15.0         # nakaratın sadece son satırını duydu, 15 sn'lik parçalarda tamamını
SEAM_ZONE = 2.0      # parça sınırının iki yanında çift duyulan kelime aranır (s)
TAIL_P = 0.2         # parça sonunda bundan düşük olasılıklı kelimeler uydurma kuyruğu
TAIL_SHARE = 0.7     # ...kuyruğun en az bu kadarı düşük olasılıklıysa atılır
LOOP_MIN = 3         # aynı satır art arda bu kadar söylendiyse şüpheli
ZERO = 0.02          # bundan kısa kelime "sıfır süreli" (s)
ZERO_SPAN = 8        # sıfır yoğunluğu penceresi (kelime)
ZERO_MIN = 4         # ...içinde bu kadar sıfır süreli kelime varsa şüpheli
SIM_OK = 0.75        # kelime ipucu sözcüklerinden birine bu kadar benziyorsa "doğru" sayılır
SURE_P = 0.3         # puan alan kelimenin en düşük olasılığı
ON_TOPIC = 0.5       # kaynak söz varken emin olunan yeni kelimelerin en az bu kadarı sözlere benzemeli
MARGIN = 1          # yeni sonuç eskisinden en az bu kadar puan iyi olmalı (uydurmaları olasılık şartı eliyor; 2 gerçek bir onarımı da engelledi)
MAX_PASSES = 2
LONG_WORD = 4.0      # bundan uzun ve
LONG_WORD_P = 0.5    # ...olasılığı bundan düşük kelime "uzamış" sayılır
LONG_WORD_VOICED = 0.5  # ya da süresinin bundan azı sesliyse (enstrümantal arayı yutmuş)
CLAMP_TO = 1.0       # uzamış kelimenin sonu buraya kırpılır (s)
NARROWER = 0.6       # denenmiş pencerenin bu oranından darsa içindeki pencere yeniden dinlenir

# Söz değil nida/gülme: boşlukta sadece bunlar duyulursa "nida" sayılır (Monke'de
# "Ah! Oh! Whoa!", Everynyan'da "おうおう"). Karaoke'ye yazılmaz, raporda ayrı görünür.
NONVERBAL = re.compile(
    r"^(?:a+h*|o+h*|u+h*|e+h+|h+m+|m+|ha(?:ha)*h?|he(?:he)*|hi(?:hi)*|who+a+|wo+w|"
    r"ay+|huh|[あいうえおんーアイウエオン]+)$", re.IGNORECASE)


def _nonverbal(words: list[dict]) -> bool:
    toks = [t for t in (_norm(w["text"]) for w in words) if t]
    return bool(toks) and all(NONVERBAL.match(t) for t in toks)


def _mid(w: dict) -> float:
    return (w["start"] + w["end"]) / 2


def _inside(w: dict, lo: float, hi: float) -> bool:
    return lo <= _mid(w) < hi


# --- tespit -----------------------------------------------------------------

def _clamp_stretched(words: list[dict], voiced: np.ndarray) -> tuple[list[dict], list[dict]]:
    """Uzamış kelimenin sonunu kırp.

    Whisper sözü kaçırdığı bölümü bazen önceki kelimeye yapıştırıyor: Fight
    Kulüp'te "Kulüp" 180.7–205.9 (25 sn, olasılık 0.10), Ezhel'in bütün girişini
    örttü, boşluk görünmedi. Kırpılınca boşluk ortaya çıkar ve onarıma girer.

    Olasılığı yüksek olsa da süresinin çoğu sessizse başka bir hata: kelimenin
    başı önceki kelimenin sonuna yapışmış, kelime aslında aralığın SONUNDA,
    sonraki kelimenin hemen önünde söyleniyor. Baştaki ses önceki kelimenin
    uzatılan notası. Shallow "Tell" 54.2–66.4 (me 66.4'te), Gotye "Like"
    22.3–26.5 (when 26.5'te), "Now" 129.5–134.1 (you're 134.1'de). Kelime sona
    taşınır, önceki kelime notasını kapsayacak kadar uzar. Uzun tutulan gerçek
    nota sesli olduğu için kırpılmaz.
    """
    out, clamped = [], []
    for w in words:
        a, b = int(w["start"] / FRAME), max(int(w["end"] / FRAME), int(w["start"] / FRAME) + 1)
        span = voiced[a:b]
        quiet = bool(span.size) and span.mean() < LONG_WORD_VOICED
        if w["end"] - w["start"] > LONG_WORD and quiet:
            clamped.append({"text": w["text"], "start": w["start"], "end": w["end"], "moved": True})
            new_start = round(w["end"] - CLAMP_TO, 3)
            if out and abs(out[-1]["end"] - w["start"]) < 0.05:
                run = a
                while run < b and voiced[run]:
                    run += 1
                out[-1] = {**out[-1], "end": round(min(run * FRAME, new_start), 3)}
            w = {**w, "start": new_start}
        elif w["end"] - w["start"] > LONG_WORD and w.get("p", 1.0) < LONG_WORD_P:
            clamped.append({"text": w["text"], "start": w["start"], "end": w["end"]})
            w = {**w, "end": round(w["start"] + CLAMP_TO, 3)}
        out.append(w)
    return out, clamped


def _zero_windows(words: list[dict]) -> list[tuple[float, float]]:
    out = []
    for i in range(max(0, len(words) - ZERO_SPAN + 1)):
        span = words[i:i + ZERO_SPAN]
        if sum(1 for w in span if w["end"] - w["start"] < ZERO) >= ZERO_MIN:
            out.append((span[0]["start"], span[-1]["end"]))
    return out


def _timeline(aligned: list[dict]) -> list[dict]:
    """Hizalanmış kelimelerden söyleniş listesi: {line, start, end}, zamana göre."""
    occ: dict[str, dict] = {}
    for w in aligned:
        key = w.get("line", "")
        li = align.source_line(key)
        if li is None or key.startswith("U"):
            continue
        o = occ.setdefault(key, {"line": li, "start": w["start"], "end": w["end"]})
        o["start"], o["end"] = min(o["start"], w["start"]), max(o["end"], w["end"])
    return sorted(occ.values(), key=lambda o: o["start"])


def _loop_windows(timeline: list[dict], source: list[list[str]]) -> list[tuple[float, float]]:
    text = [" ".join(_norm(w) for w in line) for line in source]
    # kaynakta aynı satır art arda kaç kez yazılmış ("somebody" ×2 gibi): o kadarı normal
    allowed: dict[str, int] = {}
    run = 0
    for i, t in enumerate(text):
        run = run + 1 if i and text[i - 1] == t else 1
        allowed[t] = max(allowed.get(t, 0), run)

    out, i = [], 0
    while i < len(timeline):
        j = i
        while j + 1 < len(timeline) and text[timeline[j + 1]["line"]] == text[timeline[i]["line"]]:
            j += 1
        k = j - i + 1
        if k >= LOOP_MIN and k > allowed[text[timeline[i]["line"]]]:
            out.append((timeline[i]["start"], timeline[j]["end"]))
        i = j + 1
    return out


def _unheard_windows(aligned: list[dict]) -> list[tuple[float, float]]:
    spans: dict[str, list[float]] = {}
    for w in aligned:
        if w.get("line", "").startswith("U"):
            s = spans.setdefault(w["line"], [w["start"], w["end"]])
            s[0], s[1] = min(s[0], w["start"]), max(s[1], w["end"])
    return [tuple(s) for s in spans.values()]


def detect(words: list[dict], source: list[list[str]] | None, vocals: Path,
           duration: float, voiced: np.ndarray,
           sung: list[tuple[float, float]] = ()) -> tuple[list[dict], list[dict]]:
    """Şüpheli pencereler (birleşik, bağlamlı) ve hizalama zaman çizelgesi.

    sung: sözsüz söylendiği bilinen aralıklar (singers.json'daki vokaliz
    parçaları, "a~a~a~~"). Boşluk sayılmaz; yoksa maymun klibinde Whisper
    vokalize söz uydurdu."""
    raw: list[tuple[float, float, str]] = []
    raw += [(a, b, "sıfır") for a, b in _zero_windows(words)]
    _, gaps = uncovered(voiced, words + [{"start": a, "end": b} for a, b in sung])
    raw += [(g["start"], g["end"], "boşluk") for g in gaps]

    timeline: list[dict] = []
    if source:
        aligned, _ = align.align_words(words, source, vocals, duration)
        timeline = _timeline(aligned)
        raw += [(a, b, "döngü") for a, b in _loop_windows(timeline, source)]
        raw += [(a, b, "duyulmadı") for a, b in _unheard_windows(aligned)]

    windows: list[dict] = []
    for a, b, kind in sorted(raw):
        a, b = max(0.0, a - PAD), min(duration, b + PAD)
        if windows and a - windows[-1]["end"] < MERGE:
            windows[-1]["end"] = max(windows[-1]["end"], b)
            windows[-1]["kinds"].add(kind)
        else:
            windows.append({"start": a, "end": b, "kinds": {kind}})
    return windows, timeline


# --- ipucu ve dinleme -------------------------------------------------------

def local_hint(win: dict, timeline: list[dict], source: list[list[str]] | None
               ) -> tuple[str | None, list[int]]:
    """Pencerede beklenen satırlar: önceki ve sonraki duyulan satır arası.

    Arada çok satır olsa da (nakarat başa sarınca) hepsi ipucu olur. Önceden
    12 satırdan kalabalıksa sadece hiç duyulmayanlar kalıyordu, ama başka yerde
    duyulmuş nakarat boşlukta yeniden söyleniyor: Herr Mannelig 156–181 sn bu
    filtreyle onarılamadı (kapsama %90 → %84). Filtre, bir değişken ezilmesi
    yüzünden zaten her turun sadece ilk penceresinde çalışıyordu; korpusun
    sonuçları filtresiz davranışla alınmıştı.
    """
    if not source:
        return None, []
    before = [o for o in timeline if o["end"] <= win["start"] + PAD]
    after = [o for o in timeline if o["start"] >= win["end"] - PAD]
    a = before[-1]["line"] if before else -1
    b = after[0]["line"] if after else len(source)
    n = len(source)
    between = list(range(a + 1, b)) if a < b else list(range(a + 1, n)) + list(range(0, b))
    lines = ([a] if a >= 0 else []) + between + ([b] if b < n else [])
    if not lines:
        return None, []
    return " ".join(" ".join(source[li]) for li in lines), lines


def _chunks(lo: float, hi: float, voiced: np.ndarray) -> list[tuple[float, float]]:
    if hi - lo <= MAX_WINDOW:
        return [(lo, hi)]
    n = math.ceil((hi - lo) / CHUNK)
    cuts = [lo]
    for k in range(1, n):
        target = lo + (hi - lo) * k / n
        # hedefin ±3 sn'sinde sessiz bir kare varsa oradan kes, kelime bölünmesin
        a, b = int((target - 3) / FRAME), int((target + 3) / FRAME)
        quiet = [i for i in range(max(a, 0), min(b, len(voiced))) if not voiced[i]]
        cut = min(quiet, key=lambda i: abs(i * FRAME - target)) * FRAME if quiet else target
        cuts.append(max(cut, cuts[-1] + 1.0))
    cuts.append(hi)
    return list(zip(cuts, cuts[1:]))


def _drop_zero_runs(words: list[dict], run: int = 3) -> list[dict]:
    """Art arda en az `run` sıfır süreli kelime: ipucu kopyası, atılır."""
    out, i = [], 0
    while i < len(words):
        j = i
        while j < len(words) and words[j]["end"] - words[j]["start"] < ZERO:
            j += 1
        if j == i:
            out.append(words[i])
            i += 1
            continue
        if j - i < run:
            out.extend(words[i:j])
        i = j
    return out


def _trim_tail(words: list[dict]) -> list[dict]:
    """Parça sonundaki uydurma kuyruğunu at.

    Ses parçanın sonunda cümlenin ortasında kesilince Whisper ipucundan satır
    uyduruyor: Gotye 96.2–97.2'de "Now you're just somebody that I used to
    know" 1 saniyeye sıkıştı, olasılıklar 0.00–0.14. Gerçek kelimeler 0.98+.
    Düşük olasılıklı kelimeyle başlayan ve çoğu düşük olan en uzun son kısım atılır.
    (Parçaları örtüştürmek denendi: yarım cümleyle başlayan parça satır atlıyordu.)
    """
    cut = len(words)
    low = 0
    for i in range(len(words) - 1, -1, -1):
        low += words[i].get("p", 1.0) < TAIL_P
        if words[i].get("p", 1.0) < TAIL_P and len(words) - i >= 3 \
                and low / (len(words) - i) >= TAIL_SHARE:
            cut = i
    return words[:cut]


SEAM_RUN = 2   # birleşim noktası için sınırda en az bu kadar ortak ardışık kelime


def _merge(prev: list[dict], nxt: list[dict], seam: float) -> list[dict]:
    """Ardışık iki parçayı birleştir.

    Sınırın iki yanında (seam ± SEAM_ZONE) iki parçanın da duyduğu ardışık
    kelime dizisi aranır; bulunursa önceki parça o diziye kadar, sonraki o
    diziden itibaren alınır. Sınıra düşen satır iki parçada da çıkınca
    ("And I don't even need your love") biri ezik kopya oluyordu.
    """
    pa = [i for i, w in enumerate(prev) if _mid(w) >= seam - SEAM_ZONE]
    nb = [j for j, w in enumerate(nxt) if _mid(w) < seam + SEAM_ZONE]
    ta = [_norm(prev[i]["text"]) for i in pa]
    tb = [_norm(nxt[j]["text"]) for j in nb]
    best = None
    for x in range(len(ta)):
        for y in range(len(tb)):
            n = 0
            while x + n < len(ta) and y + n < len(tb) and ta[x + n] == tb[y + n]:
                n += 1
            if n >= SEAM_RUN:
                i, j = pa[x], nb[y]
                gap = abs(_mid(prev[i]) - seam)
                if best is None or (n, -gap) > (best[0], -best[1]):
                    best = (n, gap, i, j)
    if best:
        _, _, i, j = best
        return prev[:i] + nxt[j:]
    # ortak dizi yok: sabit sınırdan kes
    return [w for w in prev if _mid(w) < seam] + [w for w in nxt if _mid(w) >= seam]


def score(words: list[dict], vocab: list[str] | None) -> int:
    """+1 süresi olan, Whisper'ın emin olduğu (olasılık ≥ SURE_P) ve ipucu
    sözcüklerinden birine benzeyen kelime; -1 sıfır süreli kelime. İpucu
    yoksa süresi olan ve emin olunan her kelime +1.

    Olasılık şartı uydurmaları eler: ipucundan kopyalanan satırların ve
    "Herkese saygı dilerim" türü uydurmaların olasılığı 0.00–0.15."""
    s = 0
    for w in words:
        if w["end"] - w["start"] < ZERO:
            s -= 1
        elif w.get("p", 1.0) < SURE_P:
            continue
        elif vocab is None or max((_sim(_norm(w["text"]), v) for v in vocab), default=0) >= SIM_OK:
            s += 1
    return s


# --- ana akış ---------------------------------------------------------------

def _sha(words: list[dict], source, language: str) -> str:
    blob = json.dumps([words, source, language, VERSION], ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


def run(song_dir: Path, words: list[dict], source: list[list[str]] | None, vocals: Path,
        duration: float, language: str, model_size: str, device: str,
        force: bool = False, sung: list[tuple[float, float]] = ()) -> tuple[list[dict], dict]:
    dest = song_dir / FILENAME
    sung = [tuple(s) for s in sung]
    base = _sha([words, sung], source, language)
    if dest.exists() and not force:
        cached = json.loads(dest.read_text(encoding="utf-8"))
        if cached.get("base_sha") == base:
            print(f"  atlandı: {FILENAME} zaten var")
            return cached["words"], cached

    from faster_whisper import decode_audio

    voiced = voiced_frames(vocals)
    model = load_model(model_size, device)
    audio = decode_audio(str(vocals), sampling_rate=16000)
    words, clamped = _clamp_stretched(sorted(words, key=lambda w: w["start"]), voiced)
    info = {"version": VERSION, "base_sha": base, "edits": [], "flagged": [], "bleed": [],
            "nonverbal": [], "clamped": clamped}
    tried: list[tuple[float, float]] = []

    for _ in range(MAX_PASSES):
        windows, timeline = detect(words, source, vocals, duration, voiced, sung)
        # Denenmiş pencerenin içindeki belirgin daha dar pencere yeni bir deneydir:
        # Atma Türkü 29–52 sn onarıldı ama içindeki 30–40 boşluğu kaldı; tek başına
        # dinlenince 25 kelime çıkıyor. Sadece benzer genişlikteki tekrar atlanır.
        todo = [w for w in windows
                if not any(min(w["end"], b) - max(w["start"], a) > 0.5 * (w["end"] - w["start"])
                           and w["end"] - w["start"] > NARROWER * (b - a)
                           for a, b in tried)]
        if not todo:
            break
        for win in todo:
            lo, hi = win["start"], win["end"]
            tried.append((lo, hi))
            hint, hint_lines = local_hint(win, timeline, source)
            vocab = sorted({_norm(w) for li in hint_lines for w in source[li]}) if hint_lines else None
            if source and vocab is None:
                vocab = sorted({_norm(w) for line in source for w in line})

            def relisten(lo: float, hi: float) -> list[dict]:
                out: list[dict] = []
                for k, (a, b) in enumerate(_chunks(lo, hi, voiced)):
                    got = _trim_tail(_drop_zero_runs(listen(model, audio, a, b, language, hint)))
                    out = _merge(out, got, a) if k else got
                return [w for w in out if _inside(w, lo, hi)]

            new = relisten(lo, hi)
            # Whisper pencere sınırına kaotik derecede hassas: Atma Türkü 29.15–41.25
            # hiç segment vermedi (kendi "konuşma yok" kontrolü), 29.9–40.5 ise 25
            # kelime. Boş dönen boşluk sızıntı sayılmadan önce dolgusuz bir kez daha.
            if not new and "boşluk" in win["kinds"] and hi - lo > 2 * PAD + 1:
                new = relisten(lo + PAD, hi - PAD)
            old = [w for w in words if _inside(w, lo, hi)]
            s_new, s_old = score(new, vocab), score(old, vocab)
            entry = {"start": round(lo, 2), "end": round(hi, 2), "kinds": sorted(win["kinds"]),
                     "hint_lines": hint_lines, "old_words": len(old), "new_words": len(new),
                     "score_old": s_old, "score_new": s_new}

            # Kaynak söz varken yeni kelimelerin çoğu beklenen sözlere benzemeli:
            # maNga'nın sonundaki "Herkese saygı dilerim" 3 kelimenin 1'i tuttuğu
            # için geçiyordu, sözlerde yok, bilinen bir uydurma.
            # (Yeni sonuç boşsa ya da emin olunan kelime yoksa kural uygulanmaz:
            # ipucu kopyasını silen onarım da böyle görünür.)
            sure = sum(1 for w in new if w.get("p", 1.0) >= SURE_P and w["end"] - w["start"] >= ZERO)
            on_topic = source is None or sure == 0 or score(new, vocab) >= ON_TOPIC * sure
            if s_new >= s_old + MARGIN and on_topic:
                words = sorted([w for w in words if not _inside(w, lo, hi)] + new,
                               key=lambda w: w["start"])
                entry["new_text"] = " ".join(w["text"] for w in new)[:200]
                info["edits"].append(entry)
            elif win["kinds"] == {"boşluk"} and new and _nonverbal(new):
                info["nonverbal"].append(entry)
            elif win["kinds"] == {"boşluk"} and not new and not hint:
                info["bleed"].append(entry)
            elif win["kinds"] == {"boşluk"} and not new:
                # ipucuyla bile hiçbir şey duyulmadıysa ipucusuz bir kez daha dinle:
                # yine boşsa sızıntı, sadece nidaysa nida, doluysa söz var ama tanınmıyor
                probe = listen(model, audio, lo, hi, language, None)
                (info["bleed"] if not probe else info["nonverbal"] if _nonverbal(probe)
                 else info["flagged"]).append(entry)
            elif "döngü" in win["kinds"] and len(win["kinds"]) == 1:
                pass  # yeniden dinleme de aynısını verdiyse gerçek tekrar
            else:
                info["flagged"].append(entry)

    info["words"] = words
    dest.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return words, info


def summary(info: dict) -> str:
    return (f"{len(info['edits'])} pencere düzeltildi, {len(info['flagged'])} işaretlendi, "
            f"{len(info['bleed'])} boşluk sızıntı (söz değil), {len(info.get('nonverbal', []))} nida")
