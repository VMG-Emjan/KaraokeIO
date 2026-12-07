---
tags: [karaokeio, plan, hukuk, devir]
guncelleme: 2026-11-09
---
# KIO Ticari Hazırlık Devri

Site bugün aile için. Bu not, siteyi **ticari hale getirmek için gereken adımları** iki gruba ayırır: bugün koda uygulananlar (taslakta, commit yok) ve uygulanamayıp bir sonraki projeye devredilenler. Kaynak denetim: [[KIO Hukuki Uyum Planı]] (K, S, M numaraları oradan).

İstek (Güven, aynen): "Amacımız bunu commercial hale getirmek için gerekli adımları anlamak ve siteye şu an uygulayabileceğimiz bütün adımları uygulamak. Eksik kalan adımları ne yapılması gerektiğiyle beraber not etmek ve bir sonraki projeye devretmek için hazır tutmak."
Sonra (aynen): "Arka plan değişiklikleri için de değişiklik kodunu hazırlayalım ama herhangi bir commit yapmayalım."

> [!important] Kapsam
> - **YouTube telifi kapsam dışı** (Güven, 2026-11-05: "YouTube'dan gelecek olan telif kısımlarını konu dışında tutacağız ... ayrı bir yöntem geliştirdiğimizi bilmen yeterli"). [[KIO Hukuki Uyum Planı]] §6 (M1–M7: ayrı ses deposu, saklama süresi, engel listesi, site şifresi) bu notta yok. Ayrı ses deposunun süresiz saklanması (S4, S5) ve 2026-11-04'te gelen çeviri dosyaları (`altyazi.<dil>.json`) da o yöntemin konusu.
> - **Bu bir hukuk görüşü değil.** "Doğrulanmalı" yazan her yer bir hukukçuya sorulmalı.
> - **Emircan'ın onayı yok** (2026-11-05): ortak dosyalara (`kio-dil.js`, `kio/rapor.py`, `kio.css`, `kio.js`) dokunulmadı. Onlara düşen işler §3'te.

---

## 0. Taslağın durumu

> [!success] 2026-11-09: ana koda alındı
> Güven, `Verilecek Kararlar/Bekleyen Kararlar.md` 2.1 (b): "Şimdi ana koda alınsın (commit + push), Emircan'a sonra haber verilsin." Yama, 1.2 (oda kapanınca ses ve altyazı silinir) ve 2.2 (erişim günlüğü) ile birlikte `main`'e girdi. **Sunucuya gönderilmedi:** gizlilik ve koşullar sayfalarındaki boşluklar (§2) dolunca. Aşağıdaki "taslak" satırları tarih kaydı olarak duruyor.

| | |
|---|---|
| Nerede | `%USERPROFILE%\Desktop\Projeler\KaraokeIO-taslak` (git worktree, `main`'den ayrık, **commit yok, branch yok**). Taban: `09d19ae` (Emircan'ın 2026-11-04 son hali) |
| Neden ayrı | Güven'in çalışma klasörü `origin/main`'in 6 commit gerisinde ve yerel değişikliği var; ona dokunulmadı |
| Benzetim | `taslak-sim/docker-compose.yml`: sunucudaki `karaokeio-oyun`'un aynı Dockerfile'ı ve komutu, Caddy yok, port 8090. `cd taslak-sim; docker compose up -d --build` → `http://localhost:8090/dublaj/`. Kapatmak: `docker compose down`. **2026-11-05'ten beri kapalı** (Güven: "şu an çok faydalı olduğuna inanmıyorum"); sınama ve görüntüler yerel `tools/party.py` ile |
| Görsel rehber | `TASLAK-REHBER.html` (taslak klasörünün kökünde): her değişikliğin yeri, ekran görüntüsü, benzetimdeki bağlantısı |
| Yama | `taslak-sim/hukuki-uyum.patch` (`git apply` ile ana kopyaya uygulanır; §5) |
| Sınama | §4 |

---

## 1. Taslakta uygulananlar

Hepsi Dublaj modunun kendi klasöründe (`kio/modes/dublaj/`), ayrıca yeni `tools/raporlar.py` ve `deploy/oyun/gonder.py`'de bir satır.

