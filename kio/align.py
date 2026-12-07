"""Doğru sözleri (lyrics.source.txt) Whisper'ın duyduklarıyla eşleştirir.

İki adımda çalışır:

1. prepare.py sözleri Whisper'a ipucu (hotwords) olarak verir. Dursun Zaman'da
   ölçüldü: ipucusuz 92 kelime çıktı ve 8 segment elendi (çoğu gerçek nakarat
   tekrarıydı). İpucuyla 151 kelime çıktı, elenen olmadı, yazım da düzeldi.

2. Burada Whisper'ın kelime dizisi kaynak satırlarla hizalanır. Söz siteleri
   tekrarları yazmaz ("nakarat bir kez"). Şarkıda ise satırlar tekrar eder ve
   sitede olmayan satırlar (intro, köprü) söylenebilir. Bu yüzden hizalama
   tekrar-duyarlıdır: bir satır bitince herhangi bir satırın başına atlanabilir
   (Viterbi). Sonuç şöyle kullanılır:
   - Eşleşen kelime: yazım kaynaktan, zaman Whisper'dan gelir. Satır sınırları
     kaynaktaki gibi olur.
   - Bir satırın duyulmayan kelimeleri: komşuları arasına yerleştirilir.
   - Kaynakta olmayan Whisper kelimeleri: kendi satırlarında kalır, atılmaz.
   - Hiç duyulmayan kaynak satırları: kaynaktaki önceki satırın ardından,
     vokal kanalında ses olan süreye dağıtılır. Enstrümantal sessizliğe düşmez.

Kaynakta "[Gotye]", "[Gotye + Kimbra]" gibi köşeli parantezli satırlar bölüm
etiketidir: altındaki satırları kimin söylediğini söyler. Hizalamaya girmez;
singers.from_labels bunlardan solist atamasını çıkarır.
"""
from __future__ import annotations

import re
import unicodedata
import wave
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

FILENAME = "lyrics.source.txt"
LABEL = re.compile(r"^\[(.+)\]$")
INS = -0.5            # kaynakta olmayan Whisper kelimesi (intro, köprü…)
DEL = -0.5            # söylenmemiş / duyulmamış kaynak kelimesi
JUMP = -1.0           # satır bitince başka bir satıra atlama (tekrar ya da atlama)
MIN_LINE_COVER = 0.4  # satırın en az bu kadarı duyulduysa eksik kelimeleri tamamla
MISSING_WORD = 0.3    # satır başında/sonunda duyulmayan kelimeye verilen süre (s)
FRAME = 0.05          # sesli/sessiz haritasının çözünürlüğü (s)
SILENCE_BREAK = 1.0   # bir kelimenin üstünden atlayamayacağı sessizlik (s)
SKIP_MAX = 3          # iki söyleniş arasında en çok kaç atlanmış satır tamamlanır
MERGE_WORDS = 2       # bu kadar kısa kaynak-dışı parça komşu satıra katılır
GHOST_P = 0.02        # kaynakta yok VE Whisper bu kadar bile emin değil: ipucu kopyası
MIN_FILL = 0.08       # eksik kelime başına en az bu kadar yer (s)
ORPHAN_GAP = 3.0      # satırın ilk/son kelimesi geri kalanından bu kadar sessizle ayrıksa taşınır
ORPHAN_VOICED = 0.2   # ...ve aradaki sürenin bundan azı sesliyse
ORPHAN_LEN = 0.6      # taşınan kelimeye verilen en fazla süre (s)
MERGE_GAP = 0.6       # ...komşuyla arasındaki boşluk bundan kısaysa (s)


def _source_lines(song_dir: Path) -> list[str] | None:
    path = song_dir / FILENAME
    if not path.exists():
        return None
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()]
    return [ln for ln in lines if ln and not ln.startswith("#")]


def load_source(song_dir: Path) -> list[list[str]] | None:
    """Satır listesi (her satır kelime listesi). Boş, # ile başlayan ve [etiket] satırları atlanır."""
    lines = _source_lines(song_dir)
    if lines is None:
        return None
    return [ln.split() for ln in lines if not LABEL.match(ln)]


