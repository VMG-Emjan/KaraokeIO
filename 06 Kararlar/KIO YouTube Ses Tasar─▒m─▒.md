---
tags: [karaokeio, karar, tasarim]
guncelleme: 2026-11-09
---
# KIO YouTube Ses Tasarımı

"Herhangi bir YouTube linki → vokalsiz eşlikle karaoke" hedefinin sistem tasarımı. Projenin bel kemiği.
Karar 2026-10-15 (Emircan); tartışma Claude + ChatGPT + bağımsız bir alt agent'la yapıldı.
**Durum (2026-10-15):** Aşama 1'in kodu Dublaj moduna yazıldı (Emircan'ın isteğiyle, Güven'in modunda): `kio/modes/dublaj/ses.py`, işçi uçları, `tools/ses_iscisi.py`, telefonda ayrı ses. Yerel sınama GEÇTİ (sahte vokal + müzik). Sunucuda yayında, belirteç oluşturuldu. Kalan: Güven'in PC'sinde işçi, gerçek iPhone denemesi (Aşama 0 artık doğrudan `/dublaj/`'da yapılır).
**2026-10-16:** "Altyazı ekle" ve "kim konuşuyor" bir videoda ölçüldü → "Altyazı ve kim konuşuyor: ölçüm ve karar". Kullanıcı planı sadeleştirdi: altyazı yalnız YouTube'dan, kişi ayırma yok. Uygulandı (`3b548c7`) → "Altyazı (uygulanan, 2026-10-16)".
**2026-10-27 (bulut ses işçisi):** ev PC'si kapalıyken sesi sunucudaki ayrı kap hazırlar (indirme ev tipi proxy, ayırma Replicate); yayında geçti → "Bulut ses işçisi (2026-10-27)".
**2026-11-09 (saklama, Güven ve Emircan):** ayrı ses deposu artık odalar arası kalıcı önbellek değil: hiçbir açık odada geçmeyen videonun sesi, altyazısı ve çevirileri bakımda silinir (`ses.py` `temizle`; [[KIO Değişmezler]] #33). Aşağıdaki "önbellek" ve "disk kotası" satırları bu tarihten önceki tasarım.
**2026-11-04:** orijinal vokal varsayılan %100 (kart ve mp3), 🎤 🎵 tıklanır, ses yazılarında YouTube yok (`e21600b`, sunucuda). Aynı gün altyazı: YouTube altyazısı ve LRCLIB yoksa Whisper, Latin harfleri, kişiye özel dil, kendi çevirimiz (`ab365eb`, `0bf5998`, sunucuda) → "Altyazıda dil seçimi, çeviri ve Whisper yedeği (uygulandı, 2026-11-04)".
Dublaj modu Güven'in alanı: değişiklik [[LogKareoke]]'de; Güven'e haber verilir.
Proje: [[KaraokeIO]] · kararın özeti [[KIO Karar Günlüğü]] · yol haritası [[KIO Plan]] (madde 10).

> [!important] Ana fikir
> **Görüntü ile ses ayrı.** Video YouTube'un gömülü oynatıcısında **sessiz** oynar (indirilmez). Aynı videonun sesi ayrıca indirilir, demucs ile **vokal** ve **vokalsiz müzik** olarak ikiye ayrılır; telefon bu ikisini Web Audio ile kendisi çalar.
> **YouTube'dan indiren makine ile vokali ayıran makine ayrıdır.** Asıl darboğaz ayırma değil, YouTube'un veri merkezinden indirmeyi engellemesi.

## Elimizdeki dört şey

| # | Ne | Nereden | Telefonda |
|---|---|---|---|
| 1 | Video (görüntü) | YouTube IFrame, inmez | Hep `mute()`, yalnız görüntü |
| 2 | Orijinal ses | yt-dlp, yalnız ses akışı (`-f bestaudio`, 4 dk ≈ 4 MB, 5–20 sn) | Gitmez; ayırmanın girdisi |
| 3 | Vokalsiz müzik | demucs `--two-stems=vocals` | Varsayılan %100. 🎵: tıkla %0, tekrar tıkla eski düzey, sürgü %0–150 (2026-11-04; önce "Müziği kapat / Müziği aç", 2026-10-16). Ayrı gain düğümü, ~10 ms'de geçiş |
| 4 | Yalnız vokal | demucs | **Varsayılan %100** (2026-11-04, Emircan; 2026-10-15'ten beri kapalıydı: "adamın sesi geliyor halen"). Düzey = kişisel 🎤 × kart. Bölüm dışında çalar (3 + 4 ≈ orijinal), seslendirilen bölümde 20–50 ms'de 0'a iner, kayıt 3'ün üstüne gelir. Karaoke düzeni için kart %0'a çekilir |

- Ses ve görüntü aynı video kimliğinden geldiği için zaman çizelgesi aynıdır; gerekirse sabit birkaç on ms fark bir kez ölçülür.
- Ses hazır değilken (ilk 30–90 sn) video kendi sesiyle oynar (bugünkü Dublaj); hazır olunca kendiliğinden ayrı sese geçilir. Video sesine geri dönme düğmesi yok (2026-10-16'da "Video sesine geç / Ayrı sese geç" kalktı).
- **Video altındaki 🎤 🎵 (2026-11-04, Emircan):** tıkla %0, tekrar tıkla eski düzey (Çekim'de düzey saklanır; sayfa yenilenince %0'dan dönüş %100). Üstüne gelince (telefonda dokununca, dokunuş aynı zamanda keser) sürgü açılır. Hype ve İndirme'de kişisel düzey o aşama için, aşama değişince %100'den başlar. Bir alttaki satırdaki düğme yazıları eskidir.
- **Video altındaki satır (2026-10-16, Emircan):** ses hazırken bilgi yazısı yok, yalnız iki düğme: "Orijinal vokali aç / Vokali kapat" ve "Müziği kapat / Müziği aç". Durum yazısı yalnız ses hazır değilken (sırada, hazırlanıyor, hata, yükleniyor / yüklenemedi, ayrı ses yok).

## Neden sesi ev internetinden indiriyoruz

| Yer | Neden olmaz / olur |
|---|---|
| Telefonun tarayıcısı | Gömülü oynatıcının sesine ve YouTube ses dosyasına başka kökenden erişilemez |
| Sunucu (OVH VPS) | YouTube veri merkezi IP'lerini "bot musun" diye engelliyor; PO token aracı (bgutil) veri merkezinde ayrıca çerez istiyor (hesap riski). Sunucu IP'si sunucudaki öteki projelerle paylaşılıyor: **sunucunun kendi IP'sinden yt-dlp denenmez** (2026-10-27 ölçümü: düz 1/3, PO token 1/10). Sunucudaki bulut işçisi yalnız ev tipi proxy'den indirir (aşağıda) |
| Ev interneti | Sıradan kullanıcı gibi görünür, çalışır (JS motoru Deno/Node + `yt-dlp-ejs` şart, yoksa 403) |

Ev PC'sinin buradaki asıl rolü GPU değil, **ev IP'si**.

## Akış

```mermaid
flowchart LR
  L[Link yapıştırılır] --> V{VPS: video kimliği\nönbellekte mi?}
  V -- evet --> P[Telefon: video sessiz +\nvokal ve müzik Web Audio]
  V -- hayır --> Q[VPS: SQLite kuyruğu]
  Q --> W[Ev işçisi: yt-dlp yalnız ses]
  W --> D[demucs: vokal + müzik, AAC]
  D --> U[VPS'e yükleme]
  U --> P
```

## Aşamalar

| Aşama | Ses nerede iner | Ayırma nerede | Not |
|---|---|---|---|
| **0. iPhone deneyi** | — | — | Mimariyi doğrular (aşağıda). Önce bu |
| **1. Başlangıç (MVP)** | İşçiyi en son başlatanın PC'si (şimdilik sınamalar Emircan'ın RTX 4050'sinde) | Aynı PC'nin GPU'su, `htdemucs` | Fatura yok. İşçi yoksa bugünkü Dublaj'a düşer. Devralma aşağıda |
| **2. Sonra** | Evde 7/24 açık küçük cihaz (Pi 4/5 64-bit ya da eski laptop) ya da PC | Bulut GPU (Modal), PC kapalıyken | Yalnız ayırma buluta gider; indirme evde kalır. **2026-10-27'de başka yoldan yapıldı:** indirme ev tipi proxy, ayırma Replicate, işçi sunucuda (aşağıda) |

**MVP'nin parçaları:**
- **VPS:** SQLite iş kuyruğu (tek komutla iş alma, 60 sn kiralama + kalp atışı), önbellek anahtarı `videoId + model`, aynı anda gelen aynı link tek işe abone olur. Yüklemeyi diske akıtır, en fazla 30 MB, `ffprobe` ile gerçekten ses mi diye bakar, dosya adını kendisi verir. Dosyaları Caddy sunar. Disk kotası 3–5 GB, en eski kullanılan silinir.
- **Ev işçisi:** dışa bağlanır (long poll; port açılmaz), işçi başına ayrı belirteç. `yt-dlp -f bestaudio` → `htdemucs --two-stems=vocals --shifts 0` (model bellekte sıcak) → AAC (m4a ~128 kbps) → yükleme. Hedef: 4 dk şarkı için toplam 45–90 sn (GPU süresi ölçülmedi). yt-dlp'yi kendi günceller, günlük iş sınırı (ev IP'si işaretlenirse ailenin YouTube'u da etkilenir).
- **Telefon:** iframe hep `mute()`; iki parça Web Audio'da; `navigator.audioSession.type = 'playback'`; mikrofon odaya girişte bir kez açılır; kayıtta kulaklık uyarısı.

**Sonraya kalanlar:** ikinci işçi (Emircan'ın RTX 4050'si); arkada `htdemucs_ft` ile kaliteyi yükseltme; sözlerin daha doğru zamanı (zorlamalı hizalama, LRCLIB; 2026-10-16'da ölçüldü, şimdilik yapılmadı → "Altyazı ve kim konuşuyor" bölümü; YouTube altyazısı uygulandı → "Altyazı (uygulanan, 2026-10-16)"); film/meme için diyalog ayırma modu; Pi + Modal (ancak "işçi yok" oranı ölçülüp yüksek çıkarsa).

## Devralma (kim hazırlar)

Karar 2026-10-15 (Emircan): "pc güveninki olmasın, oturumu kim açtıysa o an ona geçsin, devralma ayarı getir"; seçenekten: **işçiyi en son başlatan devralır**.

| Olay | Sonuç |
|---|---|
| Bir işçi başlar | Aktif olur, işler ona gelir. Odaya "Ses işçisi bağlandı: Ad" |
| Başka PC'de işçi başlar | **O devralır**; öteki beklemeye düşer (iş almaz, elindekini bitirir). Odaya "Sesi artık Ad hazırlıyor" |
| Aktif Ctrl+C ile kapanır | Beklemedeki hemen devralır |
| Aktif sessizce düşer | 90 sn sonra beklemedeki devralır (iş sürerken işçi 20 sn'de bir nabız yollar) |
| `--yedek` ile başlayan işçi | Devralmaz; yalnız başka işçi yokken aktif |

- **Ölçüm (2026-10-15, Emircan'ın RTX 4050'si, htdemucs):** 4 dk şarkı indirme 5 sn + ayırma 18 sn + AAC 7 sn = **30 sn** (+ yükleme ~10 MB); 20 sn'lik video uçtan uca 32 sn (ilk sefer). Hedef (<1–2 dk) tutuyor.
- İşçi adı odada görünür (`--ad`, varsayılan Windows kullanıcı adının ilk sözcüğü). Durum satırı: "Ses sırada, hazırlayan: Emircan…", "Ses hazırlanıyor / işleniyor / kuruluyor (Emircan)…" (indirme / ayırma / yükleme; 2026-11-04'ten beri aşama yazılarında YouTube geçmez).
- Kod: `kio/modes/dublaj/ses.py` (`isci_gor`, `aktif`, `cikis`), `server.py` (`isci_bak`, `/isci/cikis`), `tools/ses_iscisi.py` (`--ad`, `--yedek`, nabız).

## Bulut ses işçisi (2026-10-27)

Kullanıcı ev PC'sini 7/24 açık bırakamıyor ("ben pc yi sürekli açık bırakamıyorum ... 7/24 açık kalan server' im yok"). Tartışma ve ölçümler: [[KIO Fikir İstasyonu]] → "Ses işçisi ev PC'si kapalıyken". Kod `21a8abb`, `369872a`.

| Parça | Ne |
|---|---|
| Kap | `karaokeio-isci` (`deploy/oyun/Dockerfile.isci`: `python:3.11-slim` + ffmpeg + yt-dlp + yt-dlp-ejs + deno 2.9.1 + Latin harfleri için pypinyin, cutlet, unidic-lite, korean-romanizer (2026-11-04; kalıp 1.34 GB, unidic-lite ~250 MB); torch / demucs yok). Aynı `docker-compose.yml`'de, `mem_limit 512m`, yalnız iç ağ `ic` (öteki projenin ağına girmez); oyuna `http://karaokeio-oyun:8080`. Kod oyunla aynı `app/` (salt okunur) |
| Komut | Açılışta `pip install -U yt-dlp yt-dlp-ejs`, sonra `tools/ses_iscisi.py --ad Bulut --yedek --ayirici replicate --proxy --proxy-portlar 10000-20000` |
| Devralma | `--yedek`: ev PC'sindeki işçi açıkken iş ona gider (bedava); yalnız başka işçi yokken Bulut alır |
| İndirme | DataImpulse ev tipi proxy, her iş kendi sticky portu (`gw.dataimpulse.com:10000–20000`, bilgi + altyazı + indirme aynı IP). Proxy yt-dlp'ye **komut satırında değil** alt sürecin `HTTP(S)_PROXY` ortamında verilir (Hata #26); işçinin kendi istekleri (sunucu, Replicate, LRCLIB) proxy'siz. Bilgi (`-J`) bir kez çıkarılır, iş klasöründe `bilgi.json`; altyazı ve indirme `--load-info-json` ile onu kullanır (olmazsa eski yol: baştan çıkarma, indirmede varsayılan / `mweb` / `web_music`; `9acd53e`, Hata #30). Bilgi alınamazsa ya da sticky proxy'de 60 sn'yi (`BILGI_SURE`) aşarsa başka port, en çok 3 deneme (evde sınır yok) |
| Ayırma | Replicate `cjwbw/demucs` sabit sürüm (`htdemucs`, `stem=vocals`, FLAC); yüklenen dosya sonra silinir. İsteklerde User-Agent şart (Hata #27). Modal'a geçilmedi: kalite evdekiyle aynı |
| Gizli dosyalar | Sunucuda `/opt/karaokeio/isci/` (700; `.kio_isci_token`, `.kio_proxy`, `.kio_replicate`, 2026-11-04'ten beri `.kio_deepseek` 600) → kapta `/gizli` (`HOME`). `.env`'de değil: `gonder.py --cal` `.env`'i baştan yazar. Koymak / yenilemek: `gonder.py --isci-gizli` (Emircan'ın PC'sindeki `~\.kio_proxy`, `~\.kio_replicate`, varsa `~\.kio_deepseek`; içerik okunmadan kopyalanır; belirteç `songs/_dublaj/isci_token`'dan). Değerler notlara / depoya / günlüğe girmez |
| Gönderim | `gonder.py` kodla birlikte `tools/ses_iscisi.py` ve `Dockerfile.isci`'yi de yollar; `docker compose up -d --build` + `restart` (iki kap da yeni kodla) |
| Günlük / durdurma | `docker compose logs -f karaokeio-isci`; `docker compose stop karaokeio-isci` (ses yine ev PC'sindeki işçiyle çalışır) → `deploy/oyun/README.md` |

- **Ölçüm (yayında, 2026-10-27, ev işçisi kapalı):** `dQw4w9WgXcQ` 120 sn uçtan uca (19 sn GPU), `9bZkp7q19f0` 85 sn (22 sn GPU; ilk port bilgi alamadı, ikincisi geçti). Kap boşta 13 MB, işte ~110 MB bellek.
- **Maliyet:** şarkı başı ~0.005 $ ayırma + ~4–5 MB proxy (~0.005 $). Fatura riski artık Replicate ve proxy'de. Koddaki sınırlar: video en çok 10 dk (`ses_iscisi.py` `EN_UZUN = 600`), saatte en çok 30 yeni iş, en çok 10 bekleyen iş (`ses.py` `SAATTE_EN_COK`, `EN_COK_SIRA`); günlük bulut iş sınırı yok.
- **Süre dağılımı:** bilgi 4–6 sn, indirme 5–10 sn, Replicate uçtan uca 67–122 sn (GPU 19–26 sn; geri kalanı ~40 MB FLAC yükleme, sıra / model yükleme, 2 × ~45 MB FLAC indirme). Evde ~30 sn.
- **Aşama süreleri günlükte (`c7d2809`):** `hazır: <vid> (N sn: bilgi · altyazı · indirme · ayırma · kodlama + yükleme)`; Replicate satırı `hazırlık · yükleme (MB) · ayırma (sıra, GPU) · indirme (MB)` (sıra = `created_at` → `started_at`, model yükleme dahil). Bakmak: `docker compose logs karaokeio-isci`.
- **mp3 çıktı denendi, geçilmedi (2026-10-27, `60ItHLz5WEA`, 213 sn):** FLAC yolu: yükleme 8 sn (45 MB), ayırma 64 sn (sıra 41 + GPU 21; model sıcakken sıra 0, ayırma 20), indirme 4 sn (81 MB), m4a 14 sn. Replicate `output_format` mp3 (320k): indirme 2 sn (17 MB) ama **+25.06 ms geç** (kodlayıcı gecikmesi temizlenmiyor; FLAC 0.00 ms), faturalanan GPU 66 sn (~3 kat; kodlamayı Replicate yapıp faturalıyor), SNR ~1.5–2 dB düşük. Kazanç en çok ~10 sn → FLAC kalır ([[KIO Karar Günlüğü]]). Asıl süre soğuk başlangıç (~41 sn; kalkması için sürekli açık ücretli dağıtım gerekir, önerilmiyor) ve iki m4a'nın sırayla kodlanması (13–14 sn; paralel kodlama ~7 sn kazandırır, senkron / kalite değişmez: öneri, yapılmadı).
- **LRCLIB yeterlilik denetimi (`bf07ded`):** az satırlı LRCLIB sonucu reddedilmiyordu (`dQw4w9WgXcQ`: tek satır `{"t": "probe"}` altyazı diye yazıldı). Artık `lrc_yeterli()`: en az 8 sözlü satır, ilk satırdan sonuncuya şarkının en az %40'ı; değilse YouTube altyazısı ([[KIO Hata Günlüğü]] #29). Ev işçisi için de geçerli.
- **Yavaş proxy IP'si (2026-10-27, `9acd53e`):** Emircan'ın odasında 37 sn'lik `DtWQGXjhy78` 483 sn sürdü (bilgi 128 · altyazı 113 · indirme 168 · ayırma 70 (sıra 59, GPU 4) · kodlama + yükleme 5; aşama süresi satırı canlıda böylece doğrulandı). Üç yt-dlp çağrısının her biri sayfa + ~2 MB player + deno JS çözümünü baştan alıyordu; yavaş IP'de çağrı başı ~100 sn. Artık bilgi bir kez, sonra `--load-info-json`; bilgiye 60 sn sınır. Yerelde proxy ile aynı video bilgi 11 · altyazı 3 · indirme 8 sn. **Canlıda doğrulandı** (düzeltmeden sonraki ilk iş `CYXJYQZ3FX0`, 165 sn: bilgi 8 · altyazı 1 · indirme 1 · ayırma 152 (sıra 142, GPU 3) · kodlama + yükleme 3 → YouTube tarafı 409 → 10 sn; kalan süre Replicate soğuk başlangıcı) → [[KIO Hata Günlüğü]] #30.
- **Replicate ısıtma (2026-10-27, `6a565ff`, `7cbb8b2`):** soğuk başlangıç bugün sıra 41, 59, 142 sn. `isitici()` iş parçacığı (yalnız `--ayirici replicate`): 30 sn'de bir bakar; `/dublaj/durum`'da bağlı oyuncu varsa (2026-10-27'den beri etkin oyuncu, aşağıda) ve Replicate son `ISIT_ARALIK = 120` sn'de kullanılmadıysa (`SON_REPLICATE`, gerçek işler de günceller) 1 sn, mono, 22.05 kHz çok kısık gürültüyü (data URI ~58 KB) aynı model / sürümle ayırtır. Oda yokken ısıtma yok; hata işi bozmaz. Günlük: `ısıtma: <durum> · sıra N sn · GPU N sn`.
  - Aralık: 240 sn'de sıra 31 (soğuk), 0, 0, 86 (kapanmış) → sınırda; 120 sn'de 0, 1, 68, 0 → model bazen 2 dk içinde de kapanıyor. Isıtma çoğu zaman sıcak tutar, garanti değil.
  - Maliyet: ısıtma başı faturalanan GPU ~0.9–1 sn (~0.0002 $); oda açıkken saatte ~30 ısıtma ≈ 0.7 sent.
  - Canlı iş ısıtmayla: `B2BrCApoUCI` (~1.5 dk, 15 MB FLAC) 44 sn = bilgi 10 · altyazı 2 · indirme 4 · ayırma 20 (sıra 4, GPU 9) · kodlama + yükleme 9 (sabah 37 sn'lik video 483 sn'ydi).
  - Soğuk başlangıç tamamen ancak sürekli açık (ücretli) Replicate dağıtımıyla kalkar: önerilmedi ([[KIO Karar Günlüğü]]).
  - **Yalnız etkin oyuncu varken (2026-10-27, `03505db`):** `isitici()` artık `/dublaj/durum`'un `etkin`'ine bakar (alan yoksa, eski sunucuda, `oyuncu`). `etkin` = bağlı ve son `ETKIN_SURE = 1200` sn'de (20 dk; `KIO_ETKIN_SURE`) sayfaya dokunmuş oyuncu sayısı. Sayfa `pointerdown` / `keydown` / `touchstart` / `wheel`'de en çok dakikada bir WS `etkin` yollar (kopukken gitmez; saat eşitleme ping'i sayılmaz); `hello` da zamanı yazar. Oda kapanmaz, kimse atılmaz: yalnız ısıtma durur (Emircan: "Odayı kapatma, yalnız ısıtmayı durdur", [[KIO Karar Günlüğü]]). Replicate'te açılış ve boşta bekleme bedava; ısıtma başı ~1 sn GPU (~0.02 sent).

## Senkron

| Mod | Ana saat | Video takılırsa (reklam, tampon) |
|---|---|---|
| Karaoke | Ses (oda saati → `AudioContext`) | Ses devam eder; video ~300 ms'den fazla kayarsa sesin olduğu yere `seekTo` |
| Dublaj | Video | Ses de durur; video yeniden oynamaya başlayınca yeni bağlantı noktası. Dudak senkronu bozulmasın |

- YouTube oynatma hızı yalnız 0,25'lik basamaklarla değişiyor (doğrulanmadı) → ince hız ayarı yok, kayma `seekTo` ile düzeltilir.
- Müzik videolarının çoğunda ön reklam var; gömülü oynatıcıda kapatılamaz. Ortak geri sayım video gerçekten "oynuyor" durumuna geçince başlar.
- Cihaz gecikmesi: Bluetooth kulaklık 150–300 ms ekler; cihaz başına bir dokunuşla ayar adımı gerekecek (bugün elle ± ms).

## Fatura ve kötüye kullanım

- MVP'de (yalnız ev GPU'su) fatura yok.
- Bulut işçisinde (2026-10-27) risk Replicate + proxy'de (şarkı başı ~0.01 $ toplam). Önceki tahmin Modal içindi: site şifresiz, biri art arda link yapıştırırsa her biri bulutta GPU çalıştırır. Bir iş ~45 sn GPU ≈ 1 sent; Modal'ın ücretsiz planı ayda $30 kredi (2026-10-15).
- Önlemler: önbellek; video en çok 10 dk (üst veride denetlenir, 2 saatlik video baştan reddedilir); oda başına 10 dk'da 3 iş, IP başına saatte 10 iş; günlük bulut iş sınırı; mümkünse Modal'a kart takmamak (kartsız çalışıp çalışmadığı doğrulanacak).
- Gömülmesi yasak, yaş ya da bölge kısıtlı videolar (IFrame 101/150 hatası) kuyruğa alınmadan elenir.

## Bilinen riskler (doğrulanacak)

| Risk | Durum |
|---|---|
| iOS'ta `setVolume` / `video.volume` çalışmıyor, yalnız `mute()` | WebKit bilerek yok sayıyor (r171259). **Bugünkü Dublaj'ın "%12'ye kıs"ı iPhone'da büyük olasılıkla etkisiz** ([[KIO Plan]] madde 9). Gerçek cihazda bakılacak |
| iOS Web Audio sessiz anahtarda susuyor | `audioSession.type = 'playback'` ile çözülür (Safari 16.4+) |
| Mikrofon açılınca ses ahizeye gidiyor ya da kısılıyor | iOS ses oturumu play-and-record'a geçiyor. **En büyük risk**; Aşama 0'da ölçülür |
| iOS'ta Opus çözümü belirsiz | AAC (m4a) kullanılır |
| Kayda hoparlör sesi sızar (`echoCancellation:false`) | Kulaklık uyarısı |
| Ayrılmış parçaların toplamı orijinalle birebir değil | Bölüm dışında hafif yapay ses duyulabilir; filmde ortam sesi vokalle birlikte kapanabilir |

## Aşama 0: iPhone deneyi

Ayrı ses Dublaj'a girdiği için deneme doğrudan `/dublaj/`'da yapılır (ayrı deneme sayfası gerekmedi): sesi hazır bir videoda ayrı ses dinlenir (🎤 ve 🎵 ile parçalar ayrı ayrı duyulur), kendi bölümünü kaydederken mikrofon açılır. Video sesiyle karşılaştırma düğmesi ("Video sesine geç") 2026-10-16'da kalktı; video sesi ancak ayrı ses hazır olmadan önce duyulur.
Bakılacaklar: `setVolume` ile `mute()` farkı; hoparlörde ve kulaklıkta ses; sessiz anahtar açık/kapalı; mikrofon açılınca ses düzeyi ve hangi çıkıştan geldiği; video ile sesin uyumu.
Sonuçlar bu nota ve [[LogKareoke]]'ye yazılır.

## Altyazı (uygulanan, 2026-10-16)

Karar (Emircan, aynen): "1- sanırım youtube subtitle ile devam edilir yoksa kısa sürede çalışmayacak bu biraz ağır oluyor gibi
2- kişi ayırmayı yapmayayı insanlar videodan kendileri belirler çok sakat iş ses ayırma işi
3- Subtitle aç kapa düğmesi ekleyelim youtube subtitle' sini bizim siteye uygun hale getirip ekranda çıkartalım
4- Müzik videolarında lyric' leri sitenin sol tarafına aktaralım ve işaretlediğim yer aynı zamanda sol tarafta boyansın" → [[KIO Karar Günlüğü]].
Kod `3b548c7` (Emircan; Dublaj Güven'in modu, Güven'e haber verilir). Zorlamalı hizalama, Whisper, ECAPA / kim konuşuyor, A0 veri modeli **şimdilik yok**. (2026-11-04: Whisper yedek olarak geldi, satırlara `o` ve `kaynak: "whisper"` eklendi, aşağıdaki bölüm; öteki üçü yine yok.)

```mermaid
flowchart LR
  I["İşçi: yt-dlp -J<br/>süre, kategori, altyazı izleri"] --> S{iz_sec}
  S -- var --> J["json3 indir → altyazi.py<br/>satırlar + kayma düzeltmesi"]
  S -- yok --> Y["yok: true"]
  J --> U["POST isci/altyazi/video"]
  Y --> U
  U --> V["VPS: ses/video/altyazi.json<br/>altyazilar.json durum"]
  V --> T["Telefon: ses.altyazi = var<br/>GET ses/video/altyazi.json"]
```

| Parça | Ne yapar |
|---|---|
| `kio/modes/dublaj/altyazi.py` (yeni) | yt-dlp `json3` → `altyazi.json`: `{"v": 1, "kaynak": "youtube_auto" \| "youtube_elle", "dil", "muzik", "satirlar": [{"s", "e", "t", "k": [[t, kelime]]}]}`. İşçi bu dosyayı mod paketini yüklemeden doğrudan okur |
| Satırlar (otomatik altyazı) | Kelime zamanından: kelimeler arası 0.9 sn + kelime süresi boşluk, cümle sonu (`.?!…`), 42 harf ya da 7 sn → yeni satır. Satır sonu = son kelime + süresi + 0.3 sn, sonraki satırı aşmaz |
| Satırlar (yükleyici altyazısı) | Olay zamanı aynen (`tStartMs`, `dDurationMs`); kelime zamanı yok, `k` yok |
| Etiketler | `[Müzik]`, `[Kahkaha]`, `[ __ ]` gibi köşeli parantezli parçalar atılır |
| **Kayma düzeltmesi** | YouTube duraklamadan önceki kelimeyi sonrakinden tam 1.00 sn önceye koyuyor (ölçüm aşağıda). Sonrakinden 1.00 sn (±0.015) önce duran ve öncekinden > 0.8 sn uzak kelime, önceki kelimenin hemen arkasına alınır (kelime süresi 0.25 + 0.05 × harf, en çok 0.9 sn) |
| İz seçimi (`iz_sec`) | Önce yükleyicinin orijinal dildeki altyazısı (orijinal dil = otomatik izlerdeki `xx-orig`, yoksa `language`; sonra tr, en), yoksa otomatik `xx-orig`. Çeviri izleri istenmez (429 riski) |
| Sunucu doğrulaması (`dogrula`) | En çok 5000 satır, satır 300 harf, satır başına 80 kelime; zaman 0–36000 sn ve `s ≤ e`; bozuksa 400 |
| İşçi (`tools/ses_iscisi.py`) | Video bilgisi tek `yt-dlp -J` (süre sınırı, kategoriler, izler). Altyazı **sesten önce** çekilip yüklenir; yoksa ya da çekilemezse `{"yok": true, "neden": …}`, ses işi sürer. Müzik = YouTube kategorisi "Music". İş türü `"is": "altyazi"` gelirse yalnız altyazı |
| VPS (`ses.py`, `server.py`) | Altyazı durumu ses durumundan ayrı: `_dublaj/ses/altyazilar.json` (var / yok / istendi / isleniyor), dosya `_dublaj/ses/<video>/altyazi.json`. Ses hazır ama altyazısı hiç sorulmamış video açılınca yalnız altyazı işi sıraya girer; ses işleri önce verilir, altyazı işinin kirası 120 sn. Uçlar: `POST isci/altyazi/<video>` (belirteçli, ≤ 2 MB), `GET ses/<video>/altyazi.json` (uzun önbellek; telefon `?v=<av>` ile ister; **2026-11-23'ten beri yalnız `/o/<KOD>/ses/...` altından ve odanın videosuysa, önbellek `private` 1 gün; işçi belirteçle `isci/ses/<video>/...`**, [[KIO Değişmezler]] #35). Odaya `ses.altyazi` (durum) + `ses.av` (sürüm) |
| Telefon (`static/index.html`) | Video altında altyazı katmanı (beyaz kalın yazı, koyu yarı saydam zemin). "Altyazıyı kapat / aç" ses düğmelerinin yanında, cihaz başına (`kio-dub-altyazi`, varsayılan açık). Bizim altyazı varken YouTube'un kendi altyazısı kapatılır (`unloadModule('captions' / 'cc')`, `cc_load_policy: 0`); yoksa YouTube'unki yedek kalır. Kendi kaydında altyazı katmanı gizlenir, yerine replik: bölümdeki satır "Sıra sende!" altında büyük (önce ilk satır, sonra o an söylenecek olan) |
| Müzik videosu: "Şarkı sözleri" paneli | Yalnız müzik videosunda (`muzik`), solda oyuncular kartının altında. `59523a0`'dan beri YouTube Music'teki "Şarkı sözleri" gibi düz metin: yapışkan "Şarkı sözleri" başlığı, satırlar arası > 2.5 sn ara = yeni kıta (boşluk); geniş ekranda sol sütun 300 px (`.room.sozlu`), 980 px altında tek sütun, panel en çok 50vh (geniş ekranda 72vh). Çalan satır kalın ve sarı zeminli, yalnız panel kayar; bölümle örtüşen satır (örtüşme ≥ satırın %40'ı ya da 0.6 sn, hangisi küçükse) bölüm sahibinin renginde (`.bolum`); satıra dokununca oda o satırın 0.3 sn öncesine sarar |

**Kayma düzeltmesinin ölçümü** (Güldür Güldür `oH4QI5go_kg`, zorlamalı hizalamaya göre): en büyük kayma 16.2 → 3.8 sn, p95 1.26 → 0.28 sn, > 1 sn kayan kelime 20 → 6; "çoğaltıyorum" 71.2 → 59.97 sn, "uzatabilirim?" 186.2 → 170.26 sn (kulakla 59.6 / 169.8). `altyazi.py`'nin açıklamasında p95 "0.33" yazıyor; iki ölçüm arasındaki fark doğrulanmadı.
**Sınama:** `tools/test_altyazi.py` (ağsız) ve `tools/test_dublaj.py` altyazı adımı GEÇTİ (yerel) → [[KIO Test ve Doğrulama]].
**Sınanmadı:** gerçek YouTube altyazısı yayında uçtan uca; gerçek telefonda katman ve panel; yükleyici altyazılı ve altyazısız video; Latin dışı alfabeli altyazı (dönüştürme yok; 2026-11-04'te geldi, aşağıda).

## Altyazıda dil seçimi, çeviri ve Whisper yedeği (uygulandı, 2026-11-04)

Emircan (aynen): "Diğer dillerde altyazı seçeneği eklenicek (altyazı olmayan yerlerde whisper çalıştırılacak), (Latinceye önem ver.)". Kod `ab365eb`, `0bf5998`, sunucuda. Karar [[KIO Karar Günlüğü]], yol haritası [[KIO Plan]] madde 20. İlk plandan iki fark: dil seçimi YouTube'un dilleriyle olamadı (ölçüm aşağıda), bu yüzden "Önce yalnız orijinal dil" de değişti, çeviri kendimizin.

```mermaid
flowchart LR
  L{"Müzikse LRCLIB<br/>yoksa YouTube altyazısı"} -- var --> Y["latinle → POST altyazi"]
  L -- yok --> S["Ses hazır olunca<br/>vokalde 3 sn+ ses var mı"]
  S -- evet --> W["Whisper → whisper_cevir"]
  W --> Y
  Y --> V["altyazi.json"]
  V --> C{"Oyuncu dil seçti<br/>çeviri var mı"}
  C -- hayır --> D["İşçi: DeepSeek, 40'lık parti<br/>altyazi.dil.json"]
  C -- evet --> T["Yalnız o cihazda gösterilir"]
  D --> T
```

| Parça | Ne yapar |
|---|---|
| Whisper ne zaman (`ses_iscisi.py` `whisper_altyazi`) | Yalnız YouTube altyazısı ve LRCLIB yoksa, ses hazır olduktan sonra (oda beklemez, altyazı arkadan gelir). Sesi önceden hazır videoda (yalnız altyazı işi) vokal sunucudan alınır. Vokalde 3 sn'den (`SESLI_EN_AZ`) az ses varsa çalışmaz: enstrümantalde uydurur, para da gider. Olmazsa altyazı `yok` kalır, iş bozulmaz |
| Whisper nerede | Bulutta Replicate `openai/whisper` (sürüm sabit `80996966…`, `condition_on_previous_text` kapalı; yüklenen dosya sonra silinir). Evde faster-whisper varsa o (large-v3, ses diziyle: [[KIO Hata Günlüğü]] #23), yoksa anahtar dosyası varsa Replicate |
| `altyazi.py` `whisper_cevir` | `sesli_araliklar` (ffmpeg silencedetect -38 dB, 0.4 sn) ile satır ses olan yere kırpılır; satır birkaç bloğa yayılınca metnin sığdığı (harf başına 0.12 sn) son bloklardan başlar (Rick Astley 0.0 → 18.77); sessizdeki satır atılır; satır en çok 10 sn; `avg_logprob` < -1.2 ve `compression_ratio` > 4 elenir. Kaynak `"whisper"` |
| Latin harfleri (`latinle`, `altyazi.py` `yazi_dili`) | Yazıya bakar, dil etiketine değil (YouTube etiketi yanlış olabiliyor, LRCLIB'de hiç yok); Latin çoğunlukta dokunmaz. Latin dışıysa `t` Latin, `o` asıl yazı (`dogrula` korur), satırın `k`sı düşer. `kio/romanize.py`: zh pypinyin, ja cutlet, ko korean-romanizer, ru tablo, ar yalnız tablo (kısa ünlüler yazılmadığı için kaba). Kütüphane yoksa asıl yazı kalır. LRCLIB, YouTube, Whisper ve çeviri çıktısının hepsine uygulanır. Önceden kaydedilmiş altyazılar kendiliğinden Latinleşmez (ör. Gangnam LRCLIB), yalnız yeni gelenler |
| Sayfa: yazı | Çark → Bu cihaz → 🔤 Altyazı yazısı Latin / Orijinal (`kio-dub-yazi`, varsayılan Latin; yalnız `o` varsa görünür); altyazıda, sözlerde, kayıttaki replikte geçerli |
| Sayfa: dil | 💬 yanında menü: Orijinal + 18 dil (bu cihaz, `kio-dub-altdil`, varsayılan Orijinal). Çeviri hazırsa o, değilse asıl altyazı; "Altyazı çevriliyor…" / "Altyazı çevrilemedi, asıl dili gösteriliyor". Seçilen dil altyazının kendi diliyse çeviri istenmez |
| Sunucu (`ses.py`, `server.py`) | WS `altyazi_dil` → `ceviri_iste`: `CEVIRI_DILLER` 18 dil, `CEVIRI_SAATTE` 60, çevrilemeyen `CEVIRI_TEKRAR` 10 dk sonra yeniden, kira `CEVIRI_KIRA` 300 sn. Durum `_dublaj/ses/ceviriler.json` (`video\|dil`), dosya `_dublaj/ses/<video>/altyazi.<dil>.json`, uç `GET ses/<video>/altyazi.<dil>.json` (2026-11-23'ten beri yalnız oda koduyla, #35; işçi çevireceği asıl altyazıyı belirteçle `isci/ses/<video>/altyazi.json`'dan alır), yükleme `POST isci/altyazi/<video>?dil=<dil>`; odaya `ses.ceviri`. Hazır çeviri ikinci kişiye para harcatmaz. Asıl altyazı değişince çeviriler silinir |
| İş dağıtımı | Çeviri işi yalnız `X-Isci-Ceviri: 1` olan işçiye (anahtarı olan; beklemede de olsa, çünkü ev işçisinde anahtar olmayabilir); ses ve altyazı işi önce verilir; `isci/is` yanıtı `{"is": "ceviri", "dil": …}`. Eski kodlu ev işçisi başlık yollamaz, çeviri işi almaz, sorun çıkmaz |
| Çeviri (`ceviri_satirlar`, `ceviri_isi`) | DeepSeek (`kio/llm.py`, `deepseek-flash`), 40 satırlık parti; satır sayısı tutmazsa parça ikiye bölünüp yeniden denenir; tek satır bozuksa asıl metin kalır; zamanlar asıl altyazıdan ([[KIO Değişmezler]] #4). Kaynak satır `o` varsa asıl yazıdan çevrilir. Latin dışı hedefte (ör. Rusça) yine `latinle`. Anahtar `DEEPSEEK_API_KEY` ya da `~/.kio_deepseek` |

**Sınama:** `tools/test_ceviri.py` ve `tools/test_altyazi.py` GEÇTİ → [[KIO Test ve Doğrulama]]. Yayında Claude deneme odasında Gangnam Style 59 satır → Türkçe 6 sn GEÇTİ ("커피 식기도 전에 원샷 때리는 사나이" → "Kahve soğumadan bir dikişte içen bir erkek"); 375 px'te menü sığıyor, sayfa taşmıyor.
**Sınanmadı:** Whisper'ın yayında gerçek altyazısız videoda uçtan uca işi (kapta `whisper_altyazi` gerçek vokalle geçti, yalnız siteye yazmadı); gerçek telefon; evde faster-whisper yolu çalıştırılmadı.
**Koddan, sınanmadı:** durumu bir kez `yok` kaydedilmiş videoda Whisper kendiliğinden çalışmaz (`ses.py` `iste` yalnız hiç sorulmamış videoya altyazı işi açar) → [[KIO Plan]] madde 15, altyazı yeniden isteme düğmesi.

### Ölçümler (2026-11-04)

| Konu | Ölçüm | Sonuç |
|---|---|---|
| YouTube çeviri izi sunucudan (işçi kalıbı, sticky proxy) | 5 videoda 5 dil, 25 denemenin 6'sı geçti, 19'u HTTP 429; geçenlerin 5'i videonun kendi / yükleyici altyazısı, YouTube çevirisinden yalnız 1 (Gangnam → de) | Sunucudan çekilemez |
| YouTube oynatıcısının kendi çevirisi (captions modülü, `setOption` track + `translationLanguage`; gerçek tarayıcıda 2 video) | Kendi dili görünüyor, 156 çeviri dili listeleniyor; çeviri seçince altyazı kayboluyor, seçim tutmuyor. Sebep bilinmiyor (oynatıcı istekleri görünmüyor), belgesiz özellik | Bırakıldı |
| DeepSeek `deepseek-flash`, 40 satırlık partiler | 149 satır 10 sn, 2024 + 1229 jeton, satır sayısı TUTMADI (model satır birleştirdi → bölerek yeniden deneme); 58 satır 5 sn; 59 satır 6 sn; 2.00 $ bakiye görünürde düşmedi | Kendi çevirimiz |
| Kap | Kalıp 1.34 GB (unidic-lite ~250 MB), kapta Whisper + Latin en yüksek bellek 89 MB (sınır 512), sunucuda 24 GB boş | Kalıp boyutu sorun değil |

Replicate `openai/whisper` (sürüm `80996966…`, T4, vokal parçasıyla):

| Video | Süre | İşlem | Maliyet | Sözcük benzerliği |
|---|---|---|---|---|
| Rick Astley | 3:33 | 49 sn | ~1 sent | %90 |
| Gangnam Style | 4:12 | 36 sn | ~0.6 sent | %51 |
| Güldür Güldür | 6:15 | 124 sn | ~2.6 sent | %83 |
| 37 sn'lik video | 0:37 | 22 sn | ~0.2 sent | %1 (bulgu: Türkçe video, YouTube etiketi en-US; sitedeki altyazı yanlış, Whisper doğru) |

- `no_speech_prob` vokal parçasında güvenilmez (doğru satırların 41/57'si yüksek): kullanılmaz.
- `compression_ratio` satırın değil pencerenin değeri: Whisper'ın 2.4 eşiği nakarattan 16 doğru satır atıyordu → 4.0 ([[KIO Hata Günlüğü]] #36).
- Yanlış etiket düzeltilmedi; "altyazı bazen olmuyor"un bir sebebi olabilir → [[KIO Hata Günlüğü]] "Açık / bilinen".

## Altyazı ve kim konuşuyor: ölçüm ve karar (2026-10-16)

> [!important] Kullanıcı kararıyla sadeleşti (2026-10-16)
> Bu bölüm ölçümdür. Uygulanan: yalnız YouTube altyazısı (yukarıda). Zorlamalı hizalama, Whisper ve ECAPA ile kim konuşuyor kullanıcı ağır bulduğu için **şimdilik yapılmadı**; ölçümler ileride dönülürse diye duruyor.

Kullanıcı (Emircan): "Altyazı Ekle seçeneği gelsin sistemimize". Soru: altyazı metni YouTube'dan mı Whisper'dan mı, zaman nereden, "hangi sesin nerde olacağı" (kim konuşuyor) nasıl bulunur. **Kod yok**, yalnız ölçüm (betikler oturumun geçici klasöründe, depoda değil). Tartışma: ChatGPT (Emircan'ın hesabı, "Sistem Tasarımı Tartışması") + iki bağımsız alt agent. Kullanıcı farkları ve replikleri iki dinleme sayfasında (claude.ai Artifact, yalnız Emircan'a açık: "Altyazı Hakem Masası", "Replik Kimin") tek tek dinleyip işaretledi.

**Deney videosu:** Güldür Güldür, "Sizi Dinlene Dinlene Çoğaltıyorum Hocam!" (YouTube `oH4QI5go_kg`, 6:15). Konuşma; 4:40'tan sonra bağırış / şive, 5:48.4'ten sonra outro şarkısı. Emircan'ın PC'si (RTX 4050).

### Metin: YouTube mu, Whisper mı

| Ölçüm | YouTube otomatik Türkçe altyazı | Whisper large-v3 |
|---|---|---|
| Nasıl alındı | yt-dlp `json3`: 516 parça, kelime başına başlangıç (`tStartMs + tOffsetMs`; belgelenmemiş biçim), `acAsrConf` hep 0 (güven yok), bir `[Kahkaha]` etiketi | Projenin ayarları (`tr`, kelime zamanı, `condition_on_previous_text=False`, `hallucination_silence_threshold=2.0`, ipucusuz). Orijinal ses 108 sn, vokal parçası 67 sn |
| Birebir aynı | 515 kelimenin 434'ü (%84) | |
| Kullanıcı hükmü (47 fark + 2 zaman örneği = 49) | **27 doğru** | **14 doğru** (+2 zaman örneğinde Whisper'ın zamanı doğru) |
| İkisi de yanlış / ikisi de olur | 5 / 1 (ör. YT "Eksi Ayköy", WH "eksi aykiyoyla", doğrusu "eksi IQ'yla") | |
| Metin puanı (100 kelimede doğru, yaklaşık) | **~93** (0–4:40 diyalog 98; 4:40–6:15 bağırış ~80) | ~88 (diyalog 94; bağırış ~80) |
| Zaman puanı | ~89 | **~99** |

- Kullanıcının 1:25 notu: "Timing yanlış olduğundan böyle gözüküyor burası".
- **Whisper'ın kelime güveni ters çalışıyor:** p 0.9–1.0'da 4 doğru / 7 yanlış ("sevebiliyorsun" p 0.99, yanlış); p < 0.5'te 5 doğru / 4 yanlış.
- **Otomatik seçim kuralları (47 farkta doğru sayısı):** hep YouTube 28 · p ≥ 0.9 ise Whisper 25 · üçlü oy (YT + Whisper orijinal + Whisper vokal) 16 · hep Whisper 15 · kusursuz seçici (üst sınır) 42. Hiçbir kural "hep YouTube"u geçmedi.
- **Boşluk:** YouTube'un "boş" sandığımız 8 yeri (~40 sn) kahkahaydı; Whisper orada uydurmadı. YouTube'un boş bıraktığı yere Whisper'ın eklediği kelimeler: 3 doğru, 3 yanlış, 1 ikisi de yanlış (yazı tura) → boşluk otomatik doldurulmaz.

### Zaman: YouTube kayıyor, zorlamalı hizalama düzeltiyor

| | YouTube zamanı | Zorlamalı hizalama (YouTube metni → ses) |
|---|---|---|
| Yöntem | json3 kelime başlangıçları | torchaudio `MMS_FA`, kelimeler arası yıldız jetonu, 30 sn'lik parçalar |
| Süre | — | **6.3 sn** (Whisper 108 sn; ~18 kat hızlı) |
| Kapsam | 515 kelime | 513/515 kelime hizalandı |
| Whisper'la fark | medyan 0.24 sn, p95 1.6–1.8, en büyük **16.4 sn** | medyan 0.20 sn, en büyük 4.7 sn (bağırış bölümü; hizalama skoru 0.01–0.1, yani belirsizliğini kendisi gösteriyor) |
| Doğrulanan iki yer (kulakla) | "çoğaltıyorum" 1:11.2 (gerçek 0:59.6); "uzatabilirim?" 3:06.2 (gerçek 2:49.8) | 0:59.8 ve 2:50.0 |

- **YouTube kayma deseni (alt agent):** duraklamadan önceki kelimeyi bir sonrakinden tam 1.00 sn önceye koyuyor (515'te 58 kelime, çoğu cümle sonu).
- Kullanıcı: "zamanlama olarak whisper' ı çalıştırmak bile whisper' ı baştan çalıştırmaya bedel aslında sadece timing olarak çalıştıramayız değil mi ?" → Whisper'ı yalnız zaman için çalıştırmak gerekmiyor: zorlamalı hizalama metni bilinen sese 18 kat hızlı oturtuyor.

### Kim konuşuyor (ECAPA kümeleme)

- Yöntem: projedeki `kio/voices.py` ECAPA kodlayıcısı, vokal parçası; replikler zorlamalı hizalama zamanlarından (0.45 sn boşluk ya da cümle sonu): 151 replik, ≥ 1 sn olan **84**'ü kümelendi; agglomerative kosinüs, en iyi k = 3 (silüet 0.22; `voices.py`'nin kendi eşiği 0.23, yani pipeline'ın kuralı burada tek kişi derdi).
- Kullanıcı adları: A = Hoca, B = Sunucu, C = Fikri, D = Mustafa (model ayırmadı). Kullanıcı yalnız yanlışları işaretledi (işaretsiz = doğru varsayıldı).

| Kişi / bölüm | Doğru |
|---|---|
| Hoca | 42/42 |
| Fikri | 22/22 |
| Sunucu | 2/4 |
| Mustafa | 0/3 (hepsi Hoca'ya gitti) |
| Tek kişili replikler | **%93 (66/71)** |
| 0:00–4:13 | **49/49** |
| 4:13–5:48 | 17/30 (Mustafa 3 → Hoca, 8 replik birden çok kişi, sondaki 2 Sunucu repliği → Hoca) |
| 5:48 sonrası (outro şarkısı) | 5 replik → Hoca'ya (yanlış) |

- Kullanıcı: "4:13.2' e kadar yaptım , ondan itibaren başka bir kişi daha dahil oluyor"; "5:48.4 den itibaren outro müziği".
- Ortak desen: model emin olmadığını **en çok konuşan kişiye yığıyor**.
- **Belirsizlik ölçüsü:** replik parmak izinin kendi küme merkezine kosinüs benzerliği; doğru atananlarda medyan 0.59, yanlışlarda 0.37. Eşik 0.5: 37 replik "emin değilim" olur → yanlışların 17/18'i yakalanır, 20 gereksiz soru.

### Varılan sonuç (üç görüşün ortak önerisi; **onaylanmadı**, yerine yalnız YouTube altyazısı)

| Konu | Öneri |
|---|---|
| Konuşmada altyazı **metni** | YouTube'dan: önce yükleyicinin altyazısı, yoksa otomatik Türkçe. Whisper YouTube'u otomatik düzeltmez (güveni ters) |
| **Zaman** | Zorlamalı hizalama (`MMS_FA`); Whisper tam çalıştırılmaz |
| Whisper ne zaman | Yalnız yedek: YouTube altyazısı yok / çekilemedi / `[ __ ]` sansürü var |
| Boşluk | Otomatik doldurulmaz |
| YouTube ↔ Whisper farkı, hizalama skoru düşük yerler | Yalnız düzenleme ekranında "kontrol et"; elle düzeltme kalıcı ve paylaşılan (→ [[KIO Plan]] yol haritası 5, klip kataloğu) |
| Şarkı | Ayrı yol: önce LRCLIB (`kio/lyrics_fetch.py`), sonra YouTube, en son Whisper (vokal parçası); zaman vokal parçasından |
| Kim konuşuyor | ECAPA kümeleme ana karakterlerde güvenilir; benzerlik < 0.5 olan replik "?" ile oyuncuya sorulur; az konuşan yeni kişi ve kalabalıkta elle düzeltme şart |

**Riskler:** tek video, tek etiketleyici (YouTube üstünlüğünün %95 aralığı ~%51–78); YouTube altyazısı her videoda yok; 429 / PO token; `json3` belgelenmemiş; sansür `[ __ ]`.
**Sonraki ölçüm önerisi:** LRCLIB kaydı olan Türkçe şarkı klibi, müzikli / efektli film sahnesi, temiz konuşma; oyunda kullanılacak ~30 videonun altyazı durumu (`yt-dlp --list-subs`).
**Ortam:** faster-whisper, speechbrain ve `MMS_FA` modeli Emircan'ın PC'sine kuruldu; bu ortamda `faster_whisper.decode_audio` çalışmıyor → [[KIO Çalıştırma ve Ortam]], [[KIO Hata Günlüğü]] #23.
Uygulama planı ana oturumda ChatGPT tartışmasından sonra yazılacak.

### Uygulama planı (2026-10-16; ChatGPT'yle tartışıldı, **onaylanmadı**)

> [!important] Kullanıcı kararıyla sadeleşti
> A0–A6 yapılmadı. Kullanıcı: "sanırım youtube subtitle ile devam edilir yoksa kısa sürede çalışmayacak bu biraz ağır oluyor gibi", "kişi ayırmayı yapmayayı insanlar videodan kendileri belirler". A2'nin bir kısmı (altyazı katmanı, aç / kapat, kayıtta replik) YouTube altyazısıyla yapıldı → "Altyazı (uygulanan, 2026-10-16)". Aşağısı ileride dönülürse diye duruyor.

Kullanıcı: "notlara yaz gpt ile tartış planı çıkart". Taslağı Claude yazdı, ChatGPT eleştirdi; değişen yerler aşağıda işli.

| Aşama | Ne | Not |
|---|---|---|
| **A0 veri modeli** | İki ayrı dosya: `altyazi.generated.json` (işçinin ürettiği, yeniden üretilebilir) ve `altyazi.edits.json` (kullanıcı düzeltmeleri: metin, ses adı, replik → ses, zaman). Kalıcı kimlikler (`u_0041`, `spk_02`), dizi sırasıyla düzeltme saklanmaz. Adım sürümleri ayrı (altyazı çekici, normalleştirici, hizalayıcı, replik bölücü, gömme, kümeleme): yalnız değişen adımdan sonrası yeniden üretilir. Kelimede `display` ("%50") ve `align_form` ("yüzde elli") ayrı. | En büyük risk modeller değil, düzeltmelerin kaybolması |
| **A1 işçi** | Ses hazır olduktan sonra ikinci iş (karaoke'yi bekletmez): yt-dlp yalnız orijinal dil altyazısı (önce yükleyici, sonra otomatik; json3 → srv3/vtt yedek) → normalleştir → zorlamalı hizalama → replikler → ECAPA ses grupları + benzerlik → yükle. Altyazı yok / 429 / `[ __ ]` → Whisper large-v3 (ses diziyle verilir, Hata #23). Latin dışı alfabeler MVP'de Whisper. GPU'da modeller **sırayla ve ayrı süreçte** (demucs → hizalama → ECAPA → gerekirse Whisper; 6 GB kart). | Ek süre ~15 sn + küçük yükleme |
| **A2 telefon** | Video üstü altyazı katmanı (şimdiki replik büyük, önceki/sonraki soluk), "Altyazı aç/kapat"; kayıtta teleprompter (bölüme ~1.5 sn kala sıradaki replik, sonra büyük) | |
| **A3 sesler paneli** | "Önerilen ses grupları" (kesin rol değil): ad verme, örnek dinleme, replik başına kişi atama. Benzerliği düşük replikler mevcut gruba zorlanmaz, "?" kalır (yeni kişi, kalabalık, müzik). | MVP burada biter |
| A4 düzenleme ekranı | Metin düzeltme, kişi değiştirme; zaman şüphesi: 3+ ardışık kelime hizalama skoru < 0.2 ya da replik ortancası < 0.3 (eşik ölçülecek) | |
| A5 "rolü al" | Rol = ses grubu ↔ oyuncu eşleşmesi (replik başına kalıcı atama değil, istisnalar ayrı). "59 replik: 47 kesin, 12 kontrol et". Otomatik bölüm: < 0.8 sn replik aynı kişinin komşusuyla birleşir, hedef 2–12 sn, > 15–20 sn bölünür | İkinci iterasyon |
| A6 şarkı hattı | Ayrı yol: metin LRCLIB (`kio/lyrics_fetch.py`), zaman vokal parçası + hizalama; YouTube yalnız çapraz denetim | |

**MVP = A0 + A1 + A2 + A3.**

**Teknik borç:** torchaudio'nun zorlamalı hizalama işlevi (`forced_align`, `MMS_FA`) yeni sürümlerde kaldırılıyor olabilir (ChatGPT: 2.8'de kullanımdan kalktı); Emircan'da torchaudio 2.11 ile çalıştı. Güven'in ortamında kırılmasın diye sürüm sabitlenir ya da CTC hizalaması kendi kodumuzla yazılır.

**Ölçmeden kural yapılmayacaklar:** benzerlik eşiği 0.5 (≥ 3 çok kişili video, ≥ 200 replik); kişi sayısının otomatik seçimi (Mustafa örneği başarısız; ayrıca `voices.py` `MIN_SILHOUETTE = 0.23` bu videoda "tek kişi" derdi); < 1 sn repliklerin komşuya birleştirilmesi (20–30 kısa replik elle); hizalama skoru ile gerçek zaman hatası ilişkisi (~100 kelime, skor kovaları); oyunda kullanılacak ~30 videonun altyazı durumu (yükleyici / otomatik / json3 / yedek biçim / 429 / yok).

**Belirsizliği azaltma fikri (ölçülecek):** benzerliğin yanına komşu tutarlılığı (önceki ve sonraki replik aynı sesse "?" yerine o ses önerilir). Hedef: sorulan replik oranı < %20–25, yanlış otomatik atama < %3–5.

Dublaj Güven'in modu: A1–A4 başlamadan Güven'e haber verilir.
