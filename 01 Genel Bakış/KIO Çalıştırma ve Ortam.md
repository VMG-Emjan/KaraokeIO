---
tags: [karaokeio, ortam]
guncelleme: 2026-12-07
---
# KIO Çalıştırma ve Ortam

Proje: [[KaraokeIO]]. Kurulumun adım adım hali depo kökündeki `README.md`'de ("Kurulum"); burada özet ve tuzaklar.

## Çalışma düzeni (iki kişi: kod, GitHub, sunucu)
Emircan'ın onayladığı sıra (2026-10-13 → [[KIO Karar Günlüğü]]). Kural halleri: [[KIO Değişmezler]] #23–#26.

| # | Adım | Nasıl |
|---|---|---|
| 1 | **Çek** (ilk ve en önemli adım) | İşe başlamadan `git pull`: ötekinin son değişiklikleri gelir |
| 2 | **Yerelde çalış ve dene** | Kendi mod klasöründe (`kio/modes/<ad>/`) değiştir, yerelde çalıştırıp bak ("Yerelde çalıştırma"), testleri koş ([[KIO Test ve Doğrulama]]) |
| 3 | **GitHub'a gönder** | `git push origin main`. Reddedilirse **zorla gönderme**: tekrar çek, birleştir, sonra gönder |
| 4 | **Sunucuya yaz** | Yerel kopya GitHub'daki `main` ile aynıyken `python deploy\oyun\gonder.py`. Önce oyunda kimse var mı bak: oyun yeniden başlar, açık tur kaybolur |