def load_labels(song_dir: Path) -> list[list[str]] | None:
    """Her kaynak satırını söyleyenlerin adları (load_source ile aynı sırada).

    Etiket yoksa None. İlk etiketten önceki satırlar boş liste alır.
    """
    lines = _source_lines(song_dir)
    if not lines or not any(LABEL.match(ln) for ln in lines):
        return None
    current: list[str] = []
    labels = []
    for ln in lines:
        m = LABEL.match(ln)
        if m:
            current = [n.strip() for n in re.split(r"[+&,]", m.group(1)) if n.strip()]
        else:
            labels.append(current)
    return labels


def source_line(key: str) -> int | None:
    """align_words'ün "line" anahtarından kaynak satır numarası (kaynak dışıysa None)."""
    m = re.match(r"^[LSU](\d+)", key)
    return int(m.group(1)) if m else None


def hint_text(source: list[list[str]]) -> str:
    """Whisper ipucu: kaynak metin olduğu gibi, tekrarlar dahil.

    Tekrarları atmak kötüleştiriyor, ölçüldü (Dursun Zaman, sıcaklık 0): tam
    metin 151 kelime ve ikinci turun kıtaları geldi, tekrarsız 131 kelime ve
    ikinci tur hiç yoktu. faster-whisper ipucunun ilk 223 token'ını kullanır.
    """
    return " ".join(" ".join(line) for line in source)


def _norm(word: str) -> str:
    word = unicodedata.normalize("NFKD", word.lower())
    word = "".join(c for c in word if not unicodedata.combining(c))
    return re.sub(r"[^\w]", "", word)


def _sim(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def _viterbi(hyp: list[str], src: list[str], starts: list[int]) -> list[tuple[int, float] | None]:
    """Her Whisper kelimesi için (kaynak konumu, benzerlik) ya da None (kaynakta yok).

    dp[j][p]: j Whisper kelimesi tüketildi, sıradaki kaynak kelimesi p.
    Aynı sütun içi geçişler: silme (p → p+1) ve satır sınırından bir satır
    başına atlama. Sütunlar arası: eşleme (p → p+1) ve ekleme (p → p).
    """
    m, n = len(hyp), len(src)
    sim = np.array([[_sim(h, s) for s in src] for h in hyp]) if m and n else np.zeros((m, n))
    # benzerlik 1.0 → +1.2, 0.6 → 0, 0.36 → -0.72. Az benzeyen kelimeyi kaynaktakiyle
    # değiştirmek eklemeden (-0.5) pahalı. Yoksa kaynakta olmayan bir intro
    # ("Dayan, dayan…") en yakın satırın metnine dönüştürülüyordu.
    match = sim * 3.0 - 1.8
    bounds = sorted(set(starts)) + [n]
    NEG = -1e18
    dp = np.full((m + 1, n + 1), NEG)
    back: list[list[tuple[str, int | None] | None]] = [[None] * (n + 1) for _ in range(m + 1)]

    def closure(j: int) -> None:
        row, bk = dp[j], back[j]

        def deletes() -> None:
            for p in range(n):
                if row[p] + DEL > row[p + 1]:
                    row[p + 1] = row[p] + DEL
                    bk[p + 1] = ("D", p)

        deletes()
        b = max(bounds, key=lambda q: row[q])
        for s in starts:
            if row[b] + JUMP > row[s]:
                row[s] = row[b] + JUMP
                bk[s] = ("J", b)
        # Atlamadan türeyen değerler row[b]'den küçük kalır, b'yi iyileştiremez,
        # yani geri izlemede döngü oluşmaz.
        deletes()

    for s in starts:
        dp[0, s] = 0.0
        back[0][s] = ("S", None)
    closure(0)
    for j in range(1, m + 1):
        prev, row, bk = dp[j - 1], dp[j], back[j]
        for p in range(n + 1):
            if prev[p] + INS > row[p]:
                row[p] = prev[p] + INS
                bk[p] = ("I", p)
        for p in range(1, n + 1):
            v = prev[p - 1] + match[j - 1, p - 1]
            if v > row[p]:
                row[p] = v
                bk[p] = ("M", p - 1)
        closure(j)

    assign: list[tuple[int, float] | None] = [None] * m
    j, p = m, int(np.argmax(dp[m]))
    while True:
        op, q = back[j][p]
        if op == "S":
            break
        if op == "M":
            assign[j - 1] = (q, float(sim[j - 1, q]))
            j, p = j - 1, q
        elif op == "I":
            j -= 1
        else:  # D, J: aynı sütun
            p = q
    return assign


def voiced_frames(vocals: Path) -> np.ndarray:
    """FRAME aralıklı sesli/sessiz haritası (vokal kanalının RMS'i)."""
    with wave.open(str(vocals), "rb") as wf:
        sr, ch, width = wf.getframerate(), wf.getnchannels(), wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())
    if width != 2:
        raise SystemExit(f"{vocals.name}: 16-bit PCM bekleniyordu")
    x = np.frombuffer(raw, dtype=np.int16).reshape(-1, ch).mean(axis=1) / 32768.0
    hop = int(sr * FRAME)
    frames = len(x) // hop
    rms = np.sqrt((x[:frames * hop].reshape(frames, hop) ** 2).mean(axis=1))
    db = 20 * np.log10(rms + 1e-9)
    return db > np.percentile(db, 95) - 30   # en gür bölgenin 30 dB altına kadar


