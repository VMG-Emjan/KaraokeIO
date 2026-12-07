"""Şarkıcı / parça ataması: kim, ne zaman, hangi renkle söylüyor.

Sesten otomatik çıkarılmıyor, çünkü aynı anda aynı notayı söyleyen iki sesi
mono kayıttan ayırmanın güvenilir bir yolu yok. Şarkı klasörüne elle yazılan,
isteğe bağlı bir singers.json ile tanımlanıyor:

    {
      "singers": [{"id": "m1", "name": "Maymun 1", "color": "#FFD60A"}, ...],
      "parts": [
        {"start": 1.10, "end": 5.55, "singers": ["m1", "m2"]},
        {"start": 5.60, "end": 9.95, "singers": ["m3", "m4"], "text": "♪ ~ ~ ~ ♪"}
      ]
    }

Her kelime, orta noktasının düştüğü parçanın şarkıcılarını alır. "text"
verilen parçada söz yoktur (uzun nota, vokaliz). O süre boyunca yer tutucu
gösterilir, yoksa o şarkıcılar ekranda hiç görünmez. Bu parçalar oyunda
oyunculara dağıtılacak birimle aynı şey.

lyrics.source.txt'de "[Gotye]" gibi bölüm etiketleri varsa singers.json elle
yazılmaz: from_labels hizalanmış kelimelerden üretir ve "auto": true ile
kaydeder. Otomatik dosya her çalıştırmada yeniden üretilir. Elle düzeltmek
için "auto" alanını sil, o zaman dokunulmaz.
"""
from __future__ import annotations

import json
from pathlib import Path

FILENAME = "singers.json"

# Şarkıcılar ilk duyuldukları sıraya göre "Solist 1, 2, 3…" diye adlanır ve her
# şarkıda aynı sıra aynı rengi alır: Solist 1 hep pembe, Solist 2 hep mavi…
PALETTE = ["#FF4FA3", "#33D1FF", "#FFD60A", "#7CFF4F", "#B18CFF", "#FF9F40"]


def soloist(n: int, **extra) -> dict:
    """n. solist (1'den başlar) için standart ad ve renk."""
    return {"id": f"s{n}", "name": f"Solist {n}",
            "color": PALETTE[(n - 1) % len(PALETTE)], **extra}


def load(song_dir: Path) -> dict | None:
    path = song_dir / FILENAME
    if not path.exists():
        return None
    cast = json.loads(path.read_text(encoding="utf-8"))
    ids = {s["id"] for s in cast["singers"]}
    for part in cast["parts"]:
        unknown = set(part["singers"]) - ids
        if unknown:
            raise SystemExit(f"{FILENAME}: tanımsız şarkıcı {sorted(unknown)}")
    cast["parts"].sort(key=lambda p: p["start"])
    return cast


def ass_color(hex_color: str) -> str:
    """#RRGGBB → ASS'in ters sıralı &HBBGGRR& biçimi."""
    h = hex_color.lstrip("#")
    return f"&H{h[4:6]}{h[2:4]}{h[0:2]}&".upper()


def assign(words: list[dict], cast: dict) -> list[dict]:
    parts = cast["parts"]
    out: list[dict] = []
    for word in words:
        mid = (word["start"] + word["end"]) / 2
        part = next((p for p in parts if p["start"] <= mid < p["end"]), None)
        out.append({**word, "singers": list(part["singers"]) if part else []})

    for part in parts:
        if "text" in part:
            out.append({"text": part["text"], "orig": part["text"],
                        "start": part["start"], "end": part["end"], "p": 1.0,
                        "singers": list(part["singers"]), "vocalise": True})

    out.sort(key=lambda w: w["start"])
    return out


def from_labels(words: list[dict], labels: list[list[str]], duration: float) -> dict:
    """Bölüm etiketlerinden kadro ve parçalar.

    Her kelime, hizalandığı kaynak satırının etiketini alır. Kaynak dışı kelime
    (intro, köprü) zamanca en yakın etiketli kelimeninkini alır. Şarkıcılar ilk
    duyuldukları sıraya göre Solist 1, 2, 3… olur; gerçek adları "look"ta durur.
    """
    from .align import source_line

    names: list[list[str] | None] = []
    for w in words:
        li = source_line(w.get("line", ""))
        names.append(labels[li] if li is not None and li < len(labels) and labels[li] else None)
    known = [i for i, n in enumerate(names) if n]
    if not known:
        raise SystemExit("Bölüm etiketleri hiçbir hizalanan satıra düşmedi.")
    for i, n in enumerate(names):
        if n is None:
            near = min(known, key=lambda k: min(abs(words[k]["start"] - words[i]["end"]),
                                                abs(words[i]["start"] - words[k]["end"])))
            names[i] = names[near]

    order: list[str] = []
    for n in names:
        for name in n:
            if name not in order:
                order.append(name)
    ids = {name: f"s{i + 1}" for i, name in enumerate(order)}

    parts: list[dict] = []
    for i, (w, n) in enumerate(zip(words, names)):
        sing = sorted({ids[x] for x in n}, key=lambda x: int(x[1:]))
        if parts and parts[-1]["singers"] == sing:
            continue
        if parts:
            cut = round((words[i - 1]["end"] + w["start"]) / 2, 2)
            parts[-1]["end"] = cut
        parts.append({"start": round(parts[-1]["end"], 2) if parts else 0.0,
                      "end": None, "singers": sing})
    parts[-1]["end"] = round(max(duration, words[-1]["end"]), 2)

    return {"auto": True,
            "singers": [soloist(i + 1, look=name) for i, name in enumerate(order)],
            "parts": parts}


def save(song_dir: Path, cast: dict) -> None:
    (song_dir / FILENAME).write_text(json.dumps(cast, ensure_ascii=False, indent=2),
                                     encoding="utf-8")
