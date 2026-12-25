"""KaraokeIO uygulamasının Windows paketini hazırlar (KIO Masaüstü Uygulama Planı, Aşama 1 ve 1b).

    python app/derle.py              # app/derleme/ (paketin içeriği) + app/dist/ (kurulum dosyası)
    python app/derle.py --yalniz-icerik   # electron-builder'ı çalıştırmadan yalnız app/derleme/

app/derleme/ (resources altına girer):
    python/     gömülü Python 3.11 (uv'nin python-build-standalone kopyası) ve paketler (app/py/requirements.txt);
                ayırmada yüklenmeyen paketler ayıklanır, standart kitaplık python311.zip'te (kurulum dosya sayısı, 1b)
    py/         kio_app (yerel işlem)
    ortak/      kio/ paketinden gereken ortak kod: Latin harfleri ve oda sunucusu (kio/party, kio/modes; "Oda kur"), kio.css, yazı tipleri
    cloudflared/  ev odasını internete açan geçici tünel (Apache-2.0; sabit sürüm, SHA-256 denetlenir)
    ffmpeg/     ffmpeg ve ffprobe, LGPL derlemesi (BtbN, shared). GPL derleme kullanılmaz: uygulamayı GPL yapar
    modeller/   htdemucs ağırlıkları (TORCH_HOME/hub/checkpoints) ve whisper-small (sözleri sesten yazma, dok.py)
    LISANSLAR.txt  (LICENSE ve THIRD_PARTY_NOTICES.md kurulum klasörünün köküne: package.json extraFiles)
Gereken: npm, internet (ilk derlemede); uv PATH'te yoksa sabit sürümü derleme önbelleğine iner
(%LOCALAPPDATA%\\KaraokeIO-derleme). Depodaki .venv'e dokunmaz. Kurulum dosyası zip yüklü NSIS (package.json
nsis.useZip): 7z'den ~%40 büyük ama kurulum ~2 kat hızlı (7z önce geçici klasöre açıp sonra kopyalıyor).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

APP = Path(__file__).resolve().parent
KOK = APP.parent
DERLEME = APP / "derleme"
ONBELLEK = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "KaraokeIO-derleme"
FFMPEG_URL = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-n8.1-latest-win64-lgpl-shared-8.1.zip"
AGIRLIK = "955717e8-8726e21a.th"          # htdemucs
AGIRLIK_URL = f"https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/{AGIRLIK}"
WHISPER_SURUM = "536b0662742c02347bc0e980a01041f333bce120"        # huggingface.co/Systran/faster-whisper-small (MIT)
WHISPER = {"config.json": "b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828",
           "model.bin": "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671",
           "tokenizer.json": "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
           "vocabulary.txt": "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913"}
TORCH_INDEX = "https://download.pytorch.org/whl/cpu"
CLOUDFLARED_SURUM = "2026.12.2"            # sürüm değişince özet de değişir (GitHub sürüm sayfasında yazar)
CLOUDFLARED_SHA256 = "6957105acaf646bd45a85f651057bde93738a7124dc41d6324f8abfe530a7264"
DENEME, BEKLE = 5, 5                       # indirme: en çok 5 deneme, aralar 5, 10, 15, 20 sn
UV_SURUM = "0.13.13"                       # PATH'te uv yoksa bu sürüm önbelleğe indirilir (sistem kurulmaz)
UV_URL = f"https://github.com/astral-sh/uv/releases/download/{UV_SURUM}/uv-x86_64-pc-windows-msvc.zip"


def adim(s: str) -> None:
    print(f"\n== {s}", flush=True)


def calistir(*a, **kw) -> None:
    subprocess.run([str(x) for x in a], check=True, **kw)


def indir(url: str, hedef: Path) -> Path:
    if hedef.exists():
        return hedef
    hedef.parent.mkdir(parents=True, exist_ok=True)
    gecici = hedef.with_suffix(hedef.suffix + ".part")
    print(f"  indiriliyor: {url}")
    for deneme in range(1, DENEME + 1):              # anlık kesinti (5xx, 429, kopma) derlemeyi düşürmesin; 404 gibi kalıcı hata hemen durur
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "KaraokeIO-derleme"}), timeout=120) as r, open(gecici, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            break
        except OSError as e:                         # URLError ve HTTPError de OSError
            kod = getattr(e, "code", None)
            if deneme == DENEME or (kod is not None and kod < 500 and kod != 429):
                raise
            print(f"  olmadı ({e}); {deneme * BEKLE} sn sonra yeniden", flush=True)
            time.sleep(deneme * BEKLE)
    gecici.replace(hedef)
    return hedef


def uv_bul() -> str:
    """PATH'teki uv; yoksa sabit sürüm derleme önbelleğine indirilir (kullanıcının sistemine kurulmaz)."""
    yol = shutil.which("uv")
    if yol:
        return yol
    exe = ONBELLEK / f"uv-{UV_SURUM}" / "uv.exe"
    if not exe.exists():
        with zipfile.ZipFile(indir(UV_URL, ONBELLEK / f"uv-{UV_SURUM}.zip")) as z:
            z.extract("uv.exe", exe.parent)
    return str(exe)