def _voiced_clock(vocals: Path, duration: float) -> tuple[np.ndarray, np.ndarray]:
    """(zaman, o ana kadar birikmiş sesli süre). Enstrümantal boşlukta saat durur."""
    voiced = voiced_frames(vocals)
    t = np.arange(len(voiced) + 1) * FRAME
    clock = np.concatenate([[0.0], np.cumsum(voiced) * FRAME])
    return np.minimum(t, duration), clock


def _spread_voiced(texts: list[str], lo: float, hi: float,
                   t: np.ndarray, clock: np.ndarray) -> list[tuple[float, float]] | None:
    """Kelimeleri [lo, hi] içindeki SESLİ süreye uzunluklarıyla orantılı dağıtır.
    Yeterince ses yoksa None döner."""
    c0, c1 = float(np.interp(lo, t, clock)), float(np.interp(hi, t, clock))
    if c1 - c0 < 0.3 * len(texts):
        return None
    voiced = np.diff(clock) > 0

    def at(c: float, start: bool) -> float:
        # Saat sessizlikte düz gider, yani aynı değer bir aralığa karşılık gelir.
        # Başlangıç o aralığın SONUNU (sesin yeniden başladığı an), bitiş BAŞINI
        # (sesin kesildiği an) almalı. Yoksa kelime sessizliğin üstüne yayılır.
        k = int(np.searchsorted(clock, c, side="right")) - 1 if start \
            else int(np.searchsorted(clock, c, side="left"))
        return float(t[min(max(k, 0), len(t) - 1)])

    def after_silence(start: float, end: float) -> float:
        # Önceki satırın uzatılmış son notası da sesli sayılıyor. İlk kelime o
        # kuyruktan başlayıp bir enstrümantal boşluğun üstünden atlamasın.
        a, b = int(start / FRAME), int(end / FRAME)
        new, run = start, 0
        for k, v in enumerate(voiced[a:b]):
            if not v:
                run += 1
            else:
                if run * FRAME >= SILENCE_BREAK:
                    new = (a + k) * FRAME
                run = 0
        return new if new < end - 0.05 else start

    weights = np.array([len(x) + 1 for x in texts], dtype=float)
    edges = c0 + (c1 - c0) * np.concatenate([[0], np.cumsum(weights)]) / weights.sum()
    spans = []
    for k in range(len(texts)):
        s, e = at(edges[k], True), at(edges[k + 1], False)
        s = after_silence(s, e)
        spans.append((round(s, 3), round(max(e, s + 0.05), 3)))
    return spans


