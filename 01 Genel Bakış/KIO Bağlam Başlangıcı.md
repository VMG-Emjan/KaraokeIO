---
tags: [karaokeio, baglam]
guncelleme: 2026-12-07
---
# KIO Bağlam Başlangıcı

> [!important] Nasıl kullanılır
> Projeyi **yeni bir sohbette ya da başka bir araçta** (claude.ai, başka bir yapay zekâ, depoyu görmeyen biri) açarken bu dosyanın tamamını yapıştır ya da ekle, sonra isteğini yaz.
> Claude Code'da depo klasöründe çalışırken gerekmez: `.claude/CLAUDE.md` kendiliğinden yüklenir.
> Gizli değer içermez; öyle kalmalı (anahtar, parola, `.env` buraya yazılmaz).

---

## 1. Proje

**KaraokeIO**: çok telefonlu dublaj / karaoke oyunu. Aile içi başladı; **2026-11-23'ten beri hedef sitenin herkese açılması** (YouTube'dan veri çekme bu işin dışında). Yol haritası: `06 Kararlar/KIO Herkese Açılış Devri.md`.

> **2026-11-29: yön değişti, KaraokeIO bilgisayara kurulan bir uygulama oluyor** (Güven: "UYGULAMAYI YAPALIM"; kararlar 8.0–8.5 (a)):
> - Uygulama genel amaçlı bir ses ve vokal ayırıcı, üstünde dublaj oyunu var.
> - Dosyayı kullanıcı verir; uygulamada YouTube indirme yok.
> - Ayırma kullanıcının bilgisayarında yapılır. Ayrılmış ses oyunculara P2P (WebRTC) ile gider; sunucu yalnız oda, sıra, oylama ve sinyali yönetir.
> - YouTube oynatıcısı kullanılmaz: YouTube'un kuralı (III.I.7) videoya başka ses koymayı yasaklıyor.
> - Bulut ses işçisi 2026-11-30'da durduruldu.
> - Herkese açılış uygulamayla olacak.
> - Kod `app/` klasöründe (Electron ve yerel Python). Aşama 1 (ayırıcı) kodlandı, `tools/test_uygulama.py` ile sınanıyor.
> - Plan: `06 Kararlar/KIO Masaüstü Uygulama Planı.md`. Gerekçe: `06 Kararlar/KIO Ses Modeli ve Hukuki Mantık.md`.
>
> **2026-12-07: yalnız uygulama** (Emircan söyledi, kararlar Güven'le ortak; aynen: "Sunucuda olursa bizim cihazlarımız çalışır ses ayırma işlemi için onun yerine tarayıcı tarafını boşveriyoruz sadece uygulama olarak yönelicez"):
> - Ses ayırma sunucuda yapılmaz; her oyuncu kendi bilgisayarında uygulamayla ayırır. Sunucu yalnız oda, sinyal ve TURN kimliği.
> - Tarayıcı odası uygulama yayınlanana dek açık; sonra odaya yalnız uygulamadan girilir, tarayıcıda "uygulamayı indir" sayfası. (8.2 (a)'daki "ötekiler tarayıcıdan da katılır" değişti.)
> - Telefon ileride ayrı uygulama; mobil tarayıcı desteği yok.
> - Oda ve P2P (Aşama 2) kodu `a58319b`, tasarım `06 Kararlar/KIO Oda ve P2P Tasarımı.md`; bayrak `KIO_P2P=1`, sunucuda kapalı. Cloudflare TURN Emircan'ın hesabında açıldı, gizli dosyalar henüz sunucuda değil.
>
> Aşağıdaki YouTube ses hattı anlatımı bugünkü sitenin durumu; uygulama yayına çıkınca kalkar.

- **Oyun** (`tools/party.py`, `kio/party/`, `kio/modes/dublaj/`): web uygulaması, **yalnız Dublaj** (2026-11-02, Güven: "Sadece dublaj modu ile devam edilecek"). Oda kurulur, YouTube videosu gömülü oynar, herkes kendi bölümünü seslendirir.
- **Kalkan modlar:** Sırayla (2026-10-29), Hep birlikte (2026-11-02: aynı anda söyleme, `phone.html` / `host.html`, `kio/mixdown.py`, `test_party.py`). Kodları git geçmişinde.
- **İçerik hazırlama** (`prepare.py`, `kio/*.py`): müzik videosundan enstrümantal, zamanlı sözler, solist bölümleri ve karaoke videosu üretir (GPU, demucs, Whisper). Hep birlikte'nin şarkılarını hazırlıyordu; oyun artık kullanmıyor, depoda duruyor.

## 2. Ekip ve depo

| Kim | Rol | Bilgisayar |
|---|---|---|
| Güven | GitHub `MyNameStartsWithG` (eski gizli deponun sahibi; açık depoda yazma yetkili ortak, davet 2026-12-07, kabul bekliyor); sunucu ve şarkı hazırlama | RTX 4060, CUDA, şarkı hazırlama kurulu; hazır şarkılar onda |
| Emircan | GitHub `VMG-Emjan` (açık deponun sahibi, 2026-12-07) | RTX 4050 Laptop; yalnız oyun paketleri kurulu (`C:\venvs\karaokeio`), `prepare.py` çalışmaz, hazır şarkı yok |

- **2026-11-23'ten beri işi yalnız Güven ilerletiyor.** Emircan projede kalıyor; ona sorulacaklar Güven'e sorulur, ortak sayfalar Güven'in onayıyla değişir.
- Depo: `github.com/VMG-Emjan/KaraokeIO` (**herkese açık**, GPL-3.0-or-later; 2026-12-07'de açıldı, ilk commit `3f36809`, uzak adı `origin`). Eski gizli depo `MyNameStartsWithG/KaraokeIO` yalnız arşiv: yerelde `eski` uzak adı, ona push yok (Güven arşive alacak). Geçmiş farklı: eski klonlar yeniden klonlanır. Depoda sunucu adresi ve anahtar yolu yok (`~\.kio_sunucu`). **Kod ve notlar aynı depoda**; notlar Obsidian notudur ve kodun tek doğru kaynağıdır.
- Güven'de çalışma kopyası `Desktop\Projeler\KaraokeIO` (2026-11-23'te temiz bir klon; eski kopya `Projeler\KareokeIO-V0`, orada çalışılmaz).
- Emircan'da depo, Obsidian kasasının içinde: `claudesidian\01_Projects\KaraokeIO`.
- Not adları `KIO …` önekli, dil Türkçe, tek günlük `Günlük İlerleme/LogKareoke.md` (en yeni en üstte).

## 3. Site ve modlar

Canlı: `https://karaoke.vmnotebook.cloud` (şifresiz, `noindex`).

| Adres | Ne | Kimin alanı |
|---|---|---|
| `/` → `/dublaj/` | Site giriş ekranıyla açılır (2026-10-29). `/birlikte/` ve `/host` 2026-11-02'de kalktı (404) | site sunucusu (`kio/party`) |
| `/dublaj/` · `/dublaj/o/<KOD>/` | **Dublaj**: giriş ekranı (2026-10-29: mikrofonlar X olur, hoparlörler kenarlardan gelir; profil kartı → OYNA! → oda kur ya da koda katıl; boş oda 5 dk sonra kapanır); sağ üstte Türkçe / İngilizce geçişi (kio-dil.js); YouTube gömülü oynar; Çekim'de herkes kendi cihazında oynatıp bölümleri seslendirir, Hype'ta oda birlikte izler (2026-10-23); link kutusu şarkı sırasına ekler (kişi başına 3, 👍 ile öne geçer, İndirme'de herkes ⏭ deyince sıradaki açılır; 2026-11-02); oyuncu gizli anahtarla tanınır, telefonda (Android) alt ajanlarla sınandı → [[KIO Android Test Turu]] | Güven |
| `/taslak/` | Fikir İstasyonu prototipleri (gerçek oyun değil) | — |

- Her mod kendi paketidir: `kio/modes/<ad>/` + `kio/modes/__init__.py`'deki `MODES` satırı. Ortak sayfalar ve görünüm (`kio/party`, `kio.css`, `kio.js`, gartic.io tarzı) Güven'in sürümü esas alınarak korunur.
- Dublaj'ın final sesi kendi motoruyla (`kio/modes/dublaj/final.py`); `kio.js`'teki `KIO.miks` Hep birlikte'den kaldı, kullanılmıyor → [[KIO Oda ve Final Miks Planı]].

## 4. Kod haritası (kısa)

| Yer | Ne |
|---|---|
| `prepare.py`, `kio/*.py` | İçerik hazırlama hattı (indirme, ayırma, söz, solist, onarım, rapor) |
| `kio/party/` | Site sunucusu (aiohttp: `/` → `/dublaj/`, ortak dosyalar, modları bağlar), ortak `kio.css` + `kio.js` + `kio-dil.js` + `kio-dinle.js` |
| `kio/modes/dublaj/` | `server.py`, `ses.py` (ayrı ses deposu + işçi kuyruğu), `altyazi.py` (YouTube altyazısı ve Whisper çıktısı → satırlar), `final.py`, `oylama.py`, `sira.py` (şarkı sırası), `static/giris.html` + `index.html` |
| `kio/hesap/` | Üyelik (2026-11-23, Aşama 1: çekirdek, arayüz yok): SQLite, argon2id, e-posta sürücüleri, uçlar `/hesap/api/...`. `KIO_HESAP=1` değilse bağlanmaz |
| `kio/oylama.py`, `kio/rapor.py`, `kio/dinleme.py` | Raporlama / oylama ve Hype çekirdekleri (modlardan bağımsız) |
| `tools/` | `party.py` (sunucuyu başlatır, `--veri` Dublaj klasörü), `ses_iscisi.py` (Dublaj'ın ses işçisi: altyazı + sesi → demucs → yükle; altyazı yoksa Whisper, Latin harfleri, altyazı çevirisi; evde ya da sunucuda kap `karaokeio-isci`), sınamalar (`test_dublaj.py`, `test_oylama.py`, `test_sira.py`, `test_dinleme.py`, `test_altyazi.py`, `test_ceviri.py`), korpus |
| `deploy/oyun/`, `deploy/onizleme/` | Sunucuya gönderme betikleri (`gonder.py`, `yayinla.py`) ve README'leri |

Ayrıntı: `01 Genel Bakış/KIO Mimari.md`.

## 5. Çalışma düzeni (iki kişi)

1. **Önce çek:** `git pull`.
2. **Yerelde çalış ve dene:** kendi mod klasöründe değiştir, çalıştır, sına.
3. **GitHub'a gönder:** `git push origin main`. Reddedilirse çek, birleştir, tekrar gönder. **Zorla gönderim (force push) asla.**
4. **Sunucuya yaz:** yerel kopya GitHub'daki `main` ile aynıyken `python deploy\oyun\gonder.py`. Betik denetim yapmaz ve oyunu yeniden başlatır; göndermeden önce kimsenin oynamadığına bakılır.

- Sunucuda kod elle düzenlenmez (bir sonraki gönderimde silinir).
- Commit, push ve sunucuya gönderim Güven'in açık onayıyla (2026-11-23). Gizlilik ve Kullanım Koşulları sayfalarındaki sarı boşluklar dolmadan sunucuya gönderilmez.
- Emircan'ın Claude Code oturumları işe başlarken çeker ve her commit'ten sonra kendisi gönderir; sunucuya gönderim yine elle.
- Kod değiştiyse ilgili not ve günlük aynı işte güncellenir.

## 6. Yerelde çalıştırma ve sınama

- Çalıştırma: `python tools/party.py --port 8443 --no-browser` (`--veri <klasör>`, varsayılan `~\KaraokeIO-dublaj`) → `https://localhost:8443/dublaj/` (kendinden imzalı sertifika: "Gelişmiş → Devam et"). Şarkı klasörü gerekmez (2026-11-02).
- Sınamalar: `test_dublaj.py`, `test_oylama.py [--ws]`, `test_sira.py [--ws | --sayfa]`, `test_dinleme.py [--ws | --sayfa]`, `test_altyazi.py`, `test_ceviri.py`, `test_saklama.py`, `test_hukuk.py`, `test_hesap.py`.
- Düz `pip install -r requirements.txt` yapılmaz (CUDA torch'u bozar).

## 7. Sunucu

- OVH VPS, Debian 13, 2 çekirdek, 4 GB, GPU yok. Aynı makinede sunucudaki öteki projeler de çalışıyor: onlara ve ortak Caddy'ye dokunulmaz, Caddy yeniden başlatılmaz.
- KaraokeIO: `/opt/karaokeio/` (`oyun/` gerçek oyun, `site/` prototipler, `songs/_dublaj/` Dublaj'ın verisi: odalar, ayrı ses deposu, raporlar, işçi belirteci; yedeği yok). `songs/` adı eskiden kaldı; içindeki Hep birlikte şarkı klasörleri artık okunmaz.
- Erişim: SSH anahtarıyla. Sunucu adresi ve anahtar yolu her kişinin kendi bilgisayarında `~\.kio_sunucu`'da (depoda değil; `deploy/oyun/README.md` → "Sunucu ayarı"); anahtar kişiye özel (2026-10-19'da yenilendi); içeriği hiçbir sohbete ya da dosyaya yazılmaz, dosya sohbete eklenmez. SSH, birkaç hatalı denemede geçici engel.
- **Bulut ses işçisi (2026-10-27):** oyunun yanında kap `karaokeio-isci` ("Bulut", `--yedek`): ev PC'si kapalıyken Dublaj'ın ayrı sesini hazırlar. Sunucunun kendi IP'si YouTube'dan indirmez; işçi ev tipi proxy'den (DataImpulse) indirir, ayırmayı Replicate'e yaptırır. Altyazı yoksa Whisper Replicate'te, altyazı çevirisi DeepSeek'te (2026-11-04). Gizli dosyalar `/opt/karaokeio/isci/`'de, `gonder.py --isci-gizli` koyar → `06 Kararlar/KIO YouTube Ses Tasarımı.md` "Bulut ses işçisi".
- VPS yenilemesi elle; süresi dolarsa sunucu durur (2026-10-10'da oldu). Sıradaki dönem 10 Kasım 2026'dan önce yenilenmeli.

## 8. Şu anki durum (2026-10-16; ses işçisi 2026-10-27; yalnız Dublaj 2026-11-02; revizeler 2026-11-04; herkese açılış 2026-11-23; yalnız uygulama 2026-12-07; açık depo 2026-12-07)

- **Ev odası (25 Aralık, Güven; uygulama 0.3.0):** "amacimiz web sitesini kullanmadan 2 bilgisayar arasinda bunu cozmek". Uygulamada "Oda kur" oda sunucusunu kuranın bilgisayarında açar, arkadaşlar Cloudflare geçici tüneli üzerinden oda koduyla (uygulamadaki "Odaya katıl"; 0.4.0) girer, tarayıcıdan giren dosya ekleyemez; canlı site gerekmez, TURN yok. `app/ev.js`, `app/py/kio_app/oda_sunucu.py` → `06 Kararlar/KIO Oda ve P2P Tasarımı.md` "Ev odası". Kurulum dosyası imzasız deneme sürümü olarak GitHub Releases'ta.

- **Açık depo (7 Aralık, Emircan):** GPL-3.0-or-later, yeni temiz depo `VMG-Emjan/KaraokeIO`; kurulum dosyası GitHub Actions'ta derlenir (`.github/workflows/derle.yml`, `v*` etiketi); ilk geçen koşu 7 Aralık (imzasız 0.2.0, 434 MB, Release yok). İmzalama SignPath Foundation (Emircan başvuracak); `v0.2.0` etiketi SignPath onayından sonra (öneri, cevap bekleniyor) → [[KIO Karar Günlüğü]].

- **Yalnız masaüstü uygulaması (7 Aralık, Emircan; Güven'le ortak):** ayırma oyuncunun bilgisayarında, sunucu yalnız oda / sinyal / TURN; tarayıcı odası uygulama gelince kapanır; telefon ileride ayrı uygulama. P2P sınırları aynı (parça 20 MB, şarkı 10 dk, bütçe 64 MB). Odadan atma ve davet `186b0fe`. Ayrıntı: `06 Kararlar/KIO Karar Günlüğü.md` "Yön: yalnız masaüstü uygulaması".

- **13 Ekim:** zorla gönderim Güven'in 11 commit'ini GitHub'dan düşürdü; kayıpsız geri alındı. Sonra karar: Güven'in arayüzü ve site yapısı esas, modlar ek. Sırayla, Güven'in görünümünde yeniden yazılıp canlıya gönderildi.
- **Tek mod canlıda: Dublaj** (Sırayla 2026-10-29'da, Hep birlikte 2026-11-02'de kaldırıldı, Güven).
- **Bel kemiği kararı (15 Ekim):** her YouTube linki için görüntü YouTube'da sessiz, ses ayrı iner ve vokal + müzik diye ayrılır; başlangıçta ev PC'sinde. Dublaj'da yayında: video sessiz, orijinal vokal varsayılan %100 (2026-11-04; karaoke düzeni için oda kartında %0'a çekilir), 🎤 🎵 tıkla %0 / eski düzey. İşçi (`tools/ses_iscisi.py`) şimdilik Emircan'ın PC'sinde; en son başlatılan işçi devralır; 4 dk şarkı ~30 sn ayrılır + yükleme. Kalan: iPhone denemesi → `06 Kararlar/KIO YouTube Ses Tasarımı.md`.
- **Altyazı (16 Ekim):** bir Güldür Güldür videosunda YouTube otomatik altyazısı metinde Whisper'dan iyi (~93 / ~88), zamanda kötü (16 sn'ye varan kayma); zorlamalı hizalama ve ECAPA ile kim konuşuyor da ölçüldü. Emircan bunları ağır buldu: **altyazı yalnız YouTube'dan, kişi ayırma yok** (kim hangi repliği söyler, oyuncular videoya bakıp belirler). Dublaj'da yapıldı (`3b548c7`): işçi altyazıyı sesle birlikte çeker, bilinen 1.00 sn kaymasını kuralla düzeltir; telefonda sitenin görünümünde altyazı + "Altyazıyı kapat / aç", kayıtta replik, müzik videosunda solda sözler (bölüm işaretli satır sahibinin renginde). Yerel sınama geçti; yayında ve gerçek telefonda denenmedi → `06 Kararlar/KIO YouTube Ses Tasarımı.md` "Altyazı (uygulanan, 2026-10-16)". (4 Kasım'da "yalnız YouTube" kararı değişti, aşağıda; kişi ayırma yine yok.)
- **Bulut ses işçisi (27 Ekim):** Emircan ev PC'sini 7/24 açık bırakamadığı için ayrı ses artık PC kapalıyken de hazırlanıyor (sunucudaki kap, proxy + Replicate; 4 dk şarkı ~1.5–2 dk, şarkı başı ~0.01 $). Ev PC'sindeki işçi açıkken iş ona gider.
- **Revizeler (4 Kasım, Emircan):** Aşama 1 ve 2 canlıda (`e21600b`, `ab365eb`, `0bf5998`). Altyazı sırası: müzikse LRCLIB, sonra YouTube, ikisi de yoksa ayrılmış vokalden Whisper. Latin dışı yazı Latin harfleriyle (asıl yazı saklı, cihaz başına seçilir). 💬 yanında kişiye özel dil (Orijinal + 18 dil): YouTube'un çevirisi olmadı (sunucudan 429, oynatıcıda kayboluyor), çeviriyi DeepSeek yapar, video + dil için saklanır. Yayında Gangnam Style → Türkçe geçti; Whisper yayında uçtan uca ve gerçek telefon denenmedi → `06 Kararlar/KIO YouTube Ses Tasarımı.md` "Altyazıda dil seçimi, çeviri ve Whisper yedeği".
- **Hukuki uyum ve ticari hazırlık (9 Kasım, Güven):** aydınlatma bandı + Okudum, `/dublaj/gizlilik` ve `/dublaj/kosullar`, yazı tipleri kendi sunucumuzdan, `youtube-nocookie`, yüklenen altyazı odaya bağlı, yönetim aracı `tools/raporlar.py`, erişim günlüğü (`_dublaj/log/`). Oda kapanınca videonun sesi ve altyazısı da silinir (ayrı ses artık kalıcı önbellek değil; Değişmez #33). `main`'de, sunucuya henüz gönderilmedi (sayfalardaki boşluklar bekleniyor). Ayrıntı: `06 Kararlar/KIO Ticari Hazırlık Devri.md`; açık sorular `Verilecek Kararlar/Bekleyen Kararlar.md`.
- **Herkese açılış (23 Kasım, Güven):** hedef sitenin herkese açılması; işi yalnız Güven ilerletiyor. Kod değişmedi (`ecb31c4`, sunucuda değil). Açılıştan önce: sayfalardaki sarı boşluklar, hukukçu görüşü, OVH için KVKK m.9 (standart sözleşme ya da Türkiye'de sunucu), ayrılmış ses ve altyazının yalnız oda koduyla verilmesi (kodlandı 23 Kasım, Değişmez #35; sunucuda değil), hukuk sayfalarının İngilizcesi ve rapor genişletmesi (kodlandı 23 Kasım: `/dublaj/gizlilik.en`, `/dublaj/kosullar.en`; sohbet mesajı, kayıt, emoji ve altyazı da raporlanır, kopyası 30 gün; sunucuda değil), sonra yayına alma. Ardından üyelik (e-postayla kayıt, Brevo, kampanya onayı ve İYS, gece yedeği; kod girer, bayrak kapalı başlar; Aşama 1 çekirdek kodlandı 23 Kasım, Değişmez #36). Sıra ve planlar: `06 Kararlar/KIO Herkese Açılış Devri.md` §2 ve §4.
- Yol haritası Dublaj üzerinde (raporlama ve oylama arayüzü M3, gerçek telefon denemesi); Hep birlikte'ye bağlı maddeler (telefondan şarkı seçme, vokal sınırlayıcı) 2026-11-02'de düştü.
- Güncel liste: `01 Genel Bakış/KIO Plan.md` → "Yol haritası"; son yapılanlar: `Günlük İlerleme/LogKareoke.md`.

## 9. Daha fazlası

| Soru | Dosya |
|---|---|
| Nereden başlamalı | `KaraokeIO.md` |
| Durum ve sıradaki iş | `01 Genel Bakış/KIO Plan.md` |
| Kim ne kurdu, nasıl çalıştırılır, sunucuya nasıl bağlanılır | `01 Genel Bakış/KIO Çalıştırma ve Ortam.md` |
| Asla bozulmayacaklar | `05 Kalite/KIO Değişmezler.md` |
| Kararlar | `06 Kararlar/KIO Karar Günlüğü.md` |
| Herkese açılış yol haritası, hukuk, üyelik planı | `06 Kararlar/KIO Herkese Açılış Devri.md` |
| Sınamalar ve son sonuçlar | `05 Kalite/KIO Test ve Doğrulama.md` |

---

**Bakım:** Büyük bir değişiklikten sonra (yeni mod, site yapısı, çalışma düzeni, ortam) ilgili bölümü ve 8. bölümü güncelle, `guncelleme` tarihini değiştir. Ayrıntıyı buraya taşıma; bu dosya kısa bir giriş olarak kalır.
