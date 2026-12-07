---
tags: [karaokeio, fikir]
guncelleme: 2026-11-04
---
# KIO Fikir İstasyonu

Henüz plana girmemiş fikirlerin görselleştirmeleri. Proje: [[KaraokeIO]]. Bir fikir kabul edilince [[KIO Plan]] yol haritasına madde olarak girer.

| Fikir | Dosya | Durum |
|---|---|---|
| Düzeltme İstasyonu | `duzeltme-istasyonu.html` (tarayıcıda aç) | Prototip, 2026-10-07 (Emircan). Karar bekliyor |
| Parti arayüzü (gartic.io tarzı) | `parti-arayuzu.html` (tarayıcıda aç) | Prototip, 2026-10-09 (Güven); 2026-10-10'da Düzeltme İstasyonu ile **birleşik taslak** oldu. Karar bekliyor |
| Sırayla seslendirme (bayrak modu) | `kio/modes/sirayla/` | **Plana girdi** ([[KIO Plan]] yol haritası 8), kod yazıldı 2026-10-08, düzenleyici + PC ekranı + kalıcılık 2026-10-09 (Emircan); sahte şarkıyla sınandı, gerçek telefonla sınanmadı |

## Düzeltme İstasyonu
Yapay zekâ kişi sayısını ya da bölüm zamanlarını yanlış ayarlarsa oda birlikte düzeltir. Emircan'ın tarif ettiği 8 adım:
1. Oda kurulur.
2. Video linki ya da playlist atılır.
3. Videolar çıkar, seçim yapılır.
4. Videonun vokali ayrılır.
5. Seçim: bölüm zamanlarını yapay zekâ mı belirlesin, oda manuel mi yapsın?
6. Yapay zekâ seçildiyse odadaki kişi sayısı esas alınır, bölümler kişilere dağıtılır. Manuelde herkes kendi rengini seçer, sesin olduğu yeri dikdörtgenle işaretler. Ekran ortaktır: başkasının değişikliği anlık görünür.
7. İleri'den sonra herkes kendi bölümlerini seslendirir.
8. Kayıtlar birleştirilir, son kullanıcıya sunulur.

Prototipte her adımın yanında altyapı paneli var: bugünkü kodda **var / uyarlanacak / yeni** olan parçalar ve dosyaları. 6. adımdaki düzenleyici çalışır; diğer kişilerin hareketleri canlandırmadır, veriler örnektir.

