---
tags: [karaokeio, plan, tasarim, guvenlik]
guncelleme: 2026-10-24
---
# KIO Raporlama ve Oylama Planı

Bu not, **uygunsuz davranan oyuncuya odanın oylamayla yaptırım uygulamasının** ve **profil raporlamanın** uygulama planıdır.

İstek 2026-10-24 (Güven, aynen): "Raporlama ve oylama sistemi getirecegiz, uygunsuz davranan oyunculara yaptirim hakki, oyuncuyu susturma, yada bolumunu cikartma, profili raporlama uygusuz resim tarzi".
**Durum (2026-10-24):** dört temel karar alındı (§2), açık sorular önerilerle onaylandı (§7). **M1 yapıldı:** `kio/oylama.py` + `kio/rapor.py`, `tools/test_oylama.py` GEÇTİ. **M2 yapıldı:** Dublaj adaptörü `kio/modes/dublaj/oylama.py` + `server.py`'de §4'teki noktalar; `test_oylama.py --ws` GEÇTİ. Sunucu tarafı tamam: susturulanın kaydı finale / indirmeye girmez, sohbete yazamaz; çıkarılan bölüm finale girmez, ona kayıt 403; fotoğraf ve ad yayından düşer. **Telefonda çalmama henüz yok:** istemci `state.ceza`'ya bakana kadar (M3) kayıtlar odada çalmaya devam eder. Sıradaki M3: `kio-oylama.js` + Dublaj sayfasına bağlama (Emircan'a sorulacak). Dublaj sayfasına (`index.html`) dokunan kısım (M3) Emircan'la konuşulacak.
**2026-11-23 (rapor kapsamı, Hukuki Uyum K7):** profil dışında sohbet mesajı, kayıt, yüklenen altyazı ve özel emoji de raporlanır; içeriğin kopyası rapora girer (30 gün). Mesajda 🚩, oyuncu menüsünde emoji ve altyazı, çarkta altyazı, bölüm panelinde "Kaydı raporla" (finalden çıkarma oylamasını açar). Raporlanan içerik raporlayanın cihazında gizlenir. Rapor artık "yöneticilere" gider (metin). Yönetim: `tools/raporlar.py` `kayit-sil`, `mesaj-sil`, `emoji-sil`. İstemci → sunucu: `rapor {tur, hedef | mid | sid | eid}` → `rapor_ok {tur, hedef, oge}`; sunucu → istemci `chat_sil {id}`. Ayrıntı [[LogKareoke]] 2026-11-23.
**2026-11-02 (M3'ün çoğu, Güven: "add a report buton when I click the players name"):** oda sayfasında başkasının adına tıklayınca menü (🚩 Fotoğrafını / Adını raporla, 🗳️ Susturma oylaması aç ya da cezayı kaldırma oylaması, 🔇 Benim için sustur = kişisel ses 0); sağ sütunun başında oylama bandı (soru, Evet / Hayır çubuğu, geri sayım, Evet / Hayır düğmeleri; hedef ve sonradan giren oy veremez); istemcide `calar()` (susturulan / çıkarılan kayıt çalmaz, çizelgede çizgili, puan listesinde "🔇 susturuldu"); raporlanan fotoğraf raporlayanın cihazında hemen gizli (`kio-gizli-foto`). Ortak `kio-oylama.js` yerine doğrudan Dublaj `index.html`'e yazıldı (tek mod kaldı). `test_oylama.py --sayfa` GEÇTİ. **M3'te kalan:** bölüm panelinden "Bu bölümü finalden çıkar" oylaması; M4 `tools/raporlar.py`.
Proje: [[KaraokeIO]] · yol haritası [[KIO Plan]] (madde 14) · ilgili: [[KIO Oda ve Final Miks Planı]], [[KIO Değişmezler]] #28, #29.

> [!important] Kısa özet
> - **Yönetici yok, oda oylar.** Herkes "⋯" menüsünden oylama açabilir. Oylamayı açan kişinin oyu Evet sayılır.
>   - Geçmesi için: hedef hariç bağlı oyuncuların **yarısından fazlası** Evet demeli, en az **2** Evet olmalı.
>   - Süre **60 sn**.
>   - 2 kişilik odada oylama yok; yalnız "benim için" seçenekleri çalışır.
> - **Üç yaptırım** var, hepsi **bu oda boyunca** geçerli. Kaldırmak için yine oylama gerekir.
>   1. **Susturma:** kişinin kayıtları kimsede çalmaz, finale girmez; sohbete yazamaz. Kayıtları silinmez, ceza kalkınca geri gelir.
>   2. **Bölümü finalden çıkarma:** bölüm ve kaydı silinmez. Çalmaz, finale girmez, şeritte çizgili görünür.
>   3. **Profil fotoğrafını gizleme:** fotoğraf herkeste çizgi avatara döner. Kişi bu odada yeni fotoğraf yükleyemez.
> - **Raporlama:** fotoğrafı raporlayanın ekranında fotoğraf **hemen gizlenir**. Rapor sunucuda Güven ve Emircan'ın bakması için saklanır: oda, fotoğrafın kopyası, kim, ne zaman. Rapor odadaki oylamayı da açar.
> - Kural sunucuda uygulanır. İstemci yalnız gösterir. Sustur ve çıkar, oynatmada, finalde ve Hype puanında aynı yerden bakılır.

## 1. Bugün ne var

- **Dublaj odası** ([[KIO Değişmezler]] #28):
  - hesap yok, kod odanın tek anahtarı;
  - odayı kuranın ayrı bir yetkisi yok, herkes eşit;
  - oyuncu kimliği (`pid`) cihazda durur ve odadan odaya aynıdır. İşlem yapmak için gizli oyuncu anahtarı gerekir (#29).
- **Profil fotoğrafı:**
  - uç: `POST/DELETE /dublaj/o/<KOD>/foto/<pid>`;
  - telefonda 128 px JPEG'e küçültülür, en çok 200 KB;
  - `players[pid].foto` içerik özetidir ve `state` yayınına girer.
- **Kişisel susturma zaten var:** kişi sürgüsü ve kayıt başına ses ayarı. Ayrıca oda ayarı "Başkalarının kayıtlarını duy".
- **Sohbet:** `chat` → `room.say`.
- **Finalde kullanılan kayıtlar** `final_yap`'ta seçilir. Hype tepki puanı `react`'ta, çalan bölümün sahibine yazılır.
- Hep birlikte ve Sırayla'da oda, fotoğraf ve sohbet yok. Bu plan önce **Dublaj** içindir; çekirdek mod bağımsız yazılır (§4).

## 2. Kararlar (Güven, 2026-10-24, seçeneklerden)

| Soru | Cevap |
|---|---|
| Yaptırıma kim karar verir? | **Oylama** (önerilen): hedef hariç bağlı oyuncuların yarısından fazlası, en az 2 Evet, 60 sn. 2 kişilik odada yalnız "benim için". |
| Susturma neleri kapsar? | **Kayıtları herkeste sessiz** + **sohbet yazamaz**. Tepki / Hype ve yeni kayıt / bölüm açma **serbest kalır**. |
| Bölümü çıkarma ne yapar? | **Finalden çıkar** (önerilen): silinmez, çalmaz, finale girmez, çizgili görünür, oylamayla geri alınır. |
| Uygunsuz fotoğraf raporlanınca? | **Oyla gizle + kayıt** (önerilen): raporlayanda hemen gizlenir; oylama geçerse herkeste gizlenir ve bu odada yeni fotoğraf yüklenemez; rapor sunucuda saklanır. |

## 3. Kurallar (ayrıntı)

### 3.1 Oylama
- **Açan:** odada bağlı herhangi bir oyuncu. Hedef kendisi olamaz.
- **Kim oy verir:** oylama açıldığı anda bağlı olan oyuncular, hedef hariç. Sonradan girenler oy vermez. Çıkanın oyu sayılmaz, eşik yeniden hesaplanmaz.
- **Geçer:** Evet > seçmen sayısı / 2 **ve** Evet ≥ 2.
- **Düşer:**
  - Hayır'lar geçmeyi imkânsız kılınca hemen;
  - ya da 60 sn dolunca.
- **Odada aynı anda tek oylama.** Biri sürerken yenisi açılmaz ("Önce şu oylama bitsin").
- **Kötüye kullanma sınırları:**
  - kişi 2 dk'da en çok 1 oylama açar;
  - düşen öneri (aynı yaptırım, aynı hedef) 3 dk yeniden açılamaz.
- **Hedef görür:** "Senin için oylama açıldı: susturma". Kimin açtığı ve kimin ne oy verdiği **gösterilmez**; yalnız Evet / Hayır sayısı görünür. Aile içinde kırgınlık çıkmasın diye.
- **Sonuç:** sohbete oda duyurusu düşer: "Oylama geçti: Ali susturuldu (3/4)". Düşerse "Oylama düştü".
- **Kaldırma:** aynı kurallarla "Cezayı kaldır" oylaması. Hedefin kendi oyu yok.

### 3.2 Susturma
- Kişinin **bütün kayıtları** (sahibi ya da kaydı yapan o olan) kimsede çalmaz ve finale girmez.
  - Dosyaları silinmez.
  - Ceza kalkınca geri gelir.
- Sohbete yazdığı gitmez. Kendisine "Bu odada susturuldun" bildirimi gelir.
- Serbest kalanlar: tepki, Hype, bölüm açma, kayıt. Kaydı yine yüklenir ama çalmaz.
- Hype tepki puanı: susturulmuş kişinin bölümüne puan yazılmaz, çünkü bölüm zaten çalmıyor.
- Hep birlikte'de "kayıtlar" tur karışımındaki kayıtlardır (§4, sonra).

### 3.3 Bölümü finalden çıkarma
- Hedef **bir bölümdür**, kişi değil. Oylama bölüm panelinden açılır ("⋯ → Bu bölümü finalden çıkar").
- Çıkarılan bölüm (`sec.cikar = true`):
  - oynatmada çalmaz, finale ve indirmeye girmez;
  - şeritte çizgili ve soluk görünür;
  - ona kayıt yapılamaz;
  - sahibi bölümü yine **silebilir**: içerik zaten gider, bu ceza sayılmaz.
- Geri alma yığını (Ctrl+Z) `cikar` bayrağına dokunmaz. Bayrak yalnız oylamayla değişir.

### 3.4 Profil fotoğrafı
- **Raporla** (kişi kartında "⋯ → Fotoğrafı raporla"):
  1. Raporlayanın cihazında fotoğraf hemen gizlenir (yalnız o cihaz, `localStorage`).
  2. Sunucu raporu saklar (§3.5).
  3. Odada "fotoğrafı gizle" oylaması açılır. Başka bir oylama sürüyorsa yalnız rapor kalır, oylama sonra elle açılır.
- **Oylama geçerse:**
  - `players[pid].foto` yayından düşer, herkes çizgi avatarı görür;
  - `foto_engel = true` olur, foto yükleme ucu bu odada 403 verir ("Bu odada fotoğraf yükleyemezsin");
  - dosya silinir.
- Kişinin öteki odaları etkilenmez. Hesap yok; kimlik cihazdan gelir.
- **Ad da raporlanır** (§7.1, onaylandı): aynı akış, tür `ad`; geçerse ad bu odada "Oyuncu N" olur ve değiştirilemez.

### 3.5 Rapor kaydı (Güven ve Emircan için)
- Yer: `<_dublaj>/raporlar/<YYYYMMDD-HHMMSS>-<KOD>-<kısa id>/`. Oda klasörünün **dışında**, çünkü oda kapanınca silinir.
  - `rapor.json`: tür, oda kodu, hedef pid ve adı, raporlayan pid ve adı, an, oylama sonucu (sonradan yazılır).
  - `foto.jpg`: raporlandığı andaki fotoğrafın kopyası.
- **Saklama:** 30 gün, sonra kendiliğinden silinir. Kişinin fotoğrafı sunucuda gereğinden uzun durmasın.
- **Bakmak için:** `tools/raporlar.py` sunucudan listeler; SSH ile, yalnız okur.
- **Sınırlar:**
  - IP başına saatte 10 rapor;
  - aynı kişi aynı hedefi bir odada bir kez raporlar.
- Raporun içeriği notlara ve günlüğe girmez; yalnız sayısı girebilir.

### 3.6 "Benim için" (oylamasız)
Her zaman çalışır. 2 kişilik odada tek yol budur.
- **Bu kişiyi benim için sustur:**
  - mevcut kişi sürgüsünü 0 yapar;
  - o kişinin sohbet iletilerini bu cihazda gizler.
- **Fotoğrafını benim için gizle:** yalnız bu cihaz, `localStorage` `kio-gizli-foto`.

## 4. Mimari

```
kio/oylama.py                 çekirdek, mod bağımsız, ağsız (Güven) ✅ M1
  gerek(n)                      yarıdan fazla, en az 2
  Oylama(tur, hedef, acan, secmenler, kaldir, kisiler, an)
                                oy(pid, evet) · cikti(pid) · sonuc(an) → "gecti" | "dustu" | None · view(pid)
  Cezalar(d)                    tür → hedef anahtarları (sustur / foto / ad: pid; cikar: "vid:sid"); var · uygula · dict()
  Masa(cezalar)                 ac(...) → (oylama, hata) · oy · cikti · bak(an) · dusur() · view(pid); sınırlar bellekte
kio/rapor.py                  Raporlar(kok): yaz(...) → (id, hata) · sonuc_yaz · liste · temizle (30 gün); IP yalnız bellekte ✅ M1
kio/modes/dublaj/oylama.py    adaptör: MESAJLAR, handle(room, ws, m, pid), uygula(room, ceza)
kio/party/static/kio-oylama.js  ortak arayüz: oylama bandı, ⋯ menüsü, sonuç bildirimi (KIO.oylama)
kio/party/static/kio.css      .oy-* stilleri
```

**Durum:**
- `room.cezalar` `state.json`'a girer. Sunucu yeniden başlarsa cezalar korunur.
- Süren oylama bellekte durur. Yeniden başlarsa oylama düşer, duyurulur.

**Yayın:**
- `state` iletisine `ceza: {sustur: [pid], cikar: [sid], foto: [pid]}` eklenir. Odadaki video için yalnız o videonun `cikar`'ı gider.
- Süren oylama ayrı iletiyle gider: `{t:"oylama", tur, hedef, evet, hayir, secmen, bitis, benim}`. `benim`: ben oy verdim mi, seçmen miyim.

**WS iletileri (istemci → sunucu):**
- `oy_ac {tur: "sustur"|"cikar"|"foto"|"kaldir", hedef, sid?}`
- `oy {evet: bool}`
- `rapor {tur: "foto", hedef}`

**Sunucudaki uygulama noktaları (Dublaj):**
| Yer | Değişiklik |
|---|---|
| `handle` | `if t in oylama.MESAJLAR: return await oylama.handle(...)`: 2 satır, `dinleme` satırının yanında |
| `chat` | susturulmuşsa `room.say` yok; kendisine uyarı |
| `final_yap`, `indir` | `kayitlar` süzgecinde `room.calar(sec, tk)` (sustur + cikar) |
| `react` (Hype puanı) | `sec` bulunurken aynı süzgeç |
| `state()` | `ceza` alanı; `foto` gizlenen için `None` |
| `foto_yukle` | `foto_engel` → 403 |
| kayıt yükleme | `cikar` bölüme 403 |

**M2'de uygulanan sözleşme (istemcinin bağlanacağı yer):**
- `state.ceza = {sustur: [pid], foto: [pid], ad: [pid], cikar: [bölüm id]}`. `cikar` yalnız açık videonun bölümleri; `players[].name` ad cezasında zaten "Oyuncu N", `players[].foto` foto cezasında `null`.
- `{t: "oylama", o}` her sokete kendi görüntüsüyle: hello'dan sonra, oylama açılınca, her oyda, bitince (`o: null`). `o = {tur, hedef, kaldir, evet, hayir, secmen, gerek, bitis (ms), hedefim, benim: {secmen, oy}}`; `cikar`'da `hedef` "<video>:<bölüm>".
- İstemci → sunucu: `oy_ac {tur, hedef | sid, kaldir?}`, `oy {evet}`, `rapor {tur: "foto" | "ad", hedef}` → `rapor_ok {tur, hedef}` (raporlayan kendi cihazında gizler).
- Ret ve uyarılar bugünkü `{t: "error", text}` ile (sayfa zaten gösteriyor); açılış ve sonuç sohbete "🗳️ …" oda duyurusu.
- Kayıt süzgeci sunucuda tek yerde: `oylama.calar(room, sec, tk)`; istemcideki karşılığı aynı kural: bölüm `cikar`'da değil ve kaydı yapan (`tk.pid || sec.p`) `sustur`'da değil.
- Sınama için `KIO_OYLAMA_SURE` (sn) oylama süresini kısaltır.

**İstemci (Dublaj `index.html`, Emircan'ın dosyası):**
- **Oynatma:** `activeSec` ve kayıt çalma, `st.ceza`'ya bakıp susturulanı / çıkarılanı atlar. Tek yardımcı: `calar(sec)`.
- **Şerit:** çıkarılan bölüm çizgili. Susturulanın kartında 🔇.
- **⋯ menüsü:** kişi kartında ve bölüm panelinde. Kendisi `KIO.oylama`'dan gelir; sayfa yalnız düğmeyi koyar.
- **İletiler:** `oylama` iletisi `ov.mesaj(m)`'e verilir.

## 5. Aşamalar

| Aşama | İş | Kim | Sınama |
|---|---|---|---|
| **M1** ✅ 2026-10-24 | `kio/oylama.py` + `kio/rapor.py`, ağsız birim sınaması `tools/test_oylama.py` (eşik, düşme, tek oylama, sıklık, çıkan seçmen, kaldırma, kalıcılık) | Güven | `test_oylama.py` |
| **M2** ✅ 2026-10-24 | Dublaj adaptörü + sunucu uygulama noktaları (§4 tablo) | Güven (Dublaj `server.py` Emircan'la paylaşılıyor: ileti atılır) | `test_oylama.py --ws`: 4 istemci; sustur → final kayıtsız, sohbet gitmez; çıkar → finalde yok; foto → yayında yok, yükleme 403; rapor klasörü; yeniden başlatma |
| **M3** (çoğu ✅ 2026-11-02; bölüm paneli kaldı) | `kio-oylama.js` + `.oy-*` + Dublaj sayfasına bağlama (⋯ düğmesi, oynatmada `calar`, çizgili şerit) | ortak dosya Güven; `index.html` **Emircan'a sorulur** | `test_oylama.py --sayfa`: PC 1280 + telefon 390; `test_dublaj` |
| **M4** | `tools/raporlar.py` (sunucudan liste) + 30 gün temizliği | Güven | elle, sunucuda |
| ~~**M5**~~ | ~~Hep birlikte ve Sırayla~~ (düştü: ikisi de kaldırıldı, 2026-10-29 / 2026-11-02; site yalnız Dublaj) | — | — |

## 6. Riskler
- **Yeni kimlikle kaçma:** susturulan kişi tarayıcı verisini silip yeniden girerse yeni oyuncu olur. Hesap olmadığı sürece kapanmaz. Aile içi kullanımda kabul.
- **Küçük odada çoğunluk:** 3 kişide hedef dışındaki iki kişinin ikisi de Evet demeli. 4 kişide 3'ün 2'si yeter.
- **Fotoğraf sunucuda kalıyor:** yalnız raporlananlar, 30 gün. Sunucu ortak (sunucudaki öteki projeler); klasör yalnız oyunun kullanıcısına okunur.
- **Emircan'ın `index.html`'i** sık değişiyor. M3'ten önce çek, küçük kancalarla bağla.

## 7. Açık sorular (2026-10-24, Güven: "onaylandi" → üçü de önerildiği gibi)
1. **Uygunsuz ad** da raporlanıp oylanabilsin mi? Geçerse ad "Oyuncu N" olur. Önerim: evet, fotoğrafla aynı akış. **Onaylandı.**
2. Rapor **Güven ve Emircan'a bildirim** olarak gelsin mi (ör. e-posta ya da Telegram), yoksa `tools/raporlar.py` ile bakmak yeter mi? Önerim: şimdilik bakmak yeter. **Onaylandı.**
3. Susturulan kişinin **Hype'ta kendi bölümü** atlansın mı (Make It Meme sırası)? Önerim: evet, sırada çalmayan bölüm gösterilmez. **Onaylandı.**