def python_bul(uv: str) -> Path:
    """python-build-standalone 3.11, derleme önbelleğine (uv'nin kullanıcı klasörüne değil). uv, kurulumdan sonra
    "cpython-3.11-…" kısa adlı bağlantıyı kullanıcı adında Ü olan klasörde kuramıyor ve hata veriyor (2026-12-07);
    Python yine de iniyor, tam sürümlü klasörden alınır."""
    kok = ONBELLEK / "python"
    subprocess.run([uv, "python", "install", "3.11", "--install-dir", str(kok), "--no-bin"])
    adaylar = sorted(p for p in kok.glob("cpython-3.11.*-windows-x86_64-none") if (p / "python.exe").exists())
    if not adaylar:
        sys.exit(f"Python 3.11 kurulamadı: {kok}")
    return adaylar[-1]


def python_kur() -> None:
    adim("Gömülü Python ve paketler")
    uv = uv_bul()
    kaynak = python_bul(uv)
    hedef = DERLEME / "python"
    shutil.copytree(kaynak, hedef)
    (hedef / "Lib" / "EXTERNALLY-MANAGED").unlink(missing_ok=True)      # kopya artık uv'nin değil, uygulamanın
    py = hedef / "python.exe"
    calistir(uv, "pip", "install", "--python", py, "-r", APP / "py" / "requirements.txt",
             "--index-url", TORCH_INDEX, "--extra-index-url", "https://pypi.org/simple", "--index-strategy", "unsafe-best-match")
    calistir(uv, "pip", "install", "--python", py, "--no-deps", "demucs==4.0.1",
             "faster-whisper==1.2.1", "ctranslate2==4.9.5", "tokenizers==0.23.3")      # av ve huggingface_hub bilerek yok (dok.py)
    ayikla(hedef)
    stdlib_zip(hedef)


# Ayırmada hiç yüklenmeyen klasörler (2026-12-07 izi: paketteki Python'la gerçek ayırma + dört dilde Latin harfleri;
# sys.modules ve yüklenen DLL'ler). Kurulumu uzatan, binlerce küçük dosya. torch ya da demucs sürümü değişince iz
# yeniden alınır (KIO Masaüstü Uygulama Planı, Aşama 1b) ve tools/test_uygulama.py --exe ile sınanır.
AT_PYTHON = ("include", "libs", "Scripts", "share", "tcl", "Lib/test", "Lib/idlelib", "Lib/tkinter", "Lib/turtledemo",
             "Lib/lib2to3", "Lib/ensurepip", "Lib/venv", "Lib/msilib", "Lib/pydoc_data", "Lib/distutils")