- **Eşitleme GitHub üzerinden olur, sunucu üzerinden değil.** Sunucu iki kişinin kodunu kendiliğinden birleştirmez: `gonder.py` çalıştıranın bilgisayarındaki kopya gider ve öncekinin yerine geçer.
- Sunucuya GitHub'da olmayan kod gitmez; böylece sunucudaki kod her zaman bir commit'e karşılık gelir. `gonder.py` bunu **denetlemez**: çalışma klasöründeki `kio/` ve `tools/party.py`'yi olduğu gibi paketler (commit edilmemiş değişiklik de gider). Sıra elle tutulur.
- Zorla gönderim (force push) hiçbir zaman yapılmaz. 2026-10-13'te zorla gönderim Güven'in 11 commit'ini uzak `main`'den düşürdü; kayıp olmadı ama birleştirme gerekti ([[LogKareoke]]).
- **Emircan'ın tarafında gönderim otomatik (2026-10-13):** Emircan'ın Claude Code oturumları işe başlarken kendisi çeker (adım 1), her commit'ten sonra sormadan `git push origin main` yapar (adım 3); reddedilirse çeker, birleştirir, tekrar gönderir. Zorla gönderim yine yok. Adım 4 (sunucuya `gonder.py`) önce otomatik değildi; **2026-10-20'den beri o da otomatik** (Emircan: "gönder direk hep sunucuya sormana gerek yok"): iş bitip push olunca sormadan gönderilir, ama önce oda boş mu bakılır (oyun yeniden başlar; başkası oynuyorsa beklenir / sorulur), sonra yayın denetimi. Kural Emircan'ın kişisel talimat dosyasında durur (kasa kökündeki `CLAUDE.md`, depoya girmez); Güven'in oturumlarını bağlamaz. GitHub Desktop'tan elle gönderim de aynen çalışır.
- **Üyelik (2026-11-23):** kod `kio/hesap/`, varsayılan kapalı. Yerelde denemek için `KIO_HESAP=1` ortam değişkeni ve `python tools\party.py --hesap <klasör>` (veri `hesap.db`; e-postalar `<klasör>\eposta\` altına dosya olarak yazılır, ağ gerekmez). Gereken tek paket `argon2-cffi`: Güven'in `.venv`'ine 2026-11-23'te kuruldu (25.1.0); başka bilgisayarda `pip install argon2-cffi` (düz `pip install -r requirements.txt` yapılmaz). Bayrak kapalıyken paket gerekmez. Sunucuda bayrak açılmaz: [[KIO Değişmezler]] #36.
- **Güven'in tarafında (2026-11-23):** işi yalnız Güven ilerletiyor. Commit, push ve sunucuya gönderim Güven'in açık onayıyla yapılır. Gizlilik ve Kullanım Koşulları sayfalarındaki sarı boşluklar dolmadan `gonder.py` çalıştırılmaz ([[KIO Herkese Açılış Devri]] §1, B6).

### Neden sunucuda doğrudan kod yazılmaz
VS Code Remote-SSH / WinSCP **yalnız bakmak için** (günlük okuma, dosya kontrolü). Sunucuda dosya düzenlenmez, çünkü:
- İki kişi aynı dosyayı düzenlerse kayıt tutulmaz, biri ötekinin işini ezer.
- Site canlı: kaydedilen yarım kod oyunculara gider.
- `gonder.py` her gönderimde sunucudaki `oyun/app`'i silip yerine koyar; elle yapılan değişiklik kaybolur.
- Sunucuda yedek yok. VPS'in süresi 10 Ekim'de doldu, 13 Ekim'de yenilendi; silinseydi sunucuda yazılan her şey giderdi.
- Sunucu küçük (2 çekirdek, 4 GB, sunucudaki öteki projelerle ortak → `deploy/oyun/README.md`).

## Doğrulanmış ortam (Güven'in PC'si)
- **Klasör (2026-11-23):** çalışma kopyası `%USERPROFILE%\Desktop\Projeler\KaraokeIO` artık temiz bir `git clone` (yol aynı kaldı). Eski kopya `Projeler\KareokeIO-V0` adıyla duruyor: eski thread dökümleri, `.obsidian/`, taslak arşivi; orada çalışılmaz, ne zaman kaldırılacağı Güven'in kararı. `.venv` V0'dan yeni kopyaya taşındı (yeniden kurulmadı; Python 3.10.11, sınamalar geçti). Obsidian kasası yeni klasörden açıldı.
- Windows 11, Python 3.10.11, RTX 4060 Laptop (8 GB), CUDA.
- torch 2.9.1+cu126 (global), torchaudio 2.9.1+cu126, demucs 4.1.0, faster-whisper 1.2.1.
- ffmpeg full build (libass + libmp3lame + h264_nvenc), `ffmpeg` / `ffprobe` PATH'te.
- **Docker Desktop (2026-11-05):** sunucu 29.9.2. Açılışta motor birkaç dakika hazır olmayabilir (`dockerDesktopLinuxEngine` bulunamadı); bekleyince geldi. Sunucudaki oyunun yerel benzetimi için kullanıldı: `deploy/oyun/Dockerfile` + kod salt okunur bağlı, port 8090 ([[KIO Ticari Hazırlık Devri]] §0).
- YouTube için JS motoru: Deno, yoksa Node.js (yt-dlp yoksa HTTP 403 verir) + `yt-dlp-ejs`.

## Kurulum tuzakları
- **Düz `pip install -r requirements.txt` yapılmaz:** demucs'un bağımlılık çözümü CUDA torch'un üstüne CPU torch yazabilir, demucs 10 kat yavaşlar → [[KIO Değişmezler]].
- venv `--system-site-packages` ile (global torch görünsün), demucs `--no-deps` ile kurulur.
- ctranslate2 için önce `import torch` gerekir (cublas DLL).
- Whisper modeli önce `local_files_only=True` ile, ECAPA yerel klasörden (`~/.cache/karaokeio/ecapa`) yüklenir; Hugging Face güncelleme kontrolü ağda takılabiliyordu ([[KIO Hata Günlüğü]]).
- **Emircan'da:** depo Obsidian kasasının içinde. `.venv` ve `songs/` kasayı şişirir (Obsidian görsel / ses dosyalarını da listeler) → venv'i kasa dışında kurmak daha iyi (ör. `python -m venv C:\venvs\karaokeio --system-site-packages`), şarkı çıktısı için `--songs <kasa dışı klasör>`.
  - 2026-10-08: `C:\venvs\karaokeio` kuruldu (Python 3.12, yalnız parti modu paketleri: aiohttp, segno, psutil, cryptography, numpy, librosa, soundfile; Playwright global). torch / demucs / faster-whisper **yok** → bu PC'de `prepare.py` henüz çalışmaz, parti modları ve sınamalar çalışır.
  - 2026-10-13: depoda `.venv` yok (bilerek, yukarıdaki sebeple). `C:\venvs\karaokeio` yerinde; sekiz paket (aiohttp, soundfile, psutil, cryptography, librosa, segno, numpy, playwright) içe aktarılıyor. O günkü yerel çalıştırma ise bununla değil, geçici bir ortamla yapıldı (`%TEMP%\kio-venv`, `--system-site-packages`; kalıcı değil). Aynı gün sonradan `C:\venvs\karaokeio` ile `test_sirayla --fake` ve `test_party --limit 10` çalıştırıldı: ikisi de GEÇTİ (Playwright Chromium 1243 dahil). Yerel çalıştırma ve sınamada bu ortam kullanılır, yeni ortam kurulmaz.
  - **Doğrulanmış ortam (Emircan'ın PC'si, 2026-10-13):**
    - Windows 11, sistem Python 3.12.10; kalıcı ortam `C:\venvs\karaokeio` (Python 3.12.10). Komut kalıbı: `C:\venvs\karaokeio\Scripts\python.exe tools\<araç>.py …`.
    - GPU: NVIDIA RTX 4050 Laptop (+ Intel UHD). **2026-10-15:** ses işçisi için `C:\venvs\karaokeio`'ya torch 2.14.1+cu126 + torchaudio, demucs 4.1.0 (`--no-deps`, + dora-search einops julius lameenc openunmix pyyaml tqdm sphn safetensors huggingface-hub), yt-dlp + yt-dlp-ejs kuruldu; CUDA çalışıyor. faster-whisper, speechbrain hâlâ yok → `prepare.py`'nin söz adımı bu PC'de çalışmaz, `tools/ses_iscisi.py` çalışır.
    - **2026-10-16 (altyazı ölçümü için):** faster-whisper 1.2.1 (ctranslate2 4.8.3, CUDA çalışıyor; large-v3 modeli Hugging Face önbelleğinde, `models--Systran--faster-whisper-large-v3`), speechbrain 1.1.2 (ECAPA modeli `~/.cache/karaokeio/ecapa`), torchaudio `MMS_FA` hizalama modeli (1.2 GB, `~/.cache/torch/hub/checkpoints/model.pt`) eklendi. Sürümler: torch 2.14.1+cu126, torchaudio 2.11.0+cu126, av (PyAV) 19.0.1, yt-dlp 2026.8.19.
    - **Sürpriz (2026-10-16): bu ortamda `faster_whisper.decode_audio` çalışmıyor.** faster-whisper 1.2.1 `av.open(..., metadata_errors="ignore")` çağırıyor, PyAV 19.0.1 bu parametreyi kabul etmiyor → `TypeError`. Geçici yol: sesi ffmpeg ile 16 kHz mono float32 diziye çevirip `model.transcribe(dizi)` vermek. Koddan (çalıştırılmadı): `kio/transcribe.py` `transcribe()` dosya yolu veriyor, `kio/repair.py` diziyi `decode_audio` ile üretiyor → `prepare.py`'nin söz ve onarım adımları bu ortamda kırılır; `kio/voices.py` sesi librosa ile okuduğu için etkilenmez. Kod değiştirilmedi → [[KIO Hata Günlüğü]] #23. Güven'in ortamındaki av sürümü doğrulanmadı.
    - Araçlar: ffmpeg + ffprobe 9.0.2 (winget), node, git, gh (hesap `VMG-Emjan`), tar, OpenSSH var; deno yok.
    - Depoda `.env` yok (DeepSeek anahtarı bu PC'de tanımlı değil; 2026-11-04'ten beri `~\.kio_deepseek` var, aşağıda), `songs/` yok, `Desktop\KaraokeIO-Test` yok.
    - **2026-11-04 (altyazı):** `C:\venvs\karaokeio`'ya pypinyin, cutlet, unidic-lite, korean-romanizer kuruldu (Latin harfleri, `kio/romanize.py`). `~\.kio_deepseek` var (gizli girişle yazıldı; içerik okunmaz). Bu PC'de faster-whisper kurulu olduğu için işçi Whisper'ı burada faster-whisper'la çalıştırır; bu yol henüz çalıştırılmadı (ses dizi olarak verilir, [[KIO Hata Günlüğü]] #23'e takılmaz; koddan). Güven'in `.venv`'inde bu paketler ve anahtar doğrulanmadı: paket yoksa asıl yazı kalır, anahtar yoksa işçi çeviri işi almaz.
    - **Sürpriz (2026-12-03, P2P sınaması):** Playwright'ın Chromium'u, `route` ile verilen bir sayfadan `ws://127.0.0.1`'e bağlantıyı `net::ERR_BLOCKED_BY_LOCAL_NETWORK_ACCESS_CHECKS` ile engelliyor (sayfanın adres alanı bilinmiyor). `tools/test_p2p.py` Chromium'u `--disable-features=WebRtcHideLocalIpsWithMdns,LocalNetworkAccessChecks` ile açar (ikincisi bunun için, birincisi aynı makinedeki bağlamlar yerel IP adayıyla buluşsun diye). Sunucunun kendi sayfasını açan sınamalar etkilenmiyor.
    - **Cloudflare Realtime TURN (2026-12-07):** Emircan'ın Cloudflare hesabında açıldı (ücretsiz katman ayda 1000 GB), TURN anahtarı oluşturuldu. Gizli dosyalar **yalnız Emircan'ın PC'sinde**: `~\.kio_turn\anahtar_kimligi`, `~\.kio_turn\belirtec` (içerik okunmaz, notlara girmez). Yerel sunucuda kullanmak: `KIO_P2P=1` ve `KIO_TURN_GIZLI=%USERPROFILE%\.kio_turn` (`kio/modes/dublaj/turn.py`). Gerçek Cloudflare'den kimlik alındı: 201, 8 adres, TURN var (`urllib` ve `aiohttp` ile). Güven'in PC'sinde ve sunucuda yok.
    - **Uygulama paketi (2026-12-07):** bu PC'de `uv` ve `app/.venv-app` yok. `app/derle.py` uv'yi (0.13.13) ve Python 3.11'i kendisi `%LOCALAPPDATA%\KaraokeIO-derleme`'ye indirir; `python app/derle.py` `C:\venvs\karaokeio` Python'uyla çalışır (~5 dk). `node_modules` (Electron, electron-builder, Playwright) `app/` altında var. Uygulama sınamaları `KIO_APP_PY=C:\venvs\karaokeio\Scripts\python.exe` ile ya da `--exe` ile paketlenmiş uygulamaya karşı.
    - **Sürpriz (2026-12-07):** `uv python install`, kullanıcı adında Ü olan klasörde "minor version link" bağlantısını kuramıyor ve hata veriyor (Python yine iniyor; `derle.py` tam sürümlü klasörü kullanıyor). Depo yolu uzun olduğu için torch'un lisans klasörlerinde yol 260 karakteri aşıyor; silme `\\?\` önekiyle.
    - **Sürpriz (2026-12-07):** Git Bash, bir Windows programına doğrudan verilen `/S`'yi `S:/`'ye çeviriyor. Kurulum ya da kaldırıcı Bash'ten çağrılınca sessiz çalışmıyor, pencere açılıyor. PowerShell'den, Python `subprocess`'ten ya da `MSYS_NO_PATHCONV=1` ile çağrılmalı.
    - **Sürpriz (2026-12-07):** Cloudflare'in TURN ucu Python `urllib`'in varsayılan User-Agent'ıyla 403 veriyor; `aiohttp` (`turn.py`'nin kullandığı) sorunsuz. Elle denemede `urllib` kullanılırsa başka bir User-Agent verilmeli.
    - GitHub: komut satırı git'i `gh auth login --web` + `gh auth setup-git` ile bağlı (2026-10-13; `VMG-Emjan`, depoda yazma yetkisi). Öncesinde `gh`'de ince ayarlı (fine-grained) bir belirteç vardı; bu tür belirteç başkasının hesabındaki ortak depoya erişemediği için komut satırından `pull`/`push` 403 veriyordu (GitHub Desktop kendi oturumuyla çalışıyordu). 403 tekrar görülürse `gh auth status` ile belirteç türüne bak.
    - **Sürpriz (2026-12-07):** Windows `tar`, `git archive` arşivini açarken Türkçe dosya adlarını bozdu (yeni deponun ilk commit'inde; `012fec5` ile düzeltildi). Türkçe adlı dosyaları arşivle taşırken adları denetle.
    - **Depo değişti (2026-12-07):** uzaklar `origin` = `VMG-Emjan/KaraokeIO` (herkese açık), `eski` = `MyNameStartsWithG/KaraokeIO` (arşiv, push yok). Yerel git `user.email` GitHub gizli adresi (`<id>+VMG-Emjan@users.noreply.github.com`). Güven'in kopyası eski geçmişte: yeni depoyu yeniden klonlamalı.
- **Claude Code için kısa talimat:** `.claude/CLAUDE.md` (her oturumda kendiliğinden yüklenir; önce hangi nota bakılacağını ve çiğnenmeyecek kuralları söyler). Ortamla ilgili yeni bir şey öğrenilince buraya, bu nota tarihle yazılır.

## DeepSeek (isteğe bağlı)
- `.env.example` → `.env`, `DEEPSEEK_API_KEY=`. `.env` depoya girmez, anahtar loglanmaz.
- Varsayılan model `deepseek-flash` (`DEEPSEEK_MODEL` ile değişir). Anahtar yoksa ilgili adımlar atlanır.
- **Ses işçisinde altyazı çevirisi (2026-11-04):** anahtar `DEEPSEEK_API_KEY` ya da `~\.kio_deepseek`; sunucuda `/opt/karaokeio/isci/.kio_deepseek` (600), `gonder.py --isci-gizli` koyar. Anahtarı olmayan işçi çeviri işi almaz. Hesaba Emircan 2 $ yükledi; birkaç denemede bakiye görünürde düşmedi.

## Komutlar
| İş | Komut |
|---|---|
| Şarkı hazırla | `python prepare.py "<URL ya da dosya>"` |
| Sadece varlıklar | `--no-render` |
| Adımı yeniden çalıştır | `--force transcribe` (virgüllü liste ya da `all`) |
| Dil / yazı | `--lang tr` (varsayılan `auto`), `--script orig` |
| Kısa deneme | `--max-seconds 60` |
| Oyun (Dublaj) | `python tools/party.py` (`--veri <klasör>`, VPN varsa `--ip <YEREL_IP>`) → `/dublaj/`. Hep birlikte ve `tools/mix.py` 2026-11-02'de kalktı |
| Testler | [[KIO Test ve Doğrulama]] |

## Yerel ağ notları (telefondan bağlanmak)
- HTTPS şart (mikrofon); kendinden imzalı sertifika `~/.cache/karaokeio/party/`, IP değişince yenilenir. Telefonda "Gelişmiş → Devam et".
- Windows güvenlik duvarı python için izin ister. Wi-Fi profili "Genel" ise Genel ağa izin gerekir.
- Windows'ta HTTPS sendfile sorunu: `AIOHTTP_NOSENDFILE=1` ([[KIO Hata Günlüğü]]).

## Yerelde çalıştırma (Emircan'ın PC'si, 2026-10-13'te denendi)
- **Paketler** (sunucu + sınamalar): aiohttp, psutil, cryptography, numpy, playwright (+ Chromium). Hep birlikte'yle (2026-11-02) librosa, soundfile, segno oyun için gerekmez oldu. Ortam: "Kurulum tuzakları" → "Emircan'da".
- **Çalıştırma:** `python tools/party.py --port 8443 --no-browser` (şarkı klasörü gerekmez; Dublaj verisi `--veri`, varsayılan `~\KaraokeIO-dublaj`; eski kullanımda verilen klasörün yanındaki `_dublaj`). Kendinden imzalı HTTPS: tarayıcıda "Gelişmiş → Devam et".

| Adres | Ne |
|---|---|
| `https://localhost:8443/` | Giriş ekranına (`/dublaj/`) yönlenir (2026-10-29) |
| `https://localhost:8443/dublaj/` | Dublaj: giriş (oda kur / koda katıl); oda `/dublaj/o/<KOD>/` |
| `https://<PC'nin IP'si>:8443/dublaj/` | Telefondan, aynı Wi-Fi'de |

## İnternet sitesi (sunucu)
- **Dublaj modu** (gartic.io tarzı, YouTube gömülü): `https://karaoke.vmnotebook.cloud/dublaj/`. Durum sunucuda `/opt/karaokeio/songs/_dublaj/` (`state.json` + kayıtlar; ayrı ses `ses/<video>/`; profil fotoğrafları `foto/<oyuncu>.jpg`, 2026-10-20).
  - **Ayrı ses işçisi** (2026-10-15) → [[KIO YouTube Ses Tasarımı]]. Sunucuda belirteç dosyası `/opt/karaokeio/songs/_dublaj/isci_token` yoksa işçi uçları kapalıdır, oda video sesiyle çalışır.
    - Belirteci bir kez oluşturmak (sunucuda, içeriği ekrana basmadan): `ssh -i <ANAHTAR> <HEDEF> "umask 077; openssl rand -hex 24 > /opt/karaokeio/songs/_dublaj/isci_token"`, sonra `docker compose restart` (`/opt/karaokeio/oyun`).
    - İşçinin PC'sine almak: `ssh -i <ANAHTAR> <HEDEF> cat /opt/karaokeio/songs/_dublaj/isci_token > $HOME\.kio_isci_token` (PowerShell). Belirteç depoya ve notlara yazılmaz.
    - Çalıştırmak (GPU + demucs + yt-dlp kurulu PC; Emircan'da `C:\venvs\karaokeio\Scripts\python.exe tools\ses_iscisi.py`): açık kaldıkça iş alır; 2026-10-16'dan beri videonun YouTube altyazısını da çeker (ek paket gerekmez, yt-dlp yeter), sesi hazır videolar için yalnız altyazı işi gelir. **Sunucuya yeni kod gidince işçi de güncel kodla yeniden başlatılır** (eski işçi yalnız altyazı işini tam iş sanıp sesi yeniden ayırır; koddan, sınanmadı); `--model htdemucs_ft` daha temiz, 4 kat yavaş. **2026-11-04:** altyazı yoksa Whisper (evde faster-whisper varsa o, yoksa `~\.kio_replicate` varsa Replicate), Latin harfleri için pypinyin, cutlet, unidic-lite, korean-romanizer, çeviri için `~\.kio_deepseek`; eski kodlu işçi çeviri işi almaz, sorun çıkmaz. **Devralma:** en son başlatılan işçi aktif olur, öteki beklemeye düşer; `--yedek` devralmaz, `--ad` odada görünen ad. Hazır parçaları yüklemek (GPU gerekmez): `python tools/ses_iscisi.py --yukle <video kimliği> --vokal vocals.wav --muzik instrumental.wav`. Sınama: `python tools/test_dublaj.py` (yerel) ya da `--url https://karaoke.vmnotebook.cloud` (yayındaki odayı değiştirir: sonra `_dublaj` temizlenmeli).
- **Gerçek oyun** internette: `https://karaoke.vmnotebook.cloud` (2026-10-10, şifresiz, `noindex`). Yalnız `/dublaj/` (Sırayla 2026-10-29'da, Hep birlikte 2026-11-02'de kalktı; `/birlikte/` ve `/host` 404). Ayrıntı: `deploy/oyun/README.md`.
  - Kod göndermek: `python deploy/oyun/gonder.py` (şarkı gönderme `--sarki` / `--cal` kalktı). Önce "Çalışma düzeni" (adım 4).
  - Yayındaki oyunu sınamak: `python tools/test_dublaj.py --url https://karaoke.vmnotebook.cloud` (yayındaki odayı değiştirir).
- Fikir İstasyonu prototipleri: `https://karaoke.vmnotebook.cloud/taslak/`. Gerçek oyun değil, örnek veriyle çalışan sayfalar.
- Sunucu Güven'in OVH VPS'i, sunucudaki öteki projeler de orada. Konteyner `/opt/karaokeio/`, istek ortak Caddy'den gelir. Ayrıntı ve kurallar: `deploy/onizleme/README.md`.
- Prototip değişince: `python deploy/onizleme/yayinla.py` (SSH anahtarı gerekir; aşağıda).

### Sunucu erişimi (SSH)
- **Kimde var:** Güven'in PC'si; Emircan'ın PC'si (2026-10-13'te kuruldu ve doğrulandı). Emircan tarafında anahtar yalnız bu bilgisayarda kurulu.
- **Ne var, ne yok:** SSH ile komut satırı ve dosya erişimi (scp / sftp açık). Masaüstü arayüzü yok; Uzak Masaüstü ile bağlanılmaz.
- **Komut (PowerShell):** `ssh -i <ANAHTAR> <HEDEF>`
- **Anahtar:** `~\.ssh\<anahtar>` konumunda, dosya izni yalnız kullanıcıya daraltıldı. **2026-12-07'den beri** sunucu adresi, anahtar yolu ve Caddy'nin docker ağı depoda yazmaz (depo herkese açık): gönderme betikleri `~\.kio_sunucu`'yu okur (`hedef=`, `anahtar=`, `ag=`; ortam değişkenleri `KIO_SUNUCU`, `KIO_ANAHTAR`, `KIO_WEB_AG` önce gelir; `deploy/sunucu.py`). Emircan'ın PC'sinde dosya 2026-12-07'de bugünkü değerlerle kuruldu; Güven'in PC'sinde de kurulmalı (yoksa `gonder.py` bağlanmadan durur). Bağlanmadan denetim: `python deploy/oyun/gonder.py --kuru`. Anahtarın içeriği hiçbir nota, günlüğe ya da depoya yazılmaz.
- **2026-10-19: anahtar yenilendi (Güven).** Eski ortak `<eski anahtar>` (`<anahtar>-setup`) anahtarı iptal edildi (12 Ekim raporunun önerisi; gizli anahtar bir Claude oturumunda okunmuştu). Güven Emircan'a yeni anahtar üretti (`emircan-2026-10-19`), sunucuya ekledi; haber vermeyi unuttuğu için 19 Ekim öğleden sonra Emircan'ın gönderimleri `Permission denied` aldı. 2026-10-20'de aynı yere (`~\.ssh\<anahtar>`, ad aynı, betikler ayarsız) kondu, izin yalnız kullanıcıya (R), masaüstünde kopya bırakılmadı; `ssh ... "echo ok"` → ok.
- **Dikkat (2026-10-20):** yeni gizli anahtarın içeriği de bir Claude oturumuna girdi (dosya sohbete `@` ile eklendi). Yeniden yenilenip yenilenmeyeceği Güven'in kararı; **kapandı** (Emircan, 2026-10-20: "ssh key konusunda endişelenmene gerek yok"). Gizli anahtar dosyası sohbete eklenmez, `Read` ile okunmaz; Claude yalnız yolunu kullanır. 19 Ekim'de üretilen `~\.ssh\kio_emircan` (`emircan-kio`) kullanılmıyor, sunucuda kayıtlı değil; `KIO_ANAHTAR` ortam değişkeni kaldırıldı.
- **Güven'in PC'si (2026-10-20, sürpriz):** sunucu `~\.ssh\<anahtar>`'yi artık reddediyor (`Permission denied (publickey,password)`); Güven'in geçerli anahtarı `~\.ssh\<Güven'in anahtarı>` (19 Ekim). `gonder.py` için `KIO_ANAHTAR` gerekir: `$env:KIO_ANAHTAR = "$env:USERPROFILE\.ssh\<Güven'in anahtarı>"` (kalıcı olması için kullanıcı ortam değişkeni). Aynı gün kalıcı kullanıcı değişkeni olarak ayarlandı.
- **Bulut ses işçisi durduruldu (2026-11-30, Güven, 8.4 (a)):** `karaokeio-isci` `exited`. Compose'da `isci` profilinde olduğu için gönderimde kalkmaz. Ev PC'sindeki işçi de başlatılmaz. Neden: [[KIO Masaüstü Uygulama Planı]]. Aşağıdaki satır eski durumu anlatıyor.
- **Bulut ses işçisi sunucuda (2026-10-27):** kap `karaokeio-isci` (`/opt/karaokeio/oyun`, oyunla aynı compose), odada "Bulut", `--yedek`; indirme DataImpulse ev tipi proxy, ayırma Replicate. Gizli dosyalar `/opt/karaokeio/isci/` (700 / 600: `.kio_isci_token`, `.kio_proxy`, `.kio_replicate`, 2026-11-04'ten beri `.kio_deepseek`); koymak / yenilemek `gonder.py --isci-gizli`. Kalıp 1.34 GB (Latin harfleri paketleriyle), sunucuda 24 GB boş (2026-11-04). Günlük `docker compose logs -f karaokeio-isci`, durdurma `docker compose stop karaokeio-isci`. Ayrıntı: `deploy/oyun/README.md`, [[KIO YouTube Ses Tasarımı]] "Bulut ses işçisi".
- **Sürpriz (2026-10-27):** Emircan'ın PC'sinde `~\.kio_proxy` ve `~\.kio_replicate` **yoktu** (27 Ekim'in ilk denemeleri sohbete yazılan değerlerle yapılmış). Aynı gün Emircan yeni Replicate anahtarı oluşturdu (eskisi silindi); iki dosya gizli girişli bir betikle yazıldı (içerik ekrana basılmadı). Bu dosyalar `gonder.py --isci-gizli`'nin kaynağı; yerel işçi `--proxy` / `--ayirici replicate` ile de bunları okur. Yerelde yt-dlp'nin JS motoru: deno yoksa node (`kio/download.py`); bu PC'de deno'nun bugün olup olmadığı doğrulanmadı (2026-10-13'te yoktu).
- **Ses işçisi Güven'in PC'sinde (2026-10-20):** `.venv` ile çalışıyor (torch 2.9.1+cu126, demucs, yt-dlp 2026.08.19 + yt-dlp-ejs 0.8.0, node); belirteç `~\.kio_isci_token`. Başlatma: `.venv\Scripts\python.exe tools\ses_iscisi.py --ad Güven`. İlk ölçüm: 3.5 dk şarkı 657 sn, çoğu indirme (Emircan'da ~30 sn); sebebi bakılmadı.
- **Sürpriz (2026-10-20):** `KIO_ANAHTAR` kullanıcı ortamından kalktı ama o sırada açık olan Claude uygulaması eski değeri (`kio_emircan`) oturumlarına vermeye devam etti; `gonder.py` bu yüzden `Permission denied` aldı (1 hatalı giriş). Uygulama yeniden başlatılana kadar gönderimde: `env -u KIO_ANAHTAR python deploy/oyun/gonder.py` (Git Bash). Göndermeden önce `echo $KIO_ANAHTAR` boş olmalı.
- **Yönetici yetkisiyle girilir:** sunucudaki öteki projelere ve ortak Caddy'ye dokunulmaz ([[KIO Değişmezler]] #26; Caddy kuralları `deploy/onizleme/README.md`).
- **SSH, birkaç hatalı denemede geçici engel** koyar: reddedilirse en çok bir kez daha dene.
- **TURN gizli dosyaları sunucuda yok (2026-12-07):** yer `/opt/karaokeio/turn-gizli/`. Aynı gün hazırlandı (gönderilmedi): `gonder.py --turn-gizli` `~\.kio_turn\`'u oraya koyar (700 / 600, içerik okunmaz), `--p2p 1|0` sunucuda `oyun/.env`'e `KIO_P2P` yazar; `docker-compose.yml` `KIO_P2P: "${KIO_P2P:-0}"` (varsayılan kapalı), `KIO_TURN_GIZLI=/turn-gizli`, klasör salt okunur. Atma tuzu `songs/_dublaj/atma_tuz` (kalıcı). Kontrol listesi `deploy/oyun/README.md` "Canlı P2P açılışı".
- Hazır kontrol komutları: [[KIO Sunucu Testi]] (A5–A7, D).

## Test klasörleri
Korpus kökü varsayılan `Desktop\KaraokeIO-Test` (Güven'de `%USERPROFILE%\Desktop\KaraokeIO-Test`). Klasör listesi [[KIO Plan]] → "Test klasörleri". Emircan'da bu klasör yok (2026-10-13'te bakıldı).
