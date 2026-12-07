---
tags: [karaokeio, mimari]
guncelleme: 2026-11-04
---
# KIO Mimari

Dosyalar, modüller ve veri akışı. Proje: [[KaraokeIO]]. Kurulum ve komutlar: [[KIO Çalıştırma ve Ortam]].

## Veri akışı
```mermaid
flowchart LR
  A[URL / dosya] --> B[download]
  B --> C[separate<br/>demucs]
  C --> D[transcribe<br/>faster-whisper]
  D --> E[lyrics<br/>LRCLIB]
  E --> F[repair]
  F --> G[align + singers<br/>+ romanize]
  G --> H[subtitles + render]
  H --> I[report + qa]
  G --> J[(song.json)]
```

> [!note] 2026-11-02: oyun yalnız Dublaj
> Bu hat Hep birlikte'nin şarkılarını hazırlıyordu; Hep birlikte (ve `kio/mixdown.py`) kalktı, oyun `song.json` okumuyor. Hat depoda duruyor.

`prepare.py` adımları (`STEPS`): `separate`, `transcribe`, `lyrics`, `repair`, `render`. Her adım tamamlanmış çıktıyı atlar; `--force <adım>` yeniden çalıştırır.

## Modüller
| Dosya | Satır | Görev |
|---|---|---|
| `prepare.py` | 240 | İçerik hazırlama boru hattı (CLI, adım sırası) |
| `kio/download.py` | 79 | yt-dlp ile indirme ya da yerel dosyayı kopyalama; `--max-seconds` kırpma |
| `kio/separate.py` | 45 | demucs `htdemucs_ft --two-stems=vocals` |
| `kio/transcribe.py` | 305 | faster-whisper, kelime zamanları, satır kurma (`build_lines`, `tidy_words`) |
| `kio/lyrics_fetch.py` | 172 | LRCLIB'den kaynak söz bulma → `lyrics.source.txt` |
| `kio/repair.py` | 435 | Whisper'ın sessiz hatalarını bulup pencereyi yeniden dinletme (VERSION 14) |
| `kio/align.py` | 516 | Kaynak sözlerle tekrar-duyarlı Viterbi hizalama; `[Ad]` etiketleri |
| `kio/singers.py` | 129 | Solist / parça ataması (kim, ne zaman, hangi renk) |
| `kio/voices.py` | 178 | Etiketsiz sözde solisti ses tınısından tahmin (ECAPA + kümeleme, VERSION 2) |
| `kio/romanize.py` | 250 | Latin alfabesi: zh pypinyin, ja cutlet, ko korean-romanizer, ru tablo, ar tablo + DeepSeek |
| `kio/llm.py` | 126 | DeepSeek (yalnız metin); önbellek `llm.json` |
| `kio/subtitles.py` | 192 | ASS karaoke altyazısı (`\kf`, RTL'de `\k`), yerleşim |
| `kio/render.py` | 55 | `karaoke.mp4` (h264_nvenc), 720p altını büyütme |
| `kio/report.py` | 160 | `report.json` kalite ölçümü |
| `kio/qa.py` | 100 | `qa.png` kontak sayfası (en çok 12 kare) |
| `kio/song.py` | 88 | `song.json` — render'ın ve oyunun tek gerçek kaynağı |
| `kio/util.py` | 94 | slug, ffmpeg / ffprobe çağrıları, cihaz seçimi |
| `kio/dinleme.py` | ~150 | Final dinleme ve Hype çekirdeği (modlardan bağımsız, 2026-10-20): `bolum_bul`, `Calma` (ortak çalma saati), `Defter` (Hype günlüğü, bölüm başına 3 hak, +100, dalga, tablo) → [[KIO Final Dinleme ve Hype Planı]] |
| `kio/oylama.py` + `kio/rapor.py` | ~190 | Raporlama ve oylama çekirdeği (modlardan bağımsız, 2026-10-24): `Masa` (odanın cezaları + süren tek oylama + sınırlar), `Oylama` (yarıdan fazla, en az 2 Evet, 60 sn; yayında yalnız sayılar), `Cezalar` (sustur / cikar / foto / ad / sira); `Raporlar` (oda dışında rapor klasörü, foto kopyası, 30 gün) → [[KIO Raporlama ve Oylama Planı]] |
| `kio/party/server.py` | ~50 | Site sunucusu (aiohttp): `/` → `/dublaj/`, ortak dosyalar, `mount(app, veri)`; `EXT`, `now_ms`. Hep birlikte (lobi, `/host`, kayıt toplama, birleştirme) 2026-11-02'de kalktı |
| `kio/party/cert.py` | 96 | Yerel ağ için kendinden imzalı HTTPS sertifikası; LAN IP seçimi |
| `kio/party/static/` | — | `kio.css` + `kio.js` (tüm modların ortak görsel dili ve avatar/kimlik; `/kio.css`, `/kio.js`), `kio-dinle.js` (`/kio-dinle.js`: final dinleme + Hype arayüzü `KIO.dinle`, `.dn-*` stilleri `kio.css`'te; 2026-10-20), `kio-dil.js` (`/kio-dil.js`: İngilizce sözlük ve kalıplar; `kio.js`'teki `KIO.dil` yalnız İngilizce seçilince yükler, sayfadaki Türkçe metni yerinde çevirir, sonradan gelenleri `MutationObserver` ile; bayraklı geçiş sayfanın `[data-kio-dil]` yerinde ya da sağ üstte; seçim `kio-dil`, varsayılan Türkçe; 2026-10-29) |
| `kio/modes/__init__.py` | 35 | Oyun modları kayıt defteri: her modu `/<ad>/` altına alt uygulama bağlar (`mount(app, veri)`), `/modes` listesi; tek mod Dublaj (Sırayla 2026-10-29'da, Hep birlikte 2026-11-02'de kalktı) |
| `prompts/` | — | DeepSeek istemleri: `arabic_latin.md`, `lyrics_language.md` |
| `kio/modes/dublaj/` | — | Dublaj modu: odanın bölümleri Çekim → Hype → İndirme (2026-10-21, `server.py` `ASAMA`, `ekran` / `istek` / `acik`, WS `asama`), Hype bölümü (oda sayfasında video dublajla; puan sağ üstteki tepkilerle, `react`: o an çalan seslendirilmiş bölümün sahibine +10; 2026-10-21 — `hype.py` kaldırıldı), özel tepki emojileri (`POST /o/<KOD>/emoji/<oyuncu>` 64 px PNG ≤ 48 KB, kişi başına 24, yalnız yükleyen görür, `emoji/<id>.png`, durumda `emojiler`; 2026-10-21/22), altyazı dosyası (`POST /o/<KOD>/altyazi/<oyuncu>` .srt / .vtt ≤ 1 MB → `altyazi.py` `srt_vtt_cevir`, videonun altyazısı olur; 2026-10-22), WS `sec_bol` (Ctrl+T: bölümü ikiye, kayıt iki parçada paylaşılır; 2026-10-22), indirme uçları `indir/bolum/<id>`, `indir/kisi/<oyuncu>` (2026-10-21), `final.py` (miks tarifi + mp3 final: müzik, orijinal vokal, bölüm kayıtları), `oylama.py` (raporlama ve oylama, 2026-10-24: `Room.masa` cezaları state.json'da `cezalar`; `calar()` susturulan / çıkarılan kaydı finalden, indirmeden, Hype puanından süzer; WS `oy_ac` / `oy` / `rapor`, her sokete `oylama`; raporlar `_dublaj/raporlar`), `sira.py` (şarkı sırası, 2026-11-02: `Room.sira` + `calan_kim` state.json'da, kişi başına 3, 👍 ile sıra, WS `sira_ekle` / `sira_cikar` / `sira_oy` / `sira_gec`; video yalnız oda boşken ve İndirme'de herkes ⏭ deyince değişir), `dinleme.py` + `static/dinle.html` (final dinleme ve Hype, sayfa `/dublaj/o/<KOD>/dinle/`: oda başına oturum, WS `dinle_ac` / `dinle_iste` / `dinle_oynat` / `dinle_durdur` / `hype`, günlük `hype/<video>-<n>.json`, Hype puanı genel puana da; 2026-10-20), `odalar.py` (oda kur / kodla katıl: 6 karakterlik kod, IP başına sınırlar, boş oda 5 dk sonra kapanır; oda `/dublaj/o/<KOD>/`, klasörü `_dublaj/odalar/<KOD>/`; `/dublaj/` giriş ekranı `static/giris.html`), `server.py` (oda başına birlikte izleme, bölümler, kayıtlar, işçi uçları), `ses.py` (ayrı ses deposu + iş kuyruğu: `_dublaj/ses/<video>/{vokal,muzik}.m4a, altyazi.json, altyazi.<dil>.json`, `isler.json`, `altyazilar.json`, `ceviriler.json`; belirteçli işçi uçları; iş türü `tam`, yalnız `altyazi` ya da `ceviri` (2026-11-04: WS `altyazi_dil` → `ceviri_iste`, 18 dil, saatte 60, yalnız `X-Isci-Ceviri: 1` işçiye)), `altyazi.py` (2026-10-16: YouTube `json3` → satırlar, 1.00 sn kayma düzeltmesi, iz seçimi, sunucu doğrulaması; uçlar `POST isci/altyazi/<video>` (`?dil=` çeviri), `GET ses/<video>/altyazi.json`, `altyazi.<dil>.json`; 2026-11-04: `whisper_cevir`, `yazi_dili`, satırda `o` asıl yazı), `static/index.html` (telefon: YouTube sessiz + vokal/müzik Web Audio'da; orijinal vokal varsayılan %100 (2026-11-04; kart `MIKS0`, `final.py` `VARSAYILAN`), 🎤 🎵 cihaz başına: tıkla %0, tekrar tıkla eski düzey, sürgü %0–150; açık vokal bölümde kapanır; ayrı ses yoksa video sesi kısılır, iOS'ta susturulur; kendi şeridine dokun = 4 sn'lik bölüm, fareyle sürükle = istenen uzunluk; altyazı katmanı + "Altyazıyı kapat / aç", kayıtta replik, müzik videosunda solda "Sözler" bölüm rengiyle; 2026-11-04: 💬 yanında dil menüsü `kio-dub-altdil`, çark → 🔤 Altyazı yazısı `kio-dub-yazi`) → [[KIO YouTube Ses Tasarımı]] (2026-10-16, 2026-11-04), WS `etkin` (sayfaya dokunuş, en çok dakikada bir) + `/dublaj/durum` `etkin` sayısı (son `ETKIN_SURE` = 20 dk; bulut işçisinin ısıtması buna bakar; 2026-10-27) |
| `tools/` | — | `corpus.py`, `party.py` (site sunucusunu başlatır; `--veri` Dublaj klasörü), `test_dublaj.py`, `test_oylama.py`, `test_sira.py`, `test_dinleme.py`, `test_altyazi.py`, `test_ceviri.py`, `test_prompts.py` (Hep birlikte'nin `mix.py`, `sim_takes.py`, `test_party.py`, `sahte_sarki.py` 2026-11-02'de kalktı) → [[KIO Test ve Doğrulama]]; `ses_iscisi.py`: Dublaj'ın ses işçisi (iş al → `yt-dlp -J` → YouTube altyazısı → yt-dlp yalnız ses → demucs → AAC → yükle; ya da yalnız altyazı). Evde yerel demucs; sunucuda kap `karaokeio-isci` (2026-10-27, `deploy/oyun/Dockerfile.isci`): `--proxy` (ev tipi sticky proxy, `HTTP(S)_PROXY` ortamında) + `--ayirici replicate`, `--yedek`. 2026-11-04: `whisper_altyazi` (altyazı yoksa, ses hazır olunca; Replicate ya da faster-whisper), `latinle` (`kio/romanize.py`), `ceviri_isi` (DeepSeek, `kio/llm.py`) → [[KIO YouTube Ses Tasarımı]] |

Satır sayıları 2026-10-06 itibarıyla.

## Şarkı klasörü (`songs/<slug>/`)
| Dosya | Ne |
|---|---|
| `source.*` | kaynak |
| `vocals.wav`, `instrumental.wav/.mp3` | demucs çıktısı |
| `lyrics.json` | ham Whisper (onarım dokunmaz); `lyrics.whisper.json` elle düzeltme öncesi kopya |
| `lyrics.source.txt` | doğru sözler (`[Ad]` etiketli olabilir); `lyrics.fetch.json` arama kaydı |
| `lyrics.repair.json` | onarılmış kelimeler + `edits` / `flagged` / `bleed` |
| `singers.json` | solistler; `"auto": true` → etiketten, `"method": "ses"` → ECAPA, ikisi de yoksa elle |
| `lyrics.ass`, `karaoke.mp4` | altyazı ve türetilmiş görünüm |
| `song.json` | hepsini bağlayan manifest (`lang`, `segments`, `parts`, `singers`) |
| `report.json`, `qa.png` | kalite ölçümü, kontrol karesi |

## Parti modu (Hep birlikte; 2026-11-02'de kaldırıldı, tarihçe)
- Kod git geçmişinde (`69c159c` ve öncesi). Uç noktalar (`server.py`): `/` (telefon) ve `/host` sayfa, `/song`, `/instrumental.mp3`, `/guide.mp3`, `/qr.svg`, `/info`, `/mix/{name}`, `POST /upload/{run}/{pid}`, `/ws` (WebSocket).
- Akış: telefon ad + solist seçer → "Hazırım" → herhangi bir telefon "Başlat" → sunucu saatine göre 4 sn geri sayım (10 ping ile saat farkı) → telefon kaydı 0.7 sn önce başlatır, `X-Offset` ile yollar → yükleme → ffmpeg wav → `kio.mixdown`.
- Birleştirme (`mixdown.py`): onset zarfı çapraz korelasyonu (±1 sn, 10 ms), seviye eşitleme, bölüm dışı kapı (±0.4 sn, 80 ms), tepe sınırı. `MIN_CONF = 0.15`.
- Kararlar K7 (PC'den yerel ağ web uygulaması), K8 (hep birlikte aynı anda) → [[KIO Karar Günlüğü]].

## Sitenin yapısı ve oyun modları (`kio/modes/`)
```mermaid
flowchart LR
  K["/ → /dublaj/<br/>giriş ekranı"] --> D["/dublaj/o/&lt;KOD&gt;/<br/>Dublaj odası (kio/modes/dublaj)"]
```
- `kio/party` artık yalnız site sunucusu (2026-11-02, Hep birlikte kalktı). Modlar `kio/modes/<ad>/` paketinde durur, `make_app` sonunda `mount(app, veri)` ile `/<ad>/` altına bağlanır; tek mod Dublaj.
- Site sunucusuna dokunuş: yalnız `mount` satırı. (Sırayla modu 2026-10-29'da kaldırıldı: paketi, sayfaları ve `test_sirayla.py` silindi; sahte şarkı `tools/sahte_sarki.py`'de.) 2026-10-09'da denenen `/` ana sayfa + `/birlikte/` yapısı 2026-10-13'te geri alındı → [[KIO Karar Günlüğü]].
- Mod site sunucusundan yalnız `EXT`, `now_ms` okur; kalıcı klasörü `veri` (sunucuda `/songs/_dublaj`, `tools/party.py --veri`). Kendi durumu ve WebSocket'i (`/<ad>/ws`) vardır.