Prototipe eklenenler (Emircan'ın listesinde yoktu, onay bekliyor):
- Yapay zekâ seçilse de 6. adımda her bölüm elle düzeltilebilir; iki mod tek ekranda birleşir.
- 8. adımdaki "vokalle beraber" kayıtlar + enstrümantal diye yorumlandı; orijinal vokalin kalıp kalmayacağı açık soru.

Açık kararlar (prototipin "Karar bekleyenler" bölümü):
- Aynı bölüme iki kişi aynı anda dokunursa: son yazan mı kazansın, yoksa dikdörtgen kilitlensin mi?
- Şarkıda 2 solist, odada 4 kişi varsa bölümler sırayla mı paylaşılsın, yoksa iki kişi aynı bölümü birlikte mi söylesin?
- Playlist'te hepsi baştan mı hazırlansın, yoksa yalnız seçilen video mu? Her video GPU'da dakikalar sürüyor.
- Oda nerede çalışacak: ev Wi-Fi'ında PC mi, sunucu mu (K6)?

İlgili yol haritası maddeleri: telefondan şarkı seçme (1), vokal sınırlayıcı (3), klip kataloğu (5).

Çevrimiçi kopya (yalnız Emircan'ın hesabı ve paylaştığı kişiler açabilir): https://claude.ai/artifact/7z3Xtmh5dVF492UVC6wWRe

## Birleşik taslak (2026-10-10): Parti arayüzü + Düzeltme İstasyonu
Güven: "Emir'in HTML tasarımı ile benim dizaynı birleştirmemiz gerek." `parti-arayuzu.html` artık ikisinin birleşimi; `duzeltme-istasyonu.html` değişmeden duruyor.

**Karşılaştırma (birleştirmeden önce):**
| | Düzeltme İstasyonu (Emircan) | Parti arayüzü (Güven) |
|---|---|---|
| Güçlü | Linkten sonuca bütün akış (playlist, vokal ayırma, yapay zekâ/manuel); çalışan ortak zaman çizelgesi (çiz, taşı, uzat, canlı imleçler, değişiklik akışı); kartlarda korpustan gerçek yapay zekâ sonucu; ayrıntılı altyapı paneli ve haritası | Oyun hissi: avatar, lobi, sohbet, üç şarkıdan seçim, üç sütunlu sahne, tepki, podyum ve oylama; PC / telefon görünümü |
| Zayıf | Araç gibi görünüyor, oyun değil; puan, sohbet, tepki yok; düzenleyici masaüstüne göre | Şarkıyı hazır varsayıyor; bölüm yalnız solist başına, düzenleme yok |

**Birleşik akış (7 adım), görsel dil Güven'in:**
1. **Giriş** (Güven): avatar, takma ad. Kişinin rengi avatarın zemini.
2. **Lobi** (Güven + Emircan): oda kodu KIO-4821, QR, sertifika uyarısı, mod, tur, orijinal ses, sohbet; "odadaki kişi sayısı bölümlerde esas alınır" notu.
3. **Şarkı seçimi:** "Hazır şarkılar" sekmesi (Güven: 15 sn'de üç şarkıdan biri, hazırlama atlanır) + "Link ya da playlist" sekmesi (Emircan: 8 korpus klibi, yapay zekâ sonucu, katalogda / hazır rozeti).
4. **Hazırlama** (Emircan): indirme → vokal ayırma → söz çıkarma → onarım, dalga formları. Hazır şarkıda atlanır.
5. **Bölümler** (Emircan): yapay zekâ / manuel seçimi, şarkıya göre öneri, ortak zaman çizelgesi düzenleyicisi, seçili bölüm paneli, değişiklik akışı.
6. **Sahne** (Güven + Emircan): üç sütunlu sahne; sözlerin sahibi düzenleyicideki bölümlerden gelir; altında "Sıra sende! / Hazırlan… / Dinle" ve kendi bölümlerini gösteren mini çizelge.
7. **Sonuç** (Güven + Emircan): podyum, oylama, renkli şeritli birleşik dalga formu, bölüm/süre/gecikme/güven/kazanç tablosu.

Altta Emircan'ın altyapı haritası (4 katman, sayımlar) ve iki taslağın açık kararları tek listede.

**Birleştirmede verilen karar (onay bekliyor):** renk **kişiye** ait (Emircan'ın önerisi). Güven'in ilk taslağında renk solistindi. Karaoke videosundaki "Solist 1, 2…" adlandırmasıyla ilişkisi açık karar olarak listede.

## Parti arayüzü (gartic.io tarzı)
Güven (2026-10-09): "gartic.io gibi bir arayüzlü site tasarımı yapalım". Gartic'in oda düzeni karaokeye uyarlandı: solda oyuncular ve puan, ortada sahne, sağda sohbet ve tepkiler; kalın çizgili, alt gölgeli düğmeli, nota desenli mavi zeminli görsel dil. Solist renkleri `kio/singers.py` paletiyle aynı.

Beş adım (prototipte her biri tıklanır, PC ekranı / telefon görünümü değiştirilebilir):
1. **Giriş:** avatar seç (‹ ›), takma ad, "OYNA!".
2. **Lobi:** QR + adres, oyuncular (oda sahibi, hazır), mod seçimi (Hep birlikte / Sırayla), şarkıyı kim seçer, tur sayısı, orijinal ses anahtarı, sohbet, BAŞLAT.
3. **Şarkı seçimi:** gartic'teki kelime seçimi gibi, sırası gelen 15 saniyede üç hazır şarkıdan birini seçer; sonra solist dağıtımı (avatara dokununca bir sonraki soliste geçer).
4. **Sahne:** video alanı + kelime kelime renklenen sözler, "Sıra: Solist N" işareti, kimin söylediği, mikrofon seviyesi, Bitir, tepki düğmeleri (sahnede uçuşur), sohbet.
5. **Sonuç:** podyum ve puan, birleşik şarkı oynatıcı, 👍/👎 oylama, hizalama tablosu (Güven'in satırı 2026-10-05 gerçek turundan).

Her adımın yanında altyapı paneli: bugünkü kodda **var / uyarlanacak / yeni** parçalar. Öne çıkanlar:
- Şarkı seçimi yol haritası 1'in (telefondan şarkı seçme) arayüzü. `Party.song` ve Sırayla modunun `Relay`'i şarkıyı açılışta bir kez alıyor; tur başına şarkı değişince ikisi de etkilenir → Emircan'la konuşulacak.
- Solist seçimi bugün giriş ekranında; şarkı seçimi gelince şarkıdan sonraya taşınmalı.
- Yeni: avatar, sohbet, tepkiler, oylama, turlar boyu puan.

Açık kararlar (prototipin "Karar bekleyenler" bölümü):
- Puan neye göre: dinleyen oyu mu, hizalama güveni mi (güven zamanlamayı ölçer, şarkıcılığı değil)?
- Şarkıyı kim seçer: sırası gelen (taslak), oylama, oda sahibi?
- Söylerken sohbet açık mı? Öneri: sahnede yalnız tepki, sohbet lobide ve sonuçta.
- PC ekranı ortak sahne mi, oyuncu mu?
- 2 solist 4 kişi: birlikte mi söylesinler (taslak), sırayla mı?
- Ana kodla ilişkisi: önce ayrı bir sayfa/mod mu (`kio/modes` kuralı), yoksa `phone.html`'in yerine mi geçer?

Çevrimiçi kopya (yalnız Güven'in hesabı ve paylaştığı kişiler açabilir): https://claude.ai/artifact/5gHV15C6Nhsm6ByemWS9wy

## Sırayla seslendirme (bayrak modu)
Emircan (2026-10-08): "arayüzden anlık olarak kişiler sesini belirlediği yere kaydetse ve uploadlasa, diğer oyuncular o kısmı dinleyip devam ettirse; play'e basınca timing üstteki videoyla eşlense". Düzeltme İstasyonu'nun 7. adımına ("herkes aynı anda") alternatif.

**Alınan kararlar (2026-10-08, Emircan):**
| Soru | Karar |
|---|---|
| Şimdiki mod ne olacak? | **İkinci mod.** Lobide "Hep birlikte" / "Sırayla" seçilir; K8 (hep birlikte) kalır |
| Kayıt kutusu neye denk? | **Solist bölümü** (`song.json` → `parts`) |
| Video nerede? | **Her telefonda ayrı:** kişi kendi bölümünün zamanını videoda işaretler, kaydı ona göre alır |
| Aynı bölüm yeniden kaydedilirse? | **Yenisi eskisinin yerine geçer.** Emircan: "silinmezse üst üste biner"; eskisi karışıma girmez |

**Akış (öneri):**
1. Telefonda üstte video (sessiz), altında zaman çizelgesi: her solist bölümü bir kutu (boş / "X kaydetti" / çalıyor).
2. Kişi kendi bölümünü seçer. Başlangıç ve bitişi yapay zekânın verdiği yerdir, video üzerinde ince ayar yapılabilir.
3. Kutuya dokununca video ve ses bölümden 3 sn önce başlar. Bu ön kısımda **önceki bölümün kaydı** çalar (bayrağı devralma); önceki bölüm boşsa orijinal vokal kısık çalar.
4. Bölüm boyunca kayıt, bitişten 0.4 sn sonra kendiliğinden durur ve **hemen yüklenir**.
5. PC kaydı yalnız o bölüm penceresinde orijinal vokale hizalar (`mixdown.estimate_lag`, ±1 sn) ve herkese "bölüm hazır" der. Herkesin çizelgesinde kutu dolar, oynatınca o kayıt çalar.
6. Ana saat **video zamanıdır.** Enstrümantal ve kayıtlar ona bağlı çalar, kayma birikirse düzeltilir.
7. Her kayıtta ±ms kaydırma: otomatik hizalama başlangıç değeridir, kulağa yanlış gelirse elle ayarlanır ve kaydedilir.
8. Sonuç: bütün bölümler + enstrümantal → mp3, videoyla birleşik mp4.

**Şimdiki moda göre farkı:**
| | Hep birlikte (bugün) | Sırayla |
|---|---|---|
| Kayıp riski | Tur boyu kayıt bellekte | Yalnız o bölüm |
| Hata yapınca | Bütün şarkı baştan | Yalnız o bölüm |
| Aynı anda olmak | Şart | Gerekmez (ileride farklı evlerden, K6) |
| Zamanlama | Saat eşitleme + sonradan hizalama | Video saati + bölüm bölüm hizalama + elle ayar |

**Altyapı:**
| Durum | Parça | Dosya |
|---|---|---|
| var | Bölüm zamanları, solistler | `song.json` → `parts`, `singers` |
| var | Orijinal video, karaoke videosu | şarkı klasörü `source.*`, `karaoke.mp4` |
| var | Gecikme bulma, seviye, kapı | `kio/mixdown.py` (`estimate_lag`, `_rms`, `_gate`) |
| var | Mikrofon, kayıt, yükleme, rehber vokal | `kio/party/static/phone.html`, `server.py` |
| uyarlanacak | Kapı solistin bütün bölümleri yerine tek bölüm penceresi | `mixdown.mix` |
| yeni | Video + zaman çizelgesi ekranı, bölüm kaydı | `phone.html` |
| yeni | Bölüm yükleme, bölüm durumu yayını, `/video` | `server.py` |
| yeni | Videoyla birleşik mp4 çıktısı | ffmpeg |

**Açık sorular (kodda varsayılan seçildi, Emircan onaylamadı):**
- Bölümler sırayla mı kaydedilmeli? Kodda **serbest**: herkes istediği bölümü kaydeder; ön kısım boşsa orijinal vokal kısık çalar ("Boş bölümde orijinal ses", varsayılan açık).
- Kulaklık: ön kısımda çalan kayıt hoparlörden mikrofona girmesin diye önerilir (giriş ekranında yazıyor).
- Video: kodda **ikisi de**, telefonda seçilir (Orijinal / Altyazılı). Orijinal klip açılamazsa altyazılıya geçer. Birleşik mp4 o an seçili videoyla yapılır.

**Uygulama (2026-10-08):** ayrı oyun modu olarak, sitenin `/sirayla/` bölümü. Emircan: "bunları ayrı oyun modları olarak tasarlayalım, ana kod zarar görmez". Ayrıntı [[KIO Mimari]] → "Oyun modları".

## Gürültü engelleme (araştırma, 2026-10-22)
Kullanıcı (aynen): "Gürültü engelleme olayını araştır entegre olabilir mi sistemimize." Kod değişmedi; seçenekler:

| Yol | Nerede | Artı | Eksi |
|---|---|---|---|
| Tarayıcının kendi `noiseSuppression` kısıtı | telefon, kayıt anında | sıfır kod (getUserMedia'da `true`), ek yük yok | tarayıcıya göre değişir, şarkıda sesi bozar; bu yüzden şimdi kapalı ([[KIO Değişmezler]] #16) → yalnız konuşma için kişisel bir "Gürültü engelle" anahtarı olabilir |
| RNNoise (WASM, AudioWorklet) | telefon, kayıt anında | hafif, gerçek zamanlı; Jitsi Meet de böyle kullanıyor (ana iş parçacığından ayrı AudioWorklet'te) | 48 kHz mono; paket seçimi gerekir (ör. `@shiguredo/rnnoise-wasm`, Apache-2.0); müzikte / şarkıda yine bozabilir |
| DeepFilterNet (Python) | ev işçisi ya da sunucu, kayıt yüklendikten sonra | kalite yüksek, gerçek zaman oranı not defteri CPU'sunda ~0.04–0.19; açık kaynak (MIT / dual); kayıt bozulursa orijinal saklanır | yalnız 48 kHz wav; işçide ek paket (torch zaten var); sunucu küçük (2 çekirdek) → işçide yapılmalı |

Öneri (onaylanmadı): önce **kayıt başına "Gürültüyü temizle" düğmesi** (işçide DeepFilterNet, orijinal kayıt durur, istenirse geri alınır); gerekirse sonra kayıt anında RNNoise anahtarı.
**Yapılan (2026-10-22):** kullanıcı "gürültü engelleme derken kayıt alırkenki konuşma gürültüsü", sonra "ikisi de seçilebilsin ayarlar kısmında gürültü engelleme tercihleri olsun, yok seçeneğide eklensin" → Dublaj'da kayıt anında Yok / Tarayıcı / RNNoise ([[LogKareoke]] 2026-10-22). DeepFilterNet (kayıttan sonra) yapılmadı.
Kaynaklar: Jitsi "Enhanced noise suppression" (jitsi.org/blog/enhanced-noise-suppression-in-jitsi-meet), DeepFilterNet (Interspeech 2023, arxiv 2305.08227; DeepFilterNet2 arxiv 2205.05474), npm `@shiguredo/rnnoise-wasm`.

## Telefon: web mi, Android uygulaması mı? (tartışma, 2026-10-23)

Kullanıcı (aynen): "chrome üstünden gpt yi aç ve tartış nasıl olması gerektiğini gerekirse bunun için uygulama yapalım ?" (konu sorusuna: "Telefon: web mi, uygulama mı"). Claude, ChatGPT ile iki tur tartıştı (ChatGPT geçmişinde "Mobil Web Mi Android App").

**Ortak görüş (karar değil, öneri):**
- Şimdi mobil Chrome; sonra PWA (ana ekrana ekleme, aynı kod). Uygulama ancak ölçüm bir sorunu kanıtlarsa; o zaman da önce Capacitor + küçük yerel kayıt eklentisi, Kotlin en son. TWA Chrome motorunu kullanır (ses sınırları aynı); Capacitor WebView kullanır, yerel eklenti yazılmadıkça kayıt kalitesini değiştirmez.
- Bluetooth kulaklıkta mikrofon kullanılınca HFP'ye düşme (boğuk ses) uygulamayla da çözülmez: kulaklığın sınırı. Öneri: çıkış kulaklık, giriş telefonun kendi mikrofonu ya da kablolu mikrofon.
- YouTube Android Player API 2023'te kaldırıldı; WebView'de IFrame çalışır ama Referer / istemci kimliği (hata 153) ve otomatik oynatma engeli dikkat ister.
- **YouTube politikası:** API kuralları videonun sesini ayırmayı / yerine başka ses çalmayı yasaklıyor; ayrı ses (demucs) ve dublaj bununla çelişir. Proje kararı: kişisel, aile içi kullanım, hukuk kapsam dışı ([[KIO Karar Günlüğü]] Kapsam 1). Uygulamaya geçmek bunu değiştirmez.
- Asıl darboğaz senkron: MediaRecorder `onstart` anındaki `getCurrentTime()` ilk ses örneğinin yerini garanti etmez. Otomatik kalibrasyon (hoparlörden tık, mikrofondan yakala) gidiş-dönüş gecikmesini ölçer, giriş gecikmesini ayırmaz; kulaklıkla (akustik yol yok) çalışmaz, rotaya göre değişir. **Önce ölçüm:** aynı cihazda 20 kayıt, hata medyanı ve P95 (hedef < 100 ms); sonra AudioWorklet PCM kaydıyla karşılaştır; kalibrasyon P95'i en az %30 düşürmezse elle ± ms kalsın.
- Ucuz kazançlar: kayıtta ekranı açık tut (Wake Lock), kayıt sırasında sayfa arka plana giderse uyar, `track.getSettings()` ile echoCancellation / AGC'nin gerçekten kapandığını doğrula, otomatik oynatma engelini (`onAutoplayBlocked`) yakala.
- Mobil test listesi (ChatGPT): kayıt senkronu (20 tekrar), uzun kayıt (30 sn / 2 dk / 5 dk), dahili / BT / kablolu mikrofon, kayıt sonrası ses yönlendirme (10 tekrar), 10 dk YouTube senkronu (sar, durdur), ekran kilidi / uygulama değiştirme / arama, RNNoise açık-kapalı, 6 kişi eşzamanlı yükleme ve kopan ağ, Chrome sekmesi ile kurulu PWA karşılaştırması.

## Ses işçisi ev PC'si kapalıyken: kullandıkça ödenen bulut (tartışma, 2026-10-27)

Kullanıcı (aynen): "knk biz ses işlemini şuan bu gpu dan yapıyoruz gpu kiralayınca bu işlemi gpu ya yaptırabilir miyiz", "teknik olarak veri merkezi olarak gözükmeyen gpu ya ihtiyacımız var", "sistemimiz hep aktif değil saatlik ücret değilde, kullandıkça gibisinden bi hizmet var mı", "runpod veri merkezi olarak geçiyor mu", "knk bu olayı çözmek için sen bi subagent vede chat gpt ile ortak çalışır mısın gpt' ye chrome dan bağlanabilirsin". Claude + araştırma alt ajanı (kaynaklı, 2026 liste fiyatları) + ChatGPT (sohbet "Mimari seçenekleri karşılaştırma"). **Karar değil, öneri.**

- **Asıl engel GPU değil, YouTube:** veri merkezi IP'lerinden indirme "bot değilim" doğrulamasına takılıyor (RunPod, Modal, Replicate de veri merkezi). PO token (bgutil) kendi belgesinde garanti vermiyor, çerez hesabı kapatabilir: kişisel Google çerezi sunucuya taşınmaz. 2026'da yt-dlp YouTube için deno (EJS) istiyor.
- **Sunucu:** 2 vCPU (Haswell), 3.7 GB RAM, Güven'in servisleriyle ortak → demucs'u sunucu işlemcisinde çalıştırmak elendi (şarkı başına tahminen 10–20 dk).
- **Fiyatlar (4 dk şarkı):** ayırma Replicate `cjwbw/demucs` T4 ~0.015–0.023 $ (~65 sn, girdi / çıktı 1 saatte silinir), Modal T4 ~0.01 $ (ayda 30 $ ücretsiz kredi, kendi kodumuz), RunPod ~0.007–0.01 $ (soğuk başlangıç faturalanır). Ev tipi proxy kullandıkça: DataImpulse 1 $/GB (en az 5 $, süresiz), Decodo 4 $/GB; video başı ~8 MB → 200 video ~1.6 $. Evde küçük cihaz: N100 ~26 TL/ay, Pi 5 ~13 TL/ay elektrik. SaladCloud gerçekten ev IP'si ama kuralları belirsiz, düğüm düşebilir: önerilmedi.
- **Ortak öneri:** sunucuda kuyruk + işçi; indirme ev tipi proxy (aynı videoda aynı IP), ayırma Modal (kalıcı; ücretsiz kredi bizim ölçeği karşılar), Replicate ilk kalite testinde ve yedek; ev PC'si açıksa iş ona (bedava). İşçi aşamalara bölünür (indir → ayır → kodla → yükle; aşama başına tekrar deneme, aynı video tekrar işlenmez).
- **Önce deney (~5–10 $):** (1) aynı 3 şarkı RTX 4050 / Modal / Replicate'te aynı ayarla (htdemucs, iki parça) → kalite, süre, maliyet; (2) proxy ile 30 video (5 + 15 farklı uzunluk + 10 dayanıklılık): ilk denemede ≥%95 başarı, 4 dk video için uçtan uca P95 ≤180 sn, gerçek MB / video; bot doğrulama ve 403 ayrı sınıf.
- **Olmazsa:** evde düşük güçlü küçük cihaz yalnız indirir, ayırma bulutta (ev PC'sinden bağımsız). Ev PC'sini uzaktan uyandırmak (Wake-on-LAN) ancak router destekliyorsa; yalnız bunun için cihaz almak gereksiz.
- **Sunucudan ölçüldü (2026-10-27, kullanıcı: "birkaç kere denemeden birşey olmaz ilk önce replicate den başlarız", PO token denemesine "Dene"):** geçici Docker kabında (oyunun kalıbı, iş bitince silindi) yt-dlp 2026.10.26: düz indirme 3 videoda 1; bgutil PO token sağlayıcısı + deno ile 10 videoda 1 (hep aynı video), 9'u "Sign in to confirm you're not a bot". Sonuç: sunucunun adresi engelli, PO token çözmüyor → indirme için ev tipi proxy şart (evde açık cihaz olmayacağı için; kullanıcı: "ben pc yi sürekli açık bırakamıyorum ... 7/24 açık kalan server' im yok"). Ayırmada ilk deneme Replicate, kalıcı Modal.
- **Proxy ölçümü (2026-10-27, DataImpulse ev tipi, kullanıcı mobil veriden kayıt oldu; ev internetinde `app.` / `api.dataimpulse.com` bağlantı kesiliyor, SNI engeli):** sunucudan geçici kapta, aynı 10 video: dönen port `823` → 6/10 (3× HTTP 403: YouTube indirme linki IP'ye bağlı, IP istekler arasında değişiyor; 1× bot doğrulaması); **sticky portlar (`gw.dataimpulse.com:10000–20000`, her video kendi portu, IP ~30 dk sabit) → 10/10**, video başına 15–52 sn, 4 dk ses ~3.4–5.8 MB (10 video 59 MB). İşçide kural: her işe ayrı sticky port. İstenirse kullanıcı adına ülke eki (ör. Türkiye) ile ülkeye kapalı videolar için konum sabitlenir (belgede doğrulanacak). Proxy kullanıcı adı / parolası sohbete yazıldı → panelden yenilenecek; değer notlara ve depoya girmez.
- **Kalite denemesi (2026-10-27, yerel RTX 4050 `htdemucs --two-stems=vocals` ↔ Replicate `cjwbw/demucs` sürüm `25a17310`, `stem=vocals`, FLAC):** 3 şarkı (3:33, 4:42, 5:59). Evde 17–19 sn; Replicate uçtan uca (FLAC'a çevir + yükle + bekle + indir) 73–97 sn, faturalanan GPU süresi 26–29 sn (T4 ≈ 0.000225 $/sn → şarkı başı ~0.006 $, tahminin altında). İki sonucun benzerliği (SNR) vokalde 21–24 dB, müzikte 23–25 dB: aynı model, fark Demucs'un rastgele kaydırmasından; duyulur fark beklenmez. → Replicate yeterli; Modal'a geçmek şart değil.
- **Hepsinde:** YouTube'un kuralları indirmeyi yasaklıyor (bugünkü düzen dahil); proje kararı kişisel / aile içi kullanım ([[KIO Karar Günlüğü]]). Hesap açma ve ödeme kullanıcıda; anahtarlar sunucu `.env`'ine, depoya ve notlara girmez; sunucuda yeni süreç için Güven'e haber.
- **Uygulandı (2026-10-27, `21a8abb`, `369872a`):** sunucuda oyunun yanında ayrı kap `karaokeio-isci` ("Bulut", `--yedek`): indirme DataImpulse sticky proxy, ayırma Replicate (Modal'a geçilmedi). Gizli dosyalar `.env`'de değil `/opt/karaokeio/isci/`'de. Yayında 2 video geçti (85–120 sn uçtan uca, 19–22 sn GPU). **Süre (4 dk civarı video, kullanıcı: "şuanda 3-4 dakikalık bir video bizim kaç dakikamızı alıyor ayırmak"):** bulutta uçtan uca 85–120 sn: bilgi 4–6 sn, indirme 5–10 sn, Replicate uçtan uca 67–122 sn (faturalanan GPU yalnız 19–26 sn; geri kalanı ~40 MB FLAC yükleme, sıra / model yükleme, 2 × ~45 MB FLAC indirme); evde ~30 sn (demucs 17–19 sn). Replicate anahtarı yenilendi; DataImpulse parolası yenilenmeyecek (Emircan: "parolayı yenilememe gerek yok sıkıntı değil") → [[KIO YouTube Ses Tasarımı]] "Bulut ses işçisi", [[LogKareoke]] 2026-10-27.
- **Hızlandırma denemesi (2026-10-27; kullanıcı: "bu optimizasyonu yapmak bize ne kazandırır ne kaybettirir listele", "senkron riski büyük bir kayıp 😃 direk siteyi kullanılmaz hale getirir"):** aşama süreleri işçi günlüğüne eklendi (`c7d2809`). Replicate'ten mp3 çıktı almak (`60ItHLz5WEA`): dosya taşıma toplam ~12 sn, mp3 en çok ~10 sn kazandırır; karşılığında +25 ms senkron kayması, ~3 kat GPU faturası, ~1.5–2 dB SNR kaybı → **reddedildi, FLAC kalır**. Süreyi asıl soğuk başlangıç (~41 sn) ve sırayla iki m4a kodlaması (13–14 sn) belirliyor. Kalan fikirler: m4a'ları paralel kodlamak (~7 sn, risksiz; kullanıcıya soruluyor); sürekli açık Replicate dağıtımı (soğuk başlangıç kalkar, saatlik ücret: önerilmiyor).
- **Yavaş proxy IP'si (2026-10-27, `9acd53e`):** 37 sn'lik video bulutta 483 sn sürdü (üç yt-dlp çağrısı yavaş IP'de her biri ~100 sn); bilgi artık bir kez çıkarılıp `--load-info-json` ile yeniden kullanılıyor, bilgiye 60 sn sınır → [[KIO Hata Günlüğü]] #30. Kalan: `curl_cffi` (yt-dlp "impersonation" uyarısı) bakılmadı.
- **Replicate ısıtma uygulandı (2026-10-27, `6a565ff`, `7cbb8b2`):** oda açıkken model 120 sn boşta kaldıysa 1 sn'lik kısık sesle ayırma (saatte ~0.7 sent); soğuk başlangıcı çoğu zaman önler, garanti değil. Sürekli açık Replicate dağıtımı önerilmedi → [[KIO YouTube Ses Tasarımı]] "Bulut ses işçisi".
- **Sonra (isteğe bağlı): akıllı ısıtma.** Kullanıcı (aynen): "4 dakikalık bir video atıyorum 30 dakika 1 saat belki işlem görüyor bu şartlar altında gpu' muzu 1 saat boşa çalıştırmış oluruz", "baya küçük bir miktar , sonradan optimize edilir sanırım". Replicate herkese açık modelde açılış ve boşta bekleme bedava (belge: "Setup and idle time for the model is free"), yalnız ısıtma başı ~1 sn GPU (~0.02 sent; 10 ısıtma ~0.2 sent) ödeniyor; ama dublaj sürerken ısıtma işe yaramıyor. Fikir: yalnız yeni link yakınken ısıt (oda kurulunca / biri girince, Hype ya da İndirme'ye geçilince, link kutusuna tıklanınca), çekimde ısıtma yok → video başına 2–5 ısıtma. Dublaj sayfası + sunucuda küçük sinyal gerekir (işçi bu anları bilemez).
  - *İlk adım yapıldı (2026-10-27, `03505db`):* 20 dk sayfaya dokunmayan oyuncu ısıtmada sayılmaz (`/dublaj/durum` `etkin`; oda kapanmaz) → [[KIO YouTube Ses Tasarımı]] "Bulut ses işçisi". "Yalnız yeni link yakınken ısıt" kısmı hâlâ fikir.

## Altyazı çevirisi: YouTube mu, kendi çevirimiz mi (deney, 2026-11-04)

Kullanıcı (aynen): "Diğer dillerde altyazı seçeneği eklenicek (altyazı olmayan yerlerde whisper çalıştırılacak), (Latinceye önem ver.)"; ölçümler üzerine "Önce YouTube oynatıcısı", o olmayınca "Kendi çevirimiz". Uygulandı (`0bf5998`) → [[KIO YouTube Ses Tasarımı]] "Altyazıda dil seçimi, çeviri ve Whisper yedeği (uygulandı, 2026-11-04)", [[KIO Plan]] madde 20.

- **YouTube çeviri izi sunucudan (işçi kalıbı, sticky proxy):** 5 videoda 5 dil, 25 denemenin 6'sı geçti, 19'u HTTP 429; geçenlerin 5'i videonun kendi / yükleyici altyazısı, YouTube çevirisinden yalnız 1 (Gangnam → de). Sunucudan çekilemez.
- **YouTube oynatıcısının kendi çevirisi (captions modülü, `setOption` track + `translationLanguage`; gerçek tarayıcıda 2 video):** kendi dili görünüyor, 156 çeviri dili listeleniyor, çeviri seçince altyazı kayboluyor ve seçim tutmuyor. Sebep bilinmiyor (oynatıcı istekleri görünmüyor), belgesiz özellik; bırakıldı.
- **DeepSeek `deepseek-flash` (40 satırlık partiler):** 149 satır 10 sn, 2024 + 1229 jeton, satır sayısı tutmadı (model satır birleştirdi → bölerek yeniden deneme); 58 satır 5 sn; 59 satır 6 sn; 2.00 $ bakiye görünürde düşmedi. Seçilen yol.
- **Whisper (Replicate):** 4 videoda 22–124 sn, ~0.2–2.6 sent; tablo Ses Tasarımı'nda.
- **Sonra (fikir, plana girmedi):** Arapça için DeepSeek'le harekeli okunuş (bugün yalnız tablo, kaba). Altyazı yeniden isteme düğmesi plan maddesi: [[KIO Plan]] madde 15.

