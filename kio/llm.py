"""DeepSeek ile metin yargısı: sadece metin görür, ses ve görüntü görmez.

Anahtar DEEPSEEK_API_KEY ortam değişkeninde ya da proje kökündeki .env
dosyasında durur. Anahtar hiçbir yere yazılmaz, loglanmaz, komut satırında
geçmez. Anahtar yoksa ya da istek başarısız olursa her görev None döner ve
pipeline o adımı atlar: DeepSeek iyileştirir, pipeline'ın ona bağımlılığı yok.

Model çıktısı her zaman JSON şemasıyla alınır ve doğrulanır (sayılar tutuyor
mu, alanlar var mı). Zamanlama, satır yapısı gibi her şeyi pipeline hesaplar;
model sadece metin döndürür. Sonuçlar şarkı klasöründe llm.json'da
önbelleğe alınır: aynı girdi için ikinci kez para ödenmez.

İstemler prompts/ altında sürümlü dosyalarda (başlıktaki "sürüm:" satırı
önbellek anahtarına girer; istem değişince sonuç yenilenir).
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts"
URL = "https://api.deepseek.com/chat/completions"
DEFAULT_MODEL = "deepseek-flash"
CACHE = "llm.json"
TRIES = 3


def _key() -> str | None:
    key = os.environ.get("DEEPSEEK_API_KEY")
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "DEEPSEEK_API_KEY":
                key = value.strip().strip('"').strip("'")
    return key or None


def available() -> bool:
    return _key() is not None


def _prompt(name: str) -> tuple[str, str]:
    """(istem metni, sürüm). İlk satır '# sürüm: N' olmalı."""
    text = (PROMPTS / f"{name}.md").read_text(encoding="utf-8")
    first = text.splitlines()[0]
    version = first.split(":", 1)[1].strip() if first.startswith("# sürüm:") else "0"
    return text, version


def _call(system: str, user: str, max_tokens: int) -> dict | None:
    key = _key()
    if not key:
        return None
    body = json.dumps({
        "model": os.environ.get("DEEPSEEK_MODEL", DEFAULT_MODEL),
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "response_format": {"type": "json_object"},
        # görevler basit metin dönüşümü: düşünme açıkken 57 kelimelik Arapça
        # 4000 jetonu tüketip boş dönüyordu, kapalıyken aynı sonuç 0 jetonla
        "thinking": {"type": "disabled"},
        "temperature": 0,
        "max_tokens": max_tokens,
    }).encode("utf-8")
    req = urllib.request.Request(URL, data=body, headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(TRIES):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"].get("content") or ""
            if content.strip():          # belge: ara sıra boş içerik dönebilir
                return json.loads(content)
        except urllib.error.HTTPError as err:
            if err.code in (401, 402, 403):
                print(f"  DeepSeek: istek reddedildi (HTTP {err.code}), anahtar/bakiye kontrol edilmeli")
                return None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError):
            pass
        time.sleep(2 ** (attempt + 1))
    print("  DeepSeek: cevap alınamadı, adım atlandı")
    return None


def ask(song_dir: Path | None, task: str, payload: dict, max_tokens: int = 2000) -> dict | None:
    """prompts/<task>.md istemiyle payload'ı sor; sonuç song_dir/llm.json'da önbellekli."""
    system, version = _prompt(task)
    user = json.dumps(payload, ensure_ascii=False)
    key = hashlib.sha1(f"{task}|{version}|{user}".encode("utf-8")).hexdigest()[:16]
    cache_path = song_dir / CACHE if song_dir else None
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path and cache_path.exists() else {}
    if key in cache:
        return cache[key]["result"]
    result = _call(system, user, max_tokens)
    if result is not None and cache_path:
        cache[key] = {"task": task, "version": version, "result": result}
        cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


# --- görevler -----------------------------------------------------------------

def arabic_latin(song_dir: Path | None, lines: list[list[str]]) -> list[list[str]] | None:
    """Arapça kelimelerin harekeli okunuşu, satır satır ve kelime kelime aynı sayıda."""
    out = ask(song_dir, "arabic_latin", {"lines": lines}, max_tokens=4000)
    got = (out or {}).get("lines")
    if not isinstance(got, list) or len(got) != len(lines):
        return None
    if any(not isinstance(g, list) or len(g) != len(src) for g, src in zip(got, lines)):
        return None     # kelime sayısı tutmazsa zamanlama bozulur; tablo yedeğine düş
    return [[str(w) for w in g] for g in got]


def lyrics_language(song_dir: Path | None, text: str) -> str | None:
    """Söz metninin dili (ISO 639-1). Whisper'ın dili yanlış seçtiğini yakalamak için."""
    # sınır düşünme jetonlarını da kapsar (cevaptan önce 30-100+ jeton harcanabiliyor)
    out = ask(song_dir, "lyrics_language", {"lyrics": text[:3000]}, max_tokens=1000)
    code = str((out or {}).get("language", "")).strip().lower()
    return code if len(code) == 2 and code.isalpha() else None
