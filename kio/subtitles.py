r"""Kelime zamanlamalarını ASS karaoke altyazısına çevirir.

ASS formatı karaoke için tasarlandı: \kf etiketi metni soldan sağa, verilen
santisaniye süresinde SecondaryColour'dan PrimaryColour'a doldurur. Canvas ile
kare kare render etmeye gerek yok, ffmpeg bunu zaten biliyor.

Şarkıcı renkleri (singers.json varsa): tek kişilik satır o kişinin rengiyle
dolar. Birden fazla kişinin birlikte söylediği satır yatay şeritlere bölünür,
her şerit bir şarkıcının rengini alır (sarı-pembe satır = 1 ve 2 birlikte).
Şeritler, aynı olayın \clip ile kırpılmış kopyaları. Her biri ayrı katmanda
(Layer) olduğu için libass onları üst üste bindirir, çakışma önleme devreye
girip birini yukarı itmez.
"""
from __future__ import annotations

import unicodedata
from pathlib import Path

from .singers import ass_color
from .transcribe import CJK_MAX_CHARS, MAX_CHARS, word_gap

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: KIO,Arial,{size},&H0000FFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},2,2,{margin},{margin},{marginv},1
Style: KIOBOX,Arial,{size},&HFF000000,&HFF000000,&H60000000,&HFF000000,-1,0,0,0,100,100,0,0,3,{pad},0,2,{margin},{margin},{marginv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

HOLD = 0.6            # satır bittikten sonra ekranda kalma süresi (saniye)
CHAR_W = 0.6          # kalın Arial'de Latin harfin ortalama genişliği / punto (bol tahmin)
CJK_CHAR_W = 1.0      # CJK karakteri kare
MIN_LINE_CHARS = 14   # dar ekranda bile satır bundan kısa bölünmez
LEGEND_DIM = "&HA8&"  # o an söylemeyen şarkıcının adı: yarı saydam
LEGEND_LAYER = 20     # şerit katmanlarının (0, 1, ...) üstünde kalsın


def ass_time(t: float) -> str:
    cs = max(0, int(round(t * 100)))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def escape(text: str) -> str:
    # süslü parantez ASS'te etiket başlatır, sözde geçerse bozar
    return text.replace("\\", "/").replace("{", "(").replace("}", ")")


def layout(width: int, height: int, cjk: bool = False) -> dict:
    """Yazı boyutu, satır uzunluğu ve kenar boşlukları.

    Boyut önce yüksekliğe göre seçilir. Tam satır genişliğe sığmıyorsa (dikey
    ya da dar video) satır kısaltılır, o da yetmezse yazı küçülür. Eskiden
    boyut sadece yüksekliğe bağlıydı: 208x360 dikey videoda satır taşıyordu.
    """
    char_w = CJK_CHAR_W if cjk else CHAR_W
    target = CJK_MAX_CHARS if cjk else MAX_CHARS
    margin = int(width * 0.05)
    usable = width - 2 * margin
    size = height * 0.068
    max_chars = target
    fit = usable / (size * char_w)
    if fit < target:
        max_chars = max(MIN_LINE_CHARS, int(fit))
        size = min(size, usable / (max_chars * char_w))
    return {"size": int(size), "max_chars": max_chars, "margin": margin,
            "marginv": int(height * 0.09), "usable": usable}


def _is_rtl(text: str) -> bool:
    return any(unicodedata.bidirectional(ch) in ("R", "AL") for ch in text)


def _dialogue(layer: int, start: float, end: float, text: str, style: str = "KIO") -> str:
    return f"Dialogue: {layer},{ass_time(start)},{ass_time(end)},{style},,0,0,0,,{text}"


def _band_clips(n: int, width: int, height: int, size: int, marginv: int) -> list[str]:
    """Satırı n yatay şeride böler.

    Kesimler küçük harf gövdesinin içine (taban çizgisi ile x-yüksekliği
    arası) düşer. Tüm yazı yüksekliğine göre bölseydik şeritlerden biri
    çoğunlukla boş kalan üst bölgeye düşerdi.
    """
    bottom = height - marginv
    top_ref, bot_ref = bottom - 0.75 * size, bottom - 0.20 * size
    cuts = [round(top_ref + (bot_ref - top_ref) * k / n) for k in range(1, n)]
    edges = [0, *cuts, height]
    return [f"\\clip(0,{edges[k]},{width},{edges[k + 1]})" for k in range(n)]


def _legend(cast: dict, colors: dict[str, str], active: set[str] | None,
            width: int, height: int) -> str:
    """Tüm şarkıcıları renkleriyle listeleyen üst şerit.

    active=None → taban katmanı, herkes soluk. Aksi halde üst katman:
    söyleyenler tam opak, diğerleri tamamen saydam, altlarındaki soluk hal
    görünür. İkisi aynı metin + aynı \pos olduğu için harfi harfine örtüşür.
    """
    # dört solistlik anahtar dikey videoda taşmasın: genişliğe de sığdır
    plain = sum(len(s["name"]) + 6 for s in cast["singers"])
    size = int(min(height * 0.042, width * 0.9 / (plain * CHAR_W)))
    chunks = []
    for singer in cast["singers"]:
        if active is None:
            alpha = LEGEND_DIM
        else:
            alpha = "&H00&" if singer["id"] in active else "&HFF&"
        chunks.append("{\\1c%s\\alpha%s}● %s"
                      % (colors[singer["id"]], alpha, escape(singer["name"])))
    # \pos'lu olaylar çakışma önlemeye girmez, katmanlar birebir üst üste biner
    head = "{\\an8\\pos(%d,%d)\\fs%d\\bord2\\shad0}" % (width // 2, int(height * 0.05), size)
    return head + "\\h\\h\\h\\h".join(chunks)


def write_ass(lines: list[dict], dest: Path, width: int = 1920, height: int = 1080,
              sep: str = " ", cast: dict | None = None,
              duration: float | None = None, band: bool = False) -> Path:
    """band=True: satır ekrandayken arkasına yarı saydam şerit (KIOBOX stili,
    ayrı ve en alt katmanda). Videonun kendi gömülü altyazısıyla ya da açık
    renkli sahneyle çakışınca sözler okunur kalsın diye."""
    width = width or 1920
    height = height or 1080
    lay = layout(width, height, cjk=not sep)
    size, marginv = lay["size"], lay["marginv"]
    base = 1 if band else 0   # şerit 0. katmanda, yazı üstünde

    out = [HEADER.format(w=width, h=height, size=size, margin=lay["margin"],
                         outline=max(2, size // 18), marginv=marginv,
                         pad=max(4, size // 4))]
    colors = {s["id"]: ass_color(s["color"]) for s in cast["singers"]} if cast else {}
    legend: list[str] = []

    for i, line in enumerate(lines):
        start = line["start"]
        end = line["end"] + HOLD
        if i + 1 < len(lines):
            # sonraki satıra taşma, ama en az kendi süresi kadar dursun
            end = min(end, max(line["end"], lines[i + 1]["start"] - 0.05))

        # Sağdan sola yazıda (orijinal Arapça) libass kelime sırasını doğru dizer
        # ama \kf dolumu kelimenin içinde soldan sağa, yani ters akar. \k kelimeyi
        # tek seferde boyar: yön sorunu kalmaz.
        k = "k" if _is_rtl(line["text"]) else "kf"
        cursor = start
        parts: list[str] = []
        prev = ""
        for word in line["words"]:
            between = word_gap(prev, word["text"], sep)
            prev = word["text"]
            gap = int(round((word["start"] - cursor) * 100))
            if gap > 0:
                # boşluk da dolum efektine dahil; CJK'da sep boş, etiket sadece bekletir
                parts.append("{\\%s%d}%s" % (k, gap, between))
            elif parts:
                parts.append(between)
            dur = max(1, int(round((word["end"] - max(word["start"], cursor)) * 100)))
            parts.append("{\\%s%d}%s" % (k, dur, escape(word["text"])))
            cursor = word["end"]
        karaoke = "".join(parts)
        if band:
            out.append(_dialogue(0, start, end, escape(line["text"]), style="KIOBOX"))

        ids = [sid for sid in line.get("singers", []) if sid in colors]
        if not ids:
            out.append(_dialogue(base, start, end, karaoke))
            continue

        clips = _band_clips(len(ids), width, height, size, marginv)
        for layer, (sid, clip) in enumerate(zip(ids, clips)):
            out.append(_dialogue(base + layer, start, end,
                                 "{\\1c%s%s}" % (colors[sid], clip) + karaoke))
        legend.append(_dialogue(LEGEND_LAYER + 1, start, end,
                                _legend(cast, colors, set(ids), width, height)))

    if cast:
        total = duration or ((lines[-1]["end"] + 1.0) if lines else 1.0)
        out.append(_dialogue(LEGEND_LAYER, 0, total, _legend(cast, colors, None, width, height)))
        out.extend(legend)

    dest.write_text("\n".join(out) + "\n", encoding="utf-8")
    return dest
