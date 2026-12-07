---
tags: [karaokeio, plan, hukuk]
guncelleme: 2026-11-05
---
# KIO Hukuki Uyum Planı

Bu not, 2026-11-05'teki kod denetiminin (6502, 6563, 5846, 5651, KVKK m.9 / m.10 / m.12) sonucu ve **siteye eklenmesi gerekenlerin planıdır**.

İstek (Güven, aynen): "Sunucu konumu Turkiye disi Bir hariç bütün maddeleri eklemek istersek sayfanın neresinde neyin olması gerektiğini anlatan bir açıklama metni yaz. Ya da kodda değiştirilmesi gereken işlemler varsa ya da sistemsel hatalar varsa bunları bir MD dosyası haline getir ve yaz. Birincinin riskini ve yapılması gerekenleri ayrı bir başlık altında belirt."

**Durum (2026-11-05):** öneri. Hiçbir kod değişmedi.
Proje: [[KaraokeIO]] · ilgili: [[KIO Karar Günlüğü]] (Kapsam 1), [[KIO Raporlama ve Oylama Planı]], [[KIO YouTube Ses Tasarımı]], [[KIO Değişmezler]].

> [!important] Okumadan önce
> - **Bu bir hukuk görüşü değil.** Kanun maddeleri ve süreler, uygulamadan önce bir hukukçuyla doğrulanmalı ("doğrulanmalı" yazan yerler özellikle).
> - Proje kararı bugün *"kişisel, aile içi kullanım; hukuk konusu kapsam dışı"* ([[KIO Karar Günlüğü]] 1). Ama site herkese açık ve şifresiz (`https://karaoke.vmnotebook.cloud`). Bu plan uygulanırsa o karar değişir; karar Güven ile Emircan'ın.
> - "Madde 1" (ayrı ses deposu ve telif) bu planın geri kalanından ayrı tutuldu: §6.

---

## 1. Denetimin özeti

| # | Başlık | Durum | Risk | Bu planda |
|---|---|---|---|---|
| 1 | Ayrı ses deposu: YouTube sesinin indirilmesi, saklanması, sunulması (5846) | Kaldırma yolu yok, saklama süresi yok, oda kodu olmadan erişiliyor | **Yüksek** | §6 (ayrı başlık) |
| 2 | Aydınlatma metni (KVKK m.10) | Yok | Yüksek | §2.1, §2.2, §2.4, K3–K6 |
| 3 | Hak sahibi / şikayet bildirimi, künye (5846, 5651) | Kısmen: yalnız foto ve ad raporlanıyor | Orta–yüksek | §2.3, K7, K8 |
| 4 | Yurt dışı istekler ve sunucunun Türkiye dışında olması (KVKK m.9) | Onaysız ve bildirimsiz | Orta–yüksek | §3, K1, K2 |
| 5 | Kullanıcının altyazısı bütün odalara geçiyor ve süresiz kalıyor | Sistemsel hata | Orta | S2, K9 |
| – | Ödeme / abonelik (6502), ticari e-posta (6563) | Özellik yok | Uygulanamaz | – |

**Sunucu konumu:** Türkiye dışında (OVH; Güven, 2026-11-05). Ülke bu notta `<ülke>` diye yazıldı; OVH panelinden bakılıp doldurulmalı.

---

## 2. Sayfada neyin nerede olacağı

Bütün yeni metinler Dublaj modunun kendi klasöründe durur (`kio/modes/dublaj/static/`). İngilizce çevirileri ortak `kio-dil.js`'e girer: bu ortak dosyadır, Güven'e sorulmadan değişmez.

### 2.1 Giriş ekranı (`static/giris.html`)

| Yer | Ne | Neden |
|---|---|---|
| Profil kartının altı, **OYNA!'dan önce** | Kısa aydınlatma bandı (taslak aşağıda) ve **"Okudum"** düğmesi. Okunduğu tarayıcıda sürümüyle tutulur (`localStorage` `kio-aydinlatma` = metin sürümü); metin değişince yeniden gösterilir. | KVKK m.10: bilgi, veri toplanmadan önce verilir. Bu bir **açık rıza değildir**: "Okudum" yalnız bilgilendirmenin yapıldığını gösterir. |
| Sayfanın en altı (alt bilgi) | Üç bağlantı: **Gizlilik ve Aydınlatma** · **Künye ve iletişim** · **Telif / şikayet bildir** | KVKK m.10, 5651 m.3 (tanıtıcı bilgiler), 5846 bildirim yolu |