def _roomy(span: tuple[float, float] | None, count: int) -> tuple[float, float] | None:
    """Yanlış duyulmuş kelimelerin aralığı eksikleri alacak kadar geniş mi.
    Değilse (Shallow'un sonunda 0 sn'lik bir artık) varsayılan yerleşim kullanılır."""
    return span if span and span[1] - span[0] >= MIN_FILL * count else None


def align_words(words: list[dict], source: list[list[str]], vocals: Path,
                duration: float) -> tuple[list[dict], dict]:
    src_text = [w for line in source for w in line]
    src_line = [li for li, line in enumerate(source) for _ in line]
    starts, pos = [], 0
    for line in source:
        starts.append(pos)
        pos += len(line)

    assign = _viterbi([_norm(w["text"]) for w in words], [_norm(w) for w in src_text], starts)

    # Ardışık eşleşmeleri "söyleniş"lere topla: aynı satır, ilerleyen konum.
    # Konum geri giderse aynı satırın tekrarıdır, yeni söyleniş başlar.
    out: list[dict] = []
    occurrences: list[dict] = []
    occ: dict | None = None
    extra_run = 0
    ghosts = 0
    for j, w in enumerate(words):
        a = assign[j]
        if a is None:
            # sözde yok, duyulduğu da şüpheli (Shallow: "boy" 0.001, ipucundan kopya)
            if w.get("p", 1.0) < GHOST_P:
                ghosts += 1
                continue
            if not out or not out[-1]["line"].startswith("x"):
                extra_run += 1
            out.append({**w, "line": f"x{extra_run}", "aligned": False})
            continue
        p, s = a
        li = src_line[p]
        if occ is None or occ["line"] != li or p <= occ["last"]:
            occ = {"line": li, "key": f"L{li}.{len(occurrences)}", "last": p, "hits": {}}
            occurrences.append(occ)
        occ["last"] = p
        word = {"text": src_text[p], "start": w["start"], "end": w["end"],
                "p": round(s, 3), "line": occ["key"], "aligned": True}
        occ["hits"][p] = word
        out.append(word)

    # Aynı söylenişin iki eşleşmesi arasına sıkışmış kaynak-dışı kelimeler o
    # satırın yanlış duyulmuş kelimeleridir. Tamamlama adımı doğru yazımı koyacak,
    # yanlış hali ekranda ikinci kez görünmesin.
    misheard = 0
    kept: list[dict] = []
    for idx, w in enumerate(out):
        if w["line"].startswith("x"):
            before = next((o["line"] for o in reversed(out[:idx]) if not o["line"].startswith("x")), None)
            after = next((o["line"] for o in out[idx + 1:] if not o["line"].startswith("x")), None)
            if before is not None and before == after:
                misheard += 1
                continue
        kept.append(w)
    out = kept

    # Satırın başında/sonunda eksik kelime varsa ve hemen bitişiğinde kaynak-dışı
    # kelimeler duruyorsa, bunlar o eksik kelimelerin yanlış duyulmuş halidir
    # ("Dursun zaman" → "Dursun seni dönsün"). Onları at, zaman aralıklarını
    # doğru kelimelere ver.
    positions: dict[str, list[int]] = {}
    for idx, w in enumerate(out):
        positions.setdefault(w["line"], []).append(idx)
    absorbed: set[int] = set()
    for occ in occurrences:
        idxs = positions.get(occ["key"])
        if not idxs:
            continue
        first = starts[occ["line"]]
        ps = sorted(occ["hits"])
        trail = first + len(source[occ["line"]]) - (ps[-1] + 1)
        lead = ps[0] - first
        run, k = [], idxs[-1] + 1
        while k < len(out) and out[k]["line"].startswith("x"):
            run.append(k)
            k += 1
        if trail and run and len(run) <= trail + 1:
            occ["trail_span"] = (out[run[0]]["start"], out[run[-1]]["end"])
            absorbed.update(run)
        run, k = [], idxs[0] - 1
        while k >= 0 and out[k]["line"].startswith("x") and k not in absorbed:
            run.append(k)
            k -= 1
        if lead and run and len(run) <= lead + 1:
            occ["lead_span"] = (out[run[-1]]["start"], out[run[0]]["end"])
            absorbed.update(run)
    misheard += len(absorbed)
    out = [w for idx, w in enumerate(out) if idx not in absorbed]

    # Satırın duyulmayan kelimelerini komşu eşleşmeler arasına yerleştir.
    filled = 0
    for occ in occurrences:
        first = starts[occ["line"]]
        last = first + len(source[occ["line"]])
        hits = occ["hits"]
        if len(hits) < MIN_LINE_COVER * (last - first):
            continue
        ps = sorted(hits)
        k = first
        while k < last:
            if k in hits:
                k += 1
                continue
            run_end = k
            while run_end < last and run_end not in hits:
                run_end += 1
            prev = max((q for q in ps if q < k), default=None)
            nxt = min((q for q in ps if q >= run_end), default=None)
            count = run_end - k
            if prev is not None and nxt is not None:
                lo, hi = hits[prev]["end"], hits[nxt]["start"]
            elif nxt is not None:
                lo, hi = _roomy(occ.get("lead_span"), count) or (
                    hits[nxt]["start"] - MISSING_WORD * count, hits[nxt]["start"])
            else:
                lo, hi = _roomy(occ.get("trail_span"), count) or (
                    hits[prev]["end"], hits[prev]["end"] + MISSING_WORD * count)
            if prev is not None and nxt is not None and hi - lo < MIN_FILL * count:
                # Arada yer yok: önceki kelimenin süresini eksiklerle paylaş. Yoksa
                # eksik kelime sonraki kelimenin içine düşer ve sıra bozulur
                # (Shallow: "deep watch end").
                pw = hits[prev]
                if hi > pw["start"]:
                    pw["end"] = round(pw["start"] + (hi - pw["start"]) / (count + 1), 3)
                    lo = pw["end"]
            if hi <= lo:
                hi = lo + 0.05 * count
            step = (hi - lo) / count
            for x in range(count):
                out.append({"text": src_text[k + x], "start": round(lo + x * step, 3),
                            "end": round(lo + (x + 1) * step, 3), "p": 0.0,
                            "line": occ["key"], "aligned": False})
                filled += 1
            k = run_end

    out.sort(key=lambda w: w["start"])
    t, clock = _voiced_clock(vocals, duration)

    # Sırası atlanan satırlar: zamanda art arda gelen iki söyleniş kaynak sırasında
    # 1-3 satır atlıyorsa (4. satırdan sonra 6. duyulmuş), aradakiler o turda
    # Whisper'ın kaçırdığı satırlardır. Aradaki sesli süreye yerleştir.
    skipped_fill = 0
    timeline = sorted(occurrences, key=lambda o: min(w["start"] for w in o["hits"].values()))
    for a_occ, b_occ in zip(timeline, timeline[1:]):
        gap_lines = list(range(a_occ["line"] + 1, b_occ["line"]))
        if not 1 <= len(gap_lines) <= SKIP_MAX:
            continue
        lo = max(w["end"] for w in out if w["line"] == a_occ["key"])
        hi = min(w["start"] for w in out if w["line"] == b_occ["key"])
        # Arada Whisper'ın duyduğu HERHANGİ bir kelime varsa (kısmen bile) orada
        # başka bir şey söyleniyor, atlanan satır değil (köprü: "Yok bi'…").
        busy = any(w["end"] > lo + 0.01 and w["start"] < hi - 0.01
                   and w["line"] not in (a_occ["key"], b_occ["key"]) for w in out)
        if hi <= lo or busy:
            continue
        texts = [src_text[q] for b in gap_lines for q in range(starts[b], starts[b] + len(source[b]))]
        spans = _spread_voiced(texts, lo, hi, t, clock)
        if spans is None:
            continue
        q = 0
        for b in gap_lines:
            for _ in source[b]:
                out.append({"text": texts[q], "start": spans[q][0], "end": spans[q][1],
                            "p": 0.0, "line": f"S{b}.{a_occ['key']}", "aligned": False})
                q += 1
            skipped_fill += 1
    out.sort(key=lambda w: w["start"])

    # Hiç duyulmayan kaynak satırları: bloklar halinde, kaynaktaki önceki satırın
    # İLK söylenişinden sonraki söze kadar olan sesli süreye dağıt.
    heard = {occ["line"] for occ in occurrences} | {
        int(w["line"][1:].split(".")[0]) for w in out if w["line"].startswith("S")}
    unheard = [li for li in range(len(source)) if li not in heard]
    placed: list[int] = []
    li = 0
    while li < len(source):
        if li in heard:
            li += 1
            continue
        block = [li]
        while block[-1] + 1 < len(source) and block[-1] + 1 not in heard:
            block.append(block[-1] + 1)
        li = block[-1] + 1
        before = [o for o in occurrences if o["line"] == block[0] - 1]
        lo = max(w["end"] for w in before[0]["hits"].values()) if before else 0.0
        hi = next((w["start"] for w in out if w["start"] >= lo + 0.01), duration)
        texts = [src_text[q] for b in block for q in range(starts[b], starts[b] + len(source[b]))]
        spans = _spread_voiced(texts, lo, hi, t, clock)
        if spans is None:
            continue
        q = 0
        for b in block:
            for _ in source[b]:
                out.append({"text": texts[q], "start": spans[q][0], "end": spans[q][1],
                            "p": 0.0, "line": f"U{b}", "aligned": False})
                q += 1
            placed.append(b)
    out.sort(key=lambda w: w["start"])

    # Satırından kopmuş ilk/son kelime: Whisper kelimenin başını önceki kelimenin
    # sonuna yapıştırabiliyor (Shallow: "Tell" 54.2'de, "me something, boy" 66.4'te,
    # arada 11 sn sessizlik). Aradaki sessizse kelime satırının yanına taşınır.
    voiced = voiced_frames(vocals)

    def quiet(a: float, b: float) -> bool:
        span = voiced[int(a / FRAME):int(b / FRAME)]
        return span.size > 0 and span.mean() < ORPHAN_VOICED

    moved = 0
    for occ in occurrences:
        ws = sorted((w for w in out if w["line"] == occ["key"]), key=lambda w: w["start"])
        if len(ws) < 3:
            continue
        first, second = ws[0], ws[1]
        if second["start"] - first["end"] > ORPHAN_GAP and quiet(first["end"], second["start"]):
            first["end"] = second["start"]
            first["start"] = round(first["end"] - min(ORPHAN_LEN, first["end"] - first["start"]), 3)
            moved += 1
        last, before = ws[-1], ws[-2]
        if last["start"] - before["end"] > ORPHAN_GAP and quiet(before["end"], last["start"]):
            dur = min(ORPHAN_LEN, last["end"] - last["start"])
            last["start"] = before["end"]
            last["end"] = round(last["start"] + dur, 3)
            moved += 1
    out.sort(key=lambda w: w["start"])

    # Bir-iki kelimelik kaynak-dışı parçalar ("Yok") tek başına satır olmasın,
    # bitişikteki satıra katılsın.
    i = 0
    while i < len(out):
        if not out[i]["line"].startswith("x"):
            i += 1
            continue
        j = i
        while j < len(out) and out[j]["line"] == out[i]["line"]:
            j += 1
        if j - i <= MERGE_WORDS:
            nxt = out[j] if j < len(out) else None
            prv = out[i - 1] if i > 0 else None
            key = None
            if nxt and not nxt["line"].startswith("x") and nxt["start"] - out[j - 1]["end"] < MERGE_GAP:
                key = nxt["line"]
            elif prv and not prv["line"].startswith("x") and out[i]["start"] - prv["end"] < MERGE_GAP:
                key = prv["line"]
            if key:
                for q in range(i, j):
                    out[q]["line"] = key
        i = j

    report = {
        "words": len(out),
        "matched": sum(1 for a in assign if a is not None),
        "filled": filled,
        "extra": sum(1 for a in assign if a is None) - misheard - ghosts,
        "ghosts": ghosts,
        "moved": moved,
        "misheard": misheard,
        "occurrences": len(occurrences),
        "skipped_filled": skipped_fill,
        "unheard_lines": unheard,
        "placed_lines": placed,
    }
    return out, report