AT_SITE = (
    # torch'un bağımlılıkları ama torch.compile / sembolik şekil / dağıtık olmadan yüklenmiyor; pip ve setuptools
    # (GPU paketi de uv ile kurulur, pip gerekmez)
    "pip", "setuptools", "_distutils_hack", "distutils-precedence.pth", "sympy", "mpmath", "isympy.py", "networkx",
    "jinja2", "markupsafe", "fsspec", "filelock", "functorch",
    # torch'un yüklenmeyen alt paketleri
    "torch/_inductor", "torch/_dynamo", "torch/onnx", "torch/_numpy", "torch/_lazy", "torch/_vendor/quack",
    "torch/_export/db", "torch/ao/pruning", "torch/ao/ns", "torch/share", "torch/bin", "torch/include",
    "torch/lib/libshm", "torch/lib/libshm_windows", "torch/lib/mimalloc-2.5",
    "numpy/f2py", "numpy/_pyinstaller",
    "ctranslate2/cudnn64_9.dll", "faster_whisper/assets",      # NVIDIA dosyası (yalnız CPU kullanılır) ve sessizlik modeli
    "torch/utils/benchmark", "torch/utils/tensorboard", "torch/utils/hipify", "torch/utils/model_dump", "torch/utils/_sympy",
    *(f"torch/distributed/{a}" for a in ("checkpoint", "elastic", "fsdp", "tensor", "pipelining", "_shard", "optim", "nn",
                                         "_tools", "_transport", "_symmetric_memory", "_composable", "flight_recorder", "debug")),
)
AT_UZANTI = (".pyi", ".h", ".hpp", ".cuh", ".cpp", ".lib", ".pdb")      # tür taslakları, başlıklar, bağlama kitaplıkları


def ayikla(hedef: Path) -> None:
    """Paket içinde gereksiz: önbellekler, sınama klasörleri, başlıklar ve ayırmada yüklenmeyen paketler."""
    once = sum(1 for p in hedef.rglob("*") if p.is_file())
    for p in list(hedef.rglob("__pycache__")):
        shutil.rmtree(p, ignore_errors=True)
    site = hedef / "Lib" / "site-packages"
    yollar = [hedef / a for a in AT_PYTHON] + [site / a for a in AT_SITE]
    paketler = {a for a in AT_SITE if "/" not in a and not a.endswith((".py", ".pth"))}
    yollar += [d for d in site.glob("*.dist-info") if d.name.split("-")[0].lower() in paketler]
    yollar += [d for d in site.rglob("tests") if d.is_dir()]                # paketlerin kendi sınamaları
    for p in yollar:
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
    for p in [p for p in site.rglob("*") if p.suffix in AT_UZANTI and p.is_file()]:
        p.unlink()
    print(f"  ayıklandı: {once} → {sum(1 for p in hedef.rglob('*') if p.is_file())} dosya")


# Gömülü Python'un kendisiyle çalışır (.pyc biçimi sürüme bağlı): Lib'in site-packages dışındaki .py'leri derlenir, zip'e
# yazılır. -B: derlerken içe aktarılan modüller __pycache__ bırakmasın.
STDLIB_DERLE = (
    "import compileall, sys, zipfile, pathlib\n"
    "lib = pathlib.Path(sys.argv[1])\n"
    "with zipfile.ZipFile(sys.argv[2], 'w', zipfile.ZIP_DEFLATED) as z:\n"
    "    for p in sorted(lib.iterdir()):\n"
    "        if p.name == 'site-packages':\n"
    "            continue\n"
    "        for py in ([p] if p.suffix == '.py' else sorted(p.rglob('*.py')) if p.is_dir() else []):\n"
    "            if not compileall.compile_file(py, quiet=1, legacy=True):\n"
    "                sys.exit(f'derlenemedi: {py}')\n"
    "            z.write(py.with_suffix('.pyc'), py.with_suffix('.pyc').relative_to(lib).as_posix())\n"
)


def stdlib_disi(lib: Path):
    """Lib altında site-packages dışındaki her şey (site-packages'a girilmez: torch'un lisans klasörlerinde yol çok uzun)."""
    for p in lib.iterdir():
        if p.name == "site-packages":
            continue
        yield p
        if p.is_dir():
            yield from p.rglob("*")


