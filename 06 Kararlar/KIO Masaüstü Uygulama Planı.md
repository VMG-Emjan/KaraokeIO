---
tags: [karaokeio, uygulama, plan, mimari]
guncelleme: 2026-12-25
durum: onaylı (2026-11-29, 8.0–8.5 hepsi (a)); Aşama 0 bitti (TURN hariç, §9); Aşama 1 kodlandı, sınandı ve GitHub'a gönderildi (§11, 2026-11-30); Aşama 2 (2.2–2.8, mobil hariç) GitHub'da; Aşama 1b paketleme 0.2.0 (§12, 2026-12-07); 0.3.0 ev odasıyla: oda uygulamanın içinde, site gerekmez ([[KIO Oda ve P2P Tasarımı]] "Ev odası", 2026-12-25)
---
# KIO Masaüstü Uygulama Planı

Güven (2026-11-29, aynen): "UYGULAMAYI YAPALIM". Model: [[KIO Ses Modeli ve Hukuki Mantık]] (Güven'in notu). Bu not o modeli koda çevirir: teknoloji, mevcut koddan ne kalacağı, sunucuda ne değişeceği, açılış yol haritasıyla ilişkisi ve aşamalar. Kullanıcının göreceği kararlar §8'de seçenekli; cevaplar `Verilecek Kararlar/Bekleyen Kararlar.md`'ye yönlendirici aracılığıyla gider. Teknik seçimler bu notta, gerekçeleriyle.

Kısaca:
- Uygulama genel amaçlı bir **ses ve vokal ayırıcı**, üstünde karaoke ve dublaj oyunu var.
- İçinde YouTube indirme yok, eklenti olarak da yok. Dosyayı kullanıcı kendisi verir.
- Ayırma kullanıcının bilgisayarında yapılır.
- Ayrılmış ses oyunculara P2P (WebRTC) ile gider. Sunucu oda, sıra, oylama, sinyal ve skoru yönetir; şarkı sesini görmez.

---

## 1. Modelden üç düzeltme

1. **Görüntü YouTube'dan gelmez.** Modelin §7'sinde görüntü, sesi kısılmış gömülü YouTube oynatıcısından geliyordu. YouTube API Services Developer Policies III.I.7 şunu yasaklıyor: "separate, isolate, or modify the audio or video components of any YouTube audiovisual content". Maddenin örneği de şu: "you must not apply alternate audio tracks to videos". Gömülü oynatıcının önüne katman koymak da yasak (Required Minimum Functionality, "Overlays and frames"). Bu sayfalar 2026-11-29'da okundu; III.I'nın metni sayfadan çıkarılan özetten alındı, birebir değil.
   - **Sonuç:** uygulamada YouTube oynatıcısı hiç yok.
   - **İlk sürümde görüntü:** sözler ve bir görsel (dosyanın içindeki kapak resmi, yoksa kullanıcının seçtiği bir resim ya da düz tema).
   - **Sonra:** kullanıcının kendi videosu. Uygulama 480p önizleme üretir, bu da sıra beklerken P2P gider (Aşama 4). Seçim §8 S3'te.
   - **Bugünkü site için de geçerli:** bugün sitede video sessiz oynuyor, ses ayrı çalıyor. Bu da aynı kurala takılıyor (§8 S4).
2. **Parmak iziyle eşleştirme ilk sürümde yok.** Modelin §7'sindeki "dosyayı YouTube videosuyla ses parmak iziyle eşleştir" özelliği, dosyanın YouTube'dan indirildiğini varsayıyor. 1. madde yüzünden de anlamı kalmadı. Plana girmedi; ileride de girmesi önerilmiyor.
3. **Oda davetli mi herkese açık mı:** bu kullanıcının göreceği bir karar ve hukuki sonucu var (modelin "kapalı küçük çevre" savunması buna bağlı). §8 S1'de Güven'e soruluyor.

---

## 2. Teknoloji (teknik seçimler)

### 2.1 Bileşenler

```
┌──────────────── Uygulama (kullanıcının PC'si) ─────────────────┐
│ Electron kabuğu ── oyun sayfası (siteden, sunucudan yüklenir)  │
│   │  önyükleme köprüsü: window.kioApp (dar, yalnız bizim alan) │
│   │  WebRTC veri kanalı (P2P) · Web Audio · mikrofon           │
│   └─ yerel Python işlemi (127.0.0.1, rastgele port + belirteç) │
│        ffmpeg · Demucs · faster-whisper · final.py             │
└────────────────────────────────────────────────────────────────┘
          │ WS: oda, sıra, oylama, sinyal         ▲ P2P: vokal + müzik
          ▼                                       │ (gerekirse TURN)
   Sunucu (OVH, bugünkü aiohttp)          Öteki oyuncular
```

| Konu | Seçim | Gerekçe |
|---|---|---|
| Masaüstü çerçevesi | **Electron** | Chromium'u kendisi getirir, böylece WebRTC, Web Audio, MediaRecorder ve mikrofon izni her makinede aynı çalışır. Bugünkü sayfalar (`index.html`, `kio.js`, `kio-dinle.js`) neredeyse olduğu gibi çalışır. Güncelleme (`electron-updater`) ve kurulum paketi (`electron-builder`, NSIS) hazır. Tauri daha küçük ama macOS ve Linux'ta sistemin WebView'ini kullanır; WebRTC ve ses orada farklı davranır. pywebview tamamen Python ama WebView2'de mikrofon izni ve güncelleme elle kurulur. Electron'un ~100 MB'lık fazlası, torch'un yanında belirleyici değil (§2.3). Node 24 ve npm Güven'in PC'sinde var |
| Oyun sayfası | **Siteden yüklenir** (`https://karaoke.vmnotebook.cloud/dublaj/`), uygulama ona köprü ekler | Arayüz değişince uygulamayı yeniden dağıtmak gerekmez. Tarayıcıdan girenle uygulamadan giren aynı sayfayı görür. Köprü yalnız bizim alan adında açılır; `contextIsolation`, `nodeIntegration` kapalı, `kioApp`'in yalnız birkaç işlevi var (dosya seç, ayır, ilerleme, parçayı belleğe ver, final üret) |
| Ses işleri | **Yerel Python işlemi.** Electron başlatır, yalnız `127.0.0.1`'de dinler, her açılışta rastgele port ve belirteç kullanır | Ayırma, Whisper ve final kodu zaten Python (`ses_iscisi.py`, `final.py`). Aynı kod taşınır, yeniden yazılmaz |
| Python dağıtımı | **Gömülü Python 3.11** (python-build-standalone) ve **uv** ile kurulu paketler, uygulama klasöründe. PyInstaller kullanılmaz | torch'u PyInstaller ile paketlemek kırılgan. Ayrı klasördeki taşınabilir Python'u (ComfyUI'deki gibi) güncellemek ve GPU paketini sonradan eklemek kolay. Kullanıcının sistem Python'una dokunulmaz |
| Ayırma | **Demucs `htdemucs`** (bugünkü model), ağırlıkları pakette (~80 MB). `htdemucs_ft` isteğe bağlı | Bugün çalışan ve bilinen kalite. Ağırlıklar pakette olunca ilk açılışta indirme gerekmez |
| ffmpeg | **LGPL derlemesi** (GPL değil), pakette | GPL derleme uygulamanın tamamını GPL yapar. Bize yalnız çözme, AAC ve Opus kodlama, ileride 480p H.264 gerekiyor. H.264 için LGPL derlemede Windows'un kendi kodlayıcısı (`h264_mf`) kullanılır |
| Sözler | Sırayla: kullanıcının LRC / SRT dosyası → LRCLIB (dosyanın etiketindeki sanatçı, ad, süre) → yerel Whisper (isteğe bağlı) | YouTube altyazısı artık yok. LRCLIB isteği kullanıcının PC'sinden gider (bugün de ev işçisinden gidiyor) |
| Aktarım biçimi | Müzik AAC 128k stereo, vokal AAC 64k mono, `.m4a` (4 dk ≈ 5,8 MB) | Opus daha küçük (~4,5 MB) ama iPhone tarayıcısında `decodeAudioData` desteği belirsiz. Tarayıcıdan katılım açıksa (S2 (a)) AAC güvenli. Bugünkü kod da `.m4a` |
| P2P | WebRTC veri kanalı, parça başına 16 KB'lık bloklar, sıralı ve güvenilir kanal. Şarkıyı ekleyen herkese ayrı yükler | 3–6 kişilik odada en basit yol. Alıcıların birbirine aktarması (dallanma) Aşama 5'te, ancak gerekirse |
| TURN | **Cloudflare Realtime TURN**. Sunucu kısa ömürlü kimlik bilgisi üretir, Cloudflare anahtarı sunucuda gizli dosyada durur (`/opt/karaokeio/turn-gizli/`, `.env` değil) | Modelin önerisi: aktarıcı bizim değil. Ücretsiz kota var; miktarı Aşama 0'da hesap açılınca doğrulanır. Hesabı Güven açar |
| Şarkı kimliği | Dosya içeriğinin SHA-256'sının ilk 16 hanesi (`^[0-9a-f]{16}$`). Bugünkü 11 karakterlik YouTube kimliğinin (`VID_RE`, `VIDEO_RE`) yerini alır | Aynı dosya aynı kimliği alır. Sunucu dosyayı görmeden kimliği bilir |

### 2.2 GPU yoksa

- **Temel paket CPU'da çalışır** (torch'un CPU sürümü). `htdemucs`, `shifts=0` ile ve parçalı işler. 4 dakikalık şarkının CPU'da kaç dakikada ayrıldığı Aşama 0'da Güven'in PC'sinde GPU kapatılarak ölçülür. Sıra beklerken arka planda hazırlandığı için 2–4 dakika kabul edilir; ölçüm bunu aşarsa daha hafif model denenir.
- **NVIDIA varsa:** uygulama ekran kartını görür ve "GPU hızlandırma (~2,5 GB indirme)" önerir. uv, CUDA'lı torch'u uygulama klasörüne kurar. Kullanıcı istemezse CPU'da kalır.
- **AMD, Intel ya da Apple:** ilk sürümde CPU. Aşama 0'da bir deneme yapılır: Demucs'un ONNX'e çevrilip Windows'ta **DirectML** ile (her DX12 ekran kartında) çalışması. Kalite ve hız tutarsa torch'un yerine geçer ve paket ~1 GB küçülür. Tutmazsa torch kalır. Karar ölçümle verilir, bu notta yazılır.

### 2.3 Kurulum boyutu (tahmin; Aşama 0'da ölçülür)

| Parça | Diskte |
|---|---|
| Electron ve uygulama | ~200 MB |
| Gömülü Python ve küçük paketler (numpy, aiohttp, soundfile) | ~150 MB |
| torch (CPU) ve Demucs | ~700 MB |
| htdemucs ağırlıkları | ~80 MB |
| ffmpeg (LGPL) | ~100 MB |
| **Temel toplam** | **~1,2 GB** (indirme ~450 MB, sıkıştırılmış) |
| İsteğe bağlı: GPU paketi (CUDA'lı torch) | +2,5–3 GB |
| İsteğe bağlı: Whisper `small` / `large-v3` | +0,5 GB / +3 GB |
| ONNX ve DirectML yolu tutarsa temel toplam | ~0,4 GB |

### 2.4 Platform

İlk sürüm yalnız **Windows 10/11 64 bit** (öneri, §8 S5). macOS için Apple geliştirici hesabı (yıllık 99 $) ve imzalama gerekir; Apple Silicon'da Demucs MPS ile çalışır. Linux sonra.

---

## 3. Oyunun yeni akışı

Örnek oda: Ahmet, Ayşe, Mehmet; şarkıyı Ahmet ekler.

1. Ahmet uygulamada "Şarkı ekle" der ve dosyasını seçer (mp3 / wav / flac / m4a / mp4). Uygulama şarkı kimliğini hesaplar ve sıraya **yalnız** kimliği, adı, süresi ve sözlerin olup olmadığını yollar.
2. Ahmet'in PC'si sesi çıkarır ve ayırır, sonra iki `.m4a` üretir. Video hiçbir yere gitmez.
3. Sıra beklerken parçalar P2P ile Ayşe ve Mehmet'e gider. Sözler de parçalarla birlikte P2P gider.
4. Alıcıda parçalar **yalnız bellekte** durur, diske yazılmaz. Oda kapanınca ya da şarkı sıradan çıkınca silinir. Herkes "hazır %" gönderir; şarkı herkes hazır olunca çalar (ya da sırası gelince, hazır olmayan beklemede kalır).
5. **Saat:** YouTube oynatıcısının yerini `KIO.sesOynatici` alır. Bu, Web Audio üzerinde YT.Player'ın kullandığımız arayüzünü (`getCurrentTime`, `seekTo`, `playVideo`, `pauseVideo`, durum) taklit eder. Sunucudaki eşzamanlama mantığı (hedef zaman, oynat, duraklat) değişmez. `index.html`'de `player` kullanan yerler aynı kalır.
6. **Kayıt:** bugünkü gibi. Herkes kendi bölümünü kaydeder ve kayıt sunucuya yüklenir. Kayıtlarda yalnız oyuncunun sesi var, oda kapanınca silinir (#33); rapor ve kaldırma aracı aynen çalışır. Kulaklık önerisi bugünkü gibi kalır.
7. **Final ve Birlikte dinle:** sunucu final üretmez (müzik parçası sunucuda yok). Her oyuncu finali kendi tarayıcısında, `OfflineAudioContext` ile kurar: kendisindeki parçalar, sunucudan gelen kayıtlar ve odanın miks tarifi. Kurallar `final.py` ile aynı; bugünkü önizleme zaten bu kuralları Web Audio'da uyguluyor. `kio-dinle.js` mp3 adresi yerine hazır ses tamponunu alır.
8. **İndirme:** final mp3'ü ya da mp4'ü (görüntü + miks) yalnız şarkıyı ekleyen kendi uygulamasında üretir (`final.py`, yerel ffmpeg). Paylaşıp paylaşmamak ona kalır. Bölüm ve kişi kayıtlarının indirilmesi (`indir`, yalnız ses) bugünkü gibi sunucudan.
9. **Şarkıyı ekleyen ayrılırsa:** parçaları almış olanlar çalan şarkıyı bitirir. O kişinin sıradaki şarkıları sıradan düşer, sohbete bir satır yazılır.

---

## 4. Mevcut koddan ne kalır, ne taşınır, ne kalkar

| Ne | Durum |
|---|---|
| `kio/party/server.py`, Dublaj odası, sıra (`sira.py`), oylama (`oylama.py`), dinleme ve Hype (`dinleme.py`, `kio-dinle.js`), rapor (`kio/rapor.py`, `tools/raporlar.py`), üyelik (`kio/hesap/`), hukuk sayfaları, foto, emoji, sohbet, kayıt yükleme (`upload`, `take`), `indir`, erişim günlüğü, `kio.css` / `kio.js` / `kio-dil.js`, rnnoise | **Kalır** |
| `index.html` | Kalır. YouTube oynatıcısı yerine `KIO.sesOynatici`. Ses `fetch` yerine P2P'den gelen tampon. "Video ekle" kutusu yerine "Şarkı ekle (uygulamada)". Görüntü alanı sözler ve görsel olur |
| `altyazi.py` (LRC, SRT / VTT, Whisper çevirileri, `dogrula`) | **Ortak kalır.** Hem sunucu (odaya yüklenen altyazı) hem uygulama kullanır |
| `ses_iscisi.py`: `ayir`, `aac`, `_whisper_yerel`, `sesli_araliklar`, `latinle`, LRCLIB sorgusu | **Uygulamaya taşınır** (`app/py/`). LRCLIB'e YouTube bilgisi yerine dosya etiketi verilir |
| `final.py` | **Uygulamaya taşınır.** mp4 çıkışı eklenir. Sunucudaki `final_yap` ve `final_dosya` kalkar |
| `kio/romanize.py` | Uygulamaya taşınır (Latin harfleri) |
| YouTube oynatıcısı (`onYouTubeIframeAPIReady`, `YT.Player`, `youtube-nocookie`, `i.ytimg.com`) | **Kalkar** |
| `ses.py` (iş kuyruğu, devralma, işçi uçları) | **Kalkar.** Yerine küçük bir `sarki.py`: şarkı kaydı ve kimin hazır olduğu |
| `/o/{kod}/ses/...`, `/isci/*` uçları | **Kalkar** |
| `tools/ses_iscisi.py` (yt-dlp, proxy, Replicate, işçi döngüsü), `deploy/oyun/Dockerfile.isci`, compose'daki `karaokeio-isci` | **Kalkar** |
| Çeviri (DeepSeek, bugün işçide) | İlk sürümde yok. Sonra istenirse sunucu çevirir (yalnız söz metni gider) |
| `kio/download.py` (yt-dlp), `prepare.py`'nin URL yolu | Uygulama paketine **hiç girmez**. Depodan kalkması S4'e bağlı |
| `tools/test_saklama.py`, `test_ceviri.py` | Ses ve işçi kısımları kalkar. Yerine `test_sinyal.py` gelir (aşağıda) |

Yeni klasör: depo kökünde `app/` (Electron: `main.js`, `preload.js`, `package.json`; Python: `app/py/`). Uygulamanın Python kodu `kio/`'daki ortak modülleri (`altyazi.py`, `romanize.py`) içe aktarır, kopyalamaz. Mod kuralı (`kio/modes/<ad>/`) bozulmaz: Dublaj sunucu kodu yerinde kalır.

---

## 5. Sunucu tarafı

**Eklenecekler**
- **Sinyal:** odanın WS'ine `rtc` iletisi (`{t:"rtc", to:pid, d:{...}}`). Sunucu bunu yalnız aynı odadaki o oyuncuya iletir, içine bakmaz. Boyut sınırı 16 KB, oyuncu başına hız sınırı. Ses verisi WS'ten geçmez: bu, sınamada denetlenir.
- **Şarkı kaydı:** `sarki_ekle {id, ad, sure, soz:var/yok}`, `hazir {id, yuzde}`. Sıra kuralları (kişi başına 3, yalnız ekleyen çıkarır; #32) aynen geçerli; video kimliği yerine şarkı kimliği.
- **TURN kimliği:** `/dublaj/o/{kod}/turn`. Yalnız odadaki oyuncuya, kısa ömürlü (1 saat) kimlik verir.
- **Uygulama sayfası:** `/dublaj/uygulama` (indirme bağlantısı, sürüm, kısa tanıtım). Tanıtım dili modelin §5 "Dikkat 3" kuralına uyar.

**Kalkanlar:** §4'teki ses ve işçi uçları, `_dublaj/ses/` klasörü, işçi kabı, sunucudaki `/opt/karaokeio/isci/` gizli dosyaları. Sunucudaki silme işleri Güven'in onayıyla, gönderimle birlikte yapılır.

**Değişmezler:**
- #35 ("ayrılmış ses oda kodu olmadan verilmez") yerine yeni bir madde: **"Sunucu şarkı sesi ve görüntüsü taşımaz, saklamaz ve üretmez. Şarkı sesi yalnız oyuncular arasında P2P gider; sunucu yalnız sinyali iletir."** Sınaması `tools/test_sinyal.py`: sunucuda ses dosyası yolu yok, `rtc` iletisi boyut sınırını aşınca düşer, başka odaya iletilmez.
- #33 sadeleşir: "ayrılmış ses, altyazı, çeviri bakımda silinir" kısmı düşer.

**Sunucu yükü azalır:** işçi kabı (1,34 GB kalıp), proxy ve Replicate gideri, ses dosyalarının diski ve bant genişliği kalkar.

---

## 6. Herkese açılış yol haritasıyla ilişkisi ([[KIO Herkese Açılış Devri]] §2)

| # | Madde | Uygulamayla |
|---|---|---|
| B1 | Sarı boşluklar | **Geçerli.** Aynı sayfalar, aynı boşluklar |
| B2 | Hukukçu görüşü | **Geçerli.** Modelin §9'undaki sorular, YouTube ses hattına ait eski soruların yerini alır; yeni madde eklenmez |
| B3 | KVKK m.9, OVH | **Geçerli.** Oda verisi, kayıtlar ve erişim günlüğü yine OVH'de. TURN için Cloudflare, aynı işin içinde bir alıcı satırı olarak yazılır |
| B4 | Ayrılmış ses yalnız oda koduyla | **Düşer.** Ses uçları kalkıyor. Kod ve #35, Aşama 5'e kadar yerinde kalır |
| B5 | İngilizce hukuk sayfaları, rapor | **Geçerli.** Kodlandı; kayıt, sohbet, emoji ve altyazı raporu aynen çalışır |
| B6 | Yayına alma | **Değişir.** "Ev işçisini güncel kodla yeniden başlat" adımı düşer. Açılış, uygulamanın yayını ve sunucunun yeni sürümüyle birlikte olur (Aşama 6). Bugünkü siteyi açmak S4'e bağlı |
| C1–C6 | Üyelik, Brevo, İYS, yedek, ticari | **Değişmez.** Hesap uygulamada da aynı sayfalarla çalışır |
| §3.2 | Aydınlatma metni | Değişir (#34, sürüm artar). Çıkacak satırlar: YouTube oynatıcısı (Google), Replicate, DataImpulse, sunucudaki ayrılmış ses. Eklenecek satırlar: P2P'de IP adresinin odadaki öteki oyunculara görünmesi; Cloudflare TURN (IP, şifreli trafik) |
| §3.4 | Yurt dışı aktarım tablosu | Google, Replicate ve DataImpulse satırları düşer, Cloudflare eklenir. LRCLIB isteği kullanıcının kendi PC'sinden gider |
| §3.7 | Saklama süreleri | "Ayrılmış ses, altyazı, çeviri" satırı düşer |

---

## 7. Aşamalar

Her aşama kendi sınamasıyla biter. Commit, push ve sunucuya gönderim her aşamada Güven'in açık onayıyla yapılır.

> [!note] 2026-12-03: Aşama 2'nin ayrıntılı tasarımı [[KIO Oda ve P2P Tasarımı]]'nda (ChatGPT ve bağımsız bir inceleyiciyle iki tur tartışıldı; Güven'in onayını bekliyor). Aşağıdaki Aşama 2 satırından farkları: alternatif kaynak ilk sürümde, kayma düzeltmesi yeniden başlatmayla, önce mobil oynatıcı (8 adım).

| # | Aşama | İçerik | Bitti sayılır |
|---|---|---|---|
| 0 | **Ölçüm** (kısa) | Electron kabuğu ve yerel Python işlemi "merhaba". Demucs'un 4 dakikalık şarkıdaki süresi: CUDA, CPU ve (deneme) ONNX + DirectML. Kurulum boyutunun gerçek değeri. İki Electron penceresi arasında 6 MB'ın P2P aktarımı: aynı ağda ve TURN üzerinden. Cloudflare hesabını Güven açar | Ölçümler bu notta. ONNX'e geçilip geçilmeyeceği yazılı |
| 1 | **İlk denenebilir sürüm: ayırıcı** (sunucu yok) | Windows kurulum paketi. Dosya bırak → ayır (CPU ya da GPU) → vokal ve müzik sürgüleri, karaoke çal, sözler (LRC / SRT ya da LRCLIB) eşzamanlı, parçaları dışa aktar (wav / m4a). İlerleme çubuğu, iptal | Paket temiz bir Windows kullanıcısında kurulur, 3 farklı dosya ayrılır. Sınama: `app/py` birim sınamaları ve Playwright'ın Electron sürücüsüyle arayüz denemesi |
| 2 | **Oda ve P2P** (yerel sunucuda) | `tools/party.py` ile: sinyal, şarkı kaydı, TURN ucu, `KIO.sesOynatici`, P2P aktarım, hazır %, eşzamanlı çalma, kayıt. YouTube yolu bu aşamada bayrakla yanında durur, silinmez | Bir uygulama ve iki pencere (biri tarayıcıdan, S2'ye göre) aynı odada: şarkı eklenir, parçalar P2P gider, üçü aynı anda çalar (fark < 50 ms), kayıt yapılır. `test_dublaj.py` şarkı kimliğiyle, yeni `test_sinyal.py`, öteki `--ws` sınamaları geçer |
| 3 | **Final** | `OfflineAudioContext` ile yerel final, Birlikte dinle ve Hype, uygulamada final mp3 / mp4 | Sunucuda final dosyası oluşmuyor. Final Web Audio'da ve `final.py`'de aynı sesi veriyor (bugünkü karşılaştırma sınaması) |
| 4 | **Görüntü** (S3'e göre; **2026-12-25'te yapıldı**, [[KIO Oda ve P2P Tasarımı]] "Şarkının görüntüsü") | Sözler ve görsel ekranı. S3 (a) ise bu aşamada kendi videosu: 480p önizleme P2P gider, `<video muted>` ses saatine bağlı oynar | 3 kişilik odada video ile ses kayması < 100 ms |
| 5 | **Sunucu temizliği** | YouTube oynatıcısı, `ses.py`, ses ve işçi uçları, işçi kabı kalkar. #35 yerine yeni madde, #33 sadeleşir, aydınlatma güncellenir (#34, altı yerde sürüm). S4'e göre `kio/download.py` | Bütün sınamalar geçer. Sunucuda ses yolu yok |
| 6 | **Dağıtım ve açılış** | İmzalı kurulum paketi, otomatik güncelleme, `/dublaj/uygulama` sayfası, GPU paketi indirme. B6'nın yeni hali. İmzalama sertifikasının bedeli (yıllık ~10–400 $, türüne göre) o aşamada Güven'e sorulur | Güven'in onayıyla yayın |

İlk denenebilir sürüm Aşama 1: sunucuya dokunmaz, tek başına işe yarar (genel amaçlı ayırıcı) ve uygulamanın paketlenme sorunlarını oyundan önce çözer.

---

## 8. Güven'in kararları

**Cevaplandı (2026-11-29):** Bekleyen Kararlar 8.0–8.5, hepsi (a). S0 → 8.0, S1 → 8.1 … S5 → 8.5. Kalıcı kayıt [[KIO Karar Günlüğü]] "Masaüstü uygulaması". Sonuçları:
- Plan onaylı.
- Odalar yalnız davetli, en çok 8 kişi.
- Uygulamayı yalnız şarkı ekleyen kurar, ötekiler tarayıcıdan da katılır. **Değişti (2026-12-07):** aşağıdaki not.
- İlk sürümde sözler ve görsel.
- Bulut ses işçisi durur (sunucuda ayrı onayla).
- İlk sürüm yalnız Windows.

> [!important] 2026-12-07: yalnız masaüstü uygulaması (S2 artık (b))
> Emircan (aynen): "Sunucuda olursa bizim cihazlarımız çalışır ses ayırma işlemi için onun yerine tarayıcı tarafını boşveriyoruz sadece uygulama olarak yönelicez". Kararlar Güven'le ortak → [[KIO Karar Günlüğü]] "Yön: yalnız masaüstü uygulaması".
> - Ses ayırma sunucuda yapılmaz; her oyuncu kendi bilgisayarında uygulamayla ayırır. Sunucu yalnız oda, sinyal ve TURN kimliği.
> - Tarayıcı odası (YouTube ile) uygulama yayınlanana dek açık; yayınlanınca odaya yalnız uygulamadan girilir, tarayıcıda "uygulamayı indir" sayfası (Emircan: "Uygulama gelince kapansın"). Aşama 6'daki `/dublaj/uygulama` sayfası bu.
> - Telefon: "İleride ayrı uygulama". Mobil tarayıcı desteği yapılmaz; [[KIO Oda ve P2P Tasarımı]] 2.1 ertelendi.
> - Bu yüzden S2 (a)'ya dayanan gerekçeler (§2'de "tarayıcıdan girenle uygulamadan giren aynı sayfayı görür", AAC'nin iPhone tarayıcısı gerekçesi, Aşama 2'nin "biri tarayıcıdan" ölçütü) uygulama yayınlanınca geçersiz. Oyun sayfası yine siteden yüklenir.
> - Açık nokta (karar değil): bulut ses işçisi (Replicate) uzun vadede gereksizleşebilir (S4 (a) ile kap durdu, kod Aşama 5'te kalkacak).

Aşağıda soruların ilk hali duruyor.

**S0. Plan onayı.** (a) Plan bu haliyle onaylı, Aşama 0 ve 1'e başlanır. (b) Değişiklikle onaylı (Not'a yazılır).

**S1. Odalar davetli mi, herkese açık mı?** Modelin "kapalı küçük çevre" savunması (umuma iletim değil) bu seçime bağlı.
- (a) **Yalnız davetli:** oda yalnız kodla ya da bağlantıyla açılır, oda listesi yok, oda en çok **8 kişi** (bugün 12). Kişi sayısı P2P yükleme yükünü de sınırlar.
- (b) Herkese açık oda listesi de olsun: tanımadığın kişilerle oynanır. Bu durumda tanımadığın kişiye IP adresin görünmesin diye bağlantılar hep TURN'den geçer; TURN gideri artar.
- (c) Davetli, ama kişi sınırı 12 kalsın.

**S2. Uygulamayı kim kurmalı?**
- (a) **Yalnız şarkı ekleyen.** Öteki oyuncular tarayıcıdan da (bilgisayar ya da telefon) katılır; parçaları P2P'yi tarayıcıda alırlar. Katılma eşiği bugünkü kadar düşük kalır.
- (b) Herkes uygulamayla katılır, tarayıcıdan katılma kalkar.

**S3. Görüntü ne olacak?** (YouTube oynatıcısı kurallar gereği kullanılamıyor, §1.)
- (a) **İlk sürümde sözler ve görsel** (dosyadaki kapak resmi ya da seçilen resim). Aşama 4'te şarkıyı ekleyen isterse kendi videosu: 480p önizleme oyunculara P2P gider.
- (b) Kendi videosu ilk sürümden olsun (Aşama 2'ye eklenir, ilk sürüm gecikir).
- (c) Yalnız sözler ve görsel; video hiç olmasın.

**S4. Bugünkü YouTube ses hattı ve site.** Bugünkü site, sesi kısılmış YouTube ve ayrı ses ile çalışıyor (modelin §2'si ve §1'deki III.I.7).
- (a) **Bulut ses işçisi şimdi durdurulur** (sunucuda `docker compose stop karaokeio-isci`; bu da sunucuda bir işlem, ayrıca onay istenir). Site, uygulama hazır olana dek aile içinde video sesiyle açık kalır: ayırma ve final yok. B6 bugünkü haliyle yapılmaz, açılış uygulamayla olur. Aşama 5'te yt-dlp, proxy ve Replicate kodu depodan da kalkar (`kio/download.py` dahil; `prepare.py` yalnız dosyayla çalışır).
- (b) Site uygulama hazır olana dek bugünkü gibi çalışır (işçi açık), Aşama 5'te kalkar. Depodaki `prepare.py` URL yolu kalır.
- (c) Site uygulama hazır olana dek kapatılır.

**S5. İlk sürüm hangi bilgisayarlarda?**
- (a) **Yalnız Windows.** macOS sonra (Apple geliştirici hesabı yıllık 99 $).
- (b) Windows ve macOS birlikte (ilk sürüm gecikir, hesap bedeli şimdi).

---

## 9. Aşama 0: ölçümler (2026-11-30)

Güven'in PC'sinde ölçüldü: RTX 4060 Laptop, Intel Iris Xe, 16 mantıksal çekirdek. Ses, ffmpeg'le üretilmiş 4 dakikalık sentetik bir stereo ses (44,1 kHz); süre şarkının içeriğine değil uzunluğuna bağlı. Model `htdemucs`, `shifts=0`, `overlap=0.25`. Deneme dosyaları depoya girmedi (oturumun geçici klasöründe).

| Ölçüm | Sonuç |
|---|---|
| torch + CUDA (RTX 4060) | **10,4 sn** (model yükleme 3,3 sn) |
| torch CPU, 12 iş parçacığı (`.venv`, torch 2.9.1) | **275 sn** (~4,6 dk) |
| torch CPU, 16 iş parçacığı (yalnız CPU'lu torch 2.11, Python 3.11, uv ortamı) | 354 sn (o sırada başka iş de çalışıyordu) |
| ONNX (ağ kısmı), onnxruntime CPU | **281 sn**, sonuç torch'la aynı (en büyük fark 6,5·10⁻⁵) |
| ONNX, DirectML, RTX 4060 | 15,3 sn, **sonuç yanlış** (fark 3,4·10⁴) |
| ONNX, DirectML, Intel Iris Xe | 350 sn, **sonuç yanlış** |
| P2P: iki Electron penceresi arasında müzik (3,9 MB) ve vokal (2,0 MB) `.m4a` | 5,86 MB 3,8 sn'de; SHA-256 özetleri tuttu; alıcıda `decodeAudioData` 1,7 sn + 1,1 sn, 240 sn stereo / mono |
| Yerel Python işlemi | Açılış 0,2 sn; doğru belirteçle 200, yanlış belirteçle 403 |
| Opus ile aynı parçalar (96k stereo + 48k mono) | 3,7 MB (AAC'de 5,9 MB) |

**Boyutlar (diskte):**
- Electron 45: 358 MB (açık hali; paketleyince küçülür).
- Python 3.11 (python-build-standalone): 80 MB.
- Ortam: 590 MB, bunun 489 MB'ı yalnız CPU'lu torch.
- htdemucs ağırlıkları: 81 MB. ONNX dosyası (float32): 174 MB.
- onnxruntime-directml: 68 MB.
- ffmpeg ölçülmedi: PC'deki GPL'li "full" derleme tek dosyada 227 MB, LGPL derlemesi daha küçük. Tahmin ~100 MB kalıyor.
- **Temel toplam ~1,2 GB**, §2.3'teki tahminle aynı.

**Sonuçlar ve kararlar:**
1. **Aşama 1 torch'la yapılır** (CPU ve isteğe bağlı CUDA, tek kod yolu). Bugünkü ayırma kodu olduğu gibi çalışır.
2. **CPU'da 4 dakikalık şarkı ~4,5–6 dakika sürüyor**, tahminin (2–4 dk) üstünde; zayıf işlemcide daha uzun olur. Bu yüzden:
   - Şarkı sıraya eklenince ayırma hemen başlar.
   - Uygulama kalan süreyi gösterir.
   - CPU'da `overlap` 0,1'e iner; hesap yaklaşık %15 azalır, kalitesi Aşama 1'de dinlenerek denetlenir.
   - Odada bekleme yazısı "şarkı hazırlanıyor (yaklaşık N dk)" olur.
3. **DirectML şimdilik yok.** Hız çok iyi (NVIDIA'da 15 sn) ama çıktı yanlış. Ara düğümler çıktı yapılınca DirectML açılmıyor, hatanın yeri bulunamadı. Aşama 6'da yeniden denenir: başka opset, dynamo dışa aktarıcısı, onnxruntime'ın yeni sürümü. O zamana dek NVIDIA dışındaki kartlar CPU'da çalışır.
4. **ONNX'in CPU'da işe yaradığı yer boyut.** Hız torch'la aynı, ama STFT numpy'a taşınırsa torch'a gerek kalmaz ve temel paket ~400 MB küçülür. Aşama 6'da (dağıtım) bakılır.
5. **P2P aktarımı ve köprü çalışıyor.** Aynı bilgisayarda ~12 Mbit/sn ölçüldü. Gerçek ağda sınırı yükleme hızı belirler: 5 Mbit/sn'de kişi başı ~10 sn.
6. **TURN denenmedi:** Cloudflare hesabı yok. Aşama 2'de, P2P gerçek ağda denenmeden önce gerekiyor. Hesabı Güven açar; anahtar sunucuda `/opt/karaokeio/turn-gizli/`'ye konur, depoya ve notlara girmez. **2026-12-07:** hesap Emircan'da açıldı, Realtime TURN anahtarı oluşturuldu, gerçek kimlik alındı (201, 8 adres, TURN var). Gizli dosyalar Emircan'ın PC'sinde `~\.kio_turn\`; `gonder.py` henüz sunucuya taşımıyor. TURN üzerinden gerçek aktarım denenmedi.

---

## 11. Aşama 1: ayırıcı (2026-11-30, kodlandı, GitHub'da)

**Ne var:**
- Windows uygulaması. Dosya sürüklenir ya da seçilir (mp3, wav, flac, m4a, ogg, mp4, mkv…; sesi ayrılır, videonun görüntüsü 2026-12-25'ten beri sessiz 480p kopya olarak yalnız odadakilere gider).
- Ayırma htdemucs ile CPU'da ya da CUDA'da. Sıra var; ilerleme, kalan süre ve iptal gösteriliyor.
- Kütüphane: dosyadaki etiket ve kapak okunur, kaynak dosya kopyalanmaz.
- Çalar: vokal ve müzik sürgüleri, "Karaoke / Özgün / Yalnız vokal" düğmeleri.
- Sözler: LRC / SRT / VTT dosyası ya da LRCLIB (etiketle), zamanla akar; Latin harfleri (Değişmez #1).
- Dışa aktarma: WAV, FLAC ya da M4A.

**Dosyalar:**
- `app/main.js`: Electron ana süreci, yerel işlem, `kio://app` protokolü.
- `app/preload.js`: dar köprü.
- `app/arayuz/`: ekran.
- `app/py/kio_app/`: yerel işlem (`medya`, `ayir`, `soz`, `kutuphane`, `__main__`).
- `app/py/requirements.txt`, `app/derle.py` (paket), `app/package.json`.
- Sınamalar: `tools/test_uygulama.py` ve `app/test/arayuz.test.js`.

**Teknik ayrıntılar (karar):**
- Kütüphane `%LOCALAPPDATA%\KaraokeIO\kutuphane\<kimlik>\` altında: `vokal` ve `muzik` hem `.flac` (dışa aktarma için) hem `.m4a` (çalma ve Aşama 2'de P2P), ayrıca `kapak.jpg`, `soz.json`, `bilgi.json`.
- Sayfa yerel işleme doğrudan erişmez. Dosya yolu yalnız kullanıcının sürüklediği ya da seçtiği dosyadan gelir (`webUtils.getPathForFile`); sayfanın ürettiği `File` reddedilir.
- `kio://app/` tek kökendir: ayrı ana bilgisayar adları ayrı köken sayılıyor, `fetch` ve yazı tipleri CORS'a takılıyordu. Yalnız dört klasörden dosya verir; kütüphaneden yalnız `vokal.m4a`, `muzik.m4a`, `kapak.jpg`, `soz.json`.
- Python `-I` ile çalışır (kullanıcının Python ayarları karışmasın). `-I`, `PYTHONIOENCODING`'i de yok saydığı için çıktı kodda UTF-8'e alınıyor.
- `altyazi.py` dosya yolundan yüklenir: `kio.modes` paketini içe aktarmak sunucunun aiohttp'sini çekerdi. Dublaj'ın kodu değişmedi.
- CPU'da `overlap` 0,1. Konuşma sentezi ve sentetik müzikle ölçüldü: vokal SDR 0,25'te de 0,1'de de 19,86 dB. Kalite düşmüyor, hesap ~%15 azalıyor.
- ffmpeg BtbN `n8.1` LGPL shared derlemesi. `derle.py`, derlemede `--enable-gpl` görürse durur.

**Plandan sapmalar:**
- **Whisper** (söz yokken vokalden) Aşama 1'e girmedi; Aşama 2'ye kaldı. **Yapıldı (2026-12-25, 0.4.0):** `app/py/kio_app/dok.py`, faster-whisper `small` (MIT, int8, CPU), kurulumla gelir (0,46 GB). LRCLIB'de bulunamayınca kendiliğinden, eski şarkıda "📝 Sözleri sesten yaz" ile. Ayrı işlem: iptalde öldürülür. `large-v3-turbo` Türkçede biraz daha iyi ama 1,6 GB ve ~2,5 kat yavaş; `av` (GPL FFmpeg) ve `cudnn` pakete girmez.
- **İngilizce ekran** yok. Ekran Türkçe; `kio-dil.js`'e satırlar Aşama 2'de, oyun sayfasıyla birlikte eklenir.
- **GPU paketi indirme** Aşama 6'da kaldı (plandaki gibi). Paket CPU'lu torch'la geliyor. CUDA yolu depodaki `.venv` ile sınandı.
- **Uygulama simgesi** yok (Electron'un simgesi). Aşama 6'da eklenir. **Eklendi (2026-12-07, §12).**

**Ölçümler:**

| | |
|---|---|
| Paketin içeriği (`app/derleme`) | 1006 MB: Python ve paketler 765, ffmpeg 161, model 80 |
| Kurulmuş uygulama | 1364 MB |
| **Kurulum dosyası** | **336 MB** (`KaraokeIO-Kurulum-0.1.0.exe`, imzasız) |
| **Kurulum süresi** | **13 dk 21 sn** (sessiz kurulum, Güven'in PC'si). Kaldırma 25 sn |
| 12 sn ses, CPU / CUDA | 19–24 sn / 6,4 sn (çoğu model yükleme) |

**Kurulum çok uzun sürüyor.** Büyük olasılıkla binlerce küçük dosyanın açılması ve Windows Defender'ın taraması yüzünden. Aşama 6'da şunlar yapılır:
- ONNX ve numpy STFT ile torch paketten çıkar (~400 MB ve binlerce dosya eksilir).
- Kullanılmayan torch kütüphaneleri atılır.
- Kurulum süresi yeniden ölçülür.
- Hedef: 3 dakikanın altı.

**Sınamalar:**
- `tools/test_uygulama.py`: uygulamanın ortamında (CPU) ve CUDA'lı `.venv` ile GEÇTİ.
- `--arayuz` 24 madde, üç yerde GEÇTİ:
  1. Geliştirme ortamında.
  2. Paketlenmiş uygulamada (`dist/win-unpacked`); PATH'te yalnız Windows klasörleri vardı, sistemdeki Python ve ffmpeg görünmüyordu.
  3. Kurulum dosyasıyla geçici bir klasöre sessizce kurulan uygulamada; sonra sessizce kaldırıldı.
- Kaldırmadan sonra klasör, kaldırma kaydı ve kısayollar kalmadı.
- Projenin öteki sınamaları da GEÇTİ: `test_dublaj`, `test_oylama --ws`, `test_sira --ws`, `test_dinleme --ws`, `test_ceviri`, `test_saklama`, `test_hukuk`, `test_hesap`.

**Sınanmadı:**
- Başka bir Windows kullanıcısında ya da temiz bir makinede kurulum.
- Gerçek bir şarkıyla dinleyerek kalite (sayısal SDR ölçüldü).
- Sürükle-bırak elle denenmedi; sınama aynı köprü işlevini çağırıyor.
- İmzasız kurulum dosyası SmartScreen uyarısı verir (Aşama 6'da imzalama sorusu). **2026-12-07:** SignPath Foundation seçildi (ücretsiz, açık kaynak; Emircan başvuracak) → [[KIO Karar Günlüğü]] "Depo herkese açık".

---

## 12. Aşama 1b: paketleme 0.2.0 (2026-12-07, yerel, yayın yok)

Emircan (aynen): "evet paketlemeye başla". Bağlam: 2026-12-07 yön kararı (ürün yalnız masaüstü uygulaması, [[KIO Karar Günlüğü]]). Emircan'ın PC'sinde yapıldı (RTX 4050 Laptop, NVMe, Windows Defender gerçek zamanlı koruma açık).

**Ne yapıldı:**
- **Kurulum paketi oda köprüsüyle yeniden üretildi:** oda penceresi, `preload-oda`, seçim ekranı, `kioApp.odayaSarki`. Sürüm 0.2.0, dosya `app/dist/KaraokeIO-Kurulum-0.2.0.exe` (imzasız, depoya girmez: `.gitignore` `app/dist/`, `app/derleme/`).
- **Ayıklama** (`derle.py` `ayikla`, listeler `AT_PYTHON`, `AT_SITE`, `AT_UZANTI`): paketteki Python'la gerçek bir ayırma ve dört dilde Latin harfleri yapıldı, yüklenen modüller ve DLL'ler izlendi (`app/test/paket_izi.py`). Hiç yüklenmeyenler atıldı:
  - pip, setuptools, sympy, mpmath, networkx, jinja2, markupsafe, fsspec, filelock, functorch.
  - torch'tan `_inductor`, `_dynamo`, `onnx`, `distributed`'in alt paketlerinin çoğu, `utils/benchmark` …
  - Paketlerin `tests` klasörleri, `numpy/f2py`.
  - `.pyi`, `.h`, `.lib`, `.pdb` dosyaları, `Scripts/`, `lib2to3`, `ensurepip` …
  - **torch DLL'lerinin hepsi yükleniyor** (`c10`, `torch_cpu`, `libiomp5md`, `uv`, `shm` …): DLL atılamadı.
  - unidic-lite (Japonca sözlük, 248 MB, 21 dosya) duruyor: Latin harfleri için gerekli (Değişmez #1).
- **Standart kitaplık tek dosyada** (`stdlib_zip`): 514 dosya yerine `python311.zip` (3.11'in derlediği `.pyc`, 4,4 MB). Python bu dosyayı kendiliğinden `sys.path`'in başına koyuyor. `Lib/os.py` yerinde kalıyor, çünkü Python kök klasörünü onunla buluyor.
- **NSIS zip yükü** (`package.json` `nsis.useZip`): 7z yükü önce geçici klasöre açılıp sonra kopyalanıyordu (`extractAppPackage.nsh`: `Nsis7z::Extract` + `CopyFiles`), yani her dosya iki kez yazılıyor ve taranıyordu. Zip yükü doğrudan kurulum klasörüne açılıyor.
- **Electron dilleri** yalnız `tr`, `en-US` (`electronLanguages`; 55 dil dosyası, 49 MB yerine 2).
- **Simge:** `app/simge/simge.ico` (16–256 px) ve `simge.png`. `simge_uret.py` ile Pillow'da çizildi; telifli görsel yok, renkler `kio.css`'ten (mavi zemin, sarı mikrofon). Uygulama exe'sinde ve kurulum dosyasında görünüyor.
- **Derleme bu PC'de de çalışır:** uv PATH'te yoksa sabit sürümü (0.13.13) `%LOCALAPPDATA%\KaraokeIO-derleme`'ye iner. Python 3.11 de oraya kurulur, kullanıcının uv klasörüne değil. Silme sırasında torch'un lisans klasörlerinde yol 260 karakteri aştığı için `\\?\` önekiyle silinir.

**Ölçümler** (sessiz kurulum `/S /D=…`, Emircan'ın PC'si; Aşama 1'deki 13 dk 21 sn Güven'in PC'sindeydi):

| Sürüm | Kurulum dosyası | Kurulu boyut | Dosya sayısı | Kurulum süresi | Kaldırma |
|---|---|---|---|---|---|
| Taban (Aşama 1 düzeni, 0.1.0) | 336 MB | 1364 MB | 8812 | **159 sn / 230 sn** (iki koşu) | 9–11 sn |
| Ayıklama, 7z yükü | 311 MB | 1222 MB | 3077 | 81 sn | 7 sn |
| Ayıklama, zip yükü | 434 MB | 1222 MB | 3077 | 36 sn | 11 sn |
| **0.2.0 (ayıklama + standart kitaplık zip + zip yükü)** | **436 MB** | **1217 MB** | **2569** | **26 sn / 22 sn / 25 sn** (üç koşu) | 6–12 sn |

- Kurulum bu PC'de **6–9 kat hızlandı**. Güven'in PC'sinde aynı oranla ~1,5–2 dk beklenir (hedef < 3 dk), ama orada **ölçülmedi**.
- Bedeli: kurulum dosyası 336 MB'tan 436 MB'a çıktı (zip, 7z'den az sıkıştırıyor). 7z'ye dönmek tek satır (`useZip`): 311 MB, ama kurulum yaklaşık 2 kat uzun.
- İlk açılış: torch ve demucs `.pyc`'leri ilk açılışta yazılıyor. İçe aktarma ilk açılışta 5,9 sn, sonra 3,0 sn.
- Paketin içeriği (`app/derleme`) 1006 MB'tan 907 MB'a indi (Python 765 → 666 MB).

**ONNX (yapılmadı, öneri):** torch kurulu pakette hâlâ en büyük parça: 343 MB ve 1320 dosya. Aşama 0'da ONNX CPU'da torch'la aynı hızda ve aynı sonucu verdi (281 sn, en büyük fark 6,5·10⁻⁵).
- STFT / iSTFT numpy'a taşınır, demucs'un ağ kısmı ONNX'e çevrilir.
- Kazanç: torch, torchaudio, torchgen ve demucs bağımlılıkları paketten çıkar (~1500 dosya, ~350 MB). Buna karşılık ONNX modeli (float32 174 MB; float16 denenmeli) ve onnxruntime (~15–70 MB) eklenir.
- Önerim: dosya sayısı zaten düştüğü için kurulum süresi için gerekmiyor. Asıl kazanç indirme boyutunda. Aşama 6'da GPU paketiyle birlikte ele alınmalı: CUDA zaten torch istiyor; DirectML Aşama 0'da yanlış sonuç vermişti.

**Sınamalar (2026-12-07):**
- `tools/test_uygulama.py --arayuz --oda` üç yerde GEÇTİ (93 madde):
  1. Geliştirme ortamında (`KIO_APP_PY` = `C:\venvs\karaokeio`, CUDA).
  2. Paketlenmiş uygulamada (`--exe app/dist/win-unpacked/KaraokeIO.exe`): uç sınaması paketteki Python, ffmpeg ve modelle, CPU; Electron sınamalarında PATH'te yalnız Windows klasörleri.
  3. Kurulum dosyasıyla sessizce kurulan uygulamada; sonra sessizce kaldırıldı.
- Oda kısmı her üçünde yerel sunucuyla (`KIO_SITE=http://127.0.0.1:8591`, `KIO_P2P=1`) çalıştı:
  - köprü `odayaSarki` ve `surum` → `{"uygulama":"0.2.0","kopru":1}`;
  - "🎵 Şarkı ekle" → seçim penceresi → sıraya girdi;
  - tarayıcıdaki oyuncu P2P ile aldı (1,6–2,2 sn, özet tuttu) ve şarkı odada açıldı;
  - izinsiz kökene (`localhost`) geçiş engellendi.
- Kaldırmadan sonra klasör, Başlat ve masaüstü kısayolu ve kaldırma kaydı kalmadı.
- `test_p2p_oda`, `test_atma` GEÇTİ.
- Sınamaya yeni: `test_uygulama.py --exe <KaraokeIO.exe>`. Uç sınaması paketteki Python, ffmpeg ve modelle koşuyor (`main.js`'in verdiği ortam); `oda.test.js` de `KIO_TEST_EXE` ile paketlenmiş exe'yi açıyor. Sürüm denetimi `package.json`'dan okunuyor.

**Sapmalar:**
- Kurulum dosyası büyüdü (zip yükü, yukarıda).
- Uygulama Aşama 1'de olduğu gibi sistem Python'una değil kendi Python'una bağlı. Geliştirmede `app/.venv-app` bu PC'de yok; sınamalar `KIO_APP_PY` ile koştu.
- **Olay (Git Bash):** sessiz kaldırma bir kez kaldırıcıyı doğrudan Git Bash'ten çağırarak denendi. `/S` bayrağı `S:/`'ye çevrildi ve "KaraokeIO Uninstall" penceresi masaüstünde açık kaldı; Emircan elle onayladı. Kaldırıcı ve kurulum PowerShell'den ya da Python `subprocess` ile çağrılmalı (ya da `MSYS_NO_PATHCONV=1`). Ölçümler ve son sessiz kaldırma bu yolla yapıldı, pencere açılmadı.

**Sınanmadı:**
- Güven'in PC'sinde kurulum süresi; temiz bir Windows ya da başka bir kullanıcı.
- Gerçek siteye karşı oda: sunucuda `KIO_P2P` kapalı.
- Paketlenmiş uygulamada mikrofon ve kayıt; GPU (paket CPU'lu).
- SmartScreen (imzasız).

**Sonraki adıma kalan (Aşama 6):**
- İmzalama: sertifika bedeli Güven'e sorulacak.
- Otomatik güncelleme (`electron-updater`).
- `/dublaj/uygulama` indirme sayfası.
- GPU paketi indirme.
- Tarayıcı odasının kapatılması.
- ONNX kararı (yukarıda).

---

## 10. Bu planın teknik kararları (özet)

Electron ve sitedeki oyun sayfası; yerel Python işlemi; gömülü Python ve uv (PyInstaller yok); htdemucs pakette; ffmpeg LGPL; CPU temel paket, CUDA isteğe bağlı indirme, ONNX ve DirectML ölçümle; AAC `.m4a` ile P2P, alıcıda yalnız bellek; Cloudflare TURN ve sunucuda kısa ömürlü kimlik; şarkı kimliği SHA-256'nın ilk 16 hanesi; `KIO.sesOynatici` YT.Player'ın arayüzünü taklit eder; final her oyuncuda `OfflineAudioContext` ile; kayıtlar sunucuda kalır; kod `app/` klasöründe, ortak modüller `kio/`'dan içe aktarılır. Plan onaylanınca [[KIO Karar Günlüğü]]'ne ve [[LogKareoke]]'ye yazılır.
