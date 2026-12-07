#!/usr/bin/env python
"""Korpus koşucusu: test şarkılarının hepsini pipeline'dan geçirip raporlarını tek tabloda toplar.

    python tools/corpus.py                         # hepsini koş, tabloyu yaz, öncekiyle kıyasla
    python tools/corpus.py --force render          # altyazı/render kodu değiştiyse
    python tools/corpus.py --only Limit-Test       # yolunda bu geçenler
    python tools/corpus.py --no-run                # koşmadan, mevcut report.json'lardan tablo

Şarkı = içinde source.* olan klasör (kökte ve bir alt seviyede). Her şarkı,
song.json'daki dil ayarıyla (yoksa lyrics.json'daki dille) yeniden koşulur;
tamamlanmış adımlar pipeline'da zaten atlanır. Sonuç <kök>/_corpus/ altına
<zaman>.json ve <zaman>.md olarak yazılır, en son önceki koşuyla fark çıkarılır.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CORPUS = Path.home() / "Desktop" / "KaraokeIO-Test"
OUT_DIR = "_corpus"


def find_songs(root: Path) -> list[Path]:
    songs = []
    for d in sorted(root.iterdir()):
        if not d.is_dir() or d.name.startswith("_"):   # _corpus, _eval ...
            continue
        if any(d.glob("source.*")):
            songs.append(d)
        else:
            songs.extend(sorted(s for s in d.iterdir() if s.is_dir() and any(s.glob("source.*"))))
    return songs


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def song_lang(song: Path) -> str:
    return (_json(song / "song.json").get("lang")
            or _json(song / "lyrics.json").get("language")
            or "auto")


def run_song(song: Path, lang: str, force: str, log_dir: Path) -> tuple[int, float]:
    cmd = [sys.executable, str(ROOT / "prepare.py"), str(song), "--lang", lang]
    if force:
        cmd += ["--force", force]
    started = time.time()
    with open(log_dir / f"{song.name}.log", "w", encoding="utf-8") as log:
        code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=ROOT,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"}).returncode
    return code, time.time() - started


def row(song: Path, root: Path, code: int | None, seconds: float | None) -> dict:
    r = _json(song / "report.json")
    src = r.get("source")
    return {
        "song": str(song.relative_to(root)).replace("\\", "/"),
        "exit": code,
        "run_seconds": round(seconds, 1) if seconds is not None else None,
        "language": r.get("language"),
        "language_probability": r.get("language_probability"),
        "size": f"{r['video']['width']}x{r['video']['height']}" if r.get("video", {}).get("has_video") else "ses",
        "words": r.get("words"),
        "coverage": r.get("coverage"),
        "gaps": len(r.get("uncovered", [])),
        "gap_seconds": r.get("uncovered_seconds"),
        "zero_length_words": r.get("zero_length_words"),
        "source_heard": f"{src['lines_heard']}/{src['lines']}" if src else None,
        "singers": r.get("singers"),
        "edits": len(r.get("edits", [])),
        "coverage_without_bleed": r.get("coverage_without_bleed"),
        "bleed_seconds": r.get("bleed_seconds"),
        "repaired": len(r.get("repair", {}).get("edits", [])),
        "flagged": len(r.get("repair", {}).get("flagged", [])),
        "has_report": bool(r),
    }


def _pct(v):
    return f"{v * 100:.0f}%" if isinstance(v, (int, float)) else "-"


def _delta(new, old, pct=False):
    if not isinstance(new, (int, float)) or not isinstance(old, (int, float)) or new == old:
        return ""
    d = (new - old) * (100 if pct else 1)
    return f" ({'+' if d > 0 else ''}{d:.0f}{'pp' if pct else ''})"


def to_markdown(rows: list[dict], prev: dict[str, dict], stamp: str) -> str:
    head = ("| şarkı | çıkış | dil | görüntü | kelime | kapsama | sızıntı hariç | boşluk (adet / sn) | "
            "sızıntı sn | 0-süre | kaynak satır | solist | onarım / işaret | elle düzeltme |")
    out = [f"# Korpus koşusu {stamp}", "", head, "|" + "---|" * 14]
    for r in rows:
        p = prev.get(r["song"], {})
        lang = r["language"] or "-"
        if r["language_probability"] is not None:
            lang += f" %{r['language_probability'] * 100:.0f}"
        out.append(
            f"| {r['song']} | {'-' if r['exit'] is None else r['exit']} | {lang} | {r['size'] if r['has_report'] else '-'} | "
            f"{r['words'] if r['words'] is not None else '-'}{_delta(r['words'], p.get('words'))} | "
            f"{_pct(r['coverage'])}{_delta(r['coverage'], p.get('coverage'), pct=True)} | "
            f"{_pct(r.get('coverage_without_bleed'))} | "
            f"{r['gaps']} / {r['gap_seconds'] if r['gap_seconds'] is not None else '-'}"
            f"{_delta(r['gap_seconds'], p.get('gap_seconds'))} | "
            f"{r.get('bleed_seconds') or 0} | "
            f"{r['zero_length_words'] if r['zero_length_words'] is not None else '-'}"
            f"{_delta(r['zero_length_words'], p.get('zero_length_words'))} | "
            f"{r['source_heard'] or '-'}{'' if r['source_heard'] == p.get('source_heard') or not p else ' (' + str(p.get('source_heard')) + ')'} | "
            f"{r['singers'] if r['singers'] is not None else '-'} | "
            f"{r.get('repaired', 0)} / {r.get('flagged', 0)} | {r['edits']} |")

    reported = [r for r in rows if r["coverage"] is not None]
    if reported:
        mean = sum(r["coverage"] for r in reported) / len(reported)
        failed = [r["song"] for r in rows if r["exit"] not in (0, None)]
        out += ["", f"- Ortalama kapsama: **{_pct(mean)}** ({len(reported)} şarkı)",
                f"- Toplam boşluk: {sum(r['gaps'] for r in reported)} adet, "
                f"{sum(r['gap_seconds'] or 0 for r in reported):.0f} sn",
                f"- Hata veren: {', '.join(failed) if failed else 'yok'}"]
    if prev:
        out.append("- Parantez içindeki değerler önceki koşuya göre fark.")
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description="Test şarkılarını koşup raporları tabloya döker.")
    ap.add_argument("--root", type=Path, default=DEFAULT_CORPUS)
    ap.add_argument("--only", default="", help="yolunda bu metin geçen şarkılar")
    ap.add_argument("--force", default="", help="prepare.py --force değeri (ör. render)")
    ap.add_argument("--lang", default=None, help="her şarkının dil ayarını ez (ör. auto)")
    ap.add_argument("--no-run", action="store_true", help="koşma, sadece tablo")
    args = ap.parse_args()

    root = args.root.resolve()
    out_dir = root / OUT_DIR
    out_dir.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    log_dir = out_dir / f"{stamp}-logs"

    songs = [s for s in find_songs(root) if args.only in str(s.relative_to(root)).replace("\\", "/")]
    if not songs:
        raise SystemExit("Şarkı bulunamadı.")

    previous = sorted(out_dir.glob("*.json"))
    prev_rows = {r["song"]: r for r in _json(previous[-1])["rows"]} if previous else {}

    rows = []
    for i, song in enumerate(songs, 1):
        code = seconds = None
        if not args.no_run:
            log_dir.mkdir(exist_ok=True)
            lang = args.lang or song_lang(song)
            print(f"[{i}/{len(songs)}] {song.relative_to(root)}  (--lang {lang})", flush=True)
            code, seconds = run_song(song, lang, args.force, log_dir)
            if code:
                print(f"    HATA (çıkış {code}), log: {log_dir / (song.name + '.log')}", flush=True)
        rows.append(row(song, root, code, seconds))

    (out_dir / f"{stamp}.json").write_text(
        json.dumps({"stamp": stamp, "args": vars(args) | {"root": str(root)}, "rows": rows},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    md = to_markdown(rows, prev_rows, stamp)
    (out_dir / f"{stamp}.md").write_text(md, encoding="utf-8")
    print("\n" + md)
    print(f"Yazıldı: {out_dir / (stamp + '.md')}")


if __name__ == "__main__":
    main()
