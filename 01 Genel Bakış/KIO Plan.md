---
tags: [karaokeio, plan]
guncelleme: 2026-12-07
---
# KaraokeIO — Plan ve durum

Projenin yol haritası, kararları ve şu anki durumu. Yapılanların tarihli
kaydı [[LogKareoke]]'de, tasarım ilkeleri [[KIO Perspektifler]]'de. Proje: [[KaraokeIO]].
Yeni bir oturum bu iki dosyayı okuyarak kaldığı yerden devam edebilmeli.

**Güncelleme kuralı:**
- Her anlamlı adımda [[LogKareoke]]'nin en üstüne tarihli bir kayıt eklenir.
  - Başlık biçimi: `### YYYY-MM-DD · Ad (konu)`, ör. `### 2026-10-06 · Emircan (şarkı seçme)`.
  - Kaydı Claude yazdıysa da kimin oturumu olduğu yazılır.
- Buradaki kutular işaretlenir, **Durum** bölümü güncel tutulur.
- Eski kayıtlar silinmez, sadece düzeltme notu düşülür.

**İki kişi çalışırken (Güven + Emircan, Obsidian):**
- Depo kökü bir Obsidian proje klasörüdür (2026-10-06): merkez not [[KaraokeIO]], notlar numaralı klasörlerde, günlük `Günlük İlerleme/`'de.
  - Güven: üst klasör `Desktop\Projeler`'i kasa (vault) olarak açar; depo onun içinde `KaraokeIO/` (2026-10-07). `.obsidian/` depo dışında kalır.
  - Emircan: depo kendi kasasının içinde durur (`claudesidian/01_Projects/KaraokeIO`), notlar oradan görünür.
- Bağlantılar `[[Not Adı]]` (uzantısız, klasörsüz). Yeni notlar `KIO …` önekiyle adlanır: iki kasada da başka projeler var, not adları benzersiz olmalı.
- **Yazmadan önce `git pull`, bitince commit + `git push`.** Obsidian Git eklentisi bunu otomatik yapabilir: açılışta pull, birkaç dakikada bir commit/push.
  - Kod ve sunucu için sıra (2026-10-13): çek → yerelde dene → GitHub'a gönder → sunucuya yaz; zorla gönderim (force push) yok → [[KIO Çalıştırma ve Ortam]] → "Çalışma düzeni".
- Günlükte çakışma olmaz: `.gitattributes`'daki `merge=union` sayesinde aynı anda eklenen iki kayıt da korunur.
- Plan (bu not) ve diğer notlar normal birleşir. Aynı satırı ikiniz değiştirirseniz git çakışma gösterir, elle seçilir.
- **Bir işi almadan önce** Yol haritasında satırın sonuna `(alan: Ad)` yazıp gönder, böylece ikiniz aynı işe girişmezsiniz.
- Obsidian'ın kişisel pencere dosyaları depoya girmez (`.gitignore`).

---

## 1. Durum (şu an)

Son güncelleme: **2026-12-07**

**2026-12-07 (açık depo):** depo herkese açık, GPL-3.0: https://github.com/VMG-Emjan/KaraokeIO (`origin`; eski gizli depo `eski`, push yok). Otomatik derleme ikinci koşuda geçti (imzasız 0.2.0, 434 MB). İmzalama SignPath Foundation (Emircan başvuracak); `v0.2.0` etiketi onaydan sonra (öneri, cevap bekleniyor). Güven'in daveti kabul etmesi ve yeniden klonlaması bekleniyor → [[LogKareoke]], [[KIO Karar Günlüğü]].