def stdlib_zip(hedef: Path) -> None:
    """Standart kitaplığın saf Python kısmı tek dosyada: python311.zip (3.11'in derlediği .pyc). Windows'ta Python bu
    dosyayı kendiliğinden sys.path'in başına koyar (gömülebilir Python'daki gibi). Lib/os.py yerinde kalır: Python kök
    klasörünü (ve site-packages'ı) onunla bulur. Veri dosyaları ve DLLs/ klasörü yerinde."""
    lib = hedef / "Lib"
    once = sum(1 for p in stdlib_disi(lib) if p.is_file())
    calistir(hedef / "python.exe", "-I", "-B", "-c", STDLIB_DERLE, lib, hedef / "python311.zip")
    for p in [p for p in stdlib_disi(lib) if p.suffix in (".py", ".pyc") and p.is_file()]:
        if p != lib / "os.py":
            p.unlink()
    for d in sorted((d for d in stdlib_disi(lib) if d.is_dir()), key=lambda d: len(d.parts), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()
    sonra = sum(1 for p in stdlib_disi(lib) if p.is_file())
    print(f"  standart kitaplık: {once} dosya → python311.zip + {sonra} dosya")


def kod_kopyala() -> None:
    adim("Uygulama kodu ve ortak kod")
    shutil.copytree(APP / "py" / "kio_app", DERLEME / "py" / "kio_app", ignore=shutil.ignore_patterns("__pycache__"))
    ortak = DERLEME / "ortak"
    # kio/hesap: yalnız __init__ (üyelik kapalı; kio/party/server.py onu içe aktarır)
    for dosya in ("kio/__init__.py", "kio/romanize.py", "kio/transcribe.py", "kio/oylama.py", "kio/rapor.py", "kio/dinleme.py", "kio/hesap/__init__.py"):
        (ortak / dosya).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(KOK / dosya, ortak / dosya)
    for klasor in ("kio/party", "kio/modes"):
        shutil.copytree(KOK / klasor, ortak / klasor, ignore=shutil.ignore_patterns("__pycache__"))
    (ortak / "static").mkdir(parents=True, exist_ok=True)
    shutil.copy2(KOK / "kio" / "party" / "static" / "kio.css", ortak / "static" / "kio.css")
    shutil.copytree(KOK / "kio" / "modes" / "dublaj" / "static" / "font", ortak / "font")


def ffmpeg_kur() -> None:
    adim("ffmpeg (LGPL)")
    zipf = indir(FFMPEG_URL, ONBELLEK / "ffmpeg-lgpl-shared.zip")
    hedef = DERLEME / "ffmpeg"
    hedef.mkdir(parents=True)
    with zipfile.ZipFile(zipf) as z:
        for ad in z.namelist():
            p = Path(ad)
            if p.parent.name == "bin" and p.suffix in (".exe", ".dll") and p.name != "ffplay.exe":
                (hedef / p.name).write_bytes(z.read(ad))
            elif p.name == "LICENSE.txt":
                (hedef / "LICENSE-ffmpeg.txt").write_bytes(z.read(ad))
    surum = subprocess.run([hedef / "ffmpeg.exe", "-hide_banner", "-version"], capture_output=True, text=True, check=True).stdout
    if "--enable-gpl" in surum or "--enable-nonfree" in surum:
        sys.exit("ffmpeg derlemesi LGPL değil (--enable-gpl / --enable-nonfree)")
    print("  " + surum.splitlines()[0])


def cloudflared_kur() -> None:
    adim(f"cloudflared {CLOUDFLARED_SURUM}")
    kok = f"https://github.com/cloudflare/cloudflared/releases/download/{CLOUDFLARED_SURUM}"
    exe = indir(f"{kok}/cloudflared-windows-amd64.exe", ONBELLEK / f"cloudflared-{CLOUDFLARED_SURUM}.exe")
    ozet = hashlib.sha256(exe.read_bytes()).hexdigest()
    if ozet != CLOUDFLARED_SHA256:
        exe.unlink()
        sys.exit(f"cloudflared özeti tutmuyor: {ozet}")
    lisans = indir(f"https://raw.githubusercontent.com/cloudflare/cloudflared/{CLOUDFLARED_SURUM}/LICENSE", ONBELLEK / f"cloudflared-{CLOUDFLARED_SURUM}-LICENSE.txt")
    hedef = DERLEME / "cloudflared"
    hedef.mkdir()
    shutil.copy2(exe, hedef / "cloudflared.exe")
    shutil.copy2(lisans, hedef / "LICENSE-cloudflared.txt")


def model_kur() -> None:
    adim("htdemucs ağırlıkları")
    yerel = Path.home() / ".cache" / "torch" / "hub" / "checkpoints" / AGIRLIK
    kaynak = yerel if yerel.exists() else indir(AGIRLIK_URL, ONBELLEK / AGIRLIK)
    hedef = DERLEME / "modeller" / "hub" / "checkpoints" / AGIRLIK
    hedef.parent.mkdir(parents=True)
    shutil.copy2(kaynak, hedef)
    ozet = hashlib.sha256(hedef.read_bytes()).hexdigest()
    if not ozet.startswith(AGIRLIK.split("-")[1].split(".")[0]):        # demucs adlandırması: <imza>-<sha256 öneki>.th
        sys.exit(f"ağırlık dosyasının özeti tutmuyor: {ozet[:8]}")


def whisper_kur() -> None:
    adim("Whisper small (sözleri sesten yazma)")
    hedef = DERLEME / "modeller" / "whisper-small"
    hedef.mkdir(parents=True)
    for ad, ozet in WHISPER.items():
        f = indir(f"https://huggingface.co/Systran/faster-whisper-small/resolve/{WHISPER_SURUM}/{ad}", ONBELLEK / f"whisper-small-{WHISPER_SURUM[:8]}" / ad)
        if hashlib.sha256(f.read_bytes()).hexdigest() != ozet:
            f.unlink()
            sys.exit(f"Whisper dosyasının özeti tutmuyor: {ad}")
        shutil.copy2(f, hedef / ad)


def lisanslar() -> None:
    """Lisans metni ve üçüncü taraf listesi kurulum klasörünün köküne package.json extraFiles ile girer
    (LICENSE.txt, THIRD_PARTY_NOTICES.md); burada yalnız varlıkları denetlenir ve resources'a kısa bir yönlendirme yazılır."""
    eksik = [ad for ad in ("LICENSE", "THIRD_PARTY_NOTICES.md") if not (KOK / ad).exists()]
    if eksik:
        sys.exit(f"depo kökünde yok: {', '.join(eksik)} (kurulum paketine girmeli)")
    (DERLEME / "LISANSLAR.txt").write_text(
        "KaraokeIO, GPL-3.0-or-later (kurulum klasöründe LICENSE.txt).\n"
        "Üçüncü taraf bileşenler ve lisansları: kurulum klasöründe THIRD_PARTY_NOTICES.md;\n"
        "FFmpeg (LGPL-2.1+): ffmpeg/LICENSE-ffmpeg.txt; cloudflared (Apache-2.0): cloudflared/LICENSE-cloudflared.txt; yazı tipleri (OFL 1.1): ortak/font/OFL-*.txt;\n"
        "Python paketleri: python/Lib/site-packages/<paket>.dist-info/.\n",
        encoding="utf-8")


def boyut(p: Path) -> float:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / (1 << 20)


def main() -> None:
    if DERLEME.exists():
        shutil.rmtree("\\\\?\\" + str(DERLEME))     # torch lisans klasörlerinde yol 260 karakteri aşıyor
    DERLEME.mkdir()
    python_kur()
    kod_kopyala()
    ffmpeg_kur()
    cloudflared_kur()
    model_kur()
    whisper_kur()
    lisanslar()
    adim("Boyutlar (MB)")
    for p in sorted(DERLEME.iterdir()):
        print(f"  {p.name:14s} {boyut(p) if p.is_dir() else p.stat().st_size / (1 << 20):8.1f}")
    print(f"  {'toplam':14s} {boyut(DERLEME):8.1f}")
    if "--yalniz-icerik" not in sys.argv:
        adim("Electron paketi (electron-builder)")
        calistir("npx", "electron-builder", "--win", "nsis", "--x64", "--publish", "never", cwd=APP, shell=True)


if __name__ == "__main__":
    main()
