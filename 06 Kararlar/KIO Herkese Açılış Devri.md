---
tags: [karaokeio, devir, hukuk, plan]
guncelleme: 2026-11-23
---
# KIO Herkese Açılış Devri

Güven (2026-11-23, aynen): "Projeye buradan devam edeceğiz. Emircan artık çalışmıyor, tüm işi biz bitireceğiz. Oyunu public hale getirmek artık bizim sorumluluğumuzda; YouTube hariç tüm kısımları halledelim. YouTube veri çekme için yurt dışında bunu sağlayan sunucular var, legal olarak onlara bağlanacağız. Devir klasörünü ve dosyayı hazırla, oraya geçmek istiyorum."

Sonra (aynen): "Emircandan kalan hukuki kismi dusunmene gerek yok, kendisi projenin icinde ama sadece ben ilerletecegim. Emircana sorulacak olanlari bana devredebilirsin." Yani Emircan projede kalıyor; işi yalnız Güven ilerletiyor ve Emircan'a sorulacaklar Güven'e sorulur.

Bu not projeyi yeni, temiz klasöre taşır ve **herkese açılışın yol haritasını** verir. Kapanan thread'lerin (Denetim, Hukuk, Emircan'la ortak işler, Üyelik sistemi) planları, Güven'in cevaplarıyla birlikte burada.

- Önceki sürüm: `KareokeIO-V0/06 Kararlar/KIO Devir 2026-11-11.md` (yalnız klasör değişimi için yazılmıştı; bu not onun yerini alır).
- Hukukun ayrıntısı: [[KIO Ticari Hazırlık Devri]] (yapılanlar, H1–H12) ve [[KIO Hukuki Uyum Planı]] (K, S, M numaraları).
- Açık sorular yalnız `Verilecek Kararlar/Bekleyen Kararlar.md`'de; burada kopyası yok.
- Kalıcı karar kaydı: [[KIO Karar Günlüğü]].

---

## 1. Durum (2026-11-23)

| | |
|---|---|
| Proje | Emircan projede, ama işi yalnız Güven ilerletiyor (2026-11-23). Emircan'a sorulacaklar Güven'e sorulur |
| Hedef | Sitenin herkese açılması. YouTube'dan veri çekme bu işin dışında |
| Son commit | `ecb31c4` "Dublaj: hukuki uyum (aydınlatma, gizlilik, koşullar), oda kapanınca ses ve altyazı silinir, erişim günlüğü" (2026-11-09). GitHub `main`'de |
| GitHub'dan yeni gelen | **Yok.** `git fetch` 2026-11-11 ve 2026-11-23: `origin/main` = `ecb31c4`, uzakta tek dal |
| Sunucu | `ecb31c4` **gönderilmedi.** Günlüğe göre sunucudaki son gönderim 2026-11-04 (Dublaj revizeleri Aşama 2, [[LogKareoke]]); sunucuya bakılmadı |
| Yeni klasör | `git clone` (`ecb31c4`). Git dışından: `.env` (içeriği okunmadan), `.vscode/settings.json`, `.claude/settings.local.json`, `Bekleyen Kararlar.md`'nin son hali, bu not, `.claude-threads/` talimat dosyaları. `.venv` V0'dan taşınır (aynı yola döndüğü için yeniden kurulmaz) |
| V0 | `Projeler/KareokeIO-V0`: thread dökümleri, `.obsidian/`, `__pycache__/`, taslak arşivi. Hiçbir şey silinmedi |
| Taslak | `KaraokeIO-taslak` worktree'si **kaldırıldı** (karar 5.2 (b), 2026-11-23). Kod değişikliklerinin hepsi `ecb31c4`'te birebir vardı. Üyeliğin görünüm taslağı yeni kopyada: **`Fikir İstasyonu/hesap-taslak.html`** (yalnız iki CSS yolu `../../` → `../` oldu; `yayinla.py` onu yayına göndermez). Görsel rehber, ekran görüntüleri, yama ve Docker benzetimi V0'da: `KareokeIO-V0/_taslak-arsiv-2026-11-23/` |
| Talimat dosyaları | Eklenti (talimat v6) 2026-11-11'de `Yönlendirici Talimatı.md`'yi üçe böldü: `.claude-threads/Router Instructions.md`, `Thread Rules.md`, `Project Notes.md`. Eski dosyanın yedeği V0'da (`Yönlendirici Talimatı.yedek-v0-2026-11-11.md`) |
| Git dışı ayar | Yeni kopyanın `.git/info/exclude`'una 0.3 (a) için: `.claude-threads/` altında yalnız üç talimat dosyası git'e girebilir; dökümler, `kararlar/`, `istekler/`, `durum.json` yerelde kalır (denendi) |

**`ecb31c4` neden sunucuda değil:**
1. Gizlilik ve Kullanım Koşulları sayfalarında **sarı boşluklar** var (§3.3). Gönderilirse herkese açık sayfada görünürler.
2. Yönetim belirteci sunucuda henüz yok. Yoksa `/dublaj/yonetim/...` uçları 404 verir ve rapor gelince elde araç olmaz.

---