Bant taslağı:

> KaraokeIO'da adın, istersen fotoğrafın ve ses kayıtların odadakilerle paylaşılır; oda kapanınca sunucudan silinir. Sunucumuz Türkiye dışında (OVH, `<ülke>`). Video oynatıcı YouTube'dan (Google) gelir. Ayrıntı: [Gizlilik ve Aydınlatma]. **[Okudum]**

### 2.2 Yeni sayfa: Gizlilik ve Aydınlatma (`/dublaj/gizlilik`, `static/gizlilik.html`)

Tek sayfa, üç bölüm ve bölümlere bağlantı: `#aydinlatma`, `#kunye`, `#telif`. Görünüm ortak `/kio.css`'ten gelir.

**Bölüm A: Aydınlatma metni (KVKK m.10)**, şu sırayla:

1. **Veri sorumlusu:** `<ad soyad>`, iletişim `<e-posta>`. Kimin yazılacağı Güven ile Emircan'ın kararı (§8).
2. **Hangi veri, ne için, ne kadar, kimler görür:**

| Veri | Nereden | Amaç | Saklama | Kimler görür / aktarım |
|---|---|---|---|---|
| Oyuncu adı | Profil kartı | Odada tanınmak | Oda kapanınca (kimse kalmayınca 5 dk sonra) silinir; tarayıcıda sen silene dek | Odadakiler; sunucu (OVH, yurt dışı) |
| Profil fotoğrafı (isteğe bağlı) | Profil kartı | Profil | Oda kapanınca silinir; **raporlanırsa kopyası 30 gün** | Odadakiler; raporda Güven / Emircan; sunucu (yurt dışı) |
| Ses kayıtları | Mikrofon | Dublaj, final mp3 | Oda kapanınca silinir; indirilen mp3 indirenin cihazında kalır | Odadakiler (dinler, indirir); sunucu (yurt dışı) |
| Sohbet mesajları | Sohbet kutusu | Oda içi yazışma | Yalnız bellekte, son 60 mesaj; oda kapanınca ya da sunucu yeniden başlayınca gider | Odadakiler |
| Özel emoji, altyazı dosyası | Yükleme | Tepki, altyazı | Oda kapanınca (altyazı için önce K9 yapılmalı) | Odadakiler |
| Raporlar | Rapor menüsü | Uygunsuz içeriği incelemek | 30 gün | Güven / Emircan |
| IP adresi | Bağlantı | Kötüye kullanım sınırları (oda kurma, yanlış kod, rapor sıklığı) | Yalnız bellekte; sunucu yeniden başlayınca gider. **Log kararı sonrası değişebilir (K11)** | Sunucu (yurt dışı) |
| Tarayıcı depolaması | `localStorage`: oyuncu kimliği, ad, avatar, oda anahtarları, dil | Seni aynı cihazda tanımak | Sen silene dek | Yalnız senin cihazın |
| YouTube oynatıcısı | Tarayıcın doğrudan YouTube'a bağlanır | Videoyu oynatmak | Google'ın politikası | Google (yurt dışı) |

3. **Hukuki sebepler:** hizmetin sunulması için gerekli olması (m.5/2-c); kötüye kullanım sınırları ve rapor incelemesi için meşru menfaat (m.5/2-f); log tutulursa kanuni yükümlülük (m.5/2-ç). Doğrulanmalı.
4. **Yurt dışı aktarım:** sunucu `<ülke>`'de (OVH); dayanak §3'te. YouTube / Google bağlantısı.
5. **Hakların (m.11):** bilgi isteme, düzeltme, silme, itiraz vb. **Başvuru:** `<e-posta>`; en geç 30 gün içinde yanıt (m.13). Kişisel Verileri Koruma Kurulu'na şikayet hakkı.
6. **Ses kaydı biyometrik veri değildir:** kimlik tanımak için işlenmiyor. Metinde bir cümleyle belirtilir.

