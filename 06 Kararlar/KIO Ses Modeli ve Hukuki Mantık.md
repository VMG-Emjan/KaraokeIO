---
tags: [karaokeio, hukuk, ses, uygulama]
guncelleme: 2026-11-29
---
# KaraokeIO: Ses modeli ve hukuki mantık

> Güven'in notu (`Downloads/KaraokeApp.md`, 2026-11-29), değiştirilmeden alındı. Uygulama planı: [[KIO Masaüstü Uygulama Planı]]. §7'deki "sessiz YouTube oynatıcı + ayrı ses" yolu planda kullanılmıyor: YouTube'un geliştirici kuralları (III.I.7) bunu yasaklıyor, ayrıntı planın §1'inde.

Tarih: 2026-11-29 · Durum: tartışma sonucu, karar değil (karar Güven'de) · Hukuki görüş değildir; "doğrulanmalı" yazan yerler hukukçuya sorulacak.

## 1. Sorun

Herkese açılışın önündeki tek engel: **sesi almak ve işlemek.**

Bugünkü hat:
1. Oyuncu odaya YouTube linki yapıştırır.
2. Ses işçisi (`tools/ses_iscisi.py`) yt-dlp ile videonun sesini indirir (veri merkezi engeli için ev tipi proxy).
3. Demucs vokal ve müzik diye ayırır (bulutta Replicate).
4. Parçalar sunucuda `_dublaj/ses/<video>/{vokal,muzik}.m4a` olarak oda kapanana kadar durur, oda koduyla oyunculara verilir.
5. Video YouTube'un gömülü oynatıcısında sessiz oynar, ses Web Audio'dan.

Görüntü YouTube'un kendi oynatıcısından gelir: sorun yok. Sorun ses.

## 2. Neden bugünkü hat yasal değil

- **Çoğaltma (FSEK m.22):** "tamamen veya kısmen, geçici veya sürekli" her kopya. İndirilen ses bir kopya; ayrılmış parçalar şarkının kısmi kopyası. "Aynı sesin parçaları" olması kurtarmaz.
- **Umuma iletim (m.25):** parçaları sunucudan oyunculara biz veriyoruz.
- **Yapan biziz:** indirme, ayırma, saklama ve sunma bizim kodumuz. 5651 yer sağlayıcı savunması zayıf.
- **YouTube kuralları:** izin verilmeyen içeriği indirmek ve ses/görüntüyü ayırmak yasak (sözleşme; sonucu engel). yt-dlp'nin imza çözmesi bazı mahkemelerde "teknik önlemi aşmak" sayıldı (Hamburg, Sony v. Uberspace, 2023; temyiz durumu doğrulanmalı) → m.72 sorusu.
- **Vokal ayırma "işleme" mi?** Kesin değil (doğrulanmalı). Sonucu değiştirmez: indirme ve kopya üretme sorunu yine var.

## 3. Elenen fikirler ve nedenleri

| Fikir | Neden olmaz |
|---|---|
| Araya üçüncü taraf downloader sitesi koymak | Sorumluluk bizde kalır; o siteler zaten ihlal eden servisler (YouTube-mp3.org kapandı, flvto dava edildi). Dolambaç = kasıt kanıtı |
| Kullanıcıya masaüstü ses işçisi dağıtıp işlenen sesi siteye otomatik yükletmek | Saklayan ve dağıtan yine biz; aracı dağıtan olarak katkı sorumluluğu |
| yt-dlp'yi "eklenti" adıyla programa koyup "aslında vokal ayırıcıyız" demek | Mahkeme isme değil işleve bakar. Paketler / önerirsek dağıtan biziz. Depodaki notlar niyeti zaten yazıyor ("YouTube'dan ses, oyunun bel kemiği") → Grokster tipi özendirme. Kodi modeli ancak YouTube eklentisini biz yapmaz, paketlemez, önermezsek çalışır; o zaman da "link yapıştır, oyna" kolaylığı yok |
| Siteyi davetliye kapatıp m.38'e dayanmak | Herkese açık platformda kodlu oda "kişisel kullanım" değil; davet sistemi telif izni yerine geçmez |
| YouTube'dan izin | YouTube ses vermiyor, API'de yok |

Sonuç: **YouTube'dan sesi alıp işlemenin bizim üzerimizde kalmayan bir yolu yok.**

## 4. Temiz yollar

1. **Kullanıcının kendi dosyası** (seçilen yol).
2. Lisanslı ses kaynağı (B2B karaoke kataloğu; entegrasyon, çoklu cihaz, kayıt ve indirme izinlerini açıkça içeren anlaşma). Pahalı; ileride.

## 5. Seçilen model: uygulama + kullanıcının dosyası + P2P

Ortam: oyuncuların hepsi bilgisayarda, uygulama kurulu. Örnek oda: Ahmet, Ayşe, Mehmet; dosyayı Ahmet atar.

1. **Tanıtım:** uygulama genel amaçlı **ses ve vokal ayırıcı**, üstünde karaoke / dublaj oyun modu. İçinde YouTube indirme yok (Moises, LALAL.AI, UVR gibi: dosyayı kullanıcı verir).
2. **Girdi:** Ahmet kendi dosyasını (mp3 / wav / mp4) uygulamaya atar.
3. **İşleme Ahmet'in bilgisayarında:** ffmpeg sesi çıkarır, Demucs ayırır. Video asla gönderilmez.
4. **Paylaşım P2P (WebRTC):** ayrılmış parçalar Ahmet'ten Ayşe ve Mehmet'e doğrudan gider. Sunucu sesi görmez; yalnız oda, oyuncu, bağlantı kurma (sinyal) ve skor.
5. **Oyun:** herkes kendi bölümünü kaydeder; kayıtlar küçük (mono opus 32k, dakikada ~250 KB).
6. **Final:** Ahmet'in uygulaması final miksi ve isterse final mp4'ü yerelde üretir (ffmpeg: görüntü + miks). Paylaşmak isterse kendisi paylaşır; sunucuya video gelmez.

### Neden bu model

| | Siteye yükleme (sunucuda ayırma) | P2P (Ahmet'ten doğrudan) |
|---|---|---|
| Kim saklıyor | Biz | Kimse (yalnız Ahmet'in bilgisayarı) |
| Kim gönderiyor | Biz (sunucudan 2 kişiye) | Ahmet |
| Bizim rolümüz | Yer sağlayıcı / dağıtıcı | Araç üreticisi; bağlantıyı kurarız, içeriği görmeyiz |
| Benzeri | Dosya barındırma sitesi | Zoom / Discord görüşmesinde dosya paylaşmak |

- Umuma iletim "belirsiz sayıda kişi" ister; Ahmet'in iki arkadaşına vermesi kapalı küçük çevre olarak savunulabilir (doğrulanmalı).
- Ahmet'in kendi kopyası için m.38 kişisel kullanım savunulabilir (kaynağın yasallığı şartı tartışmalı, doğrulanmalı).

### Dikkat

1. **TURN sunucusu:** CGNAT yüzünden bağlantıların bir kısmı aktarıcıdan geçer. TURN bizimse ses bizden geçer ama saklanmaz ve şifreli (DTLS), içini göremeyiz: posta taşıyıcısı konumu, barındırmadan hafif. Daha temizi: TURN'ü dışarıdan almak (Cloudflare / Twilio).
2. **Amaç:** ürün telifli içeriği yaymak için tasarlanmış görünmemeli. Paylaşım oyun içinde, küçük odada, oda kapanınca biter, kalıcı kopya bırakmaz: Pirate Bay değil Discord'a benzer.
3. **Tanıtım dili:** "YouTube'dan ses sök" denmez; "kendi dosyanı ayır, karaoke yap".

## 6. Yavaş yükleme (Türkiye, ~5–10 Mbps)

| Gönderilen | Boyut (4 dk) | 5 Mbps'de |
|---|---|---|
| Ham mp4 1080p | 60–100 MB | 2–3 dk ❌ |
| Yalnız ses m4a 128k | ~4 MB | ~7 sn |
| İki parça opus (müzik 96k stereo + vokal 48k mono) | ~4,5 MB | ~7 sn |

- Video gönderilmez; yalnız sıkıştırılmış iki parça.
- **Sırada beklerken hazırlanır:** şarkı sıraya eklenince ayırma ve gönderim arka planda başlar, çalan şarkı bitene kadar hazır.
- P2P'de Ahmet her kişiye ayrı yükler: kişi başı ~5 MB. 3–4 kişilik oda rahat; kalabalık odada yavaşlar (gerekirse alıcılar birbirine aktarır).

## 7. Görüntü ve final izleme

- **Dosya YouTube'daki bir videonun sesiyse:** görüntü yine YouTube'un gömülü oynatıcısından sessiz, ses kullanıcının dosyasından (bugünkü düzen). Uygulama dosya ile video arasındaki kaymayı ses parmak iziyle bulur. Gömülü videoyu sessize alıp yanında başka ses çalmanın YouTube kurallarına uygunluğu doğrulanmalı.
- **Kendi videosuysa:** 480p önizleme (~20 MB / 4 dk) sıra beklerken P2P gönderilir, ya da canlı WebRTC yayını (kişi başı ~2 Mbps, 2–3 kişi).
- **Oda dışı:** final mp4'ü Ahmet'in uygulaması üretir, paylaşmak onun sorumluluğu.

## 8. Mevcut koddan ne kalır

- `tools/ses_iscisi.py`: ayırma (Demucs), ffmpeg dönüşümü, altyazı / Whisper kısımları uygulamaya taşınır. YouTube indirme (yt-dlp, proxy) ve bulut işçisi (Replicate) çıkar.
- Sunucu: ses uçları (`/o/<KOD>/ses/...`, `/isci/yukle`) yerine WebRTC sinyal ucu. Oda, sıra, oylama, Hype, rapor aynı kalır.
- Altyazı: YouTube altyazısı olmadan sözler için Whisper uygulamada (yerel) çalışır.

## 9. Hukukçuya sorular

1. Kullanıcının kendi cihazında çalışan, sesi sunucuya göndermeyen bir ayırma uygulaması dağıtırsak m.72 ya da ihlale yardım açısından sorumlu olur muyuz?
2. Ayrılmış sesi oyuncunun 2–3 arkadaşına P2P göndermesi "umuma iletim" sayılır mı? Uygulamanın bunu otomatik yapması bizi dağıtıcı yapar mı?
3. TURN aktarıcısı bizimse (saklamadan, şifreli) konumumuz ne olur?
4. Gömülü YouTube videosunu sessiz oynatıp yanında kullanıcının kendi ses dosyasını çalmak YouTube kurallarına aykırı mı?
5. Ayrılmış parçalar ve final mp4 hangi haklara dokunuyor (eser, ses kaydı, icracı)?

## 10. Kapsam dışı bırakılanlar (ayrıca bakılacak)

Şarkı sözlerinin gösterilmesi (LRCLIB, altyazı), DeepSeek ile söz çevirisi, final indirme lisansı. Bu notta yalnız sesi almak ve işlemek ele alındı.
