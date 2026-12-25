<div align="center">

<img src="app/simge/simge.png" alt="KaraokeIO app icon: a yellow microphone on a blue rounded square" width="120">

# KaraokeIO

**Split the vocals on your own computer, then sing or dub over the song with friends.**

A Windows desktop app: Demucs separates vocal and music locally, synced lyrics come from LRCLIB, your own file or the song itself,<br />
and in a room the song travels from device to device over WebRTC.

[![derle](https://github.com/VMG-Emjan/KaraokeIO/actions/workflows/derle.yml/badge.svg)](https://github.com/VMG-Emjan/KaraokeIO/actions/workflows/derle.yml)
[![Windows 10/11 x64](https://img.shields.io/badge/Windows-10%20%2F%2011%20x64-0078d4?style=flat-square)](#build-from-source--kaynaktan-derleme)
[![Electron 45.5.0](https://img.shields.io/badge/Electron-45.5.0-47848f?style=flat-square&logo=electron&logoColor=white)](app/package.json)
[![Python 3.11](https://img.shields.io/badge/Python-3.11%20%28embedded%29-3776ab?style=flat-square&logo=python&logoColor=white)](app/derle.py)
[![Demucs 4.0.1](https://img.shields.io/badge/Demucs-4.0.1%20htdemucs-f4c430?style=flat-square)](app/py/requirements.txt)
[![Version 0.4.0](https://img.shields.io/badge/version-0.4.0%20%28test%20release%29-24292f?style=flat-square)](app/package.json)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue?style=flat-square)](LICENSE)

<sub>Every section: **English** first, then **Türkçe** · Her bölümde önce İngilizce, sonra Türkçe</sub>

<a href="#download"><img alt="Download" src="https://img.shields.io/badge/Download-4493F8?style=for-the-badge" height="40"></a> <a href="#showcases"><img alt="Showcases" src="https://img.shields.io/badge/Showcases-24292f?style=for-the-badge" height="40"></a> <a href="#how-it-works"><img alt="How it works" src="https://img.shields.io/badge/How%20it%20works-24292f?style=for-the-badge" height="40"></a> <a href="PRIVACY.md"><img alt="Privacy policy" src="https://img.shields.io/badge/Privacy%20policy-24292f?style=for-the-badge" height="40"></a>

<br />

<img src="docs/assets/hero.svg" alt="A song file goes through FFmpeg to Demucs htdemucs on your own GPU or CPU and comes out as vocal and music stems in FLAC and M4A. Below: synced lyrics from LRCLIB or your LRC file, a karaoke preset with vocal at 0 % and music at 100 %, and rooms where songs go peer-to-peer." width="1000" />

<sub>One file in, two stems out, on your own computer. / Bir dosya girer, iki parça çıkar; hepsi senin bilgisayarında.</sub>

<img src="docs/assets/readme/app-player.jpg" alt="The KaraokeIO window: the library on the left with two test songs, the player on the right showing the current lyric line in yellow, the Karaoke preset selected with vocal at 0 % and music at 100 %, and the lyrics and export buttons." width="1000" />

<sub>Real screen of the app's interface on its own local Python process. The song is a generated sine-tone test file and the lyrics come from an LRC file written for the test. / Uygulamanın gerçek ekranı; şarkı üretilmiş bir sinüs sesi, sözler sınama için yazılmış bir LRC dosyası.</sub>

</div>

**English.** KaraokeIO is a desktop karaoke and dubbing app for Windows. Drop in a song or video and it splits
the vocals from the music on your own computer (Demucs, no upload), shows synced lyrics, and lets you sing
or dub over it. Friends can join a room and play together: the room runs on the computer of the person who opens
it (no website needed), friends enter with a room code, and songs go from device to device (WebRTC).

**Türkçe.** KaraokeIO, Windows için masaüstü karaoke ve dublaj uygulaması. Bir şarkı ya da video ekle; vokal ile
müzik senin bilgisayarında ayrılır (Demucs, yükleme yok), sözler zamanlı görünür, üstüne söyler ya da
seslendirirsin. Arkadaşlar bir odaya girip birlikte oynar: oda, kuranın bilgisayarında açılır (site gerekmez),
arkadaşlar oda koduyla girer, şarkı cihazdan cihaza gider (P2P, WebRTC).

<a id="download"></a>

## Download / İndirme

Installers are built by GitHub Actions and published on the
[Releases page](https://github.com/VMG-Emjan/KaraokeIO/releases) as test releases
(`KaraokeIO-Kurulum-<version>.exe`). They are not code-signed, so Windows SmartScreen may warn on first run. What the app sends over the network:
[privacy policy](PRIVACY.md).

Kurulum dosyası GitHub Actions'ta derlenir ve
[Releases sayfasında](https://github.com/VMG-Emjan/KaraokeIO/releases) deneme sürümü olarak yayınlanır. İmzalı değil:
Windows SmartScreen ilk açılışta uyarabilir. Uygulamanın ağa ne gönderdiği: [gizlilik politikası](PRIVACY.md).

<a id="showcases"></a>

## Showcases / Örnekler

The screenshots below show the app's real interface and its real local Python process; the separation was a real
Demucs run. They were taken with headless Google Chrome (Playwright) and a small stand-in for the Electron bridge,
because Electron was not installed on the capture machine. No real song or person appears: the audio is a generated
sine-tone file and the lyrics were written for the test. A live room is not shown, since it needs the room server and
other players.

Aşağıdaki görüntüler uygulamanın gerçek arayüzü ve gerçek yerel Python işlemidir; ayırma gerçek bir Demucs koşusu.
Electron bu bilgisayarda kurulu olmadığı için başsız Google Chrome (Playwright) ve Electron köprüsünün yerine geçen
küçük bir ara katmanla alındı. Gerçek şarkı ya da kişi yok: ses üretilmiş bir sinüs sesi, sözler sınama için yazıldı.
Canlı oda gösterilmedi: oda sunucusu ve başka oyuncular gerekir.

### Split the vocals on your own computer / Vokali kendi bilgisayarında ayır

<img src="docs/assets/readme/ayirma.svg" alt="Separation steps: drop the file, read tags, Demucs htdemucs on CUDA or CPU, write vocal and music as FLAC and M4A, then look up lyrics. Measured on a 4-minute song: about 10 s on an RTX 4060 GPU, 275 to 354 s on the CPU. The same file is not split twice; files over 20 minutes are refused." width="800" />

<img src="docs/assets/readme/app-separating.jpg" alt="The library while working: the 2:30 sine-tone test file at 40 % with about one minute left, and a second file waiting in the queue. The device pill in the top bar names the GPU." width="800" />

<sub>Real run: Demucs separating the 2:30 test file on the GPU (development environment); the second file waits in the queue. / Gerçek koşu: 2:30'luk sınama dosyası GPU'da ayrılıyor, ikinci dosya sırada.</sub>

Drop a song or a video on the window, or pick it with "Dosya seç". The local Python process reads its tags, cover
and length with FFprobe, runs Demucs htdemucs on the GPU when CUDA is available and on the CPU otherwise, and writes
the vocal and music stems into your library (`%LOCALAPPDATA%\KaraokeIO\kutuphane`): FLAC for export, M4A for playback
and rooms. Files are separated one at a time; the rest wait in the queue and can be cancelled. The source file is
not copied. If it is a video, a silent 480p copy is kept in your library and goes to the players only when you add the
song to a room.

Şarkıyı ya da videoyu pencereye bırak ya da "Dosya seç" ile seç. Yerel Python işlemi etiketleri, kapağı ve süreyi
FFprobe ile okur; CUDA varsa GPU'da, yoksa işlemcide Demucs htdemucs çalıştırır ve vokal ile müziği kütüphanene
(`%LOCALAPPDATA%\KaraokeIO\kutuphane`) yazar: dışa aktarma için FLAC, çalma ve oda için M4A. Dosyalar tek tek ayrılır,
kalanlar sırada bekler ve iptal edilebilir. Kaynak dosya kopyalanmaz. Dosya videoysa
kütüphanende sessiz 480p bir kopyası durur; yalnız şarkıyı bir odaya eklersen odadakilere gider.

### Sing with synced lyrics / Zamanlı sözlerle söyle

<img src="docs/assets/readme/sozler.svg" alt="Where lyrics come from: LRCLIB after separation when the file has artist and title tags (only artist, title and duration are sent; a match needs the duration within 3 seconds and at least 8 lines), or your own LRC, SRT or VTT file; when nothing matches, a Whisper model on your computer writes them from the vocal, and some words can be wrong. Non-Latin lines get a Latin reading, for example Japanese to 'kore wa test no oto desu' and Russian to 'Privet mir'." width="800" />

<img src="docs/assets/readme/app-romanized.jpg" alt="The player on the Japanese-lyrics test song: the current line 'issho ni utaimashou' in yellow between the previous and the next line, all in Latin letters." width="800" />

<sub>Japanese test lyrics (written for this screenshot), shown in Latin letters by cutlet. / Sınama için yazılmış Japonca sözler, cutlet ile Latin harfleriyle.</sub>

The player plays both stems in sync with Web Audio. "Karaoke (vokal kapalı)" sets the vocal to 0 % and the music to
100 %, "Özgün" plays both, "Yalnız vokal" only the voice; each slider goes from 0 to 150 %. The lyric line follows the
playback. Lyrics in Chinese, Japanese, Korean, Russian or Arabic are shown in Latin letters, and the original line is
kept with them.

Çalar iki parçayı Web Audio ile eş zamanlı çalar. "Karaoke (vokal kapalı)" vokali %0, müziği %100 yapar; "Özgün" ikisini
de çalar, "Yalnız vokal" yalnız sesi. Her sürgü %0–150 arası. Söz satırı çalmayı izler. Çince, Japonca, Korece, Rusça ya
da Arapça sözler Latin harfleriyle gösterilir; asıl satır da yanında saklanır.

### Play together in a room / Odada birlikte oyna

<img src="docs/assets/readme/oda.svg" alt="Rooms: 'Oda kur' opens the room on your own computer and friends join with the room code. A song picked from the library sends only a manifest (length, size, SHA-256) to the server, and the two stems go to the other players over WebRTC; each player checks the SHA-256; a room on your computer has no relay for strict NATs. Limits: song up to 10 minutes, each stem up to 20 MB, 6-character room code, an empty room closes after 6 hours. The room server does see nicknames, chat, the song's title and lyrics and the dubbing recordings, but not the song audio." width="800" />

<img src="docs/assets/readme/app-picker.jpg" alt="The 'Odaya şarkı ekle' window: two ready test songs with lyrics, a 'Yeni dosya seç' button and 'Vazgeç'." width="380" /> <img src="docs/assets/readme/room-lobby.jpg" alt="The room site's lobby for the nickname 'Demo': an 'ODA KUR' button and a field to join with a code such as K7Q-F3M." width="410" />

<sub>Left: the app's "add a song to the room" window. Right: the lobby of the room site (`kio/modes/dublaj/static/giris.html`), rendered offline; no room was opened. / Solda uygulamanın "Odaya şarkı ekle" penceresi; sağda oda sitesinin girişi, çevrimdışı açıldı, oda kurulmadı.</sub>

**Oda kur** (open a room) starts the room on your own computer and shows a room code. Send it to your friends and press
"Odaya gir". They paste it into their own KaraokeIO with **Odaya katıl** (join); both sides can then add their own files
with "Dosya ekle". Someone without the app can join from Chrome or Edge with the browser link, but cannot add files.
The code comes from a temporary Cloudflare tunnel, so there is nothing to set up on the modem or firewall; it changes
every time, and the room and everything in it are deleted when you close the room or the app.

The room opens in a separate app window with a narrow bridge: the page can only ask for a song (`odayaSarki`) and the app version, and it never sees file paths. In the Dublaj room players queue
songs, record their own sections with the microphone and listen to the dub together. A song added from the app
reaches the other players directly; the room server tracks who has which part and opens the song when the players
are ready.

**Oda kur** odayı senin bilgisayarında açar ve bir oda kodu gösterir. Kodu arkadaşlarına gönder, "Odaya gir"e bas.
Onlar kodu kendi KaraokeIO'larında **Odaya katıl**'a yapıştırır; "Dosya ekle" ile iki taraf da kendi dosyasını ekler.
Uygulaması olmayan, tarayıcı bağlantısıyla Chrome ya da Edge'den girebilir ama dosya ekleyemez. Kod Cloudflare'in geçici tünelinden gelir: modemde ya da güvenlik duvarında ayar gerekmez; her açılışta değişir. Odayı ya da
uygulamayı kapatınca oda ve içindekiler silinir.

Oda, dar bir köprüyle ayrı bir uygulama penceresinde açılır: sayfa yalnız şarkı
(`odayaSarki`) ve uygulama sürümünü isteyebilir, dosya yolu görmez. Dublaj odasında oyuncular şarkıyı sıraya koyar,
kendi bölümlerini mikrofonla seslendirir ve dublajı birlikte izler. Uygulamadan eklenen şarkı öteki oyunculara
doğrudan gider; oda sunucusu kimde hangi parçanın olduğunu izler ve oyuncular hazır olunca şarkıyı açar.

<a id="how-it-works"></a>

## How it works / Nasıl çalışır

```
KaraokeIO.exe (Electron 45)
  window (app/arayuz) ──preload bridge──► main.js ──HTTP 127.0.0.1, new token per launch──► Python 3.11 (app/py/kio_app)
                                                                                             ├─ FFmpeg (LGPL build)
                                                                                             ├─ Demucs htdemucs (PyTorch)
                                                                                             └─ LRCLIB: artist, title, duration; no match: Whisper small, local
  "Oda kur" ──► room server on this computer (app/py/kio_app/oda_sunucu.py: kio/modes/dublaj, aiohttp, 127.0.0.1)
                  └─ cloudflared: temporary https://….trycloudflare.com address for friends
  room window ──HTTP(S) + WebSocket (room, signalling)──► that room server (yours or your friend's)
       └──────── song stems and video over WebRTC ────────► other players
```

The window never talks to Python directly: its requests go through the preload bridge to the main process, which
calls the local process on `127.0.0.1` with a token created at each launch. The page runs with context isolation,
the sandbox and a `'self'` Content Security Policy; the `kio://app/` protocol serves only four folders (interface,
shared style, fonts, library). The installer ships its own Python 3.11, the CPU build of PyTorch, an LGPL build of
FFmpeg, the htdemucs weights and cloudflared, so nothing has to be installed first.

Pencere Python'la doğrudan konuşmaz: istekleri köprüden ana sürece, oradan her açılışta üretilen belirteçle
`127.0.0.1`'deki yerel işleme gider. Sayfa bağlam yalıtımı, kum havuzu ve `'self'` içerik güvenliği politikasıyla
çalışır; `kio://app/` yalnız dört klasörden (arayüz, ortak görünüm, yazı tipleri, kütüphane) dosya verir. Kurulum
paketi kendi Python 3.11'ini, PyTorch'un CPU sürümünü, FFmpeg'in LGPL derlemesini, htdemucs ağırlıklarını ve
cloudflared'ı taşır;
önceden bir şey kurmak gerekmez.

## Build from source / Kaynaktan derleme

Requirements / Gerekenler: Windows 10/11 x64, Python 3.10+ (only to run the build script), Node.js 20+ and npm,
internet on the first build (~2 GB of downloads), ~6 GB free disk.

```powershell
git clone https://github.com/VMG-Emjan/KaraokeIO.git
cd KaraokeIO\app
npm ci
cd ..
python app\derle.py            # -> app\dist\KaraokeIO-Kurulum-<version>.exe and app\dist\win-unpacked\
```

`app/derle.py` downloads an embedded Python 3.11 (python-build-standalone via uv), installs the CPU build of
PyTorch and Demucs from `app/py/requirements.txt`, adds an LGPL build of FFmpeg, cloudflared and the htdemucs weights, then
runs electron-builder. Downloads are cached in `%LOCALAPPDATA%\KaraokeIO-derleme`. It never touches a
system Python or a `.venv` in the repository.

`app/derle.py` gömülü Python 3.11'i (uv ile python-build-standalone) indirir, `app/py/requirements.txt`'ten
PyTorch'un CPU sürümünü ve Demucs'u kurar, FFmpeg'in LGPL derlemesini, cloudflared'ı ve htdemucs ağırlıklarını ekler, sonra
electron-builder'ı çalıştırır. İndirmeler `%LOCALAPPDATA%\KaraokeIO-derleme`'de önbelleğe alınır.

Run in development / Geliştirirken çalıştırma: `cd app; npm start` (needs a Python environment with
`app/py/requirements.txt` in `app/.venv-app`, or its `python.exe` given as `KIO_APP_PY`).

Tests / Sınamalar:

```powershell
python tools\test_uygulama.py                                        # local process, needs KIO_APP_PY
python tools\test_uygulama.py --exe app\dist\win-unpacked\KaraokeIO.exe --arayuz --oda
python tools\test_uygulama.py --exe app\dist\win-unpacked\KaraokeIO.exe --yalniz-ev   # two apps, one hosts the room
```

Releases: push a tag `v<version>` matching `app/package.json`; `.github/workflows/derle.yml` builds, tests and
uploads the installer. / Sürüm: `app/package.json`'daki sürümle aynı `v<sürüm>` etiketini gönder.

## Quality / Kalite

- **Automated build and test:** [`.github/workflows/derle.yml`](.github/workflows/derle.yml) builds the installer on
  `windows-latest` and tests the packaged app. The [last run](https://github.com/VMG-Emjan/KaraokeIO/actions/runs/51819558194)
  (2026-12-25, version 0.4.0) passed every check, 0 failed: a request without the token is refused, separation with the bundled
  Python, FFmpeg and model gives vocal + music that add up to the original, the source file is not copied, LRCLIB matching
  rules, Latin letters for Russian and Japanese, the Electron window, and the room bridge (a browser receives the song
  over P2P with the SHA-256 verified, and the server holds no audio file), and two copies of the app where one hosts the room
  and the other joins with the room code. Lyrics written from the audio are checked against a known sentence.
- **Tests in the repository:** 20 Python test scripts in `tools/` (rooms, P2P, signalling, queue, voting, legal pages,
  retention and more) and 5 Electron tests in `app/test/`.
- **License check in the build:** `app/derle.py` refuses an FFmpeg built with `--enable-gpl` or `--enable-nonfree`.
- **Project notes:** invariants, bug log and test notes (Turkish) in `05 Kalite/`.

- **Otomatik derleme ve sınama:** [`.github/workflows/derle.yml`](.github/workflows/derle.yml) kurulum dosyasını
  `windows-latest`'te derler ve paketli uygulamayı sınar. [Son koşu](https://github.com/VMG-Emjan/KaraokeIO/actions/runs/51819558194)
  (2026-12-25, sürüm 0.4.0) bütün denetimleri geçti, 0 kaldı: belirteçsiz istek reddedilir, paketteki Python, FFmpeg ve modelle
  ayrılan vokal + müzik toplamı özgünle aynı, kaynak dosya kopyalanmaz, LRCLIB eşleşme kuralları, Rusça ve Japonca için Latin
  harfleri, Electron penceresi ve oda köprüsü (tarayıcı şarkıyı P2P ile alır, SHA-256 doğrulanır, sunucuda ses dosyası yok), ayrıca biri
  oda kuran öteki oda koduyla katılan iki uygulama. Sesten yazılan sözler bilinen bir cümleyle karşılaştırılır.
- **Depodaki sınamalar:** `tools/` altında 20 Python sınama betiği (oda, P2P, sinyal, sıra, oylama, hukuk sayfaları,
  saklama ve öteki), `app/test/` altında 5 Electron sınaması.
- **Derlemede lisans denetimi:** `app/derle.py`, `--enable-gpl` ya da `--enable-nonfree` ile derlenmiş FFmpeg'i kabul etmez.
- **Proje notları:** değişmezler, hata günlüğü ve sınama notları `05 Kalite/` altında (Türkçe).

## Known limitations / Bilinen sınırlar

- Only unsigned test releases so far.
- The installer is large: about 0.95 GB, about 1.8 GB once installed, because it carries Python, PyTorch, FFmpeg, the
  separation model and the Whisper model (0.46 GB).
- Lyrics written from the audio contain wrong words, more so in sung Turkish than in clear English speech. On the CPU a
  45-second song took 28 s and a 2-minute video 57 s (2026-12-25).
- Without an NVIDIA GPU separation runs on the CPU: a 4-minute song took 275–354 s in the measurement, against ~10 s
  on an RTX 4060.
- Files longer than 20 minutes are not separated; songs longer than 10 minutes cannot be added to a room.
- The app's interface is in Turkish only for now.
- Rooms with app songs (P2P) are new: the automated tests pass, also through a real Cloudflare tunnel with two copies
  of the app on one computer, but two computers on different networks have not been tested yet. A room on your computer
  has no relay (TURN): behind some strict networks (mobile data, company or school networks) the room opens but songs may
  not get through.
- Separation is not perfect: on dense mixes, backing vocals and reverb tails can stay audible in the music.

- Şimdilik yalnız imzasız deneme sürümleri var.
- Kurulum dosyası büyük: yaklaşık 0,95 GB, kurulunca yaklaşık 1,8 GB; içinde Python, PyTorch, FFmpeg, ayırma modeli ve Whisper modeli (0,46 GB) var.
- Sesten yazılan sözlerde yanlış kelimeler olur; Türkçe şarkıda, net İngilizce konuşmadan daha çok. İşlemcide 45 sn'lik şarkı 28 sn, 2 dakikalık video 57 sn sürdü (2026-12-25).
- NVIDIA ekran kartı yoksa ayırma işlemcide yapılır: ölçümde 4 dakikalık şarkı 275–354 sn sürdü, RTX 4060'ta ~10 sn.
- 20 dakikadan uzun dosya ayrılmaz; 10 dakikadan uzun şarkı odaya eklenemez.
- Uygulama arayüzü şimdilik yalnız Türkçe.
- Uygulama şarkılı (P2P) odalar yeni: otomatik sınamalar, aynı bilgisayarda iki uygulama ve gerçek Cloudflare tüneliyle
  de geçiyor; ayrı ağlardaki iki bilgisayar henüz denenmedi. Kendi bilgisayarında açtığın odada aktarıcı (TURN) yok: bazı
  katı ağlarda (mobil veri, şirket ya da okul ağı) oda açılır ama şarkı karşıya geçmeyebilir.
- Ayırma kusursuz değil: yoğun miksli parçalarda arka vokal ve reverb kuyrukları müzikte duyulabilir.

## Repository layout / Depo düzeni

| Path | What |
|---|---|
| `app/` | Desktop app (Electron + local Python process `app/py/kio_app`), build script `derle.py` |
| `kio/` | Shared code and the room server (Dublaj mode, P2P signalling), used by the site and by "Oda kur" in the app |
| `tools/` | Server entry point (`party.py`) and tests (`test_*.py`) |
| `deploy/` | Server deployment (Docker Compose). Server address and keys are not in the repo: see `deploy/oyun/README.md` |
| `docs/` | README images (`docs/assets/`) and the legacy command-line toolchain guide ([docs/legacy-toolchain.md](docs/legacy-toolchain.md)) |
| Turkish notes (`01 Genel Bakış/`, `05 Kalite/`, `06 Kararlar/`, …) | Project notes, an Obsidian vault; start at [KaraokeIO.md](KaraokeIO.md) |

**Belgeler** (depo kökü bir Obsidian proje klasörü; başlangıç notu [KaraokeIO.md](KaraokeIO.md)):
- [KIO Plan](<01 Genel Bakış/KIO Plan.md>): durum, yol haritası ve kararlar.
- [LogKareoke](<Günlük İlerleme/LogKareoke.md>): tarihli çalışma günlüğü.
- [KIO Perspektifler](<00 Araştırma/KIO Perspektifler.md>): tasarım ilkeleri.
- Mimari, değişmezler, hata ve karar günlükleri: `01 Genel Bakış/`, `05 Kalite/`, `06 Kararlar/`.

## Documentation / Belgeler

| Page / Sayfa | Contents / İçerik |
|---|---|
| [Privacy policy](PRIVACY.md) | What the app sends over the network / Uygulamanın ağa ne gönderdiği |
| [Third-party notices](THIRD_PARTY_NOTICES.md) | Components in the installer and their licenses / Paketteki bileşenler ve lisansları |
| [Legacy command-line toolchain](docs/legacy-toolchain.md) | `prepare.py`, local party mode, lyrics repair (Turkish) / Eski komut satırı araçları |
| [Room server deployment](deploy/oyun/README.md) | Docker Compose deployment of the room site (Turkish) / Oda sunucusunun kurulumu |
| [KaraokeIO.md](KaraokeIO.md) | Start of the project notes, an Obsidian vault (Turkish) / Proje notlarının başlangıcı |
| [KIO Mimari](<01 Genel Bakış/KIO Mimari.md>) | Which file does what, data flow (Turkish) / Hangi dosya ne yapar |
| [KIO Oda ve P2P Tasarımı](<06 Kararlar/KIO Oda ve P2P Tasarımı.md>) | Room and P2P design (Turkish) / Oda ve P2P tasarımı |
| [KIO Test ve Doğrulama](<05 Kalite/KIO Test ve Doğrulama.md>) | What to run after a change (Turkish) / Değişiklikten sonra ne koşulur |
| [License](LICENSE) | GPL-3.0-or-later |

## License / Lisans

Copyright (C) 2026 Güven (MyNameStartsWithG) & Emircan (VMG-Emjan)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General
Public License as published by the Free Software Foundation, either version 3 of the License, or (at your
option) any later version (GPL-3.0-or-later). This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR
PURPOSE. See [LICENSE](LICENSE) for the full text.

Bu program özgür yazılımdır: GNU Genel Kamu Lisansı'nın 3. sürümü ya da (seçiminize göre) sonraki bir sürümü
(GPL-3.0-or-later) koşullarıyla dağıtabilir ve değiştirebilirsiniz. Hiçbir garanti verilmez. Tam metin: [LICENSE](LICENSE).

Third-party components and their licenses (FFmpeg LGPL, Demucs MIT, PyTorch BSD, Electron MIT, fonts OFL, …):
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). / Üçüncü taraf bileşenler ve lisansları: aynı dosya.

The command-line toolchain that came before the app (`prepare.py`, local party mode) is documented in
[docs/legacy-toolchain.md](docs/legacy-toolchain.md). / Uygulamadan önceki komut satırı araçları: [docs/legacy-toolchain.md](docs/legacy-toolchain.md).