## 2. Herkese açılış yol haritası

"Şart" sütunu: açılıştan önce bitmesi gerekiyor mu.

> **2026-11-29: açılış masaüstü uygulamasıyla olur** (Güven, 8.0–8.5 (a); [[KIO Masaüstü Uygulama Planı]] §6, [[KIO Karar Günlüğü]] "Masaüstü uygulaması"):
> - B1, B2, B3 ve B5 geçerli.
> - B4 düşer: ses uçları kalkıyor. Kodu plan Aşama 5'e kadar yerinde durur.
> - B6 bugünkü haliyle yapılmaz. Yayına alma, uygulamanın yayınıyla birlikte olur (plan Aşama 6); "ev işçisini yeniden başlat" adımı düşer.
> - Bulut ses işçisi durur (8.4 (a), sunucudaki işlem ayrı onayla).
> - C maddeleri değişmez.
> - §3.4'te Google, Replicate ve DataImpulse satırları uygulama yayına çıkınca düşer, Cloudflare (TURN) eklenir.

### A. Hemen

| # | İş | Kim | Şart |
|---|---|---|---|
| A1 | **Klasör değişimi** (§8) | Güven | – |
| A2 | **Yeni klasördeki ilk oturum** (§6): 5.1 commit ve push, günlük, Karar Günlüğü, Emircan kurallarının güncellenmesi (§5) | Claude, Güven onaylar | – |

### B. Açılıştan önce

| # | İş | Kim | Bağlı | Şart |
|---|---|---|---|---|
| B1 | **Sarı boşluklar** (2.5; §3.3) | Güven, bir kısmı hukukçu | 2.5 | Evet |
| B2 | **Hukukçu görüşü** (§3.6) | Güven + hukukçu | – | Evet |
| B3 | **KVKK m.9, OVH:** karar 2.3 (a) "site aile içinde kaldıkça beklenir" diyordu; herkese açılışla bu koşul bitti. OVH'ye Kurul'un standart sözleşmesini metni değiştirmeden imzalayıp imzalamayacağı sorulur. İmzalarsa imzadan sonra 5 iş günü içinde Kurul'a bildirilir. İmzalamazsa KaraokeIO Türkiye'de bir sunucuya taşınır (§3.4) | Güven + hukukçu | – | Evet |
| B4 | **Ayrılmış ses ve altyazı yalnız oda koduyla** (karar Y1 (a), Güven 2026-11-23: "Açılışta bugünkü YouTube ses hattı önerdiğin gibi olsun"). Bugün oda kodu olmadan veriliyor (`server.py` `for on in ("", "/o/{kod}")`, S4). Kök `/ses/...` uçları kalkar, yalnız `/o/{kod}/ses/...` kalır; video odanın `videos` ya da `sira` listesinde değilse 404; önbellek `private` ([[KIO Hukuki Uyum Planı]] M1). İstemci zaten göreli `ses/...` istiyor; `test_dublaj.py` ve `kio-dinle.js` sınanır. Hattın geri kalanı (işçi, proxy, Replicate) aynı kalır. **Kodlandı (2026-11-23), sunucuda değil:** `server.py` `ses_vid`, [[KIO Değişmezler]] #35. Ses işçisi de kök adresi kullanıyordu (çeviri için altyazı, Whisper için vokal); belirteçli `/isci/ses/...` ucuna geçti. **B6'da dikkat:** gönderimden sonra ev PC'sindeki işçi de güncel kodla (`git pull`) yeniden başlatılmalı; eski kodlu işçi çeviri ve "sesi hazır videoda Whisper" işlerinde 404 alır (ses hazırlama etkilenmez) | Claude | – | Evet |
| B5 | **Hukuk sayfalarının İngilizcesi ve rapor genişletmesi** (3.2 (a), 3.3 (a); plan §4.1). Rapor: hukuka aykırı içerik bildiriminin oda içi yolu (5651), şart. İngilizce: İngilizce seçen oyuncu bugün hukuki metni Türkçe görüyor. **Kodlandı (2026-11-23), sunucuda değil:** dört yeni rapor türü, üç yönetim komutu, `gizlilik.en.html` ve `kosullar.en.html`, çeviriler, `tools/test_hukuk.py`; ayrıntı [[LogKareoke]] | Claude | – | Rapor evet; İngilizce önerilir |
| B6 | **Yayına alma:** boşluklar yerleşir; metin sürümü altı yerde birlikte artar (§3.3; `python tools/test_hukuk.py` denetler); bütün sınamalar; commit ve push; sunucuda yönetim belirteci (`umask 077; openssl rand -hex 24 > /opt/karaokeio/songs/_dublaj/yonetim_token`; belirteç depoya ve notlara girmez); `python deploy\oyun\gonder.py` (yerel = GitHub `main`, kimse oynamıyorken). Karar Günlüğü'nde Kapsam 1 kararının yerine yenisi yazılır (§3.1) | Claude, Güven onaylar | B1–B5 | Açılışın kendisi |

### C. Açılışla birlikte ya da sonra: üyelik