**Bölüm B: Künye ve iletişim (5651 m.3)**

- İçerik ve yer sağlayıcının tanıtıcı bilgileri: en az ad soyad ve e-posta. Yönetmelikteki tam liste (adres, telefon) doğrulanmalı. Ev adresi yazmak gerekiyorsa bunun gizlilik bedeli ayrıca konuşulmalı.
- Hukuka aykırı içerik bildirimi için adres: `<e-posta>`, ayrıca oda içindeki 🚩 menüsü.

**Bölüm C: Telif ve şikayet bildirimi (5846, 5651)**

- **Bildirimde ne olmalı:** bildirenin adı ve iletişim bilgisi; hangi eser; içeriğin yeri (oda kodu ya da YouTube video kimliği, ekran görüntüsü); hak sahibi olduğuna dair beyan.
- **Bizim sürecimiz:** bildirim gelince en geç 24 saat içinde içeriğe erişim kapatılır, incelenir, gerekirse silinir ve video engellenir (K8). Bildirim ve yapılan işlem kayda geçer; saklama süresi karara bağlanmalı.
- Ayrılmış şarkı sesi için §6'daki kaldırma ve engel listesi.

### 2.3 Oda sayfası (`static/index.html`)

| Yer | Ne |
|---|---|
| İlk kayıttan önce, `getUserMedia` çağrısından hemen önce (`index.html:1904`) | Tek seferlik bilgi: "Kaydın sunucuya yüklenir; odadakiler dinleyebilir ve indirebilir. Oda kapanınca sunucudan silinir." **[Tamam]** (tarayıcıda hatırlanır) |
| Fotoğraf yükleme alanı (`index.html:705` çevresi) | Küçük yazı: "Fotoğrafın odadakilere görünür. Raporlanırsa incelenmek üzere 30 gün saklanır." |
| Altyazı yükleme düğmesi (`index.html:1022` çevresi) | Küçük yazı: "Yüklediğin altyazı yalnız bu odada görünür. Başkasının çevirisini izinsiz yükleme." (K9'dan sonra doğru olur; bugün bütün odalara geçiyor) |
| Oyuncu menüsü (`index.html:887-892`) ve sohbet satırları | 🚩 seçenekleri genişler: fotoğraf, ad, **sohbet mesajı, kayıt, altyazı, emoji** (K7) |
| Çark menüsü | "Gizlilik · Künye · Telif / şikayet" bağlantıları |

### 2.4 Dinleme sayfası (`static/dinle.html`)

- Alt bilgide aynı üç bağlantı.

---

## 3. Yurt dışı aktarım (sunucu Türkiye dışında)

Kod dışı iş; bu yapılmadan K1–K2 tek başına yetmez.

| Alıcı | Ne gidiyor | Ne yapılacak |
|---|---|---|
| **OVH sunucusu** (`<ülke>`) | Bütün veri: ad, fotoğraf, ses kaydı, sohbet, IP | KVKK m.9 (2024 değişikliği): yeterlilik kararı yoksa **Kurul'un standart sözleşmesi** OVH ile imzalanır (metin değiştirilmeden) ve imzadan sonra **5 iş günü içinde Kurul'a bildirilir**. OVH'nin kendi GDPR sözleşmesi tek başına yetmeyebilir. Doğrulanmalı. Alternatif: veriyi Türkiye'deki bir sunucuya taşımak. |
| Google Fonts | IP, tarayıcı bilgisi, her sayfa açılışında | Kaldırılır: yazı tipleri kendi sunucumuzdan (K1) |
| YouTube oynatıcı, `i.ytimg.com` | IP, YouTube çerezleri, izlenen video | `youtube-nocookie.com` (K2); aydınlatmada açıkça yazılır |
| Replicate, DataImpulse, LRCLIB, YouTube oEmbed | Yalnız şarkı sesi ya da video kimliği; **kullanıcının kişisel verisi yok** | İşlem gerekmez. Bir gün kullanıcı verisi giderse yeniden bakılır |

- **Açık rıza** yeni m.9'da yalnız arızi (ara sıra, düzenli olmayan) aktarımlar için var; sürekli barındırmanın dayanağı olamaz. Bu yüzden giriş bandındaki "Okudum" rıza diye kurgulanmaz.
- **VERBİS:** küçük veri sorumluları için kayıt istisnası var (çalışan sayısı ve bilanço eşiği, özel nitelikli veri işlenmiyorsa). Bu projenin durumu doğrulanmalı.

---

## 4. Kodda yapılacaklar (madde 2–5)

| No | Ne | Nerede | Madde | Ortak dosya? | Öncelik |
|---|---|---|---|---|---|
| **K1** | Google Fonts kaldırılır; Baloo 2, Lilita One, JetBrains Mono (OFL lisanslı) `woff2` olarak moddan verilir (`@font-face` ve yeni bir statik uç) | `giris.html:8-10`, `index.html:8-10`, `dinle.html:8-10`; `/taslak/` prototipleri `Fikir İstasyonu/*.html` | 4 | Hayır (mod sayfaları). `kio.css` yalnız `var(--f-…)` kullanıyor; değişkenlerin tanımı ortaksa Güven'e sor | Yüksek, kolay |
| **K2** | YouTube oynatıcısı `host: 'https://www.youtube-nocookie.com'` ile açılır. `iframe_api` betiği yine `youtube.com`'dan gelir (kaçınılmaz), aydınlatmada yazılır. Küçük resimler (`i.ytimg.com`) ya sunucudan geçirilir ya aydınlatmada yazılır (öneri: yazılır) | `index.html:1451, 1457-1459, 1060` | 4 | Hayır | Yüksek, kolay |
| **K3** | Giriş ekranında aydınlatma bandı ve "Okudum"; `kio-aydinlatma` = metin sürümü | `giris.html` (OYNA! öncesi) | 2 | Çeviriler `kio-dil.js` (ortak) | Yüksek |
| **K4** | `gizlilik.html` (§2.2) ve uç `/dublaj/gizlilik`; giriş, oda ve dinleme sayfalarına bağlantılar | `server.py:1260` çevresi (`add_get`), yeni `static/gizlilik.html` | 2, 3 | Hayır | Yüksek |
| **K5** | Mikrofon öncesi tek seferlik bilgi | `index.html:1904` öncesi | 2 | Çeviri | Orta |
| **K6** | Fotoğraf ve altyazı yükleme yanında kısa notlar | `index.html:705`, `:1022` çevresi | 2 | Çeviri | Orta |
| **K7** | **Yapıldı (2026-11-23).** Rapor kapsamı genişler: `sohbet`, `kayit`, `altyazi`, `emoji`. Rapor içeriğin kopyasını alır (sohbet metni, altyazı dosyası, kaydın kopyası), çünkü oda kapanınca asıl dosya silinir; kopyalar da 30 gün | `kio/modes/dublaj/oylama.py:28` (`RAPOR_TUR`), `kio/rapor.py:31-60` (`yaz`), `index.html:887-892` ve sohbet satırları | 3 | `kio/rapor.py` ortak çekirdek (modlardan bağımsız); Güven'e sor | Orta |
| **K8** | Rapor inceleme ve **kaldırma aracı**: `tools/raporlar.py` (listele, göster) ve belirteçli yönetim uçları (`KIO_YONETIM_TOKEN`; işçi belirteci düzeninde, `ses.py:141-146`): oda içinde fotoğraf, kayıt, sohbet mesajı, altyazı sil; video kimliğini engelle (§6). Sunucuda `docker compose exec karaokeio-oyun python tools/raporlar.py …` ile kullanılır | yeni `tools/raporlar.py`, `server.py` (yeni `/yonetim/...` uçları) | 3, 1 | Hayır | Yüksek (bildirim gelince elde araç yok) |
| **K9** | Kullanıcının yüklediği altyazı **oda kapsamına** alınır: `room.root/altyazi/<vid>.json`, oda kapanınca silinir; istemci önce oda altyazısını, yoksa işçininkini ister | `server.py:900-919` (`altyazi_yukle`), `ses.py:198-212`, `index.html:1828` | 5 | Hayır | Orta |
| **K10** | Kişisel dosyalarda önbellek: `public, max-age=31536000, immutable` yerine `private, max-age=86400` | `server.py:643` (final), `:730` (kayıt), `:770` (foto), `:804` (emoji) | 2 | Hayır | Düşük, kolay |
| **K11** | **Log (karardan sonra):** 5651 uygulanırsa trafik bilgisi (IP, zaman, istenen adres) kanun metninde 1–2 yıl saklanır (m.5/3; uygulanıp uygulanmadığı doğrulanmalı). Uygulama düzeyinde gün başına dosya, `_dublaj/log/`, süresi dolan silinir. IP `istek_ip` ile alınır, çünkü `request.remote` Caddy'nin IP'sidir. Caddy log'u ortak Caddyfile'da, Güven'e sorulmadan dokunulmaz | `tools/party.py:55` (`web.run_app(..., access_log=…)`), `odalar.py:48-52` | 3 | Caddy ortak | Karar bekliyor (S6) |
| **K12** | Notlar: [[KIO Karar Günlüğü]] Kapsam 1 (karar sonrası), [[KIO Raporlama ve Oylama Planı]] (yeni rapor türleri), [[KIO Bağlam Başlangıcı]], [[KIO Değişmezler]] (saklama süreleri yeni değişmez olabilir), [[LogKareoke]] | notlar | – | – | Her işte |

---

## 5. Sistemsel hatalar ve tutarsızlıklar

| No | Sorun | Nerede | Etkisi | Düzeltme |
|---|---|---|---|---|
| **S1** | Rapor modülü inceleme aracı olarak `tools/raporlar.py`'yi anıyor ama **depoda yok** | `kio/rapor.py:7` | Raporlar yazılıyor ama okumak için sunucuda elle JSON açmak gerekiyor. Bildirim gelince süreç yok | K8 |
| **S2** | Odadan yüklenen altyazı odanın dışına çıkıyor: o videoyu açan **bütün odalarda** görünüyor ve ses deposunda **süresiz** kalıyor. "Oda geçicidir, kapanınca klasörü silinir" ilkesiyle çelişiyor | `server.py:900-919`, `ses.py:198-212`; ilke `odalar.py:8-10` | Bir yabancının yüklediği metin başka ailenin odasında çıkar; kaldırmanın yolu yok | K9 |
| **S3** | Kişisel dosyalar (kayıt, foto, final, emoji) bir yıllık `public, immutable` önbellekle veriliyor | `server.py:643, 730, 770, 804` | "Oda kapanınca silinir" sözü tarayıcı önbelleğinde tutmuyor | K10 |
| **S4** | Ayrı ses (vokal, müzik) ve altyazı **oda kodu olmadan** veriliyor | `server.py:1280-1282` (`for on in ("", "/o/{kod}")`) | Video kimliğini bilen herkes indirir | §6, M1. **Düzeltildi (2026-11-23):** yalnız oda koduyla ve odanın videosuysa ([[KIO Değişmezler]] #35) |
| **S5** | Ses deposunda saklama süresi yok; silme kodu yok (yalnız geçici ham dosya, `ses.py:246`) | `kio/modes/dublaj/ses.py` | Disk büyür; telif riski süresiz | §6, M2 |
| **S6** | "IP dosyaya girmez" kararı (Güven, 2026-10-24) ile 5651'deki trafik bilgisi saklama yükümlülüğü çelişiyor | `kio/rapor.py:4-5` | İkisinden biri seçilmeli | Karar (§8), sonra K11 |
| **S7** | **Düzeldi (2026-11-23, K7).** Rapor yalnız `foto` ve `ad` için vardı; sohbet, kayıt, altyazı, emoji raporlanamıyordu | `kio/modes/dublaj/oylama.py:28` | Hukuka aykırı içerik bildiriminin oda içi yolu eksik | K7 |

---

## 6. Madde 1 (ayrı başlık): Ayrı ses deposu ve telif

### 6.1 Ne oluyor

1. Oyuncu bir YouTube linki yapıştırıyor (sıraya ekliyor).
2. Ses işçisi (ev PC'si ya da sunucudaki `karaokeio-isci`) videonun sesini **indiriyor** (bulutta ev tipi proxy üzerinden), demucs ile **vokal ve müzik diye ayırıyor** (bulutta Replicate), iki parçayı sunucuya yüklüyor (`ses.py:1-20`, `tools/ses_iscisi.py`).
3. Parçalar sunucuda `_dublaj/ses/<video>/{vokal,muzik}.m4a` olarak **süresiz** duruyor.
4. Parçalar **oda kodu olmadan** `/dublaj/ses/<video>/vokal.m4a` ve `muzik.m4a` adresinden veriliyor (`server.py:1280-1282`, `:837-843`). Önbellek bir yıl, `public`. **(2026-11-23'te kalktı: M1 yapıldı.)**
5. Final mp3'ler müzik parçasını içeriyor; odadakiler indirebiliyor (`server.py:637-650`, `indir`). Bunlar oda kapanınca siliniyor (`FINAL_TUT = 3`, `server.py:98`).

### 6.2 Riski

- **5846 (FSEK):** şarkının indirilip saklanması çoğaltma (m.22). Parçaların adres bilen herkese verilmesi umuma iletim / erişime sunma (m.25) sayılabilir. Vokalin ayrılmasının "işleme" sayılıp sayılmadığı doğrulanmalı.
- **Bunu işletmecinin kendisi yapıyor.** Kullanıcı yalnız link veriyor; indirme, ayırma, saklama ve sunma bizim kodumuz. Bu yüzden 5651'deki "yer sağlayıcı" konumunun sağladığı korumaya (bildirim gelince kaldırma) dayanmak zayıf.
- **Şahsi kullanım istisnası (m.38):** kazanç amacı olmadan şahsi kullanım için çoğaltma serbest. Ama site herkese açık ve parçalar oda kodsuz erişilebilir oldukça bu savunma zayıflar. Erişim gerçekten aileyle sınırlanırsa güçlenir.
- **Yaptırım:** verdiğiniz üst sınıra göre adli para cezası seçeneği 365.000 TL, aynı maddede hapis seçeneği de var (m.71). Ayrıca hak sahibinin tazminat isteği (m.68: rayiç bedelin katları). Tutarlar doğrulanmadı.
- **Sözleşmesel:** YouTube'un kuralları indirmeyi ve sesi ayırmayı yasaklıyor; notlarda zaten yazılı (`Fikir İstasyonu/KIO Fikir İstasyonu.md:158, 176`). Sonucu hukuki cezadan çok IP / hesap engeli.
- Bir de `yt-dlp`'nin YouTube'un korumalarını aşmasının 5846'daki teknik önlem hükümleri (m.72) açısından durumu var. Hukukçuya sorulacak, burada değerlendirilmedi.

| Erişim durumu | Risk |
|---|---|
| Bugünkü gibi: site açık, parçalar oda kodsuz, süresiz | **Yüksek** |
| M1–M4 yapılmış, site açık | Orta |
| M1–M4 yapılmış ve site yalnız aileye açık (M6) | Düşük–orta |

### 6.3 Yapılması gerekenler (sırayla)

| No | Ne | Nerede | Not |
|---|---|---|---|
| **M1** | Kök `/ses/...` uçları kaldırılır, yalnız `/o/{kod}/ses/...` kalır. O uçta video, odanın `videos` ya da `sira` listesinde değilse 404. Önbellek `private` | `server.py:1280-1282`, `:837-843`, `:921-927` | İstemci zaten göreli `ses/...` istiyor (`index.html:1593, 1828`), kırılmaz. `test_dublaj.py` ve `kio-dinle.js` sınanarak doğrulanmalı. Kolay, en büyük kazanç. **Yapıldı (2026-11-23):** `server.py` `ses_vid`; önbellek `private, max-age=86400`. Planda görülmeyen: ses işçisi de kök adresi kullanıyordu (çeviri için altyazı, Whisper için vokal); belirteçli `/isci/ses/...` ucuna geçti. `kio-dinle.js` bu adresleri kullanmıyor. Sınama: `test_saklama.py` |
| **M2** | Saklama süresi: ayrı ses ve altyazı **son kullanımdan N gün** sonra silinir (öneri 7 gün). `isler.json`'a `son` alanı; `bakim()` içinde günde bir temizlik; açık bir odada çalan video silinmez | `ses.py` (yeni `temizle`), `server.py:577-587` (`bakim`) | Bedel: aynı şarkı 7 günden sonra yeniden hazırlanır (~1.5–2 dk, ~0.01 $) |
| **M3** | **Kaldırma ve engel listesi:** yönetim ucu ya da komutuyla (K8) video kimliği verilir; ses ve altyazı silinir, `_dublaj/ses/engelli.json`'a yazılır; `Ses.iste` engelli videoyu reddeder; odada "Bu video hak sahibinin isteğiyle kaldırıldı" yazar | `ses.py:109` (`iste`), K8 | Telif bildirimine 24 saatte yanıt verebilmek için şart |
| **M4** | Bildirim kanalı: gizlilik sayfasında telif bölümü (§2.2 Bölüm C) | K4 | – |
| **M5** | Final mp3 ve "İndir" müzik içeriyor: aydınlatma ve telif bölümünde "kişisel kullanım içindir, paylaşma" uyarısı. Oda kapanınca silinmesi korunur | `index.html` İndirme bölümü | – |
| **M6** | **En güçlü önlem:** erişimi aileyle sınırlamak (site şifresi ya da davetle giriş). Karar Günlüğü'ndeki "aile içi" kararıyla da uyuşur | `giris.html`, `server.py` | Ayrı bir tasarım işi; Güven ile Emircan karar verir |
| **M7** | Karar seçenekleri: **A)** M1–M4 ve M6, açık site kapanır (önerilen). **B)** Site açık kalır, M1–M5 ve hukukçu görüşü. **C)** Ayrı ses kaldırılır, yalnız YouTube'un kendi sesi; risk en düşük ama oyunun bel kemiği (karaoke, vokal kapalı) gider | [[KIO Karar Günlüğü]] | – |

---

## 7. Önerilen uygulama sırası

1. **M1** (oda kodsuz erişimi kapat) ve **K10** (önbellek): kolay, risk düşürür.
2. **K1** (Google Fonts), **K2** (`youtube-nocookie`): kolay.
3. **K4** gizlilik sayfası ve **K3** giriş bandı. Önce §8'deki boşluklar dolmalı (veri sorumlusu, e-posta, ülke).
4. **K8** inceleme ve kaldırma aracı, **M3** engel listesi.
5. **K9** altyazı oda kapsamına, **M2** saklama süresi.
6. **K7** rapor kapsamı, **K5–K6** küçük notlar.
7. §3 standart sözleşme ve bildirim (kod dışı, paralel yürür).
8. **K11** log (S6 kararından sonra).

Her adımda: `python tools/test_dublaj.py`, `test_oylama.py --ws`, `test_sira.py --ws`, `test_dinleme.py --ws`.

---

## 8. Açık sorular (Güven ve Emircan karar verir)

1. **Kapsam:** "Hukuk konusu kapsam dışı" kararı değişiyor mu? Site aileyle mi sınırlanacak (M6) yoksa açık mı kalacak?
2. **Veri sorumlusu ve iletişim:** kimin adı ve hangi e-posta yazılacak? Künye için adres gerekiyorsa ne yazılacak?
3. **Sunucunun ülkesi** (OVH panelinden) ve standart sözleşme mi yapılacak, Türkiye'ye mi taşınılacak?
4. **Log:** 5651 trafik bilgisi saklanacak mı (S6, K11)? Saklanacaksa süre ve Caddy tarafı (ortak Caddy, Güven).
5. **Ayrı ses saklama süresi** (M2: öneri 7 gün).
6. **Ortak dosyalar:** `kio-dil.js` (çeviriler) ve `kio/rapor.py` (K7) değişiklikleri için onay.
