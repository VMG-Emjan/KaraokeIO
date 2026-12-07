# KaraokeIO

**English.** KaraokeIO is a desktop karaoke and dubbing app for Windows. Drop in a song or video and it splits
the vocals from the music on your own computer (Demucs, no upload), shows synced lyrics, and lets you sing
or dub over it. Friends can join a room and play together peer-to-peer (WebRTC): songs go from device to
device, the server only relays signalling.

**Türkçe.** KaraokeIO, Windows için masaüstü karaoke ve dublaj uygulaması. Bir şarkı ya da video ekle; vokal ile
müzik senin bilgisayarında ayrılır (Demucs, yükleme yok), sözler zamanlı görünür, üstüne söyler ya da
seslendirirsin. Arkadaşlar bir odaya girip birlikte oynar; oda eşler arası (P2P, WebRTC) çalışır: şarkı
cihazdan cihaza gider, sunucu yalnız bağlantıyı kurar.

## Download / İndirme

Installers are built by GitHub Actions and published on the Releases page (`KaraokeIO-Kurulum-<version>.exe`).
They are not code-signed yet, so Windows SmartScreen may warn on first run.

Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by
[SignPath Foundation](https://signpath.org/) (application pending). See the
[code signing policy](CODE_SIGNING_POLICY.md), which also covers what the app sends over the network.

Kurulum dosyası GitHub Actions'ta derlenir ve Releases sayfasında yayınlanır. Henüz imzalı değil: Windows
SmartScreen ilk açılışta uyarabilir. İmzalama SignPath Foundation'a başvuruldu; kurallar ve uygulamanın ağa ne
gönderdiği: [imzalama politikası](CODE_SIGNING_POLICY.md).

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
PyTorch and Demucs from `app/py/requirements.txt`, adds an LGPL build of FFmpeg and the htdemucs weights, then
runs electron-builder. Downloads are cached in `%LOCALAPPDATA%\KaraokeIO-derleme`. It never touches a
system Python or a `.venv` in the repository.

`app/derle.py` gömülü Python 3.11'i (uv ile python-build-standalone) indirir, `app/py/requirements.txt`'ten
PyTorch'un CPU sürümünü ve Demucs'u kurar, FFmpeg'in LGPL derlemesini ve htdemucs ağırlıklarını ekler, sonra
electron-builder'ı çalıştırır. İndirmeler `%LOCALAPPDATA%\KaraokeIO-derleme`'de önbelleğe alınır.

Run in development / Geliştirirken çalıştırma: `cd app; npm start` (needs a Python environment with
`app/py/requirements.txt` in `app/.venv-app`, or its `python.exe` given as `KIO_APP_PY`).

Tests / Sınamalar:

```powershell
python tools\test_uygulama.py                                        # local process, needs KIO_APP_PY
python tools\test_uygulama.py --exe app\dist\win-unpacked\KaraokeIO.exe --arayuz --oda
```

Releases: push a tag `v<version>` matching `app/package.json`; `.github/workflows/derle.yml` builds, tests and
uploads the installer. / Sürüm: `app/package.json`'daki sürümle aynı `v<sürüm>` etiketini gönder.

## Repository layout / Depo düzeni

| Path | What |
|---|---|
| `app/` | Desktop app (Electron + local Python process `app/py/kio_app`), build script `derle.py` |
| `kio/` | Shared code and the web room server (Dublaj mode, P2P signalling) |
| `tools/` | Server entry point (`party.py`) and tests (`test_*.py`) |
| `deploy/` | Server deployment (Docker Compose). Server address and keys are not in the repo: see `deploy/oyun/README.md` |
| Turkish notes (`01 Genel Bakış/`, `05 Kalite/`, `06 Kararlar/`, …) | Project notes, an Obsidian vault; start at [KaraokeIO.md](KaraokeIO.md) |

**Belgeler** (depo kökü bir Obsidian proje klasörü; başlangıç notu [KaraokeIO.md](KaraokeIO.md)):
- [KIO Plan](<01 Genel Bakış/KIO Plan.md>): durum, yol haritası ve kararlar.
- [LogKareoke](<Günlük İlerleme/LogKareoke.md>): tarihli çalışma günlüğü.
- [KIO Perspektifler](<00 Araştırma/KIO Perspektifler.md>): tasarım ilkeleri.
- Mimari, değişmezler, hata ve karar günlükleri: `01 Genel Bakış/`, `05 Kalite/`, `06 Kararlar/`.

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

---

# Eski araç zinciri (komut satırı, Türkçe)

Aşağısı uygulamadan önceki komut satırı araçlarının (`prepare.py`, yerel parti modu) belgesi. Masaüstü
uygulaması bunları kullanmaz; bazı bölümler (Hep birlikte, Sırayla) kaldırıldı.

Aile içi, çok telefonlu karaoke oyunu olarak başladı. İki parçadan oluşur:

1. **İçerik hazırlama** (`prepare.py`): müzik videosu → vokalsiz enstrümantal,
   kelime kelime zamanlanmış sözler, solist bölümleri ve karaoke videosu.
2. **Parti modu** (`tools/party.py`): bilgisayar ev Wi-Fi'ında bir web uygulaması
   açar. Herkes telefonundan katılır, kulaklıkla aynı anda kendi solist
   bölümünü söyler, kayıtlar enstrümantalle tek şarkıda birleşir.

`karaoke.mp4` nihai ürün değil; `song.json`'daki varlıklardan türetilmiş bir
görünüm. Oyun enstrümantali, vokali ve kelime bazlı zamanlanmış sözleri ayrı
ayrı kullanır, o yüzden hepsi ayrı dosya olarak duruyor.

## Kurulum (eski araç zinciri)

ffmpeg gerekli (`ffmpeg` ve `ffprobe` PATH'te olmalı):

```powershell
winget install Gyan.FFmpeg
```

YouTube linkinden indirmek için bir JavaScript motoru gerekli (yoksa yt-dlp HTTP
403 verir). Deno varsa o, yoksa Node.js kullanılır. İkisi de yoksa biri kurulmalı:
`winget install DenoLand.Deno` ya da `winget install OpenJS.NodeJS.LTS`.

Python paketleri. **Düz `pip install -r requirements.txt` çalıştırma** — demucs'un
bağımlılık çözümü torch'un CUDA sürümünün üstüne CPU sürümünü yazabiliyor ve
demucs 10 kat yavaşlıyor. Sıra şu:

```powershell
python -m venv .venv --system-site-packages
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install yt-dlp-ejs segno aiohttp cryptography psutil faster-whisper pypinyin cutlet unidic-lite korean-romanizer Pillow speechbrain librosa scikit-learn
& $py -m pip install torchaudio --index-url https://download.pytorch.org/whl/cu126
& $py -m pip install --no-deps demucs
& $py -m pip install dora-search einops julius lameenc openunmix pyyaml tqdm sphn
```

`--system-site-packages` global torch'u görünür kılıyor, `--no-deps` da pip'in ona
dokunmasını engelliyor. Sisteminde CUDA torch yoksa önce onu kur:
`pip install torch --index-url https://download.pytorch.org/whl/cu126`
(`cu126` yerine sürücüne uyan sürümü seç).

Kurulum sonrası kontrol:

```powershell
ffmpeg -version
.\.venv\Scripts\python.exe -c "import torch, demucs, faster_whisper; print(torch.cuda.is_available())"
```

**DeepSeek (isteğe bağlı):** `.env.example`'ı `.env` olarak kopyala,
`DEEPSEEK_API_KEY=` satırına anahtarı yaz. DeepSeek iki şeyi iyileştirir:
- Arapça sözlerin harekeli okunuşu ("hammoud"; anahtarsız "hmud")
- Whisper'ın dili yanlış seçmesini sözlerin metninden yakalamak

Anahtar yoksa bu adımlar atlanır. İstem testi: `python tools/test_prompts.py`.
Anahtar sadece DeepSeek'e gönderilir, hiçbir dosyaya ya da loga yazılmaz.

Doğrulanmış ortam: Windows 11, Python 3.10.11, torch 2.9.1+cu126,
torchaudio 2.9.1+cu126, demucs 4.1.0, faster-whisper 1.2.1, RTX 4060 8GB,
ffmpeg full build (libass + libmp3lame + h264_nvenc).

## Kullanım

```powershell
python prepare.py "https://www.youtube.com/watch?v=..."
python prepare.py "C:\muzik\sarki.mp4" --whisper medium
python prepare.py "C:\muzik\sarki.mp4" --no-render      # sadece varlıklar, video yok
python prepare.py "C:\muzik\sarki.mp4" --force transcribe
```

Her adım tamamlanmış çıktıyı atlar. Demucs yavaş olduğu için altyazı ayarlarıyla
oynarken ayırmayı tekrar çalıştırmak zorunda kalmıyorsun. Baştan indirmek için
`songs/<slug>/source.*` dosyasını sil.

## Çıktı

```
songs/<slug>/
  source.mp4          kaynak
  audio.wav           demucs girdisi (ara dosya)
  vocals.wav          ayrılmış vokal — söz çıkarma + ileride pitch skoru
  instrumental.wav    karaoke altyapısı (mix kalitesi için kayıpsız)
  instrumental.mp3    oyunun stream edeceği hali
  lyrics.json         Whisper'ın ham çıktısı (kelime bazlı zamanlama); onarım buna dokunmaz
  lyrics.repair.json  onarılmış kelimeler + hangi pencere neden düzeltildi/işaretlendi
  lyrics.ass          karaoke altyazısı (\kf dolum efekti)
  karaoke.mp4         türetilmiş görünüm
  song.json           hepsini bağlayan manifest
  report.json         kalite ölçümü (aşağıda)
  qa.png              kontrol karesi: her bölüm, solist değişimi ve boşluktan bir kare
```

Videolu kaynakta:
- 720p'den küçük video, yazı okunsun diye 720 yüksekliğe büyütülür.
- Söz satırının arkasına yarı saydam bir şerit konur: videonun kendi altyazısı ya da açık renkli sahne sözleri okunmaz hale getirmesin.
- Dar/dikey videoda satırlar kısalır.

### Kalite raporu ve kontrol karesi

Her çalıştırma sonunda `report.json` yazılır, özeti ekrana basılır:

- **kapsama**: vokal kanalında ses olan sürenin ne kadarını bir kelime
  kapsıyor. Kıyas içindir; nefes ve arka vokal de "sesli" sayıldığı için %100
  olmaz.
- **boşluk**: 2 saniyeden uzun, sesli ama sözsüz bölgeler. Onarım dinleyip
  hiçbir şey duymadıysa **sızıntı** sayılır (vokal kanalına sızmış enstrüman,
  söz eksiği değil); `sızıntı hariç` kapsama onları saymaz. Kalanlar
  `qa.png`'de kırmızı etiketle görünür.
- **sıfır süreli kelime**: Whisper'ın ipucunu kopyalayıp uydurduğu kelimelerin izi.
- **kaynak satır**: `lyrics.source.txt` varsa kaç satırın gerçekten duyulduğu
  (aynen tekrar yazılmış satırlardan biri duyulduysa hepsi duyulmuş sayılır).
- **onarım / işaret**: onarımın düzelttiği ve düzeltemeyip işaretlediği pencereler.

### Söz onarımı

Whisper tam şarkıda bazı yerlerde sessizce bozuluyor. Onarım adımı
([kio/repair.py](kio/repair.py)) beş hata türünü arar:

| tür | belirti | örnek |
|---|---|---|
| boşluk | vokal var, kelime yok | Eminem 0:52, 3:26 |
| döngü | aynı satır art arda ≥3 kez | Gotye ilk nakarat yerine "I was glad it was over" ×3 |
| sıfır | süresi sıfır kelime yığını (ipucu kopyası) | Gotye ve Eminem'in sonu |
| duyulmadı | kaynak satırı hiç eşleşmedi | |
| uzamış | 4 sn'den uzun, düşük olasılıklı kelime; arkasındaki boşluğu örter | Fight Kulüp "Kulüp" 25 sn → Ezhel'in girişi |

Şüpheli pencere 15 sn'lik parçalar halinde yeniden dinlenir. İpucu olarak
şarkının tamamı değil, o bölgede beklenen satırlar verilir. Yeni sonuç ancak
şu şartlarla kabul edilir:
- Whisper'ın emin olduğu (olasılık ≥ 0.3), süreli ve sözlere benzeyen kelime
  sayısı eskisinden fazla olmalı.
- Kaynak söz varken yeni kelimelerin çoğu o bölgenin sözlerine benzemeli.

İpucundan kopyalanan satırların olasılığı 0.00–0.15 olduğu için bu şartlar
uydurmayı eler. Kabul edilmeyen pencere işaretlenir. Kelime uydurulmaz,
elle yayılmaz. Elle yazılmış `singers.json`'daki vokaliz parçaları söz
sayılır, onarılmaz.

`--force repair` onarımı yeniden çalıştırır. `--force transcribe` onu da
tetikler.

### Korpus koşusu

```powershell
python tools/corpus.py                    # test şarkılarının hepsi
python tools/corpus.py --force render     # altyazı/render kodu değiştiyse
python tools/corpus.py --only Limit-Test  # sadece bu klasör
```

Kök varsayılan olarak `Desktop\KaraokeIO-Test`. Sonuç tablosu
`_corpus/<zaman>.md` dosyasına yazılır ve önceki koşuyla farkı gösterir.
Her kod değişikliğinden sonra koşulur: bir şarkıda düzelen şeyin başka
şarkıyı bozmadığı buradan görülür.

`song.json` içindeki `segments`, sözler arasındaki 2.5 saniyeden uzun
enstrümantal boşluklara göre otomatik çıkarılıyor. Oyunda oyuncu başına
dağıtılacak birim bu.

## Ayarlar

| Seçenek | Ne işe yarar |
|---|---|
| `--demucs htdemucs` | ~4x hızlı, biraz daha kirli ayrım |
| `--whisper medium` | large-v3 yavaşsa; Türkçe'de doğruluk gözle görülür düşer |
| `--device cpu` | GPU varken bile CPU'ya zorla |
| `--lang tr` | dili elle sabitler; varsayılan `auto` (Whisper tahmin eder, emin değilse raporda BELİRSİZ yazar) |
| `--script orig` | Latin olmayan sözleri (zh, ja, ko, ru, ar) çevirmeden orijinal yazıyla göster (varsayılan `latin`). Arapçanın Latin hali şimdilik kaba: kısa ünlüler yazılmadığı için tahmin edilemiyor. |
| `--max-seconds 60` | kaynak uzunsa sadece ilk 60 saniyesini kullan |

Satır bölme ve bölüm eşikleri [kio/transcribe.py](kio/transcribe.py) başındaki
sabitlerde; altyazı rengi/boyutu [kio/subtitles.py](kio/subtitles.py)
içindeki `HEADER` stil satırında.

## Şarkıcı renkleri

Solistler üç yoldan birinden gelir, öncelik sırasıyla:
1. **Elle yazılmış `singers.json`**, aşağıdaki biçimde. Hiç ezilmez.
2. **Sözdeki `[Ad]` etiketleri**, aşağıda.
3. **Ses tınısı** ([kio/voices.py](kio/voices.py)): Her satırın ses parmak
   izi (ECAPA) çıkarılır, 2–4 küme denenir. Ölçülen:
   - Love The Way You Lie: %99 uyum
   - Fight Kulüp: dört rapçi, %100 uyum
   - Herr Mannelig: %100 uyum

   Ayrışma zayıfsa (Gotye/Kimbra, tek sesli şarkılar) ya da 12'den az satır
   varsa tahmin yapılmaz, tek solist sayılır. Sonuç `singers.json`'a
   `"method": "ses"` ile yazılır; rapor "N solist (ses)" der.

Elle yazmak için şarkı klasörüne bir `singers.json` koy, sonra
`--force render` ile yeniden üret:

```json
{
  "singers": [
    {"id": "m1", "name": "Maymun 1", "color": "#FFD60A"},
    {"id": "m2", "name": "Maymun 2", "color": "#FF4FA3"}
  ],
  "parts": [
    {"start": 1.10, "end": 5.55, "singers": ["m1", "m2"]},
    {"start": 5.60, "end": 9.95, "singers": ["m2"], "text": "♪ ~ ~ ~ ♪"}
  ]
}
```

- Tek kişilik satır o kişinin rengiyle dolar. Birlikte söylenen satır yatay
  şeritlere bölünür, her şerit bir şarkıcının rengini alır.
- Ekranın üstünde tüm şarkıcıların renk anahtarı durur. O an söyleyenler
  parlak, diğerleri soluk görünür.
- `text` verilen parça sözsüz kabul edilir (uzun nota, vokaliz). O süre
  boyunca yer tutucu dolar, yoksa o şarkıcılar ekranda hiç görünmez.
- Aynı anda aynı notayı söyleyen sesler mono kayıtta birbirinden
  ayrılamıyor, bu yüzden atama sesten otomatik çıkarılmıyor. Ya elle yazılır
  ya da sözlerdeki bölüm etiketlerinden üretilir (aşağıda).

### Bölüm etiketlerinden otomatik

Çoğu söz sitesi bölümleri kimin söylediğini yazar ("[Verse 2: Ceza]").
`lyrics.source.txt` içine bunlar `[Ad]` satırı olarak konursa `singers.json`
elle yazılmaz:

```
[Rihanna]
Just gonna stand there and watch me burn
...
[Eminem]
I can't tell you what it really is...
```

- Birlikte söylenen bölüm: `[Gotye + Kimbra]`.
- Her kelime, hizalandığı kaynak satırının etiketini alır. Nakarat sitede
  bir kez yazılı olsa da her tekrarı doğru kişiye gider.
- Şarkıcılar ilk duyuldukları sıraya göre Solist 1, 2, 3… olur. Gerçek adları
  `look` alanında durur.
- Üretilen `singers.json` `"auto": true` taşır ve her çalıştırmada yeniden
  üretilir. Elle düzeltmek için `"auto"` satırını sil, o zaman dokunulmaz.

## Doğru sözlerle hizalama

Whisper sözleri yanlış duyabilir ama ne zaman söylendiklerini çoğunlukla doğru
bulur. Doğru sözler şarkı klasöründe `lyrics.source.txt` olarak durur (her satır
bir karaoke satırı).

**Otomatik bulma:** `lyrics.source.txt` yoksa pipeline sözleri
[LRCLIB](https://lrclib.net)'den arar ([kio/lyrics_fetch.py](kio/lyrics_fetch.py)).
- Doğru şarkı, Whisper'ın ipucusuz duyduklarıyla örtüşmesinden (en az %35) ve
  süresinden (en çok 20 sn fark) seçilir. Tutan yoksa hiçbir şey yazılmaz.
- Dosya adında düşmüş Türkçe harfler ("Can Krklar") sanatçı + tek kelime
  aramalarıyla telafi edilir.
- Bulununca Whisper sözler ipucu verilerek yeniden çalışır.
- Arama kaydı `lyrics.fetch.json`'da. `--force lyrics` yeniden arar,
  `--no-fetch` hiç aramaz.
- Arama motorları koddan gelen isteğe bot doğrulaması döndürdüğü için
  kullanılmıyor.

Elle koymak da mümkün (sitede kim hangi bölümü söylüyor yazıyorsa bu daha iyi,
aşağıdaki etiketlerle). Sonra `--force render`.

- Sözler Whisper'a ipucu olarak verilir, sonra Whisper'ın duyduklarıyla
  tekrar-duyarlı hizalanır. Zamanlama Whisper'dan, yazım dosyadan gelir.
- Nakaratı bir kez yazmak yeter: her tekrar kendi yerinde gösterilir.
- Dosyada olmayan ama söylenen kısımlar (intro, köprü) Whisper'ın duyduğu
  haliyle kalır.
- Whisper'ın hiç duymadığı satırlar, vokal kanalında ses olan anlara dağıtılır.

## Sözleri elle düzeltme

`lyrics.json` içindeki kelime metinlerini ve zamanlarını düzenleyip
`--force render` çalıştır. Satırlar her seferinde kelimelerden yeniden
kurulduğu için bir kelimeyi başka bir zamana taşımak yeterli. Düzeltmeden
önce dosyanın bir kopyasını al, `--force transcribe` onu sıfırdan yazar.
`lyrics.json` değişince onarım da kendiliğinden yeniden çalışır, düzeltilmiş
kelimelerin üstünden geçer.

## Parti modu (telefonlarla birlikte söyleme)

```powershell
python tools/party.py <şarkı klasörü>            # --limit 30: sadece ilk 30 sn
```

1. Bilgisayarda ev sahibi sayfası açılır: QR kodu ve sonuç ekranı. Bilgisayar
   oyuncu değildir, ondan katılma.
2. Herkes telefonuyla QR'ı okutur (aynı Wi-Fi). İlk açılışta tarayıcı "güvenli
   değil" der: bu senin bilgisayarın, "Gelişmiş → Devam et". Mikrofon için
   HTTPS şart, ev ağında kendinden imzalı sertifika kullanılıyor.
3. Herkes adını yazar, solistini seçer, **kulaklık takar**, "Hazırım"a basar.
   Aynı solisti birden çok kişi seçebilir.
4. Şarkıyı ezbere bilmeyen **"Orijinal ses de çalsın"**ı işaretler: şarkıcının
   sesi kısık çalar (`guide.mp3`, ilk çalıştırmada üretilir). Kulaklıkla kayda girmez.
5. Herkes hazır olunca telefonlardan biri **"Başlat"**a basar (ev sahibi
   sayfasındaki "Başla" da olur). Geri sayımdan sonra her telefon şarkıyı
   çalar ve kaydeder. Ekranda sözler akar, kişinin kendi satırları kendi
   renginde yanar, bölümü gelince "Sıra sende!" yazar.
6. Şarkı bitince kayıtlar yüklenir ve birleştirilir. Batıran "Bitir"e basıp
   baştan alabilir. Sonuç ev sahibi sayfasında çalar ve indirilir. Dosyalar
   `<şarkı>/_party/<tarih>/`'te.

- Söylerken sayfadan çıkılırsa o kişinin kaydı iptal olur, tur kilitlenmez.
- VPN açıksa QR yanlış adresi gösterebilir: `--ip <YEREL_IP>` ile Wi-Fi
  adresini elle ver.
- Windows güvenlik duvarı ilk çalıştırmada izin isteyebilir: "Özel ağlar"a izin ver.

Uçtan uca sınama: `python tools/test_party.py <şarkı klasörü>` (iki sahte
telefonla, Playwright).

### Sitenin yapısı ve oyun modları

Aynı sunucu, aynı QR. QR "Hep birlikte" giriş sayfasını açar; diğer modlar o
sayfanın altında kart olarak durur.

| Adres | Ne |
|---|---|
| `/` | Giriş ekranına (`/dublaj/`) yönlenir (2026-10-29) |
| `/birlikte/` · `/host` | Hep birlikte: telefon (QR buraya) · PC ekranı (yukarıdaki akış) |
| `/dublaj/` | Dublaj |

Her mod `kio/modes/<ad>/` altında kendi paketidir; ana mod ondan etkilenmez.
Görünüm ortak: `/kio.css` + `/kio.js`.

**Sırayla** modu 2026-10-29'da kaldırıldı. Şarkısız sınama şarkısı:
`python tools/sahte_sarki.py <boş klasör>`.

## Oyuncu kayıtlarını birleştirme

Parti modu bunu kendisi yapar. Elle de çalıştırılabilir: her oyuncu
enstrümantali kulaklıkla dinleyip kendi solist bölümlerini söyler, kayıtlar
enstrümantalle tek mp3'te birleşir:

```powershell
python tools/mix.py <şarkı klasörü> --take s1=ali.m4a --take s2=ayse.wav -o aile.mp3
```

- `s1`, `s2`: `song.json`'daki solist kimlikleri. Her kayıt yalnızca o
  solistin bölümlerinde açık, dışında kısık (`--no-gate` ile hep açık).
- Telefonun gecikmesi kendiliğinden bulunur. Kaydın ritmi, orijinal vokalin
  o solistin bölümleriyle karşılaştırılır. Kayıt şarkının başında
  başlamadıysa `--take s1=ali.m4a@12.5` ile başladığı saniye verilir.
- Seviye, orijinal şarkıda o bölümdeki vokal seviyesine eşitlenir.
- `<çıktı>.mixdown.json`: kayıt başına bulunan gecikme, güven, seviye.
  Güven düşükse kayıt nominal yerine konur ve "hizalanamadı" yazar.

Sınama: `python tools/sim_takes.py <şarkı klasörü>` orijinal vokalden sahte
telefon kayıtları üretir (gecikme, perde kaydırma, mikrofon filtresi,
gürültü) ve bulunan gecikmeyi gerçeğiyle kıyaslar. `--jitter 40` insan ritim
sapması ekler, `--swap` kayıtları yanlış solistlere verir (reddedilmeli).

## Bilinen sınırlar

- **Backing vokal ve reverb kuyrukları kalır.** Demucs lead vokali alır ama yoğun
  prodüksiyonlu parçalarda hayalet sesler duyulur. Kötü çıkan şarkıda önce
  `--demucs htdemucs_ft` olduğundan emin ol; yetmezse UVR / MDX-Net ensemble'a
  geçmek gerekir.
- **Otomatik transkript şarkı sözünde hata yapar.** Whisper konuşma için eğitildi;
  Türkçe şarkıda kelime uydurur. `lyrics.json` elle düzeltilebilir — düzelttikten
  sonra `--force render` ile altyazı ve video yeniden üretilir (altyazı her
  çalıştırmada yeniden yazılır).
- **Enstrümantal bölümlerde uydurma satırlar** `no_speech_prob > 0.8` filtresiyle
  atılıyor ama hepsi yakalanmayabilir.