| # | İş | Kim | Bağlı |
|---|---|---|---|
| C1 | **Üyelik Aşama 1–3** (plan §4.2): kod ana koda girer, sitede bayrak kapalı (4.8 (a)). **Aşama 1 kodlandı (2026-11-23):** `kio/hesap/`, `tools/test_hesap.py`; Aşama 2 (sayfalar) ve 3 (hukuki metin) duruyor | Claude | 2.6 (gelmeden önerilen sütunla başlanabilir) |
| C2 | **Brevo** (4.5 (b)): hesap veri sorumlusunun adına; Kurul'un standart sözleşmesi ve bildirim (§3.4); DNS kayıtları (4.6) | Güven + hukukçu | 4.6 |
| C3 | **İYS** (4.3 (b)): kampanya kutusundaki onaylar İYS'ye işlenecek; hizmet sağlayıcı olarak İYS kaydı (§3.5) | Güven + hukukçu | – |
| C4 | **Yedek** (4.7 (a)): her gece şifreli yedek, OVH depolama hizmeti | Claude (Aşama 4) | 2.6 |
| C5 | **Üyeliği açmak:** bayrağın açılma şartları 2.5 boşlukları ve Brevo sözleşmesi (Emircan'ın onayı şartı düştü); İYS kaydı da önerilir | Güven onaylar | C1–C4 |
| C6 | Ticari gelir gelince: şirket ve vergi, VERBİS, ödeme (6502), ETBİS (6563) ([[KIO Ticari Hazırlık Devri]] §3.3) | Güven + hukukçu / mali müşavir | Ticari karar |

### D. Küçükler

- `test_sira --sayfa` ara sıra 👍 denetiminde düşüyor (`09d19ae`'de de var).
- [[KIO Ticari Hazırlık Devri]] §6'daki bilinen eksikler.
- V0 klasörünün ne zaman kaldırılacağı (Güven'in kararı; içinde thread dökümleri ve taslak arşivi var).

---

## 3. Hukuk

Bu bölüm bir hukuk görüşü değildir. "Doğrulanmalı" yazan her yer bir hukukçuya sorulur. YouTube'dan veri çekme bu notun dışında.

### 3.1 Değişen durum

- **Veri sorumlusu 2.5'teki cevapla yazılır.** Aydınlatma metnindeki, koşullardaki ve künyedeki ad ve iletişim adresi, sözleşmeler (OVH, Brevo) ve faturalar aynı kişi ya da şirket adına olur.
- **Karar Günlüğü Kapsam 1 ("Kişisel, aile içi kullanım; hukuk konusu kapsam dışı") artık geçerli değil.** Yerine herkese açılış kararı yazılmalı (ilk oturum, §6).
- **Aile içi istisnasına (KVKK m.28) dayanılamaz.** [[KIO Hukuki Uyum Planı]] §3 ve Hukuk thread'i bunu "asıl belirleyici soru" saymıştı; site herkese açılınca KVKK'nın tamamı uygulanır. Doğrulanmalı.
- **Karar 2.3 (a)'nın koşulu bitti.** OVH için m.9 işi açılıştan önceye geldi (B3).
- **5651:** yer ve içerik sağlayıcı olarak tanıtıcı bilgiler (künye) ve bildirim yolu veri sorumlusunun adına olur.

### 3.2 Yapılanlar (hepsi `ecb31c4`'te, sunucuda değil)

Ayrıntı ve ekran yerleri: [[KIO Ticari Hazırlık Devri]] §1. Hepsi Dublaj'ın kendi klasöründe (`kio/modes/dublaj/`).

| Ne | Nasıl | Dayanak |
|---|---|---|
| **Aydınlatma bandı** (K3) | Giriş kartında ve bağlantıyla gelinen oda kartında bant ve **Okudum**. Okunmadan OYNA! geçmez. Cihazda sürümüyle hatırlanır (`kio-aydinlatma` = `2026-11-05`). Bu bir rıza değil, bilgilendirme | KVKK m.10 |
| **Gizlilik ve Aydınlatma** (K4) | `/dublaj/gizlilik`: A. veri tablosu, hukuki sebepler, yurt dışı, haklar; B. künye; C. şikayet bildirimi | KVKK m.10, m.11; 5651 m.3 |
| **Kullanım Koşulları** (H3) | `/dublaj/kosullar`, 11 bölüm. Bantta "Oynayarak Kullanım Koşulları'nı kabul edersin". Yaş kapısı yok; "18 yaşından küçükler velisinin bilgisiyle", ücretli hizmet 18+ | Sözleşme (m.5/2-c); TMK doğrulanmalı |
| Mikrofon ve fotoğraf notları (K5, K6) | İlk kayıttan önce tek seferlik bilgi; fotoğraf ve altyazı yüklemede kısa notlar | KVKK m.10 |
| Google Fonts kalktı (K1), `youtube-nocookie` (K2) | Yazı tipleri moddan geliyor; oynatıcı çerezsiz alan adında | Gereksiz yurt dışı aktarım kalktı |
| **Oda kapanınca silme** ([[KIO Değişmezler]] #33) | Oda klasörü (kayıt, foto, emoji, final, yüklenen altyazı) kapanınca silinir. Ayrılmış ses, altyazı ve çeviriler hiçbir açık odada geçmiyorsa bakımda (15 sn) silinir. Yüklenen altyazı oda klasöründe durur, başka odaya geçmez (K9, S2) | Veri en aza (m.4) |
| **Erişim günlüğü** (K11) | `_dublaj/log/YYYY-MM-DD.log`: UTC zaman, IP, yöntem, yol, sonuç. Sorgu dizesi, başlık ve gövde yazılmaz. `KIO_LOG_GUN` (varsayılan 365) | 5651 trafik bilgisi; süre hukukçuda |
| Önbellek (K10) | Kişisel dosyalarda `private, max-age=86400` | "Oda kapanınca silinir" sözü tarayıcıda da tutsun |
| **Rapor inceleme ve kaldırma aracı** (K8, S1) | Belirteçli `/dublaj/yonetim/...` uçları ve `tools/raporlar.py` (`listele`, `goster`, `odalar`, `foto-sil`, `altyazi-sil`, `kapat`) | 5651 (bildirim gelince kaldırma) |
| Değişmezler | #33 (oda kapanınca veri kalmaz; yazılı istisnalar: raporlar 30 gün, erişim günlüğü), #34 (yeni kişisel veri aydınlatmaya girer, sürüm artar) | – |

### 3.3 Yayından önce: sarı boşluklar (Bekleyen Kararlar 2.5)

Sayfalarda `class="bos"` ile sarı duran yerler, 2026-11-11'de koddan sayıldı:

| Boşluk | Sayfa (kaç yerde) | Kim |
|---|---|---|
| Veri sorumlusu (ad soyad ya da şirket unvanı) | gizlilik (2), koşullar (1) | Güven |
| İletişim e-postası (ayrı adres önerilir) | gizlilik (4), koşullar (1) | Güven |
| Sunucunun ülkesi (OVH panelinden) | gizlilik (1) | Güven |
| KVKK m.9 dayanağı ve Kurul'a bildirim tarihi | gizlilik (1) | Güven + hukukçu (B3) |
| Künye adresi ("yönetmelikte gerekiyorsa") | gizlilik (1) | Hukukçu; ev adresi yazılacaksa önce konuşulur |
| Erişim günlüğü süresi (şimdilik 365 gün) | gizlilik (1) | Hukukçu |
| Sorumluluk sınırı | koşullar (1) | Hukukçu |
| Uyuşmazlık yolu | koşullar (1) | Hukukçu |
| Ücretli özellik (mesafeli satış, ön bilgilendirme, cayma) | koşullar (1) | Ücretli özellik gelince; açılışı engellemez |

Metin değişince sürüm birlikte artar: `giris.html` ve `index.html` `AYDIN_SURUM`, `gizlilik.html`, `kosullar.html` ve İngilizceleri (`gizlilik.en.html`, `kosullar.en.html`) `#surum`: altı yer (2026-11-23'ten beri hepsi `2026-11-23`). Boşluklar dolunca Türkçe ve İngilizce sayfada aynı yerlere yazılır. Herkes bandı bir kez yeniden görür (#34).

### 3.4 Yurt dışı aktarım (KVKK m.9)

| Alıcı | Ne gider | Durum | Ne yapılacak |
|---|---|---|---|
| **OVH sunucusu** (Türkiye dışı) | Bütün oda verisi, erişim günlüğü (IP); üyelikle hesap verisi | **Açılıştan önce şart** (B3) | Kurul'un standart sözleşmesi, metin değiştirilmeden; imzadan sonra 5 iş günü içinde Kurul'a bildirim. İmzalamazsa Türkiye'de sunucu. Açık rıza yalnız arızi aktarımlar için; sürekli barındırmanın dayanağı olamaz. Doğrulanmalı |
| **OVH depolama hizmeti** (yedek, 4.7 (a)) | Şifreli hesap yedeği | Üyelik açılmadan önce | Aynı sağlayıcı; OVH sözleşmesi bu hizmeti de kapsamalı. Bölge sunucuyla aynı ülkede ya da AB'de seçilir, aydınlatmaya yedek satırı eklenir (#34). Yedek saklama ≤ silme süresi (2.6) |
| **Brevo** (Fransa; 4.5 (b)) | E-posta adresi, e-postanın içeriği | Üyelik açılmadan önce (4.8 (a)) | AB'de olması KVKK'da kendiliğinden yeterli sayılmaz (yeterlilik kararı yok; doğrulanmalı). Kurul'un standart sözleşmesi ve 5 iş günü içinde bildirim. **4.5 (b) "doğrudan Brevo" olduğu için "önce imzalar mı diye sor" adımı atlandı:** Brevo sözleşmeyi değiştirmeden imzalamazsa dayanak kurulamaz. O durumda Güven'e yeniden sorulur (Mailjet, Amazon SES ya da Türkiye'de sağlayıcı). Aydınlatmaya alıcı ve ülke satırı eklenir |
| Google (YouTube oynatıcı, `i.ytimg.com`) | Oyuncunun IP'si, oynatınca YouTube çerezleri | Aydınlatmada yazılı | – |
| Replicate, DataImpulse, LRCLIB, DeepSeek | Yalnız şarkı sesi, video kimliği, altyazı metni; oyuncunun kişisel verisi yok | İşlem gerekmez | – |

### 3.5 Üyelik cevaplarının hukuki sonuçları

- **4.3 (b) kampanya kutusu şimdi eklenecek (boş gelir):**
  - Kutuyla verilen onaylar ticari elektronik ileti onayıdır (6563, Ticari İletişim ve Ticari Elektronik İletiler Hakkında Yönetmelik). Hizmet sağlayıcı İYS'ye kaydolur, onaylar İYS'ye işlenir. Yönetmelikteki süre (onayın kaç iş günü içinde işleneceği) doğrulanmalı.
  - Onayı geri alma Hesabım'dan tek tıkla olur ve İYS'ye de işlenir.
  - Kampanya e-postası gönderilmeden de kayıt yükümlülüğü doğar mı, doğrulanmalı.
  - Onay kaydının sürümü ve zamanı tutulur (2.6: 3 yıl). Aydınlatmaya "İYS" alıcı satırı eklenir (yurt içi).
- **4.9 (b) hesapla girenin adının yanında ✔, oda hesaba bağlanır:**
  - Odadakiler o kişinin hesabı olduğunu görür. Bu yeni bir bilgi paylaşımıdır, aydınlatmaya yazılır (#34).
  - Oda ile hesap arasındaki bağ oda verisidir: oda kapanınca silinir (#33). Hesaba oda geçmişi yazılmaz; yazılacaksa #33'e istisna ve aydınlatmaya satır gerekir.
  - Odaya e-posta ya da hesap kimliği gönderilmez, yalnız ✔ gider.
- **4.4 (a)** profil fotoğrafı hesapta saklanmayacak, yeni veri yok.
- **4.8 (a)** üyelik kodu girer, bayrak kapalı kalır. Açılma şartları: 2.5 boşlukları ve Brevo sözleşmesi. İYS kaydı da önerilir (4.3 (b)).
- **2.6** süreler gelmeden üyelik açılmaz; gelene dek kodda önerilen sütun kullanılır.

### 3.6 Hukukçuya sorulacaklar

| Konu | Neden | Kaynak |
|---|---|---|
| Aile içi istisnasının (m.28) kalkmasıyla KVKK yükümlülüklerinin tamamı | Herkese açılış | §3.1 |
| Künye: 5651 yönetmeliğinde adres ve telefon gerekiyor mu | Ev adresinin gizlilik bedeli | 2.5 |
| Erişim günlüğü süresi (5651 m.5/3) | Bugün 365 gün | 2.5 |
| Koşullar: sorumluluk sınırı, uyuşmazlık yolu | Sayfada sarı | 2.5 |
| KVKK m.9: OVH ve Brevo için standart sözleşme, bildirim; AB'nin yeterlilik durumu | Açılış ve üyelik şartı | §3.4 |
| İYS: kayıt, onayların işlenme süresi, gönderim yokken yükümlülük | 4.3 (b) | §3.5 |
| Hukuki sebepler (m.5/2-c, -f, -ç) | Gizlilik sayfasında yazılı | [[KIO Hukuki Uyum Planı]] §2.2 |
| VERBİS istisnası | Herkese açılış, şirket, üyelik | [[KIO Ticari Hazırlık Devri]] §3.2 |
| Onay kaydı süresi (öneri 3 yıl), fatura süresi | Üyelik, ödeme | 2.6 |
| Veri ihlali bildirimi (72 saat) | Üyelikle kalıcı veri | [[KIO Ticari Hazırlık Devri]] H9 |
| Küçüklerin sözleşme ehliyeti (TMK) | Koşullardaki 18+ cümlesi | [[KIO Ticari Hazırlık Devri]] §7.5 |

### 3.7 Saklama süreleri

| Veri | Bugün (kodda) | Bekleyen |
|---|---|---|
| Oda verisi (kayıt, foto, emoji, final, yüklenen altyazı, durum, hesap bağı) | Oda kapanınca (kimse kalmayınca 5 dk sonra) | – |
| Ayrılmış ses, altyazı, çeviri | Açık odada geçmiyorsa bakımda (15 sn) | – |
| Sohbet | Yalnız bellek, son 60 mesaj | Rapor kopyası 30 gün (3.3 (a)) |
| Raporlar | 30 gün | Yeni türlerin kopyaları da 30 gün |
| Erişim günlüğü | 365 gün | Hukukçu (2.5) |
| Hesap, olay günlüğü, oturum, doğrulanmamış hesap, yedek, onay kaydı | Üyelik yok | **2.6** (önerilen: 30 / 90 / 30 / 7 gün, yedek ≤ 30 gün, onay 3 yıl) |

### 3.8 Kimin kararını bekliyor

| Karar | Kim | Bekleyen Kararlar |
|---|---|---|
| Veri sorumlusu, e-posta, sunucunun ülkesi | Güven | 2.5 |
| Künye adresi, log süresi, sorumluluk, uyuşmazlık | Hukukçu | 2.5 |
| Üyelik saklama süreleri | Güven | 2.6 |
| Gönderen adres, DNS, alan adı | Güven | 4.6 |
| OVH m.9 ya da Türkiye'ye taşıma | Güven + hukukçu | B3 |
| Brevo m.9 (imzalamazsa yeniden seçim) | Güven + hukukçu | C2 |

---

## 4. Planlar (kapanan thread'lerden, cevaplar işlendi)

Dökümler V0'da: `KareokeIO-V0/.claude-threads/` (teknik kararlar `kararlar/`). Yeni klasöre alınmadı.

### 4.1 Hukuk sayfalarının İngilizcesi ve rapor genişletmesi (eski "Emircan'la ortak işler")

Cevaplar: **3.1** kalktı (Emircan'a sorulacaklar Güven'e; ortak dosyalara dokunulabilir); **3.2 (a)** ayrı İngilizce sayfalar, üstte "bağlayıcı metin Türkçedir"; **3.3 (a)** rapor gider, içerik raporlayanın ekranında gizlenir, kayıt raporlanınca "Bölümü çıkar" oylaması önerilir.

- **Çeviriler:** `kio/party/static/kio-dil.js`'e yeni satırlar: bant, Okudum, fotoğraf notu, mikrofon bilgisi, altyazı notları, "Gizlilik ve Aydınlatma", "Hakkında", koşullar bağlantısı. Bağlantılı cümle ("Oynayarak [Kullanım Koşulları]'nı kabul edersin") üç parçaya bölünüyor. Parçalar ayrı çevrilince İngilizce doğru sırada çıkıyor; bu sayfada denenecek.
- **İngilizce sayfalar:** `gizlilik.en.html` ve `kosullar.en.html` (Dublaj klasöründe). İngilizce seçen oyuncu sayfayı açınca İngilizcesi kendiliğinden gelir. Sarı boşluklar iki dilde aynı yerde durur.
- **Doğrulama:** İngilizce açılır, `KIO_EN.eksik()` giriş, oda, ayarlar ve mikrofon penceresinde boş dönmeli.
- **Yapıldı (2026-11-23).** Plandan sapmalar: kayıt raporu bölüm panelinden yapılır (oyuncu menüsünden değil), çünkü bir oyuncunun birden çok kaydı olabilir; altyazı raporu çarktaki altyazı satırında da var; emoji raporu oyuncunun son gönderdiği özel emoji içindir. Kayıt raporu oylamayı kendisi açar (foto ve ad raporundaki gibi).
- **Rapor (K7, S7):**
  - `oylama.py` `RAPOR_TUR`'a `sohbet`, `kayit`, `altyazi`, `emoji` eklenir.
  - `kio/rapor.py` `yaz` yeni isteğe bağlı parametreler alır (`dosya`, `icerik`, `oge`); bugünkü `foto` çağrısı aynen çalışır. Tekrar anahtarına öğe kimliği girer, böylece aynı kişinin farklı mesajları ayrı raporlanır. Kopyalar 30 gün saklanır.
  - Sohbet mesajlarına oda içi `id` ve gönderenin `pid`'i eklenir.
  - Altyazı raporu yalnız odaya yüklenen `.srt` / `.vtt` için.
  - `index.html`: başkasının mesajında 🚩, oyuncu menüsünde "kaydını / altyazıyı / emojiyi raporla". 3.3 (a) gereği içerik raporlayanın ekranında gizlenir; kayıtta "Bölümü çıkar" oylaması önerilir.
- **Yönetim aracı:** `tools/raporlar.py`'ye `kayit-sil KOD bölüm`, `mesaj-sil KOD mesaj`, `emoji-sil KOD emoji` eklenir. Her biri belirteçli bir yönetim ucuna gider ve sohbete "bildirim üzerine kaldırıldı" duyurusu düşer.
- Gizlilik tablosuna rapor kopyaları satırı eklenir, sürüm artar (#34).
- **Sınama:** `test_oylama --ws` dört yeni türle, sonra bütün sınamalar. Commit ve push Güven'in onayıyla; sunucuya gönderim B6 ile.

### 4.2 Üyelik sistemi

Cevaplar: **4.1 (a)** plan onaylı · **4.2 (a)** ayrı ortak bölüm `kio/hesap/`, `kio/party/server.py`'ye tek mount satırı · **4.3 (b)** kampanya kutusu şimdi (boş gelir), onaylar İYS'ye · **4.4 (a)** fotoğraf hesapta yok · **4.5 (b)** Brevo · **4.7 (a)** her gece şifreli yedek, OVH depolama · **4.8 (a)** kod girer, bayrak kapalı · **4.9 (b)** ✔ ve oda hesaba bağlı. Bekleyen: **2.6** süreler, **4.6** gönderen adres ve DNS.

| # | Aşama | İçerik |
|---|---|---|
| 1 | Çekirdek (arayüz yok). **Yapıldı (2026-11-23)**, ayrıntı ve açık kalanlar [[LogKareoke]] | SQLite şeması: `hesap`, `onay` (türler: koşullar, ticari ileti; sürüm ve zaman), `oturum`, `olay`, `belirtec`. Kayıt, doğrulama (24 saat), giriş, çıkış, parola sıfırlama (1 saat, tek kullanımlık), e-posta değiştirme. JSON indirme, hesabı silme. Oturum listesi, "ötekilerden çık". Hatalı deneme sınırı; kayıtlı mı bilgisi sızmaz. Ticari ileti onayı verme ve geri alma, İYS'ye işlenecek kayıt kuyruğu (İYS'ye gönderim yolu Aşama 4'te). Bakım döngüsü. E-posta sürücüsü: sınamada `dosya`, yayında Brevo HTTP API'si (aiohttp, yeni paket yok). `tools/test_hesap.py` |
| 2 | Sayfalar | `/hesap/` altında giriş, kayıt (koşullar zorunlu kutu, **kampanya kutusu boş**), doğrula, sıfırla, Hesabım (ticari ileti onayını geri al), sil. Dublaj girişinde üç yol. Odada hesaplı oyuncunun adının yanında **✔**: oda, oyuncuyu hesaba bağlar; bağ oda verisidir, kapanınca silinir (#33); odaya yalnız ✔ bilgisi gider. Görünüm taslağı: `Fikir İstasyonu/hesap-taslak.html` |
| 3 | Hukuki metin | `gizlilik.html` (ve İngilizcesi): [[KIO Ticari Hazırlık Devri]] §7.2 satırları, Brevo (alıcı ve ülke), İYS, OVH yedek, ✔ satırı. `kosullar.html`: H3 sürüm ve zaman kaydı, H4'ün iki cümlesi. Sürüm artışı (#34). Değişmezler'e yeni madde: hesap verisi #33'ün yazılı istisnası |
| 4 | Sağlayıcı ve dağıtım | Brevo sürücüsü ve gerçek e-posta denemesi; DNS (SPF / DKIM / DMARC, 4.6); compose'a `../hesap`; gizli anahtar `/opt/karaokeio/hesap-gizli/` (`.env` değil); İYS'ye işleme; gece şifreli yedek OVH depolama hizmetine (saklama 2.6'ya göre). Bayrak C5'te açılır |

- **Teknik kararlar** (thread'in, plan onayıyla geçerli):
  - `KIO_HESAP` bayrağı: kapalıyken `/hesap/` 404 verir, yalnız misafir yolu görünür.
  - Parola `argon2id` (`argon2-cffi`): Dockerfile'a tek paket, yerelde yalnız bu paket. Düz `pip install -r requirements.txt` yapılmaz.
  - SQLite `_dublaj` dışında durur: sunucuda `/opt/karaokeio/hesap/hesap.db`, yerelde `--hesap`.
  - Oturum belirteci 32 bayt, DB'de SHA-256 özeti. Çerez `HttpOnly; Secure; SameSite=Lax; Path=/`. Yazan isteklerde Origin denetimi ve özel başlık (CSRF).
  - Hesap ve oturum tablolarında IP yok (#34).
  - Süreler tek yerde sabit; 2.6'ya kadar önerilen sütun.
- Ortak dosyalar (`kio/party/server.py`, `kio-dil.js`) artık serbest. Yine de §4.1 ile aynı dosyalara girildiği için iki thread sırasını ayarlar.

### 4.3 Hukuk ve Denetim thread'leri

- **Hukuk (2026-11-05):** denetim ve [[KIO Hukuki Uyum Planı]]. Yurt içi / yurt dışı sunucu karşılaştırmasını yaptı (yurt içi yalnız m.9'u kaldırır). Altyazının silinmediğini gösterdi, sonra #33 ile düzeldi. Açık işi yok.
- **Denetim (2026-11-05):** ticari hazırlık taslağı, [[KIO Ticari Hazırlık Devri]], Kullanım Koşulları, üyelik hazırlığı. 2026-11-09'da `42dc0fa`, `16aa2c4`, `ecb31c4`. Sınamalar geçti. Kalan işi B6.

### 4.4 Yönlendirici

`0 Yönlendirici` kapanmadı, yeni klasörde de sürer (Güven: karar dosyası Obsidian'da onun elinde). Thread kaydı (`durum.json`, yalnız yönlendirici) ve dökümü yeni kopyanın `.claude-threads/`'ine taşındı; ikisi de git dışında. Konuşma geçmişi klasör yoluna bağlı, yol aynı kaldığı için kaybolmaz. Kuralları `.claude-threads/Router Instructions.md`, `Thread Rules.md`, `Project Notes.md`'de.

---

## 5. Emircan'a sorulmasını isteyen kurallar (güncellendi, 2026-11-23)

Emircan projede kalıyor; ekip satırları ve tarih kayıtları doğru, değişmez. Değişen yalnız şu: Emircan'a sorulacaklar artık Güven'e sorulur (Güven, 2026-11-23). Aşağıdaki dört satır ilk oturumda uygulandı (Güven: "Yapılması gerekenlere devam edelim"); ayrıca `yeni_context.md`'deki "sunucuya gönderim otomatik, sormadan" satırı kalktı. Satır numaraları güncellemeden önceki kopyadan.

| Dosya | Ne diyor | Öneri |
|---|---|---|
| `.claude/CLAUDE.md`:24 | "Ortak sayfalara (`kio/party`, `kio.css`, `kio.js`) öteki kişiye sorulmadan dokunulmaz" | "Güven'e sorulmadan dokunulmaz" |
| `.claude-threads/Project Notes.md` (Questions file) | "Mark questions that concern Emircan with **(Emircan'la)**" | Emircan'a gidecek sorular Güven'e, işaretsiz |
| [[KIO Plan]]:90 | Dublaj revizeleri "(alan: Emircan)" | İşi Güven ilerletir |
| [[KIO Bağlam Başlangıcı]] | CLAUDE.md kuralı: büyük değişiklikten sonra güncellenir | Herkese açılış hedefi, işi Güven'in ilerletmesi, yeni klasör |

---

## 6. Yeni klasördeki ilk oturum (sırayla)

1. `git pull` ve `git status`. Beklenen: değişmiş `Verilecek Kararlar/Bekleyen Kararlar.md`; yeni `06 Kararlar/KIO Herkese Açılış Devri.md`, `Fikir İstasyonu/hesap-taslak.html`, `.claude-threads/Router Instructions.md`, `Thread Rules.md`, `Project Notes.md`.
2. **5.1 commit ve push** (Güven'in kararı: "klasör değişiminden sonra devir notu yeni KaraokeIO'da commit ve push edilecek, LogKareoke'ye kayıt eklenecek"):
   - [[LogKareoke]]'nin en üstüne 2026-11-23 kaydı: Güven'in sözleri aynen; işi yalnız Güven'in ilerletmesi; herkese açılış hedefi; klasör değişimi (V0); taslağın kaldırılması (5.2 (b)) ve `hesap-taslak.html`'in yeni yeri; talimat dosyalarının bölünmesi.
   - Commit'e girenler: yukarıdaki dosyalar ve günlük. Dökümler girmez (`.git/info/exclude`, 0.3 (a)).
   - **0.3 (a) "depoya yalnız `Yönlendirici Talimatı.md` girecek"** diyor, ama o dosya artık üç dosya. Üçünün de girmesi önerilir; commit'ten önce Güven'e bir cümleyle söylenir.
   - Sunucuya gönderim yok.
3. [[KIO Karar Günlüğü]]'ne yazılır: Kapsam 1'in yerine herkese açılış kararı (2026-11-23, Güven'in sözleri); işi yalnız Güven'in ilerletmesi, Emircan'a sorulacakların Güven'e geçmesi; 0.3 (a), 5.1 (a), 5.2 (b), Y1 (a). 3.x ve 4.x kayıtlarını onları uygulayan thread'ler yazar.
4. §5'teki listeyi Güven'e gösterip onayıyla günceller; [[KIO Bağlam Başlangıcı]]'nı da günceller.
5. Yönlendiriciye thread önerileri (açılışı Güven onaylar):
   - **"Açılış hazırlığı":** B4 (ayrılmış ses yalnız oda koduyla), B1 (boşlukları yerleştirmek), B6 (yönetim belirteci, gönderim). B2 ve B3'ün takibi.
   - **"Hukuk sayfaları ve rapor":** §4.1, hemen başlayabilir.
   - **"Üyelik sistemi":** §4.2, Aşama 1 hemen. Aşama 4 Brevo, İYS ve yedekle birlikte.
   - Hukuk sayfaları ve Üyelik aynı ortak dosyalara (`kio-dil.js`, `gizlilik.html`) girer. Önerilen sıra: önce hukuk sayfaları, sonra üyeliğin Aşama 3'ü.

---

## 7. Açık sorular

`Verilecek Kararlar/Bekleyen Kararlar.md`: 2.5, 2.6, 4.6 ve yönlendiricinin tuttuğu öteki sorular. Y1 cevaplandı: (a), B4.

---

## 8. Klasör değişimi (Güven, VS Code kapalıyken)

Betik: `%USERPROFILE%\Desktop\Projeler\klasor-degistir.ps1`. Hiçbir şey silmez. Her adımdan önce kaynak var mı, hedef boş mu bakar; beklenmeyen durumda durur. Yeniden çalıştırılırsa yapılmış adımları atlar.

1. `KaraokeIO` → `KareokeIO-V0`
2. `KaraokeIO-yeni` → `KaraokeIO`
3. `KareokeIO-V0\.venv` → `KaraokeIO\.venv`, sonra `.venv` Python'unu bir kez çalıştırır.
4. Taslak worktree onarımı: taslak kaldırıldığı için atlanır.

Sonra VS Code'da **`%USERPROFILE%\Desktop\Projeler\KaraokeIO`** açılır (betikten sonra bu yol yeni klasördür; `KaraokeIO-yeni` artık yoktur). `0 Yönlendirici` eklentinin listesinde açık görünür, devam ettirilir. Sınamalar: [[KIO Test ve Doğrulama]] (betik komutları yazar). Obsidian kasası yeni klasörden yeniden açılır. Claude'un oturum belleği klasör yoluna bağlı; yol aynı kaldığı için geçerli kalır.