| # | Ne yapıldı | Dosya | Sonuç |
|---|---|---|---|
| **K1** | Google Fonts kalktı. Baloo 2 (değişken, 400–800), Lilita One, JetBrains Mono `woff2` olarak moddan (`/dublaj/font/`), @fontsource 5.3.0, SIL OFL 1.1 (lisanslar yanında). Adlar `kio.css`'tekiyle aynı: ortak dosyaya dokunulmadı | `static/font/` (yeni), `server.py` (`font` ucu), `giris.html`, `index.html`, `dinle.html` | Sayfa açılışında oyuncunun IP'si Google'a gitmiyor |
| **K2** | YouTube oynatıcısı `youtube-nocookie.com` ile açılıyor | `index.html` (`YT.Player` `host`) | Oynatılana dek YouTube çerezi yok. `iframe_api` betiği ve `i.ytimg.com` küçük resimleri yine Google'dan: aydınlatmada yazıldı |
| **K3** | Giriş kartında aydınlatma bandı ve **Okudum**. Okunmadan OYNA! geçmez (band sallanır). Bu cihazda sürümüyle hatırlanır (`kio-aydinlatma` = `2026-11-05`). Bağlantıyla doğrudan odaya gelen de görür (odanın giriş kartında aynısı) | `giris.html`, `index.html` | KVKK m.10: bilgi veri toplanmadan önce. Rıza değil |
| **K4** | Yeni sayfa `/dublaj/gizlilik`: A. aydınlatma (veri tablosu, hukuki sebep, yurt dışı, haklar), B. künye, C. şikayet bildirimi. Bağlantılar: giriş altı, oda giriş kartı, çark → Hakkında, dinleme sayfası | `static/gizlilik.html` (yeni), `server.py` | Karar bekleyen yerler sayfada **sarı** (§2) |
| **K5** | İlk kayıttan önce tek seferlik bilgi: "Kaydın sunucuya yüklenir ... Oda kapanınca silinir." **Tamam** (bu cihazda hatırlanır, `kio-mik-bilgi`) | `index.html` (`mikBilgi`, `micStream`'den önce) | |
| **K6** | Fotoğraf seçilince altında not: "Fotoğrafın odadakilere görünür. Raporlanırsa incelenmek üzere 30 gün saklanır." Altyazı yükleme açıklaması: "Bu odada ... oda kapanınca silinir", "Başkasının çevirisini ya da sözlerini izinsiz yükleme" | `giris.html`, `index.html` | |
| **K9 / S2** | Odadan yüklenen `.srt` / `.vtt` artık **oda klasöründe** (`<oda>/altyazi/<video>.json`), oda kapanınca silinir. Ses deposuna yazılmıyor, başka odalara geçmiyor. Yeni: çark → Altyazı dosyası → **Kaldır** (işçinin altyazısına döner). Oda altyazısının çevirisi yok (çeviri işçi altyazısına göre) | `server.py` (`oda_altyazi_yolu`, `altyazi_yukle`, `oda_altyazi`, `oda_altyazi_sil`, state'te `oda_altyazi`), `index.html` (`loadAltyazi`) | Bir ailenin yüklediği metin başka ailenin odasında çıkmıyor |
| **K10 / S3** | Kayıt, final, fotoğraf, emoji, oda altyazısı: `public, max-age=31536000, immutable` → `private, max-age=86400` | `server.py` | Paylaşılan önbelleğe girmez, tarayıcıda en çok 1 gün. Ses deposu dosyaları (telif kapsamı) değişmedi |
| **H3** | Yeni sayfa `/dublaj/kosullar` (Kullanım Koşulları taslağı): taraflar, kimler kullanabilir (yaş, §7 H4), yüklenen içerik ve verilen izin, yapılmayacaklar, kaldırma, kayıtların geçiciliği, YouTube şartları, süreklilik, ücretli hizmet, değişiklik, uygulanacak hukuk. Girişteki bantta "Oynayarak Kullanım Koşulları'nı kabul edersin." Bağlantılar: giriş altı, oda kartı, çark → Hakkında, dinleme, gizlilik sayfası | `static/kosullar.html` (yeni), `server.py` (`kosullar` ucu), `giris.html`, `index.html`, `dinle.html`, `gizlilik.html` | Misafir için koşullar bantla kabul edilir; hesapta ayrı zorunlu kutu (H3). Sarı yerler hukukçuda |
| **1.2 / M2** | Oda kapanınca videonun ayrılmış sesi, altyazısı ve çevirileri de silinir: açık hiçbir odada (videoları, çalanı, sırası) geçmeyen video bakımda (15 sn) gider; işlenen video iş bitince (2026-11-09) | `ses.py` (`temizle`), `server.py` (`ses_temizle`, bakım ve yönetimden kapatma) | Telif ve saklama riski süresiz değil; bedel: aynı şarkı yeni odada yeniden hazırlanır. [[KIO Değişmezler]] #33 |
| **K11** | Erişim günlüğü: her istek `_dublaj/log/YYYY-MM-DD.log`'a bir satır (UTC zaman, IP, yöntem, yol, sonuç; sorgu dizesi, başlık, gövde yok). `KIO_LOG_GUN`'den (varsayılan 365) eski dosyalar saatte bir silinir (2026-11-09) | `server.py` (`erisim_gunlugu`, `gunluk_temizle`), `gizlilik.html` (yeni satır, hukuki sebep) | Süre hukukçuda (§2). Yalnız `/dublaj/` altındaki istekler (site yalnız Dublaj; `/kio.css` gibi ortak dosyalar yazılmaz) |
| **K8 / S1** | Belirteçli yönetim uçları (`/dublaj/yonetim/...`: odalar, fotoğraf sil, oda altyazısını sil, odayı hemen kapat) ve `tools/raporlar.py` (`listele`, `goster`, `odalar`, `foto-sil`, `altyazi-sil`, `kapat`). Belirteç `KIO_YONETIM_TOKEN` ya da `<veri>/yonetim_token`; yoksa uçlar 404. `gonder.py` artık `tools/raporlar.py`'yi de gönderir | `server.py`, `tools/raporlar.py` (yeni), `deploy/oyun/gonder.py` | Bildirim gelince elde araç var. Kayıt silme ve video engelleme yok (§3, telif) |

---

## 2. Doldurulacak boşluklar (yayından önce şart)

`gizlilik.html`'de sarı yerler. Doldurulmadan sayfa yayına alınmaz.

| Boşluk | Karar veren | Not |
|---|---|---|
| Veri sorumlusu: ad soyad ya da şirket unvanı | Güven + Emircan | Ticari olunca büyük olasılıkla şirket. Şirket kurulana dek kişi |
| İletişim e-postası (başvuru, bildirim) | Güven + Emircan | Ayrı bir adres önerilir (ör. `destek@...`); kişisel adres yazılmaz |
| Sunucunun ülkesi (OVH) | Güven | OVH panelinden |
| KVKK m.9 dayanağı ve bildirim tarihi | Güven + hukukçu | §3 |
| Künye adresi | hukukçu | 5651 yönetmeliğinde adres gerekiyor mu; ev adresi yazılacaksa gizlilik bedeli konuşulmalı |
| Erişim günlüğünün süresi | hukukçu | Karar verildi (log tutulur, 2026-11-09); yalnız süre bekliyor, şimdilik 365 gün |

Metin değişince üç yerde sürüm birlikte artar: `giris.html` ve `index.html` `AYDIN_SURUM`, `gizlilik.html` `#surum`.

---

## 3. Devredilenler: ne yapılmalı

### 3.1 Emircan'ın onayını bekleyen (ortak dosyalar)

| İş | Ne yapılmalı | Dosya |
|---|---|---|
| Çeviriler | Yeni metinlerin İngilizcesi: aydınlatma bandı, Okudum, fotoğraf notu, mikrofon bilgisi, altyazı notları, "Gizlilik ve Aydınlatma", "Hakkında". Bugün İngilizce seçen oyuncu bunları Türkçe görür. `gizlilik.html`'in İngilizcesi ayrı bir sayfa olabilir (`gizlilik?dil=en`) | `kio/party/static/kio-dil.js` |
| **K7** rapor kapsamı | **Yapıldı (2026-11-23), sunucuda değil.** 🚩 menüsüne sohbet mesajı, kayıt, altyazı, emoji. Rapor içeriğin kopyasını alır (oda kapanınca asıl silinir), kopyalar 30 gün. Sonra `tools/raporlar.py`'ye kayıt silme (`kayit-sil KOD bölüm`) eklenir | `kio/rapor.py` (ortak çekirdek), `oylama.py` `RAPOR_TUR`, `index.html` oyuncu menüsü |

### 3.2 Karar ya da kod dışı iş

| İş | Ne yapılmalı | Kim |
|---|---|---|
| **Yurt dışı aktarım** (KVKK m.9) | **Karar (2026-11-09, 2.3 (a)):** site aile içinde kaldıkça beklenir. Ticari açılıştan önce OVH'ye Kurul'un standart sözleşmesini (metin değiştirilmeden) imzalayıp imzalamayacağı sorulur; imzalarsa **5 iş günü içinde Kurul'a bildirilir**, imzalamazsa KaraokeIO Türkiye'de bir sunucuya taşınır. Doğrulanmalı | Güven + hukukçu, ticari açılıştan önce |
| ~~**Log** (S6, K11)~~ | Karar verildi ve uygulandı (2026-11-09, §1 K11). Kalan: süre (hukukçu). Caddy'nin kendi günlüğü ortak Caddyfile'da, dokunulmadı | – |
| **VERBİS** | Küçük veri sorumlusu istisnası var mı (çalışan sayısı, bilanço). Şirket kurulunca yeniden bakılır | hukukçu |
| Yönetim belirteci (sunucuda) | `ssh ... "umask 077; openssl rand -hex 24 > /opt/karaokeio/songs/_dublaj/yonetim_token"`, sonra yeniden başlatma. Belirteç depoya ve notlara girmez | Güven |

### 3.3 Ticari olunca yeni çıkacaklar (bugün hiç yok)

Bunlar denetimde "özellik yok, uygulanamaz" diye geçti. Ticari model seçilince her biri ayrı bir iş olur.

| Konu | Ne gerekir (doğrulanmalı) | Ne zaman |
|---|---|---|
| Şirket ve vergi | Şahıs ya da limited şirket, vergi kaydı; veri sorumlusu ve künye şirket olur | İlk gelirden önce |
| **Kullanım koşulları** | Taslak sayfa hazır (§1 H3). Kalan: sorumluluk sınırı, uyuşmazlık yolu, hukukçu okuması | Ticari açılışta |
| **Yaş** | Karar verildi: yaş kapısı yok (§7 H4) | – |
| Ödeme (6502) | Mesafeli satış sözleşmesi, ön bilgilendirme formu, cayma hakkı (dijital içerikte istisna koşulları), fatura. Lisanslı bir ödeme kuruluşu (ör. iyzico, PayTR); kart bilgisi bizim sunucumuza hiç gelmez | Ödeme eklenince |
| E-ticaret (6563) | ETBİS kaydı; ticari elektronik ileti gönderilecekse İYS ve ayrı onay | Ödeme / e-posta eklenince |
| Hesap (üyelik) sistemi | Ayrı bölüm: §7 | Planlandı (Güven, 2026-11-05) |
| Çerez / analitik | Bugün çerez yok. Analitik eklenirse çerez bandı ve açık rıza (zorunlu olmayan çerezler) | Analitik eklenince |
| Yedek ve süreklilik | Sunucuda yedek yok ([[KIO Çalıştırma ve Ortam]]). Ücretli hizmette kesinti ve veri kaybı sorumluluğu: yedek, izleme, hata günlüğü | Ticari açılışta |
| Erişim ve kötüye kullanım | Site şifresiz ve herkese açık. Oda kurma ve rapor sınırları var; ölçek büyürse moderasyon süreci (24 saatte yanıt) için nöbet | Ölçek büyüyünce |
| Bildirim kaydı | Şikayet ve yapılan işlemin kaydı ve saklama süresi (gizlilik sayfası C'de söz verildi) | K8 sonrası |

---

## 4. Sınama (taslakta, 2026-11-05)

| Sınama | Sonuç |
|---|---|
| `test_oylama.py --ws` | GEÇTİ |
| `test_sira.py --ws` | GEÇTİ |
| `test_dinleme.py --ws` | GEÇTİ |
| `test_dublaj.py` | GEÇTİ (günlük `taslak-sim/test_dublaj.log`). İlk koşuda yeni K9 denetimi yanlış kurulmuştu (ses deposunda işçinin altyazısı zaten var); denetim "depodaki dosya yüklenen 2 satırlık değil" diye düzeltildi |
| Koşullar eklendikten sonra (aynı gün, yeniden) | Dört sınama da GEÇTİ; `/dublaj/kosullar`, `/dublaj/gizlilik` 200; koşullar ve hesap taslağı telefonda yatay taşmıyor. Yama 19 dosya, ana kopyaya `--check --3way` temiz |
| Benzetim (Docker, 8090) | Sayfalar, yazı tipleri, gizlilik 200; olmayan yazı tipi 404; yönetim ucu belirteçsiz 401; `raporlar.py odalar` / `listele` konteynerde çalıştı; giriş sayfasında `googleapis` yok |

`test_dublaj.py`'ye eklenenler: aydınlatma okunmadan OYNA! geçmez, Okudum sonrası bağlantı kalır (K3); mikrofon bilgisi bir kez çıkar (K5, `mik_bilgi`); yüklenen altyazı `oda-altyazi/`'de var, ses deposunda yok (K9).

---

## 5. Ana kopyaya almak (2026-11-09'da yapıldı)

1. Ana kopyada `git pull` (taslağın tabanı `09d19ae`; arada yeni commit varsa yama çakışabilir).
2. `git apply --3way "%USERPROFILE%\Desktop\Projeler\KaraokeIO-taslak\taslak-sim\hukuki-uyum.patch"`.
3. Sınamalar ([[KIO Test ve Doğrulama]]), sonra commit, `git push origin main`.
4. §2 boşlukları dolmadan `gonder.py` çalıştırılmaz (sarı yerler yayına çıkar).
5. Emircan'a haber: K9 onun altyazı koduna (`server.py` `altyazi_yukle`, `index.html` `loadAltyazi`) dokunuyor.
6. Taslağı kaldırmak: `git worktree remove ..\KaraokeIO-taslak` (önce `taslak-sim`'de `docker compose down`).

---

## 6. Taslakta bilinen eksikler

- Yönetimden kapatılan odada açık sekmeler yeniden bağlanmayı dener; oda yok olduğu için giriş ekranına düşmesi sınanmadı.
- Oda altyazısı varken dil seçimi (çeviri) çalışmaz, asıl yazı görünür.
- K10 öncesi indirilmiş dosyalar oyuncuların tarayıcısında bir yıla kadar önbellekte kalabilir (geriye dönük düzelmez).
- `youtube-nocookie` oynatılınca yine Google'a bağlanır; tamamen önlemek için "videoyu oynatmak için tıkla" kapısı gerekir (oyunun akışını değiştirir, önerilmedi).

---

## 7. Üyelik (hesap) sistemi hazırlığı

İstek (Güven, aynen): "ileride kayit sistemide eklenecek bunun icindde bir bolum hazirlayalim ve dedvam edelim". Burada "kayıt sistemi" üyelik (e-postayla hesap) olarak alındı; ses kaydı değil.

**Bugün:** hesap yok. Kimlik tarayıcıdadır (`localStorage`: `kio-dub-pid`, ad, avatar, oda başına gizli anahtar); sunucuda kişi verisi yalnız oda açıkken durur. Hesap gelince **ilk kez kalıcı kişisel veri** doğar; "oda kapanınca silinir" ilkesi hesap verisini kapsamaz. Aşağıdaki her şey o yüzden önceden düşünülmeli. Hukuki maddeler **doğrulanmalı**.

**Görünüm taslağı:** `KaraokeIO-taslak\taslak-sim\rehber\hesap-taslak.html` (işlevsiz, uygulamaya ve yamaya girmez). Ekranlar: 1 giriş ekranında üç yol, 2 hesap oluştur, 3 giriş yap ve e-posta doğrulama, 4 Hesabım, 5 hesabı sil, 6 odada hesaplı oyuncu. Sarı kutular aşağıdaki H maddeleri.

### 7.1 Maddeler

| # | Konu | Ne yapılmalı | Dayanak / not |
|---|---|---|---|
| **H1** | Misafir yolu | **Karar (Güven, 2026-11-05): kalacak.** Aile kullanımı bugünkü gibi hesapsız sürer; misafirin verisi bugünkü kurala bağlı ("oda kapanınca silinir") | Veri en aza (KVKK m.4) |
| **H2** | Aydınlatma | Kayıt formunda, düğmeden önce Aydınlatma Metni bağlantısı. Onay kutusu **değil**. `gizlilik.html`'e hesap satırları eklenir (aşağıdaki tablo) | KVKK m.10 |
| **H3** | Kullanım Koşulları | Yeni sayfa (§3.3). Kayıtta zorunlu kutu; kabul edilen **sürüm ve zaman** hesaba yazılır; koşullar değişince girişte yeniden onay | Sözleşme kurulması (m.5/2-c) |
| **H4** | Toplanan veri ve yaş | E-posta, parola özeti, takma ad, isteğe bağlı fotoğraf, dil. **Yaş sorulmaz.** Karar (Güven, 2026-11-05, aynen): "biz hani illegal bir kaynaktan çekmiyoruz ya da yaş sınırlaması gerektiren bir kaynaktan veri çekip sunup değiştirmiyoruz". İçerik yaş kapısı gerektirmiyor; koşullarda iki cümle yeter: "18 yaşından küçükler velisinin ya da vasisinin bilgisiyle kullanır", "ücretli hizmetleri yalnız 18 yaşını doldurmuş kişiler satın alabilir" (yaşı ödeme kuruluşu doğrular). Yaş sorulmadığı için yaş verisi de tutulmaz | İçerik sınırı ile veri / sözleşme ehliyeti ayrı konular (§7.5); küçüklerin sözleşme ehliyeti TMK; doğrulanmalı |
| **H5** | Ticari ileti | Ayrı kutu, **varsayılan boş**; vermeyen de kayıt olur. Onay İYS'ye işlenir, Hesabım'dan tek tıkla geri alınır. Doğrulama, parola sıfırlama, güvenlik e-postaları ticari ileti değil | 6563, Ticari İletişim Yönetmeliği, İYS |
| **H6** | Haklar ve silme | Hesabım'da: verilerimi indir (JSON), düzelt, **hesabı sil**. Silmede hesap hemen kapanır, veri N gün içinde silinir (öneri 30); yasal saklanması gerekenler (fatura) süresi dolunca. Yedeklerden silinme süresi de yazılır | KVKK m.7, m.11, m.13 (30 gün yanıt) |
| **H7** | Giriş güvenliği | Parola `argon2id` (ya da `bcrypt`) ile, düz metin asla. E-posta doğrulama (bağlantı 24 saat). Sıfırlama bağlantısı tek kullanımlık, kısa süreli. Hatalı denemede sınır ve bekleme. "Bu e-posta kayıtlı değil" denmez. Oturum çerezi `HttpOnly; Secure; SameSite=Lax`, yazan isteklerde CSRF koruması. Oturumlar listesi ve "ötekilerden çık" | KVKK m.12 (veri güvenliği) |
| **H8** | Hesap ve oda | Hesap oda içeriğini kalıcı yapmaz (öneri): kayıtlar, finaller, sohbet yine oda kapanınca silinir; hesaba yalnız profil bağlı. "Kayıtlarımı sakla" gibi bir özellik ayrı karar, aydınlatmada yeni satır | Bugünkü ilkeyi korur |
| **H9** | Veri ihlali | İhlal olursa Kurul'a en kısa sürede (Kurul kararı: 72 saat) ve etkilenenlere bildirim. Hangi hesapların etkilendiğini bulmak için olay günlüğü (giriş, parola değişimi, silme) | KVKK m.12/5; doğrulanmalı |
| **H10** | Yurt dışı ve sağlayıcılar | Hesap verisi de OVH'de (§3.2 standart sözleşme bunu da kapsamalı). E-posta gönderim hizmeti (ör. yurt dışı bir SMTP sağlayıcısı) e-posta adresini görür: aydınlatmaya ve m.9 dayanağına yeni alıcı. Seçenek: Türkiye'de sağlayıcı | KVKK m.9 |
| **H11** | Yedek | Hesap verisi kaybolursa kullanıcının hesabı gider: veritabanının düzenli, şifreli yedeği şart (bugün sunucuda hiç yedek yok). Silinen hesabın yedeklerden de düşmesi için yedek saklama süresi ≤ silme süresi | §3.3 "Yedek" |
| **H12** | VERBİS ve çerez | Hesapla veri hacmi ve süresi değişir: VERBİS istisnası yeniden değerlendirilir. Oturum çerezi zorunlu çerez (bant gerekmez, aydınlatmada yazılır); analitik eklenirse ayrı rıza | Doğrulanmalı |

### 7.2 Aydınlatma tablosuna eklenecek satırlar (hesap gelince)

| Veri | Amaç | Saklama | Kimler görür |
|---|---|---|---|
| E-posta | Giriş, doğrulama, parola sıfırlama | Hesap silinene dek + silme süresi | Yöneticiler; e-posta sağlayıcısı |
| Parola özeti | Giriş | Hesapla birlikte | Kimse (geri çevrilemez) |
| Koşul ve ileti onayları (sürüm, zaman) | İspat | Hesap silinse de yasal süre boyunca (doğrulanmalı) | Yöneticiler; İYS |
| Oturum çerezi, oturum listesi | Girişte kalmak | Çıkışta ya da en çok N gün | Yalnız sunucu |
| Olay günlüğü (giriş, parola değişimi) | Güvenlik, ihlal incelemesi | N gün (öneri 90) | Yöneticiler |

### 7.3 Teknik iskelet (öneri, karar sonrası)

- **Yer:** hesap bütün modların ortak katmanı olur: `kio/party/` altında yeni bir modül (ör. `kio/hesap.py`) ve sayfalar. **Ortak dosya**: Emircan'la birlikte tasarlanır (kural: ortak sayfalara sorulmadan dokunulmaz).
- **Depo:** sunucuda SQLite, `_dublaj` dışında ayrı bir klasör (ör. `/opt/karaokeio/hesap/hesap.db`); yedeği ayrı. Şema taslağı: `hesap` (kimlik, e-posta, parola özeti, ad, yaş aralığı, dil, oluşturma, silinme isteği), `onay` (hesap, tür, sürüm, zaman, ip yok), `oturum` (belirteç özeti, cihaz, son görülme), `olay` (hesap, tür, zaman).
- **Bugünkü kimlikle bağ:** girişte hesap kimliği `kio-dub-pid`'nin yerine geçmez; odaya katılırken hesap profili (ad, avatar, foto) odaya taşınır, oda yine kendi geçici anahtarını verir. Böylece misafir ve hesaplı oyuncu aynı odada oynar.
- **E-posta:** doğrulama ve sıfırlama için işlemsel e-posta sağlayıcısı; anahtar `.env`'de, depoya ve notlara girmez.
- **Sınama:** kayıt → doğrulama → giriş → odaya katılma → hesabı sil (veri gerçekten gidiyor mu) uçtan uca; hatalı deneme sınırı; çerez bayrakları.

### 7.4 Açık kararlar

1. ~~Misafir yolu kalacak mı (H1)?~~ Kalacak (2026-11-05).
2. ~~Yaş sınırı ve veli izni (H4).~~ Yaş kapısı yok, koşullarda veli bilgisi ve ücretlide 18+ (2026-11-05).
3. Silme ve günlük süreleri (H6, 7.2): öneri `Verilecek Kararlar/Bekleyen Kararlar.md` 2.6'da (2026-11-09; önerilen: hesap 30 gün içinde silinir, olay günlüğü 90 gün, oturum 30 gün, doğrulanmamış hesap 7 gün).
4. ~~E-posta sağlayıcısı ve yeri (H10, §7.6).~~ Yurt dışından bilinen sağlayıcı (2026-11-09).
5. Hesap ortak katman olacağı için Emircan'la tasarım (7.3).

### 7.5 Yaş: içerik sınırı ile veri işleme ayrı

Yaş konusu iki ayrı soru:

- **İçerik yaş sınırı gerektiriyor mu?** Hayır: oyunda yetişkin içerik yok, kaynak da yaş sınırlı değil. Bu yüzden girişte yaş kapısı gerekmez. Karar bu.
- **Çocuğun verisini işlemek ve onunla sözleşme kurmak:** içerikten bağımsız. Çocuklar da ad, fotoğraf ve ses kaydı yükleyebiliyor ve yabancılarla aynı odada sohbet edebiliyor. KVKK'da çocuk için ayrı bir yaş yok, ama kişisel veri yine kişisel veri. Ödeme ise sözleşmedir ve küçükler yasal temsilcisinin onayı olmadan borç altına giremez (TMK; doğrulanmalı). Koşullardaki iki cümle bu yüzden var: ek veri toplamadan riski açıkça yazar.
- Yaş sorulmaması veri en aza ilkesine de uyar: yaş tutulmaz, yaş verisi sızmaz.
- Gözden kaçmaması gereken tek şey moderasyon: oda kodu olmadan odaya girilemiyor (rastgele eşleşme yok), raporlama ve oylama var. Bir gün herkese açık oda listesi ya da rastgele eşleşme gelirse yaş konusu yeniden açılır.

### 7.6 E-posta gönderim hizmeti: verisi yurt dışında mı, Türkiye'de mi

Hesap gelince doğrulama ve parola sıfırlama e-postası göndermek için bir hizmet gerekir. Hizmet her e-postada alıcının adresini ve e-postanın içeriğini görür; KVKK'da **veri işleyen** olur.

| | Verisi yurt dışında (ör. ABD ya da AB'de veri merkezi olan büyük sağlayıcılar) | Verisi Türkiye'de |
|---|---|---|
| KVKK dayanağı | **m.9 yurt dışı aktarım.** Yeterlilik kararı yoksa uygun güvence şart: Kurul'un **standart sözleşmesi** (metin değiştirilmeden) imzalanır ve **5 iş günü içinde Kurul'a bildirilir**; ya da bağlayıcı şirket kuralları / Kurul izinli taahhütname. Açık rıza yalnız arızi aktarımlarda; düzenli e-posta gönderimine dayanak olamaz. Doğrulanmalı | **m.8 yurt içi aktarım.** Yurt dışı işlemi yok. Veri işleyenle yazılı sözleşme ve m.12 güvenlik önlemleri yeter |
| Pratik zorluk | Büyük sağlayıcıların çoğu kendi sözleşmesini (AB standart maddeleri) sunar; **Kurul'un Türkçe standart sözleşmesini değiştirmeden imzalamayı kabul etmeyebilir.** Bu, dayanağı kurmayı zorlaştırabilir | Sözleşme kolay, Türkçe destek |
| Teslim (spam'e düşmeme), fiyat, araçlar | Genelde çok iyi; düşük fiyat, iyi belgeler, hazır kütüphaneler | Sağlayıcıya göre değişir; teslim oranı ve API kalitesi tek tek denenmeli |
| Aydınlatma metni | Alıcı + ülke + m.9 dayanağı yazılır | Alıcı grubu yazılır |
| **Bizim durumumuzdaki asıl nokta** | Sunucumuz zaten yurt dışında (OVH). Hesap verisi OVH'de durduğu için m.9 işini **zaten** yapmamız gerekiyor (§3.2). Yurt dışı e-posta hizmeti bunun üstüne **ikinci bir yurt dışı alıcı** ekler: ikinci sözleşme ve bildirim | Türkiye'deki e-posta hizmeti **OVH sorununu çözmez**; yalnız ikinci yurt dışı alıcıyı eklememeyi sağlar |

**Üçüncü yol: e-postayı kendi sunucumuzdan göndermek** (OVH'de SMTP). Yeni alıcı eklemez, ama kendi kurulan sunucunun e-postaları çoğu zaman spam'e düşer (IP itibarı, SPF / DKIM / DMARC ayarı, bakım). Doğrulama e-postası gelmeyen kullanıcı kayıt olamaz. Önerilmez.

**Karar (Güven, 2026-11-09, 2.4 (c)):** sunucudan bağımsız, **yurt dışından bilinen bir sağlayıcı** (teslim ve fiyat). Sonucu: o sağlayıcı için de m.9 dayanağı kurulur; seçerken Kurul'un standart sözleşmesini imzalayıp imzalamadığı sorulur, AB'de veri merkezi olan tercih edilir. Aşağıdaki öneri seçilmedi, kayıt için duruyor.

**Öneri (seçilmedi):** karar, §3.2'deki sunucu kararına bağlanmalı.
- Sunucu OVH'de kalırsa: e-posta hizmeti AB'de veri merkezi olan ve Kurul'un standart sözleşmesini imzalayan bir sağlayıcı olur; iki aktarım tek bir dayanak işinde birlikte çözülür.
- Sunucu Türkiye'ye taşınırsa: e-posta hizmeti de Türkiye'de seçilir; m.9 işi tamamen kalkar.

Bu karşılaştırma hukuk görüşü değildir; sağlayıcı seçilmeden önce sözleşmesi bir hukukçuya okutulur.
