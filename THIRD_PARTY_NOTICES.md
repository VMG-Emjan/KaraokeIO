# Third-party notices / Üçüncü taraf bileşenler

KaraokeIO is licensed under GPL-3.0-or-later (see `LICENSE`). The Windows installer and this repository
also contain or download the third-party components below, each under its own license. The list for the
installer follows `app/derle.py` and `app/py/requirements.txt`; when those change, update this file.

KaraokeIO GPL-3.0-or-later lisanslıdır (`LICENSE`). Kurulum paketi ve bu depo aşağıdaki üçüncü taraf
bileşenleri de içerir ya da indirir; her biri kendi lisansıyla gelir.

## In the Windows installer (`app/derle.py`)

| Component | Version | License | Source / notes |
|---|---|---|---|
| Electron | 45.5.0 | MIT | https://github.com/electron/electron. License text in the install folder: `LICENSE.electron.txt` |
| Chromium (inside Electron) | bundled with Electron | BSD-3-Clause and many others | Full list in the install folder: `LICENSES.chromium.html`. Electron's own `ffmpeg.dll` is Chromium's FFmpeg build (LGPL-2.1+, no proprietary codecs) |
| Python (python-build-standalone) | 3.11 | PSF-2.0 (with bundled OpenSSL Apache-2.0, libffi MIT, zlib, bzip2, xz, SQLite public domain) | https://github.com/astral-sh/python-build-standalone, https://www.python.org |
| FFmpeg (`ffmpeg.exe`, `ffprobe.exe` and DLLs) | n8.1, BtbN `win64-lgpl-shared` build | LGPL-2.1-or-later | Build: https://github.com/BtbN/FFmpeg-Builds (release `latest`, file `ffmpeg-n8.1-latest-win64-lgpl-shared-8.1.zip`). Source: https://ffmpeg.org/download.html and https://git.ffmpeg.org/ffmpeg.git (tag `n8.1`). Built without `--enable-gpl` / `--enable-nonfree` (`app/derle.py` checks this). License text: `resources/ffmpeg/LICENSE-ffmpeg.txt`. The DLLs are separate files and can be replaced |
| Demucs | 4.0.1 | MIT (Meta Platforms, Inc.) | https://github.com/facebookresearch/demucs |
| htdemucs model weights (`955717e8-8726e21a.th`) | Demucs v4 | MIT (released with Demucs) | https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th |
| Whisper small model weights (lyrics from audio) | revision `536b0662`, converted by Systran | MIT (OpenAI; conversion MIT) | https://huggingface.co/Systran/faster-whisper-small, https://github.com/openai/whisper |
| faster-whisper | 1.2.1, without its `av` and `onnxruntime` dependencies and the bundled Silero VAD model | MIT | https://github.com/SYSTRAN/faster-whisper |
| CTranslate2 | 4.9.5, without NVIDIA's `cudnn64_9.dll` | MIT; bundled Intel OpenMP runtime (`libiomp5md.dll`), oneDNN Apache-2.0 | https://github.com/OpenNMT/CTranslate2 |
| tokenizers | 0.23.3 | Apache-2.0 | https://github.com/huggingface/tokenizers |
| PyTorch (CPU) | 2.15.0 | BSD-3-Clause (bundled parts: Apache-2.0, BSD-2-Clause, BSL-1.0, ISC, MIT, Zlib) | https://github.com/pytorch/pytorch |
| torchaudio (CPU) | 2.11.1 | BSD-2-Clause | https://github.com/pytorch/audio |
| NumPy | 2.4.6 | BSD-3-Clause (bundled OpenBLAS BSD-3-Clause; parts 0BSD, MIT, Zlib, CC0-1.0) | https://numpy.org |
| soundfile | 0.14.0 | BSD-3-Clause; bundled libsndfile LGPL-2.1-or-later | https://github.com/bastibe/python-soundfile, https://github.com/libsndfile/libsndfile |
| lameenc (LAME MP3 encoder) | 1.9.0 | LGPL-3.0-or-later | https://github.com/chrisstaite/lameenc, https://lame.sourceforge.io |
| dora-search | 0.1.13 | MIT | https://github.com/facebookresearch/dora |
| einops | 0.8.2 | MIT | https://github.com/arogozhnikov/einops |
| julius | 0.2.8 | MIT | https://github.com/adefossez/julius |
| openunmix | 1.3.0 | MIT | https://github.com/sigsep/open-unmix-pytorch |
| PyYAML | 6.0.4 | MIT | https://github.com/yaml/pyyaml |
| tqdm | 4.70.1 | MPL-2.0 AND MIT | https://github.com/tqdm/tqdm |
| omegaconf | 2.4.0 | BSD-3-Clause | https://github.com/omry/omegaconf |
| retrying | 1.4.2 | Apache-2.0 | https://github.com/groodt/retrying |
| submitit | 1.5.4 | MIT | https://github.com/facebookincubator/submitit |
| treetable | 0.2.6 | Unlicense | https://github.com/adefossez/treetable |
| cloudpickle | 3.1.3 | BSD-3-Clause | https://github.com/cloudpipe/cloudpickle |
| typing_extensions | 4.16.0 | PSF-2.0 | https://github.com/python/typing_extensions |
| cffi / pycparser | 2.1.1 / 3.12 | MIT-0 / BSD-3-Clause | https://github.com/python-cffi/cffi, https://github.com/eliben/pycparser |
| colorama | 0.4.6 | BSD-3-Clause | https://github.com/tartley/colorama |
| pypinyin | 0.55.0 | MIT | https://github.com/mozillazg/python-pinyin |
| cutlet | 0.5.2 | MIT | https://github.com/polm/cutlet |
| fugashi (with MeCab) | 1.5.2 | MIT AND BSD-3-Clause | https://github.com/polm/fugashi |
| unidic-lite (UniDic dictionary) | 1.0.8 | MIT (package); UniDic BSD-3-Clause | https://github.com/polm/unidic-lite |
| jaconv | 0.5.0 | MIT | https://github.com/ikegami-yukino/jaconv |
| mojimoji | 0.0.13 | Apache-2.0 | https://github.com/studio-ousia/mojimoji |
| korean-romanizer | 0.28.0 | GPL-3.0-or-later | https://github.com/osori/korean-romanizer |
| aiohttp (home room server) | 3.14.5 | Apache-2.0 AND MIT | https://github.com/aio-libs/aiohttp |
| aiohappyeyeballs | 2.7.1 | PSF-2.0 | https://github.com/aio-libs/aiohappyeyeballs |
| aiosignal, frozenlist, multidict, propcache, yarl | 1.4.0, 1.8.0, 7.3.0, 0.5.4, 1.25.1 | Apache-2.0 | https://github.com/aio-libs |
| attrs | 26.1.0 | MIT | https://github.com/python-attrs/attrs |
| idna | 3.22 | BSD-3-Clause | https://github.com/kjd/idna |
| cloudflared (`cloudflared.exe`, home room tunnel) | 2026.12.2, unmodified official build | Apache-2.0 | https://github.com/cloudflare/cloudflared. License text: `resources/cloudflared/LICENSE-cloudflared.txt`. `app/derle.py` checks its SHA-256 |
| RNNoise via `@sapphi-red/web-noise-suppressor` (room page) | 0.4.1 | MIT (wrapper); RNNoise BSD-3-Clause (Xiph.Org Foundation, Mozilla) | https://github.com/sapphi-red/web-noise-suppressor, https://github.com/xiph/rnnoise. In `resources/ortak/kio/modes/dublaj/static/rnnoise/` with its `LICENSE` |
| lamejs (room page) | 1.2.1, unmodified | LGPL-3.0 (a JavaScript port of the LAME MP3 encoder) | https://github.com/zhuker/lamejs. `resources/ortak/kio/modes/dublaj/static/lame.min.js`, licence note in `lame-LICENSE.txt`; a separate file that can be replaced with another build |
| Baloo 2 font | — | SIL Open Font License 1.1 | https://github.com/EkType/Baloo2. License: `kio/modes/dublaj/static/font/OFL-baloo-2.txt` |
| Lilita One font | — | SIL Open Font License 1.1 | https://fonts.google.com/specimen/Lilita+One. License: `kio/modes/dublaj/static/font/OFL-lilita-one.txt` |
| JetBrains Mono font | — | SIL Open Font License 1.1 | https://github.com/JetBrains/JetBrainsMono. License: `kio/modes/dublaj/static/font/OFL-jetbrains-mono.txt` |