**2026-12-07 (yön: yalnız masaüstü uygulaması):** Emircan söyledi, kararlar Güven'le ortak: ses ayırma sunucuda yapılmaz, her oyuncu kendi bilgisayarındaki uygulamada ayırır; sunucu yalnız oda, sinyal ve TURN kimliği. Tarayıcı Dublaj odası uygulama yayınlanana dek açık, sonra kapanır ("uygulamayı indir" sayfası); telefon ileride ayrı uygulama (oda ve P2P Aşama 2.1 ertelendi). P2P sınırları aynen (20 MB, 10 dk, 64 MB). Cloudflare Realtime TURN Emircan'ın hesabında açıldı; gizli dosyalar henüz sunucuda değil. Oda ve P2P Aşama 2 kodu (2.2–2.7 ve Electron köprüsü; gerçek cihaz / ağ sınamaları açık) `a58319b`, atma ve davet `186b0fe` ile GitHub'da → [[KIO Karar Günlüğü]] "Yön: yalnız masaüstü uygulaması", [[KIO Masaüstü Uygulama Planı]], [[KIO Oda ve P2P Tasarımı]].
**2026-11-23 (herkese açılış):** hedef sitenin herkese açılması; işi yalnız Güven ilerletiyor (Emircan projede, ona sorulacaklar Güven'e). Yol haritası ve sıradaki işler artık [[KIO Herkese Açılış Devri]] §2'de: açılıştan önce sarı boşluklar (B1), hukukçu görüşü (B2), OVH için KVKK m.9 (B3), ayrılmış ses yalnız oda koduyla (B4; kodlandı 2026-11-23, [[KIO Değişmezler]] #35), İngilizce hukuk sayfaları ve rapor genişletmesi (B5; kodlandı 2026-11-23), yayına alma (B6); ardından üyelik (C1–C5; Aşama 1 çekirdek kodlandı 2026-11-23, bayrak kapalı, [[KIO Değişmezler]] #36). Hukuki uyum kodu (`ecb31c4`, 2026-11-09) `main`'de, sunucuya gönderilmedi. Proje temiz bir klasöre geçti, eski kopya `Projeler\KareokeIO-V0`.
**Faz:** Faz 0–4 bitti (2026-09-29). Faz 5 sürüyor: parti modu çalışıyor ve ilk gerçek telefon turu başarılı (2026-10-05, güven 0.497). İkinci oyun modu "Sırayla" yazıldı (2026-10-08, Emircan); sahte şarkıyla iki PC'de de geçti, gerçek telefonda denenmedi. **Oyun internette** (2026-10-10): https://karaoke.vmnotebook.cloud, iki şarkı, sahte telefonlarla uçtan uca geçti; hazırlama Güven'in PC'sinde ([[KIO Çalıştırma ve Ortam]] → "İnternet sitesi").
**2026-11-04 (revize):** Emircan'ın revizeleri, Aşama 1 sunucuda (`e21600b`): ses yazılarında YouTube yok, "N hakkın kaldı", orijinal vokal varsayılan %100, 🎤 🎵 tıkla %0 / eski düzey; Çekim'de oynatıcının ortak olmadığı denetlendi. Aşama 2 de sunucuda (`ab365eb`, `0bf5998`): altyazı yoksa Whisper, Latin harfleri, kişiye özel altyazı dili, kendi çevirimiz (DeepSeek) → yol haritası 20. Site yalnız Dublaj (2026-11-02).
**2026-10-13 (2):** üç mod da aynı gartic.io görünümünde (ortak `kio.css`/`kio.js`, ortak takma ad + avatar).
**2026-10-13:** sunucu ödeme gecikmesiyle kapanıp açıldı, her şey kendiliğinden kalktı. Hep birlikte'ye "30 sn" turu eklendi (en çok söylenen yer; varsayılan), sonuç telefonda da çalıyor. Açık: Emircan'ın raporundaki SSH anahtarı yenileme kararı ([[LogKareoke]] 2026-10-13).
**2026-10-15 (bel kemiği):** "Her YouTube linki" tasarımı kararlaştırıldı: görüntü YouTube'da sessiz, ses ayrı iner ve vokal + müzik diye ayrılır; başlangıçta ev PC'si → [[KIO YouTube Ses Tasarımı]], yol haritası 10. İlk adım iPhone deneyi.
**2026-10-27 (bulut ses işçisi):** ev PC'si kapalıyken ayrı sesi sunucudaki kap `karaokeio-isci` ("Bulut", `--yedek`) hazırlar: indirme ev tipi proxy, ayırma Replicate; yayında geçti → yol haritası 10 Aşama 2.
**2026-10-20 (miks):** Dublaj'da 🎚️ miks paneli: müzik / orijinal vokal / kayıt seviyeleri, önizleme, sunucuda mp3 final, Finali izle (Faz B). **2026-10-21:** panel sayfadan kaldırıldı (Emircan), yerine Final ekranı geldi (herkes Hazır → oda miksi, Finali oluştur, 🎧 Birlikte dinle) → [[KIO Oda ve Final Miks Planı]].
**2026-10-20 (oda):** Dublaj'da oda kur / kodla katıl yayında olacak şekilde yazıldı ve sınandı (Faz A1) → [[KIO Oda ve Final Miks Planı]].
**2026-10-20 (plan):** oda sistemi (kodla katılma) ve final ses miksi (müzik / vokal / kayıt seviyeleri, önizleme, uygulamada dinleme) planlandı, onay bekliyor → [[KIO Oda ve Final Miks Planı]], yol haritası 11 ve 12.
**2026-10-16 (altyazı; 2026-11-04'te Whisper yedeği ve çeviri eklendi, yol haritası 20):** "Altyazı ekle" ve "kim konuşuyor" bir videoda ölçüldü; kullanıcı planı sadeleştirdi: altyazı yalnız YouTube'dan, kişi ayırma yok (zorlamalı hizalama, Whisper, ECAPA şimdilik yapılmadı). Dublaj'da YouTube altyazısı (kayma düzeltmeli), "Altyazıyı kapat / aç", kayıtta replik, müzik videosunda solda sözler bölüm rengiyle (`3b548c7`, yerel sınama GEÇTİ) → yol haritası 10, [[KIO YouTube Ses Tasarımı]] "Altyazı (uygulanan, 2026-10-16)".
**Ana yön (2026-10-10):** site gartic.io tarzı **Dublaj** moduna geçiyor (yol haritası 9): YouTube gömülü, indirme yok. https://karaoke.vmnotebook.cloud/dublaj/
**Sıradaki adım (2026-11-04):** Dublaj modunu gerçek telefonlarla denemek (Güven + Emircan, farklı evlerden); altyazısız bir videoda Whisper'ı yayında uçtan uca görmek (yol haritası 20). Hep birlikte, Sırayla ve telefondan şarkı seçme maddeleri düştü (2026-10-29, 2026-11-02).
**Karar bekleyen:** Birleşik taslak (parti arayüzü + Düzeltme İstasyonu) ve açık soruları → [[KIO Fikir İstasyonu]]; site şifresiz kalsın mı.
**Her değişiklikten sonra (oyun):** `python tools/test_dublaj.py`, `test_oylama.py --ws`, `test_dinleme.py --ws` (şarkı gerekmez; Hep birlikte ve `test_party.py` 2026-11-02'de kalktı).
**Beklemede:** Korece örnek (kullanıcı: "şimdilik geç").
**Her değişiklikten sonra:**
- Pipeline: `python tools/corpus.py` (render kodu değiştiyse `--force render`), sonucu taban tabloyla kıyasla.

### Yol haritası (sıradakiler, öncelik sırasıyla)
> [!note] 2026-11-02: Hep birlikte kalktı (Güven: "Sadece dublaj modu ile devam edilecek"); 1–3 onunla düştü.

1. [x] ~~**Telefondan şarkı seçme.**~~ (düştü: Hep birlikte kalktı) Şu an şarkı değiştirmek sunucuyu yeniden başlatmayı gerektiriyor. Hazırlanmış şarkılar listelensin, lobide seçilsin.
2. [x] ~~**Çok telefonlu deneme** (kullanıcı + aile).~~ (Hep birlikte için düştü; Dublaj'ın gerçek telefon denemesi madde 9'da) İki solistli şarkıda iki kişi aynı anda. Hizalama güvenleri `_party/<tarih>/turN.mixdown.json`'da.
3. [x] ~~**Vokal kanalında yumuşak sınırlayıcı.**~~ (düştü: `kio/mixdown.py` kalktı) Şu an tepe aşılırsa bütün karışım kısılıyor (gerçek turda -3.8 dB). Sadece vokal kanalı sınırlansın.
4. [ ] **Bilinen söz boşlukları:** Boss Music 34–51 sn, Monke 24–32 sn, Fight 348–378 sn. Ses belirsiz, işaretli duruyor.
5. [ ] **Klip kataloğu (repoda, video kimliğine göre).** Bir klip için doğrulanmış bilgi kalıcı olsun ve ikimiz arasında paylaşılsın. Sebep: etiketsiz ve sözsüz içerikte (meme, konuşma) kişi sayısı sesten çoğu zaman bulunamıyor; bir kez düzeltilen bilgi kaybolmasın.
   - Dosya: `katalog/<youtube-video-id>.json`. Anahtar URL değil video kimliği: `youtu.be/…`, `watch?v=…&t=30` aynı kayda düşer. Yerel dosyalar için anahtar dosya içeriğinin özeti olabilir (karar verilecek).
   - İçerik (yalnız metin, kayıt başına birkaç KB, medya yok): URL, başlık, süre, dil; kişi sayısı ve kaynağı (kullanıcı / etiket / ses); solistler ve bölüm zamanları (`singers.json`); etiketli doğru sözler (`lyrics.source.txt`); elle yapılan düzeltmeler; kısa kalite özeti (kapsama, işaretli yerler).
   - Akış: `prepare.py <link>` önce kataloğa bakar. **Kayıt varsa** söz arama (LRCLIB) ve sesten kişi tahmini atlanır, kayıttaki kullanılır; vokal ayırma ve render yine yerelde. **Kayıt yoksa** bugünkü gibi tahmin edilir. Elle düzeltilince sonuç kataloğa yazılır, commit + push ile paylaşılır.
   - Bugünkü durum: bilgiler `songs/<slug>/`'da, ama klasör adı başlıktan üretiliyor (başlık değişirse eşleşme bozulur) ve `songs/` depoya girmiyor.
   - İlgili, ayrı işler (henüz listede değil): kişi sayısını elle girme (`--singers N`), satırları oyuncu sayısına göre dağıtma.
6. [ ] **Sunucu (K6, ertelendi).** Farklı evlerden oynamak ya da PC kapalıyken şarkı hazırlamak gerekirse. GPU şart.
7. [ ] **Maskot / komik mp4 (ertelendi).** Diğer işlere bağlı değil, istendiğinde eklenebilir.
8. [x] ~~**Oyun modları: "Sırayla" (bayrak) modu.**~~ **Sırayla modu 2026-10-29'da kaldırıldı** (Güven: "Sıralı mod tamamen kalkacak"; paket, sayfalar, `test_sirayla.py` silindi; sahte şarkı `tools/sahte_sarki.py`). Her mod sitenin ayrı bölümü, kendi paketinde (`kio/modes/<ad>/`); ana kod (`kio/party`, `kio/mixdown`) yalnız bağlantı için değişir. Herkes kendi bölümünü videoyla eşli kaydeder, anında yükler, ötekiler dinleyip devam eder. Tasarım ve kararlar [[KIO Fikir İstasyonu]] → "Sırayla seslendirme". (alan: Emircan)
   - ✅ 2026-10-09: site yapısı (`/` mod seçimi, `/birlikte/`, `/sirayla/`, PC ekranlarında mod sekmeleri), dalga formlu düzenleyici (kaydı ve tutamaçları sürükleme, çalarken anında), PC ekranı `/sirayla/host`, kalıcılık + "Yeni tur" arşivi. Sahte şarkıyla uçtan uca sınandı → [[KIO Mimari]] "Sitenin yapısı".
   - ✅ 2026-10-13: Güven'in site yapısı ve görünümü esas alındı. `/` mod seçimi ve `/birlikte/` geri alındı; Sırayla sayfaları `/kio.css` görünümüne taşındı (düzenleyici, PC ekranı, kalıcılık aynen), ortak takma ad + avatar eklendi.
   - [ ] Gerçek telefonla (özellikle iPhone) ve gerçek şarkıyla deneme.
9. [~] **Dublaj modu (gartic.io tarzı, YouTube gömülü)** (alan: Güven). Karar (2026-10-10, Güven): YouTube videosu indirilmez, watch party gibi gömülü oynar; asıl iş videodaki sesi seslendirmek. Akış: giriş → link yapıştır → herkes birlikte izler → ortak çizelgede bölümler → herkes kendi bölümünü **sırayla** kaydeder → birlikte izle (bölümde video sesi **kısılır**, ~%12), tepki = puan. `kio/modes/dublaj/`, sitede `/dublaj/`. Yazıldı ve internette uçtan uca sınandı (sahte telefonlar). Kalan: gerçek telefon denemesi (iPhone dahil), sonuç/podyum ekranı, şarkıda alttan enstrümantal (hazırlanmış şarkılar için).
10. [ ] **Her YouTube linki: ayrı ses (bel kemiği)** (2026-10-15, Emircan). Video YouTube'da sessiz gömülü oynar; ses ev internetinden yt-dlp ile iner, demucs vokal + vokalsiz müzik diye ayırır, telefon Web Audio ile çalar, seslendirilen bölümde vokal kapanır. Tasarım, aşamalar, senkron, fatura ve riskler → [[KIO YouTube Ses Tasarımı]]. Dublaj istemcisine dokunacağı için Güven'le konuşulacak (ya da ayrı mod).
   - [ ] Aşama 0: iPhone deneyi, doğrudan `/dublaj/`'da (sessiz iframe + iki parça Web Audio + mikrofon). Bulgu: `setVolume` kısması iOS'ta etkisiz → iOS'ta artık susturuluyor.
   - [~] Aşama 1: ✅ 2026-10-15 kod (Emircan): VPS kuyruğu + önbellek + yükleme ucu (`kio/modes/dublaj/ses.py`), işçi `tools/ses_iscisi.py`, telefonda ayrı ses; yerel sınama GEÇTİ. Sunucuda yayında, belirteç var (2026-10-15). Devralma: en son başlatılan işçi aktif (2026-10-15). Emircan'ın PC'sinde işçiyle yayında gerçek video GEÇTİ (4 dk şarkı ~30 sn). Vokal varsayılan kapalı (2026-10-15; 2026-11-04'te %100 oldu, madde 20). Arayüz (2026-10-16, `373d0b6`): "Şu andan bölüm aç" yerine şeride dokun = 4 sn bölüm; "Video sesine geç" yerine "Müziği kapat"; bilgi kutusu yok. Kalan: iPhone.
   - [~] Aşama 2: ikinci işçi, `htdemucs_ft`, gerekirse 7/24 indirme cihazı + Modal. (Sözler: YouTube altyazısı 2026-10-16'da yapıldı, aşağıda; LRCLIB / Whisper / zorlamalı hizalama şimdilik yok. Düzeltme: LRCLIB 2026-10-16'da, Whisper yedeği 2026-11-04'te geldi, madde 20; zorlamalı hizalama yine yok.) ✅ 2026-10-20 ikinci işçi Güven'in PC'sinde. ✅ 2026-10-27 **bulut ses işçisi** (Emircan, `21a8abb`, `369872a`): ev PC'si kapalıyken sunucudaki kap `karaokeio-isci` ("Bulut", `--yedek`) iş alır; indirme ev tipi sticky proxy (DataImpulse), ayırma Replicate (`cjwbw/demucs`, Modal'a geçilmedi); yayında 2 video GEÇTİ → [[KIO YouTube Ses Tasarımı]] "Bulut ses işçisi". DataImpulse parolası yenilenmeyecek (Emircan, 2026-10-27, kapandı). ✅ 2026-10-27 LRCLIB'nin az satırlı (bozuk) sonucu reddedilir (`bf07ded`, `lrc_yeterli`, sunucuda). ✅ 2026-10-27 aşama süreleri işçi günlüğünde (`c7d2809`); Replicate'ten mp3 çıktı denendi, reddedildi (25 ms senkron kayması), FLAC kalır. ✅ 2026-10-27 yavaş proxy IP'si: yt-dlp bilgisi bir kez çıkarılır (`--load-info-json`), bilgiye 60 sn sınır (`9acd53e`, sunucuda; Hata #30; canlıda doğrulandı: YouTube tarafı 409 → 10 sn). ✅ 2026-10-27 Replicate ısıtma: oda açıkken model 120 sn boşta kaldıysa kısa ayırma (`6a565ff`, `7cbb8b2`, sunucuda); ~1.5 dk video 44 sn; garanti değil (model bazen 2 dk içinde kapanıyor), sürekli açık dağıtım önerilmedi. ✅ 2026-10-27 ısıtma yalnız etkin oyuncu varken: 20 dk sayfaya dokunmayan `/dublaj/durum` `etkin`'de sayılmaz, oda kapanmaz (`03505db`, sunucuda; Emircan'ın kararı). [ ] m4a'ları paralel kodlama (~7 sn; kullanıcıya soruluyor). [ ] `htdemucs_ft`.
   - [~] **Altyazı ekle** (2026-10-16, Emircan). ✅ 2026-10-16 araştırma (Güldür Güldür `oH4QI5go_kg`): metin YouTube ~93 / Whisper ~88, zaman YouTube ~89 / Whisper ~99; zorlamalı hizalama 6.3 sn; ECAPA ile kim konuşuyor tek kişili replikte %93 → [[KIO YouTube Ses Tasarımı]] "Altyazı ve kim konuşuyor". Uygulama planı (A0–A6) **onaylanmadı**: kullanıcı ağır buldu ("youtube subtitle ile devam edilir", "kişi ayırmayı yapmayayı insanlar videodan kendileri belirler") → [[KIO Karar Günlüğü]]. ✅ 2026-10-16 YouTube altyazısı (`3b548c7`): işçi altyazıyı sesten önce çeker (`kio/modes/dublaj/altyazi.py`, 1.00 sn kayması düzeltilir), sesi hazır videoya yalnız altyazı işi; telefonda sitenin görünümünde altyazı + "Altyazıyı kapat / aç", kayıtta replik, müzik videosunda solda "Şarkı sözleri" (çalan satır sarı, bölüm işaretli satır sahibinin renginde; `59523a0` YouTube Music tarzı, kıta araları). Yerel sınama GEÇTİ (`test_altyazi.py`, `test_dublaj.py`). ✅ Sunucuya gönderim (`59523a0`) + işçi yeniden başlatıldı; yayında Güldür Güldür altyazısı (149 satır) geldi. ✅ 2026-10-16 müzikte sözler önce LRCLIB'den (`32a2bbe`, sunucuda); kullanıcı yayında denedi, beğendi. ✅ 2026-10-16 sözler yalnız müzikte: üç kapı + odanın "Sözleri gizle / göster" düğmesi (`9c355b0`, sunucuda). [ ] Gerçek YouTube altyazısıyla yayında ve gerçek telefonda deneme (yükleyici altyazılı, altyazısız, müzik videosu). [ ] Güven'e haber. Şimdilik yok: zorlamalı hizalama, Whisper yedeği, kim konuşuyor (ECAPA), A0 veri modeli, LRCLIB şarkı hattı. (2026-11-04: Whisper yedeği ve dil seçimi uygulandı, madde 20 Aşama 2; zorlamalı hizalama, kim konuşuyor, A0 yine yok.)
11. [~] **Oda sistemi: oda kur, kodu paylaş, kodla katıl** (2026-10-20, Güven). ✅ 2026-10-20 Dublaj'da (Faz A1): `/dublaj/` giriş ekranı, oda `/dublaj/o/<KOD>/`, boş oda 5 dk sonra kapanır. Kalan: A2 (kurucu yetkileri), E (Hep birlikte ve Sırayla, şarkı seçme gelince). Önce Dublaj (`/dublaj/o/<KOD>/`, 6 karakterli kod, yanlış koda IP başına sınır), sonra Hep birlikte ve Sırayla (madde 1'e bağlı: oda başına şarkı) → [[KIO Oda ve Final Miks Planı]] §2.
12. [x] **Final ses miksi ve dinleme** (2026-10-20, Güven; final mp3, Hep birlikte'de orijinal vokal varsayılan ~%15, miksi herkes değiştirir). ✅ 2026-10-20 Dublaj (Faz B): 🎚️ paneli, önizleme, mp3 final, Finali izle. ✅ 2026-10-20 Hep birlikte (C1 + C2): miks masası telefonda ve `/host`'ta, `mixdown` `hazirla` / `topla`. ✅ 2026-10-20 Sırayla (C3): Birleştir'den sonra miks masası, `birlesikN-K.mp3` + mp4. Faz C bitti; sıradaki isteğe bağlı: bölüm bölüm kısma (D). Müzik, orijinal vokal ve eklenen kayıtlar için ayrı seviye; önizleme telefonda anında, final sunucuda aynı dengeyle ve uygulamada çalar (Dublaj'da sessiz videoyla eşli). Sıra: Dublaj → Hep birlikte → Sırayla; belirli yerlerde kısma ikinci aşama → [[KIO Oda ve Final Miks Planı]] §3.
13. [ ] **Final dinleme ve Hype ekranı** (2026-10-20, Güven; Emircan mix ekranını ayrı ekrana taşırken paralel). Oda finali birlikte dinler; Hype o anki bölüme ve seslendirene +100 yazılır, odanın genel puanına da (sayaç) eklenir (kişi başına bölüm başına 3 hak, bekleme yok, kendi bölümüne yok, düette ikisine tam, dalga +50; emoji Hype alttan yağar, sol alttan HYPE yazısı dalgası); sağda canlı lider tablosu (Kişiler / Bölümler), her basış anında ve animasyonlu. Önce Dublaj (`/dublaj/o/<KOD>/dinle/`), sonra Hep birlikte ve Sırayla. Durum: açık sorular cevaplandı, ✅ H1 çekirdek (`kio/dinleme.py`, `tools/test_dinleme.py` GEÇTİ); ✅ H2 Dublaj adaptörü (`kio/modes/dublaj/dinleme.py`, WS sınaması GEÇTİ); ✅ H3 dinleme sayfası (`/dublaj/o/<KOD>/dinle/`, ortak `kio-dinle.js`, `test_dinleme --sayfa` GEÇTİ); sıradaki H4: final haritası + mix ekranında 🎧 (Emircan). Teyit bekleyen: Sırayla'da uzun bölümde 1,2 sn'de bir ek hak → [[KIO Final Dinleme ve Hype Planı]].
14. [ ] **Raporlama ve oylama** (2026-10-24, Güven). Odada yönetici yok; uygunsuz davranana oda oylamayla yaptırım uygular (hedef hariç bağlıların yarısından fazlası, en az 2 Evet, 60 sn): **susturma** (kayıtları kimsede çalmaz ve finale girmez, sohbete yazamaz), **bölümü finalden çıkarma** (silinmez, çizgili), **profil fotoğrafını gizleme** (yeni foto yüklenemez). Fotoğraf raporu raporlayanda hemen gizler, sunucuda 30 gün saklanır. Hepsi oda boyunca, kaldırmak da oylamayla; 2 kişilik odada yalnız "benim için". Önce Dublaj. Durum: açık sorular onaylandı (uygunsuz ad da, raporlara `tools/raporlar.py` ile bakılır, susturulanın bölümü Hype'ta atlanır); ✅ M1 çekirdek (`kio/oylama.py`, `kio/rapor.py`, `tools/test_oylama.py` GEÇTİ); ✅ M2 Dublaj sunucusu (`kio/modes/dublaj/oylama.py`, `test_oylama --ws` GEÇTİ); ✅ M3'ün çoğu 2026-11-02 (ada tıklayınca rapor / oylama menüsü, oylama bandı, telefonda çalmama, `test_oylama --sayfa` GEÇTİ); ✅ M4 `tools/raporlar.py` (2026-11-09); ✅ 2026-11-23 rapor kapsamı genişledi: sohbet mesajı, kayıt, altyazı, emoji (kopyasıyla 30 gün), bölüm panelinden "Kaydı raporla" finalden çıkarma oylamasını açar, yönetim `kayit-sil` / `mesaj-sil` / `emoji-sil`; kalan: bölüm panelinden rapor olmadan finalden çıkarma oylaması → [[KIO Raporlama ve Oylama Planı]].
15. [~] **Not alınanlar (2026-10-29, Güven).** Birincisi yapıldı (Ayarlar'da 🎤 Açık / Kapalı kalktı, kişisel vokal yalnız 🎤 sürgüsü; kayıtta kendi bölümünde vokal kısılmaz); altyazı düğmesi bekliyor.
    - ✅ 2026-10-29: Kontrol panelindeki **orijinal vokal açık / kapalı** düğmesi kalksın. Orijinal vokal hep açık olacak şekilde tasarlansın; değiştirmek isteyen ses çubuğundan (🎤 sürgüsü) ayarlasın.
    - **Altyazı bazen yüklenmiyor:** yenisini istemek için bir düğme. Yeri: altyazıyı açıp kapadığımız yerin yanı ya da Ayarlar (çark). Bağlantılı (2026-11-04): durumu bir kez `yok` kaydedilmiş videoda Whisper kendiliğinden çalışmaz (`ses.py` `iste` yalnız hiç sorulmamış videoya altyazı işi açar; koddan, sınanmadı); YouTube'un yanlış dil etiketi de bir sebep olabilir → [[KIO Hata Günlüğü]] "Açık / bilinen".
16. [x] **Giriş ekranı, Sırayla'nın kalkması, Dublaj düzeni, TR / EN** (2026-10-29, Güven). ✅ 2026-10-29 hepsi yapıldı (ayrıntı [[LogKareoke]]): Sırayla silindi; `/dublaj/` yeni giriş ekranı (`static/giris.html`); Dublaj'da sütunlar, İndirme'de geri düğmesi altta, kayıt bölüm sonunda durur; `KIO.dil` + `kio-dil.js`. İstek: Sırayla modu tamamen kalkar; yeni giriş ekranı (mikrofonlar X olur, hoparlörler kenarlardan gelir, sonra bugünkü profil kartı; OYNA! → oda kur / katıl; taslak `Desktop\KareokeIOresimler\landing\`); Dublaj'da orta panel küçülür, sözler / altyazı ve sohbet sütunları genişler; herkes Hazır deyip İndirme açılınca geri dönüş düğmesi İndir'in altına iner; kayıt seçilen bölümün sonunda kendiliğinden durur; sağ üstte bayraklı Türkçe / İngilizce geçişi.
17. [x] **Dublaj: "?" açıklamaları, Hype podyumu, Hype'a geçiş animasyonu** (2026-10-29, Güven). ✅ 2026-10-29: uzun açıklamalar "?"'de (ekranın ortasında panel; miks kartı, Ayarlar), miks kartında "kayıtlı bölümde orijinal vokal" satırı kalktı, Ayarlar satırları hizalı, Hype'ta podyum (ilk üç, Hype puanı), "← Çekime dön" Devam'ın altında, Çekim → Hype'ta mikrofonlar X olur ("HYPE!") → [[LogKareoke]].
18. [x] **Hep birlikte kaldırıldı; site yalnız Dublaj** (2026-11-02, Güven). `/birlikte/`, `/host` ve uçları 404; `phone.html`, `host.html`, `kio/mixdown.py`, `tools/mix.py`, `sim_takes.py`, `test_party.py`, `sahte_sarki.py` silindi; `kio/party/server.py` ince site sunucusu; `tools/party.py` şarkı istemez (`--veri`); sunucuda `--veri /songs/_dublaj`, Dockerfile'dan librosa / soundfile / segno çıktı; `gonder.py --sarki / --cal` kalktı. Sunucudaki eski şarkı klasörleri elle silinecek (`_dublaj` kalır) → [[KIO Karar Günlüğü]].
19. [x] **Şarkı sırası: oyuncu başına en çok 3 şarkı** (2026-11-02, Güven). ✅ 2026-11-02 uygulandı (Güven, taslağı denedikten sonra: "taslak guzel bunu uygulamaya gecirelim"): sıra oyla öne alınır (👍), İndirme'de herkes "⏭ Sıradaki şarkı" deyince sıradakine geçilir, link kutusu sıraya ekler (oda boşsa hemen açar), yalnız ekleyen çıkarır, uygunsuz şarkı oylamayla çıkar (`sira.py`, `tools/test_sira.py`) → [[KIO Şarkı Sırası Planı]].
20. [~] **Dublaj: Emircan'ın revizeleri** (2026-11-04, Emircan: "önce plan yapalım sonra iş") (alan: Emircan; 2026-11-23'ten beri işi Güven ilerletiyor). İstek ve seçenek cevapları aynen [[LogKareoke]]'de, kararlar [[KIO Karar Günlüğü]]'nde.
    - [x] Aşama 1 ✅ 2026-11-04 (`e21600b`, sunucuda): "Ses hazırlanıyor / işleniyor / kuruluyor"; "N hakkın kaldı" / "hakkın doldu"; orijinal vokal varsayılan %100 (kart ve mp3, kayıtlı bölümde yine kapalı); 🎤 🎵 tıkla %0, tekrar tıkla eski düzey; Hype ve İndirme'de kişisel düzey o aşama için. Çekim'de oynatıcı denetlendi: her cihazda ayrı, kod değişmedi. Gerçek telefonda denenmedi.
    - [x] Aşama 2 ✅ 2026-11-04 (`eda5f6d`, `ab365eb`, `0bf5998`, sunucuda): YouTube altyazısı ve LRCLIB yoksa ayrılmış vokalden Whisper (bulutta Replicate, evde faster-whisper; ses hazır olduktan sonra); Latin olmayan yazı Latin harfleriyle (`latinle`, `kio/romanize.py`: zh, ja, ko, ru, ar; asıl yazı saklı, çark → 🔤 Altyazı yazısı; [[KIO Değişmezler]] #1); 💬 yanında dil menüsü (bu cihaz, Orijinal + 18 dil), seçilen dile DeepSeek çevirir, video + dil için saklanır. 2026-10-16 "altyazı yalnız YouTube'dan" ve "önce yalnız orijinal dil" kararlarını değiştirdi ([[KIO Karar Günlüğü]]). YouTube'un kendi çevirisi denendi, iki yoldan da olmadı. Sınama `tools/test_ceviri.py` GEÇTİ; yayında Gangnam Style → Türkçe GEÇTİ → [[KIO YouTube Ses Tasarımı]] "Altyazıda dil seçimi, çeviri ve Whisper yedeği (uygulandı, 2026-11-04)".
    - [ ] Kalan: Whisper'ın yayında gerçek altyazısız videoda uçtan uca denenmesi; gerçek telefon; evde faster-whisper yolu (çalıştırılmadı); YouTube yanlış dil etiketi ([[KIO Hata Günlüğü]] "Açık / bilinen"); Arapça Latin kaba (DeepSeek'le harekeli okunuş sonra); Güven'e haber.

### Proje özeti
- **Asıl fikir:** Çok cihazlı karaoke oyunu. Müzik yüklenir, vokal ayrılır, parçalar oyunculara dağıtılır, herkes kendi telefonundan kaydeder, kayıtlar birleşip birlikte dinlenir.
- **İçerik hazırlığı (`prepare.py`):** Müzik videosundan vokalsiz karaoke videosu, zamanlanmış sözler ve solist parçaları üretiliyor.
- **Oyun (`tools/party.py`):** PC'den ev Wi-Fi'ında web uygulaması. Telefonlar QR ile katılır, herkes aynı anda kulaklıkla söyler, kayıtlar `kio/mixdown.py` ile birleşir.
- **Kapsam:** Kişisel, aile içi kullanım. Hukuk konusu kapsam dışı (kullanıcı kararı).

### Kalıcı kurallar (kullanıcı)
- Karaoke altyazısı **şarkının orijinal dilinde, ama her zaman Latin alfabesiyle** olur.
- Şarkıcılar **Solist 1, 2, 3…** diye adlanır. Sıra ilk duyuluşa göredir, her solist ayrı ayrı yanar.
- Sözler webden bulunur. Kim hangi bölümü söylüyor, işaretlenir.

### Ortam
- Windows 11, RTX 4060 Laptop (8 GB), CUDA.
- venv: `.venv`, `--system-site-packages` ile kuruldu. Global torch 2.9.1+cu126 **ezilmemeli**.
- demucs 4.1.0 `--no-deps` ile kuruldu. Ayrıca: faster-whisper 1.2.1, pypinyin, librosa, speechbrain.
- Kurulum sırası README'de.
- ctranslate2 için önce `import torch` gerekiyor (cublas DLL).
- Proje git deposu (2026-10-05). `.env` (API anahtarı), `.venv`, şarkı klasörleri ve üretilen medya depoya girmez (`.gitignore`).

### Pipeline (`prepare.py`) ne yapıyor
1. **Kaynak:** URL (yt-dlp), yerel dosya ya da hazır şarkı klasörü. `--max-seconds N` ile ilk N saniye alınır.
2. **Ayırma:** demucs `htdemucs_ft --two-stems=vocals` → `vocals.wav`, `instrumental.wav/.mp3`.
3. **Söz çıkarma:** faster-whisper large-v3 (fp16) ve kelime zamanları.
   - Ayarlar ölçülerek seçildi: `condition_on_previous_text=False`, `vad_filter=False`, `hallucination_silence_threshold=2.0`.
   - `lyrics.source.txt` varsa sözler Whisper'a ipucu (hotwords) verilir, `temperature=0` olur.
   - Tekrar-duyarlı Viterbi ile kaynak sözlerle hizalanır (`kio/align.py`).
4. **Solistler:** `singers.json` elle yazılır ya da `lyrics.source.txt` içindeki `[Ad]` etiketlerinden otomatik üretilir (`"auto": true`).
5. **Latin alfabesi:** Sadece Çince (pypinyin).
6. **Altyazı:** ASS `\kf` dolumu. Çok solistli satırlar renk bantlarına bölünür, üstte solist anahtarı durur. Uzun satırlar eşit parçalara bölünür.
7. **Render:** h264_nvenc. Sesli kaynakta 1280×720 düz zemin.
8. **Çıktılar:** `song.json`, `lyrics.txt`.

### Test klasörleri (`%USERPROFILE%\Desktop\KaraokeIO-Test`)

| Klasör | Not |
|---|---|
| `sebnem-ferah-can-krklar` | tr. Kaynak söz yok, solist yok. |
| `eminem-lose-yourself` | en. Kaynak söz yok. |
| `chinese-monkeys-singing-english-translation` | zh→pinyin. 4 solist, videodan elle atandı. `lyrics.json` elle düzeltildi. |
| `herr-mannelig` | la. 2 solist (kadın/erkek, perde analizi). **Kaynak söz bekliyor** (letras.com 403). |
| `manga-dursun-zaman-ft-gksel` | tr. Kaynak söz: sozleri.co. 2 solist, tını kümelemesiyle. "Dursun zaman" satırlarında güven düşük. |
| `gotye-somebody-that-i-used-to-know` | en. Etiketli söz (lyricsjunction). Whisper hataları elle onarıldı (`edits` alanında). |
| `eminem-love-the-way-you-lie` | en. Etiketli söz (streetdirectory). 2 boşluk yeniden dinletildi, sondaki kopya silindi. |
| `fight-kulup` | tr. Etiketli söz (haberler.com), sansür açıldı. 4 solist. 0:58–1:02 Whisper duymadı, elle yayıldı. |
| `Yapilmayanlar/` | Limit testi girdileri (14 dosya). |
| `Limit-Test/` | Limit testi çıktıları, sadece pipeline, elle müdahale yok. |

`lyrics.whisper.json` = elle düzeltmeden önceki ham Whisper çıktısı.

---

## 2. Plan

İlkeler [[KIO Perspektifler]] §4'te:
- AI karar verir, pipeline uygular.
- Hata silinmez, işaretlenir.
- Kanıt pipeline'ın ürünüdür.
- Korpus regresyonu yapılır.
- Değişiklikler küçük tutulur.

Sınır numaraları (S1–S9) [[KIO Perspektifler]] §1'de. Her faz bitince korpus yeniden
koşulur ve önce/sonra karşılaştırması bu dosyaya yazılır.

### Kararlar
- [x] **K1 — Yapay zeka API'si: DeepSeek** (2026-09-29)
  - DeepSeek **sadece metin** işler: video karesi görmez, ses dinlemez. Bu yüzden şu işlere girer:
    - söz sayfası seçme ve metinden söz çıkarma
    - etiket normalizasyonu, sansür açma
    - Whisper anomalilerini metinden sınıflandırma
    - Arapçaya hareke ekleyip okunuş çıkarma
  - Videoya bakarak solist bulma (maymun klibi gibi) DeepSeek'le yapılamaz. O iş K5'teki ses kümelemesinde kalır.
  - API OpenAI uyumlu bilinir. Uç nokta ve model adları entegrasyon sırasında güncel dokümandan doğrulanacak.
  - Anahtar `.env` → `DEEPSEEK_API_KEY` olarak durur, loglanmaz, `song.json`'a yazılmaz.
  - Pipeline API'siz de çalışmalı: anahtar yoksa ilgili adım atlanır ve raporda yazar.
- [x] **K2 — Latin alfabesi dilleri: ja, ru, ar, ko** (öneri kabul edildi)
  - Aday kütüphaneler kurulumda değerlendirilecek: ja için cutlet/pykakasi, ko için Revised Romanization kütüphanesi, ru için tablo.
  - ar: kural tabanlı taban + DeepSeek ile hareke ekleme.
- [x] **K3 — Gömülü altyazı: şerit.** Kaynakta gömülü altyazı tespit edilirse sözlerin arkasına yarı saydam zemin şeridi konur.
- [x] **K4 — Şarkı olmayan içerik: girsin.** Meme ve konuşmalar da karaoke'ye girer. Faz 4 eleme değil, konuşmada kapsamı ve doğruluğu artırma işi.
- [x] **K5 — Solist ayırma: mevcut ECAPA tını kümelemesi otomatikleşecek.** pyannote yok, HF token gerekmez.
- [x] **K6 — Sunucu: şimdilik kapsam dışı** (kullanıcı: "pas geç", 2026-09-29). Aşağıdaki sorular Faz 5'e kalır:
  - GPU var mı, hangisi? (demucs ve Whisper large-v3 GPU'suz çok yavaş)
  - İşletim sistemi, RAM, disk
  - Erişim şekli (SSH?)
  - Faz 0–4 için gerekmiyor.

### Faz 0 — Ölçüm ve kanıt altyapısı (önce bu; iyileşmeyi kanıtlamanın yolu)
Perspektif: Evidence Collector, Reality Checker, Statistician.
- [x] **0.1 `report.json`, her şarkı için** (`kio/report.py`, pipeline'ın 6. adımı):
  - süre, dil ve dil güveni, kelime sayısı
  - **sesli süre kapsama %** (vokal RMS'e göre)
  - kaynakla eşleşme % (kaynak varsa)
  - işaretli bölümler, uygulanan otomatik düzeltmeler
- [x] **0.2 `qa.png` kontak sayfası** (`kio/qa.py`):
  - Her bölümden, her solist değişiminden ve her boşluktan (kırmızı etiket) birer kare, en çok 12.
  - Üstte başlık ve rapor özeti yer alır.
- [x] **0.3 Korpus koşucusu** (`tools/corpus.py`):
  - Kökteki ve bir alt seviyedeki `source.*` içeren klasörleri koşar.
  - Tabloyu `_corpus/<zaman>.md/.json`'a yazar, öncekiyle fark çıkarır.
  - Dil ayarı `song.json → lang` alanından gelir (yeni alan).
- [x] **0.4 Taban ölçüm:** aşağıda.

**Bitti sayılır:** Tek komutla korpus tablosu ve her şarkının `qa.png`'si üretiliyor. ✅ 2026-09-29

#### Taban ölçüm — `_corpus/20260929-134737` (22 şarkı, hatasız)

| şarkı | dil | görüntü | kelime | kapsama | boşluk adet/sn | 0-süre | kaynak satır | solist |
|---|---|---|---|---|---|---|---|---|
| chinese-monkeys | zh | ses | 27 | 100% | 0 / 0 | 0 | - | 4 |
| eminem-lose-yourself | en | ses | 796 | 98% | 1 / 2.4 | 1 | - | 0 |
| eminem-love-the-way-you-lie | en | ses | 739 | 98% | 1 / 2.4 | 5 | 60/60 | 2 |
| fight-kulup | tr | ses | 879 | 92% | 1 / 30.2 | 0 | 128/128 | 4 |
| gotye | en | ses | 361 | 91% | 3 / 8.2 | 1 | 41/42 | 2 |
| herr-mannelig | la | ses | 144 | 68% | 4 / 55.0 | 0 | - | 2 |
| manga-dursun-zaman | tr | ses | 161 | 56% | 7 / 116.5 | 1 | 21/22 | 2 |
| sebnem-ferah | tr | ses | 129 | 81% | 5 / 32.1 | 0 | - | 0 |
| L/atma-turku | tr %98 | 640x360 | 31 | 40% | 3 / 15.9 | 1 | - | 0 |
| L/attack-on-everynyan | ja %95 | 640x360 | 45 | 49% | 3 / 12.8 | 1 | - | 0 |
| L/bing-chilling | zh %77 | 516x360 | 37 | 100% | 0 / 0 | 1 | - | 0 |
| L/super-idol | zh %94 | 208x360 | 35 | 93% | 0 / 0 | 0 | - | 0 |
| L/sim-sim-salabim | en %96 | 304x240 | 84 | 91% | 0 / 0 | 0 | - | 0 |
| L/song-740a01 (Arapça) | ar %94 | 640x360 | 8 | 100% | 0 / 0 | 0 | - | 0 |
| L/videoplayback | ja %39 | 400x224 | 52 | 79% | 1 / 2.9 | 9 | - | 0 |
| L/videoplayback-1 | ar %99 | 192x144 | 57 | 100% | 0 / 0 | 0 | - | 0 |
| L/boss-music | ru %98 | 480x360 | 52 | 59% | 1 / 17.1 | 0 | - | 0 |
| L/baby-bob-carrot | en %97 | ses | 33 | 80% | 0 / 0 | 0 | - | 0 |
| L/boiling-poo | en %99 | ses | 33 | 98% | 0 / 0 | 1 | - | 0 |
| L/monke | en %92 | ses | 14 | 46% | 3 / 12.6 | 0 | - | 0 |
| L/russolo | en %95 | ses | 17 | 92% | 0 / 0 | 0 | - | 0 |
| L/your-phone-linging | en %48 | 640x344 | 6 | 46% | 1 / 2.3 | 0 | - | 0 |

Ortalama kapsama **%80**, toplam **34 boşluk / 310 sn**.

**Ölçümün sınırı (bulgu):** Boşluklar ipucusuz Whisper'a dinletildi (`scratchpad/probe_gaps.py`, dosyaya yazmaz).
- **Sahte boşluk:** maNga (7), Şebnem Ferah (4) ve Fight Kulüp (1) boşluklarında çıktı "Altyazı M.K." / "Allah'a emanet olun" / boş. Bunlar Whisper'ın bilinen uydurmaları; orada söz yok. Büyük ihtimalle vokal kanalına sızan distorsiyonlu gitar ya da çığlık. Yani rock şarkılarında **kapsama düşük görünür ama söz eksik değildir.**
- **Gerçek boşluk:** Herr Mannelig'in 3 boşluğunda gerçek şarkı var.
- **Sonuç:** Boşluk tek başına "kaçırılmış söz" demek değil. Faz 2.1'deki dedektör her boşluğu bu yoklamayla doğrulamalı: ipucusuz Whisper + `HALLUCINATION` filtresi. Metin çıkıyorsa gerçek boşluk, çıkmıyorsa sızıntı.

### Faz 1 — Deterministik düzeltmeler (API yok)
Perspektif: Video Streaming, i18n, Minimal Change.
- [x] **1.1 S1 — Yerleşim ölçeği** ✅ 2026-09-29
  - Yapılan: 720p altındaki videolar render'da 720 yüksekliğe büyütülüyor (`render.canvas_size`). Altyazı bu tuvale göre yazılıyor.
  - `subtitles.layout`: boyut yüksekliğe göre, satır genişliğe sığmıyorsa önce satır kısalır (en az 14 karakter), o da yetmezse yazı küçülür. Yan boşluk genişliğin %5'i.
  - Solist anahtarı genişliğe göre küçülüyor.
  - Doğrulama: Super Idol 416×720 (14 karakterlik satırlar), Arapça 960×720, Rusça 960×720 karelerinde taşma yok. 1280×720'de boyut aynı (48), maymun klibinde bozulma yok.
  - Bilinen: 4 solistli dikey videoda anahtar çok küçülür (~10px). Korpusta böyle örnek yok.
- [x] **1.2 S4 — Karışık yazı tokenleri** ✅ 2026-09-29
  - `romanize._join`: Çince olmayan diziler bitişik kalıyor ("Super Idol de", "re ai 105").
  - `transcribe.word_gap/join_words`: boşluksuz dillerde iki Latin kelime arasına boşluk giriyor (altyazı ve satır metni).
  - Doğrulama: Super Idol karesi, birim test ("あ、I wish お前").
- [x] **1.3 S2 — Latin alfabesi eklentileri** ✅ 2026-09-29
  - **ja: cutlet** (MeCab/unidic-lite). pykakasi denendi, elendi: 日→"nichi", は→"ha" okuyordu.
    - Whisper Japoncayı karakter karakter bölüyor (人/類). Metnin tamamı cutlet'e verilir, sözcükler parçalara eşlenir, sözcük düşmeyen parça öncekine katılır (zamanı da).
    - Çekim ekleri bitişir: "omoidashita".
  - **ru:** tablo (BGN/PCGN'ye yakın).
  - **ko:** korean-romanizer.
  - **ar:** harekesiz tablo, sadece taban ("hmud hbibi", "al-'bas"). Kısa ünlüler yazılmadığı için okunuş tahmin edilemiyor; iyileştirme 3.3'te DeepSeek ile.
  - Doğrulama:
    - ja: "sono hi, jinrui wa omoidashita.", "a, I wish I were a bird.", "omae ga hontou no neko ka ne?"
    - ru: "Mish, u menya dlya tebya"
    - ko: sadece birim test ("annyeonghaseyo gangnamseutail"), **korpusta Korece örnek yok**, kullanıcıdan istenecek.
  - Not: Japonca kliplerde rapordaki kelime sayısı düştü (45→27, 52→15). Gerileme değil, karakter parçaları kelimeye birleşti.
- [x] **1.4 S3 — RTL** ✅ 2026-09-29
  - Kare incelemesi: libass kelime sırasını doğru diziyor, sadece `\kf` dolumu kelime içinde ters akıyordu.
  - Sağdan sola satırlarda (`unicodedata` R/AL) `\kf` yerine `\k` kullanılıyor: kelime bir anda boyanıyor, sağdan sola ilerliyor.
  - Latin modunda (varsayılan) zaten sorun yok.
- [x] **1.5 S8 — Şerit (K3)** ✅ 2026-09-29, **tespit yerine her videoda**
  - Tespit denendi, işe yaramadı: alt bantta çerçeveli parlak yazı pikseli ölçütü (`scratchpad/burnin_probe.py`).
    - Gerçekten altyazılı Attack on Everynyan: 0.002 (medyan)
    - Altyazısız Rusça TV stüdyosu: 0.024, your-phone-linging: 0.021
    - Güvenilir tespit OCR ya da metin tespit modeli gerektiriyor.
  - Karar: şerit (KIOBOX stili, BorderStyle 3, %62 opak siyah) her **videolu** kaynakta, sadece satır ekrandayken ve satırın arkasında. Sesli kaynakta düz zemin olduğu için yok.
  - Kullanıcı istemezse ya da tespit istenirse tekrar ele alınır.
  - Doğrulama: Attack on Everynyan'da sözler gömülü altyazının üstünde okunuyor. Bing Chilling ve Rusça karelerde şerit rahatsız etmiyor.

**Bitti sayılır:** Limit-Test karelerinde S1–S4 ve S8 görünmüyor. Korpus tablosunda gerileme yok. ✅ 2026-09-29 (`_corpus/20260929-140506`: 22/22 hatasız, kapsama ve boşluklar tabanla aynı).

### Faz 2 — Kendini onaran söz çıkarma (API yok) ✅ 2026-09-29
Perspektif: Data Remediation, Voice AI, Statistician.

Kod: `kio/repair.py` (yeni adım, `prepare.py` [3/6] içinde, Whisper'dan sonra hizalamadan önce).
- `lyrics.json` ham kalır. Onarılmış kelimeler `lyrics.repair.json`'da önbelleğe alınır; anahtar kelimeler + kaynak + dil + `VERSION`.
- `--force repair` yeniden çalıştırır.

- [x] **2.1 Tespit** (dosya `anomaly.py` yerine `repair.py` içinde). Beş aile:
  - **boşluk:** vokal var, kelime yok, ≥2 sn.
  - **döngü:** aynı satır metni art arda ≥3 kez ve kaynakta bu kadar tekrar yazılı değil.
  - **sıfır:** 8 kelimelik pencerede ≥4 sıfır süreli kelime (ipucu kopyası).
  - **duyulmadı:** hizalamanın sadece tahminle yerleştirdiği (U) satırlar.
  - **uzamış (yeni):** >4 sn ve olasılığı <0.5 olan kelime. Sonu 1 sn'ye kırpılır, arkasındaki boşluk ortaya çıkar. Fight "Kulüp" 25 sn'ye uzamış, Ezhel'in girişini örtüyordu.
  - Pencereler bağlamla (±0.75 sn) genişletilir, 1.5 sn'den yakın olanlar birleşir.
- [x] **2.2 Onarım:**
  - Pencere 15 sn'lik parçalarla yeniden dinlenir (`transcribe.listen`, aynı ayarlar, model bir kez yüklenir).
  - İpucu = önceki ve sonraki duyulan satır arası (en çok 12 satır, fazlaysa sadece duyulmayanlar).
  - Parça sonundaki uydurma kuyruğu atılır (`_trim_tail`). Kuyruk olasılıkları 0.00–0.14, gerçek kelimeler 0.98+.
  - Parçalar sınırda ortak kelime dizisinden birleşir (`_merge`).
  - Kabul şartları:
    - Puan = süreli, olasılığı ≥0.3 ve bölgenin sözlerine benzeyen kelime sayısı − sıfır süreli kelime. Yeni > eski olmalı.
    - Kaynak varken emin olunan yeni kelimelerin ≥%50'si sözlere benzemeli.
  - Her karar `lyrics.repair.json → edits/flagged/bleed`'e sebebi ve puanlarıyla yazılır.
  - **Denenip bırakılanlar:**
    - Parçaları ±2 sn örtüştürmek: yarım cümleyle başlayan parça satır atladı, son parça neredeyse boş kaldı.
    - Eşik +2: gerçek onarımları da engelledi.
- [x] **2.3 Karantina ve sızıntı:**
  - Kabul edilmeyen pencere `flagged` olur. Kelime uydurulmaz, elle yayılmaz.
  - Boşluk penceresinde ipucusuz dinlemede de hiçbir şey çıkmazsa `bleed` (sızıntı) sayılır.
  - Rapor: `bleed_seconds`, `coverage_without_bleed`, boşluklara `kind`. `qa.png` sızıntıyı göstermez.
  - "Kayıp yok" hesabı ayrı alan olarak eklenmedi; kapsama + sızıntı + işaretli pencereler aynı bilgiyi veriyor.
- [x] **2.4 S6 — Dil:** faster-whisper'ın çok parçalı dil tespiti denendi, **işe yaramadı**.
  - Herr Mannelig tek parça la %42 → dört parça it %63. İkisi de yanlış, İsveççe ilk 4'te bile yok. Kısa kliplerde fark yok.
  - Yapılan: güven <%50 ise rapor ve `qa.png` "BELİRSİZ" der.
  - Asıl çözüm Faz 3: kaynak sözün metninden dil tespiti (DeepSeek ya da metin tabanlı dil tanıma).
- [x] **2.5 `no_speech_prob` elemesi:** Ayrı değişiklik gerekmedi. Elenen segment boşluk olarak görünüyor, onarıma giriyor, sonuç raporda.
- **Ek:**
  - `HALLUCINATION` filtresine "Allah'a emanet olun" ve tek başına "MÜZİK" eklendi.
  - Elle yazılmış `singers.json`'daki vokaliz parçaları onarımda söz sayılıyor. Yoksa maymun klibinde "a~a~a~~" yerine Çince uyduruyordu.
  - Rapor: aynen tekrar yazılmış kaynak satırlarından biri duyulduysa hepsi duyulmuş sayılıyor (maNga 18/22 görünüyordu, gerçek 22/22).

**Bitti sayılır:** Gotye, Eminem ve Fight Kulüp'ün ham Whisper çıktısından (`lyrics.whisper.json`) başlayınca elle yaptığım onarımlar otomatik çıkıyor ya da işaretleniyor. ✅

#### Doğrulama — ham çıktıdan otomatik onarım vs elle (`KaraokeIO-Test/_eval`, kopyalar)

| şarkı | ham | elle düzeltilmiş | otomatik onarım (v9) |
|---|---|---|---|
| Gotye | 328 kelime | 361 kelime, %91, 41/42 | 361 kelime, %92, 42/42. Nakarat döngüsü + son uydurma düzeldi, 58–63 sn sızıntı |
| Love The Way You Lie | 688 | 739, %98, 60/60 | 742, %98, 60/60. 0:52 ve 3:26 boşlukları + son uydurma düzeldi |
| Fight Kulüp | 786 | 879, %92, 128/128 | 870, %91, 126/128. Ezhel bölümü elle yapılanla neredeyse birebir (tek fark bir satırda kelime sırası). 0:58–1:02 **işaretlendi** |

- Fight 0:58–1:02 notu: Whisper'ın "Fahndung grasta" duyduğu kelimelerin olasılığı 0.00, yani ipucundan kopya. Elle yaptığım "yayma" da uydurmaydı. Doğru davranış işaretlemek.

#### Korpus — `_corpus/20260929-160125` (22/22 hatasız)
- Ortalama kapsama %80 → **%83**. Boşluk 34 / 310 sn → **30 / 248 sn**, kalan boşlukların çoğu sızıntı olarak ayrıldı.
- Elle dokunulmamış kayıtlarda:
  - Herr Mannelig %68 → %84
  - ATMA TÜRKÜ %40 → %62
  - videoplayback %79 → %94
  - Attack on Everynyan %49 → %54
  - monke %46 → %52
- Sızıntı hariç kapsama:
  - maNga %61 → **%84** (76 sn sızıntı)
  - Şebnem Ferah %82 → **%95** (29 sn sızıntı)
- Elle düzeltilmiş şarkılar (Gotye, Eminem, Fight, maymun) bozulmadı.
- Bilinen:
  - Onarım ipucusuz kayıtta Whisper'ın rastlantısallığından etkileniyor (sıcaklık yedeği). Aynı klip iki koşuda birkaç kelime farklı çıkabiliyor (your-phone-linging 6↔10).
  - Eminem LTWYL'de 176–180 sn "I didn't lie": ham çıktıdan başlayınca eklendi, elle düzeltilmiş kopyada sızıntı sayıldı. Doğrusunu dinlemeden bilemiyorum.

### Faz 3 — Söz ve solist otomasyonu (K1 = DeepSeek, K5 = ECAPA) — 3.1 ✅ 3.2 ✅ 3.3 ✅
Perspektif: Voice AI (diarization), Prompt Engineer, Workflow Architect, Secrets.
- [x] **3.1 Söz bulucu** (`kio/lyrics_fetch.py`) ✅ 2026-09-29
  - **Plan değişti:** site kazıma yerine **LRCLIB** API (lrclib.net, anahtarsız, açık).
    - Arama motorları koddan gelen isteği engelliyor: DuckDuckGo "anomaly/challenge" döndürüyor, Bing sonuçları JS ile yüklüyor. Engel aşılmadı.
    - sozleri.co'nun site içi araması sonuç vermedi.
    - LRCLIB'de solist etiketi yok, bu yüzden solistler 3.2'den geliyor.
  - Sorgular: temiz başlık, şarkı, sanatçı, sanatçı + şarkı adının tek kelimeleri. Sonuncusu düşmüş Türkçe harfler için: "Can Krklar" → "sebnem Ferah Can" → Can Kırıkları.
  - Seçim: Whisper'ın ipucusuz duyduklarıyla örtüşme ≥%35, süre farkı ≤20 sn. Sanatçı başlıkta geçiyorsa +0.03 pay (Gotye'nin "Somebody" adlı kopyası yerine kendi kaydı seçilsin).
  - 503/429'da üstel bekleyip yeniden deniyor, istekler arasında 1 sn bekliyor.
  - `prepare.py`: kaynak yoksa ara, bulursa Whisper'ı ipucuyla yeniden çalıştır. Yeni adım `lyrics`, yeni bayrak `--no-fetch`. Kayıt `lyrics.fetch.json`'da (senkron sözler de orada, henüz kullanılmıyor).
  - Doğrulama:
    - **Şebnem Ferah:** Can Kırıkları, örtüşme %77, 44/48 satır.
    - **Lose Yourself:** 327 sn'lik kayıt (434 sn'lik değil), örtüşme %93, 92/93 satır, %98 kapsama.
    - **Herr Mannelig:** Haggard kaydı, 291 sn, **İtalyanca**. Kapsama %84 → %91, 34/40 satır.
    - **Meme klipleri:** hiçbirine söz seçilmedi (örtüşme %0–7).
  - **Düzeltme:** Herr Mannelig için yazdığım "büyük ihtimalle İsveççe" tahmini **yanlıştı**. Haggard versiyonu İtalyanca söyleniyor. Şarkının dili artık `it` (`song.json → lang`).
  - Not: Şebnem Ferah'ta sızıntı hariç kapsama %95 → %77 düştü. Gerileme değil: 3:57–4:26 "Ooh ooh aah" vokalizi ipucusuz koşuda "sızıntı" sayılıyordu, ipucuyla artık "işaretli".
- [x] **3.2 Sesten solist** (`kio/voices.py`) ✅ 2026-09-29
  - Satır başına ECAPA parmak izi, 2–4 küme (average linkage, kosinüs).
  - Seçim kuralı: silhouette ≥0.23, en küçük küme ≥%10, en az 12 satır. Tutmazsa tek solist. Deneyle ayarlandı (`scratchpad/voices_exp.py`):

    | şarkı | gerçek | seçilen | uyum |
    |---|---|---|---|
    | Love The Way You Lie | 2 | 2 | %99 |
    | Herr Mannelig | 2 | 2 | %100 |
    | Fight Kulüp | 4 | 4 | %100 |
    | maNga | 2 | 3 | %87 |
    | Gotye | 2 | 1 | ses tınısı ayıramıyor, tek solist sayıldı |
    | Lose Yourself, Şebnem | 1 | 1 | doğru |
    | maymunlar | 4 | – | 6 satır, az |

  - Öncelik: elle `singers.json` > `[Ad]` etiketleri > ses. Sonuç `"method": "ses"` ile önbellekli. Raporda "N solist (ses/etiket/elle)".
  - Uçtan uca doğrulama (`_eval/*-etiketsiz`, etiketler silinmiş kopyalar):
    - Love The Way You Lie: 2 solist, etiketliyle kelime uyumu **%99.2**
    - Fight Kulüp: 4 solist, **%100**
  - Konuşmada da çalışıyor: Sim Sim Salabim'de Haji ve Jonny ayrıldı. Satırların çoğu doğru, iki kişinin aynı satırda konuştuğu yerler bölünemiyor.
- [~] **3.3 DeepSeek** (`kio/llm.py`, `prompts/`) — altyapı hazır, **anahtar yok**, gerçek istekle test edilmedi
  - Belge kontrolü (api-docs.deepseek.com, 2026-09-29):
    - `https://api.deepseek.com/chat/completions`, Bearer anahtar
    - modeller `deepseek-flash`, `deepseek-v4-pro`
    - `response_format: {"type": "json_object"}`; istemde "json" geçmeli, içerik ara sıra boş dönebilir
  - Varsayılan model `deepseek-flash`, `DEEPSEEK_MODEL` ile değişir.
  - Görevler (plandakilerden daraltıldı, sebepleriyle):
    - **arabic_latin:** harekeli okunuş. Satır satır ve kelime kelime aynı sayı zorunlu, tutmazsa tablo yedeği.
    - **lyrics_language:** sözlerin dili Whisper'ınkinden farklıysa o dille yeniden yazıya dökme.
    - *Sayfa seçimi/çıkarma:* arama yok, LRCLIB zaten temiz metin veriyor. Gerek kalmadı.
    - *Sansür açma:* LRCLIB sözleri sansürsüz. Gerek kalmadı.
    - *Anomali sınıflandırma:* Faz 2'deki olasılık kuralları yetti. Gerek görülmedi.
  - Önbellek `llm.json` (anahtar = görev + istem sürümü + girdi).
  - Anahtar `.env` ya da ortam değişkeni. `.env.example` ve `.gitignore` eklendi, anahtar loglanmıyor. 401/402/403'te açık mesaj.
  - Anahtarsız davranış doğrulandı: adımlar atlanıyor, Arapça tablo yedeğiyle çıkıyor.
  - `tools/test_prompts.py`: 2 istem × 3 vaka (mutlu, kenar, hata). **Anahtarla 6/6 geçti** (2026-09-29).
  - Düşünme kapalı (`"thinking": {"type": "disabled"}`): açıkken 57 kelimelik Arapça 4000 jetonu düşünmeye harcayıp boş dönüyordu.
  - Arapça istem sürüm 2: tek harfli kelimeye ünlü (wa, li, bi).

**Bitti sayılır:** Yeni bir etiketli şarkı tek komutla, elle hiç dokunmadan Solist renkleriyle çıkıyor.
- Durum: Etiketsiz sözle tek komutta solistler sesten geliyor (Eminem, Fight doğrulandı). Sözler LRCLIB'den geliyor (3 şarkıda doğrulandı).
- Kalan: **tamamen yeni** bir şarkının sıfırdan tek komutla koşusu (korpustaki şarkıların ayrılmış vokalleri hazırdı).

#### Korpus — `_corpus` son koşu (22/22 hatasız)
- Ortalama kapsama %83, 35 boşluk / 255 sn (Şebnem'deki vokaliz yeniden sınıflandırması dahil).

### Faz 4 — Şarkı olmayan içerik karaoke'ye girer (K4)
- [x] **4.1 S7:** ✅ 2026-09-29. Dar pencere, dolgusuz tekrar, nida sınıfı, yerel ipucu filtresi kaldırıldı. Karışım denemesi ölçümle düşürüldü. Korpus ort. %83 → %86. Konuşma ve meme seslerinde kapsamı ve doğruluğu artırmak.
  - Konuşma/şarkı ayrımı sadece ayar seçmek için yapılır, eleme için değil.
  - Konuşmada Whisper'ı ayrılmış vokal yerine orijinal karışımda da denemek ve daha iyisini seçmek.
  - Gülme ve anlamsız sesler için işaretleme.
  - Doğrulama: ATMA TÜRKÜ 17–50 sn kapsaması, "Everynyan" türü özel sözcükler.

### Faz 5 — Oyun ve sunucu (sonra, K6'ya bağlı)
- [~] Çok cihazlı kayıt → tek mp3 temel sistemi (en baştaki "Multiple Device" hedefi).
  - ✅ 2026-10-01 birleştirme motoru (`kio/mixdown.py`, `tools/mix.py`, `tools/sim_takes.py`). Benzetimde ≤18 ms.
  - ✅ 2026-10-01 kayıt alma tarafı: parti modu (`tools/party.py`). K7 = PC'den yerel ağ web uygulaması, K8 = hep birlikte aynı anda.
  - [x] Gerçek telefonla deneme: ✅ 2026-10-05, tek telefon, güven 0.497. Çok telefonlu aynı anda deneme henüz yok.
  - `song.json`'daki `parts`/`singers` oyunun girdisi.
- [ ] Pipeline'ı kullanıcının sunucusunda servis olarak çalıştırmak (GPU durumuna göre).