The exact package versions come from `app/py/requirements.txt` (demucs is installed with `--no-deps`; the
others above are its dependencies). Inside the installed app, each Python package keeps its own license
file under `resources/python/Lib/site-packages/<package>.dist-info/`.

## In this repository (web room)

Since 0.3.0 the installer carries the room page and its server too ("Oda kur"), so RNNoise, lamejs and the fonts below are
also in the installer; the server packages are not, except the ones listed above.

| Component | License | Notes |
|---|---|---|
| RNNoise via `@sapphi-red/web-noise-suppressor` 0.4.1 (`kio/modes/dublaj/static/rnnoise/`) | MIT (wrapper, `LICENSE` in that folder); RNNoise itself BSD-3-Clause (Xiph.Org Foundation, Mozilla) | https://github.com/sapphi-red/web-noise-suppressor, https://github.com/xiph/rnnoise |
| Baloo 2, Lilita One, JetBrains Mono (`kio/modes/dublaj/static/font/`) | SIL OFL 1.1 | Same files as above |
| lamejs 1.2.1 (`kio/modes/dublaj/static/lame.min.js`, unmodified; licence note in `lame-LICENSE.txt`) | LGPL-3.0 (a JavaScript port of the LAME MP3 encoder, https://lame.sourceforge.io) | https://github.com/zhuker/lamejs. Loaded by the room page only for P2P songs, to make the dubbed mp3 in the room owner's browser (`final-p2p.js`). A separate file; it can be replaced with another build |
| Python server packages (`requirements.txt`, server `Dockerfile`): aiohttp (Apache-2.0), numpy, segno (BSD-3-Clause), cryptography (Apache-2.0 OR BSD-3-Clause), psutil (BSD-3-Clause), yt-dlp (Unlicense), others | Each its own | Installed with pip, not vendored |

## Used only to build

Node.js packages in `app/package.json` `devDependencies` (electron-builder MIT, Playwright Apache-2.0) and
uv (MIT OR Apache-2.0) are build and test tools; they are not shipped in the installer.
