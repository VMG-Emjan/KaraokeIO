---
tags: [karaokeio, plan, tasarim]
guncelleme: 2026-10-20
---
# KIO Final Dinleme ve Hype Planı

Bu not **final dinleme ve puanlama ekranının** uygulama planıdır. Ekranda oda finali birlikte dinler, beğendiği anda **Hype** basar. Her Hype, o anda çalan bölüme ve o bölümü seslendiren kişiye yazılır. Sağdaki canlı lider tablosu her basışta herkeste aynı anda değişir.

İstek 2026-10-20 (Güven). Mix ekranını Emircan ayrı bir ekrana taşıyor; bu iş onunla **paralel** yürür.
**Durum (2026-10-20):** Güven açık soruları cevapladı (§11), plan buna göre güncellendi. **H1 yapıldı:** çekirdek `kio/dinleme.py` + `tools/test_dinleme.py` GEÇTİ. **H2 yapıldı:** Dublaj adaptörü `kio/modes/dublaj/dinleme.py` + T2 (`handle`'a 2 satır) + genel puan; `test_dinleme.py --ws` ve `test_dublaj` GEÇTİ. **H3 yapıldı:** sayfa `/dublaj/o/<KOD>/dinle/` (`dinle.html`), ortak `kio-dinle.js` + `kio.css` `.dn-*`, T3 + T4 rotaları; `test_dinleme.py --sayfa` GEÇTİ (§10.3). Sıradaki H4: final haritası (T1) + mix ekranında 🎧 düğmesi (Emircan). **2026-10-21 (Emircan): 🎧 düğmesi yapıldı:** odada "Final ekranı" (herkes Hazır → odanın miksi, Finali oluştur, finallerde 🎧 Birlikte dinle → `dinle_ac {n}` + `dinle/`'ye geçiş, İndir). H4'te kalan: T1 (final bölüm haritası, Güven). **Aynı gün değişti (Emircan, kullanıcı kararı → [[KIO Karar Günlüğü]]):** Final ekranındaki düğme artık "▶ Dinle" ve videoyu odada baştan oynatır; `dinle/` sayfasına giriş yok, "Finali oluştur" yok (mp3 yalnız "İndir"de). Hype'ın Dublaj'da nasıl / nerede olacağı (videolu, oda sayfasında?) Güven'le konuşulacak. **Aynı gün (Emircan, kullanıcı kararı):** Dublaj'da Hype oda sayfasında, videoyla: odanın ikinci bölümü (Çekim → Hype → İndirme). Puanlama bu nottaki çekirdekle (`Defter`, değiştirilmedi); saat odanın video saati; yeni `kio/modes/dublaj/hype.py`, WS `vhype` / `vhype_iste` (Güven'in `hype` iletisinden ayrı). Henüz yok: dalga bandı, FLIP tablo, bitiş podyumu (H5), izleyici rolü. **Sonra (aynı gün, kullanıcı: "makeit meme deki puanlama ve hype sistemini kullan"):** Dublaj'ın Hype bölümü Make It Meme usulüne geçti (bölümler sırayla, ↑ / Meh / ↓, ±1000, kanka yarısı); `hype.py` artık `Defter`'i kullanmıyor → [[KIO Karar Günlüğü]]. `kio-dinle.js`'deki "Odada 🎚️ Miks panelinden…" yazısı artık "Final ekranından" olmalı (ortak dosya, Güven). Bekleyen tek teyit: Sırayla'nın uzun bölümlerinde 1,2 sn'de bir ek hak (§11.4, H6).
**2026-11-02:** Hep birlikte kaldırıldı (Sırayla 2026-10-29'da); H6 (Hep birlikte ve Sırayla adaptörleri) ve Sırayla'daki 1,2 sn ek hak sorusu düştü. Site yalnız Dublaj.
Proje: [[KaraokeIO]] · yol haritası [[KIO Plan]] (madde 13) · önceki iş [[KIO Oda ve Final Miks Planı]].

> [!important] Kısa özet
> - **Ekran:** ayrı sayfa `/dublaj/o/<KOD>/dinle/`.
>   - Ortada: şimdi söyleyen kişi, büyük **🔥 HYPE** düğmesi ve bölüm şeridi.
>   - Sağda: canlı tablo (**Kişiler** ve **Bölümler**). Telefonda sağda dar bir şerit olarak kalır.
> - **Puan:** her kabul edilen Hype bölüm sahibine **+100** (düette her sahibe tam). Odanın genel puanına da eklenir, ekranda **sayaç** gibi akarak artar.
>   - Kişi başına **bölüm başına 3** Hype; birden çok bölüm söyleyen kişinin her bölümü için ayrı 3 hak. Sınır final başınadır, tekrar dinlemede açılmaz.
>   - Basışlar arasında **bekleme yok**.
>   - Kendi bölümüne Hype verilemez.
>   - 3 sn içinde 3 farklı kişi aynı bölüme basarsa **Hype dalgası**: o basışa +50.
>   - Emoji de Hype olarak atılabilir (aynı hak ve puan); emojiler ekranın altından yağar, "HYPE" yazısı sol alttan dalga halinde yükselir (TikTok gibi).
>   - Sınırlar düğmede görünür: ●●○ noktaları, "Senin bölümün".
>   - İleride izleyiciler de bölüm başına 3 Hype verir (içerik için; oyuncuya puan vermez).
> - **Senkron:** sunucu tek doğru kaynaktır.
>   - Basışın hangi bölüme düştüğünü sunucunun çalma saati belirler. İstemcinin bildirdiği an yalnız ±1,5 sn içindeyse kullanılır (kulaklık ve hoparlör gecikmesi).
>   - Kabul edilen her basış **tek tek** herkese gider (küçük ileti, toplama yok). Tablo hemen kayar.
>   - Basan kişi efekti basar basmaz görür; reddedilirse nedeni de görür.
> - **Mix ekranından alınacak:** final kaydı (`n`, `url`, `saniye`, `kim`) ve **finalin bölüm haritası** (`bolumler`: final zamanında `s`, `e`, seslendiren `kim`). Sözleşme ve yedek yol: §6.
> - **Çakışma:** paralel çalışmak **mümkün**.
>   - Yeni işin hepsi yeni dosyalarda.
>   - Dublaj'a 3 küçük takma noktası var (`handle` içinde 2 satır, 1 rota, `final_yap`'ta bölüm haritası). Bunlar hazır kod blokları olarak bekler.
>   - Bölüm haritası takması, Emircan'ın mix ekranı `main`'e girdikten sonra (ya da onunla konuşup önce) eklenir. O zamana kadar yedek yol çalışır.
> - **Sıra:** H0 sözleşme → H1 çekirdek + birim sınaması → H2 Dublaj adaptörü + WS sınaması → H3 sayfa, tablo ve animasyonlar → H4 birleştirme (bölüm haritası + mix ekranındaki 🎧 düğmesi) → H5 bitiş ekranı → H6 Hep birlikte ve Sırayla.

---

## 1. Bugünkü yapı: neyin üstüne kurulur (2026-10-20, `d1cbc3c`)

| Var olan | Yer | Dinleme ekranında kullanımı |
|---|---|---|
| **Tepki → puan.** Emoji basılınca o anda çalan, kayıtlı bölümün sahibine +10 puan (`REACT_POINTS`). An sunucunun oda saatinden (`room_vt()`) gelir, sohbetin altında emoji yağar | `dublaj/server.py` `t == "react"`, `index.html` `spawn()` | Hype bunun dinleme sürümü: aynı "sunucu saati → bölüm → sahip" mantığı. Farkları: final zamanı, sınırlar, kalıcı günlük, canlı tablo |
| **Finaller.** Video başına son 3 kayıt: `{n, url, kim, at, saniye, kayit, kisma_db, tarif}` | `final_yap` → `v["finaller"]` | Dinlenecek dosya ve süresi. **Eksik:** final hangi bölüm haritasıyla yapıldı? Bölüm finalden sonra değişebilir (§6) |
| **Finali izle.** Final mp3 Web Audio ile videoya eşli çalar, kayma 0,12 sn'yi aşarsa yeniden hizalanır | `index.html` `fin`, `finStart`, `finTick` | Aynı yöntem; saat videoya değil ortak dinleme saatine bağlı |
| **Saat eşitleme.** 8 ping, en kısa gidiş-dönüş → `clockOffset`; 30 sn'de bir yenilenir | `index.html` `syncClock` | Aynen alınır (ortak `kio-dinle.js`'e) |
| **Oyuncular.** `pid`, ad, renk, avatar, fotoğraf; `players[pid].score` | `Room.state()` | Tablodaki satırlar. Dinleme sayfası aynı WS'e `hello` ile bağlanır, odayı açık tutar (`odalar.kapat` `room.sockets`'a bakar) |
| **Bölümler ve kayıtlar.** `sections [{id, s, e, p, ad}]`, `takes {sid: {pid, vt0, nudge_ms}}`; finalde kayıt bölüm içine kırpılır, final zamanı = video zamanı | `final.olustur` | Bölüm haritası: seslendiren `take.pid` (bölüm sahibi `p` değil) |
| Hep birlikte | `Party.final()` → `turN-K.mp3`, `report.takes`; şarkı `parts[].singers`, oyuncu `singer` | H6: bölüm = turun penceresindeki şarkı bölümleri, sahibi o solisti söyleyen oyuncular |
| Sırayla | `Relay.final()` → `birlesikN-K.mp3` (+ mp4, bütün şarkı), `takes[i].pid`, `windows[i]` | H6: bölüm = kaydı olan parça, sahibi kaydeden (Emircan'ın alanı) |

**Bugün eksik olanlar:**
- videodan bağımsız ortak bir dinleme oturumu yok;
- finalin bölüm haritası saklanmıyor;
- puan final başına değil, oda başına tek sayı;
- sınır yok (tepkiye sınırsız basılabiliyor);
- tablo animasyonsuz, `state` yeniden çizilince değişiyor.

---

## 2. Ekran akışı

```
Mix ekranı (Emircan)                Dinleme ekranı (bu plan)                       Bitiş
┌──────────────────────┐   🎧      ┌───────────────────────────┬────────────┐   ┌──────────────────┐
│ sürgüler, Önizle     │ Birlikte  │  ŞİMDİ: (Ali) Nakarat     │ KİŞİLER    │   │ 🥇 Ali   140     │
│ Finali oluştur       │  dinle ─▶ │  0:31 ━━━━━●───── 3:04    │ 👑 Ali 140 │   │ 🥈 Ayşe  90      │
│ Final 1  ▶ İzle      │           │  [Ali][Ayşe][Ali][Can]    │  ↑ Can  90 │   │ 🥉 Can   60      │
│ Final 2  ▶ İzle  🎧  │           │    🔥🔥   🔥               │    Ayşe 60 │   │ En çok Hype:     │
└──────────────────────┘           │                           │ BÖLÜMLER   │   │ 0:31 Nakarat 🔥12│
                                   │      ┌──────────────┐     │ 0:31 Ali 🔥12│ │ [Tekrar dinle]   │
                                   │      │ 🔥 HYPE · Ali │    │ 1:40 Can 🔥8 │ │ [Miks'e dön]     │
                                   │      │    ● ● ○      │    │ …          │   └──────────────────┘
                                   │      └──────────────┘     │            │
                                   └───────────────────────────┴────────────┘
```

1. **Giriş.** Mix ekranındaki final satırında 🎧 **Birlikte dinle**. Herkes basabilir (oda kararı: "miksi herkes değiştirir"). Bu `dinle_ac {n}` yollar ve `dinle/` sayfasına geçer.
   - Odadaki öteki herkese sohbette "🎧 Ali Final #2'yi birlikte dinlemeye açtı" yazar. Odanın sayfasında bir bant çıkar: "Dinlemeye katıl →".
   - Bağlantı doğrudan açılırsa (`dinle/`) sayfa `dinle_iste` yollar. Açık oturum varsa ona katılır. Yoksa son finaller listelenir, "Birlikte dinle" düğmesiyle başlatılır.
2. **Katıl.** İlk dokunuş "🎧 Katıl" düğmesidir. iPhone sesi dokunuşsuz başlatmaz, ses bağlamı bu dokunuşta açılır. Sonra mp3 iner ve çözülür; durum "hazır (4/5 kişi)" olur.
3. **Çalma.** ▶ / ⏸ / sarma herkeste olur (Dublaj'ın birlikte izle kuralı; herkes yönetir). Ses ortak saate hizalı çalar. Ortada şunlar var:
   - şimdi söyleyenin büyük kartı (renk, fotoğraf, bölüm adı);
   - bölüm şeridi (sahibinin renginde kutular, oynatma çizgisi, gelen Hype'lar şeritte 🔥 izi bırakır);
   - **HYPE** düğmesi (o anki bölümün sahibinin renginde).
4. **Hype.** Büyük düğmeye basılır (boşluk tuşu da) ya da düğmenin yanındaki emoji şeridinden biri seçilir. Efekt hemen çıkar, sunucu kabul edince tabloda +100 akar, genel puan sayacı döner. Ayrıntı §4, §5.
5. **Bitiş.** Final süresi dolunca podyum (yalnız ses; Dublaj'da video yok, Güven 2026-10-20) (ilk 3 kişi), en çok Hype alan 5 bölüm, toplam Hype ve "en cömert" (en çok Hype veren; puan değil, rozet). Düğmeler: **Tekrar dinle** (sınırlar aynı finalde sürer) ve **Miks'e dön**.

**Yerleşim:**
- PC ve tablet (≥ 900 px): `minmax(0, 1fr) 320px`; tablo sağda, sabit.
- Telefon (390 px): sağda dar şerit (`88px`: avatar, puan, yön oku). Dokununca tam tablo alttan çekmece olarak açılır. HYPE düğmesi ekranın altında sabit, başparmak hizasında.
- "Sağ tarafta canlı tablo" isteği telefonda da korunur.
- `prefers-reduced-motion` açıksa kayma ve uçuşan efektler yerine yalnız renk parlaması ve sayı değişir.

---

## 3. Gereken değişiklikler

| Dosya | Yeni / dokunuş | İçerik |
|---|---|---|
| `kio/dinleme.py` | **yeni** | Moddan bağımsız çekirdek, aiohttp'siz. `bolum_bul`, `Calma` (ortak çalma saati), `Defter` (Hype günlüğü, sınırlar, dalga, tablo, kişinin verdikleri). Kod §9.1 |
| `kio/modes/dublaj/dinleme.py` | **yeni** | Dublaj adaptörü: oda başına `Oturum` (`WeakKeyDictionary`, `Room.__init__`'e dokunmaz), WS iletileri, final kaydından bölüm haritası (yoksa yedek yol), `_dublaj/odalar/<KOD>/hype/<video>-<n>.json` (1 sn gecikmeli yazma). Kod §9.2 |
| `kio/modes/dublaj/static/dinle.html` | **yeni** | Dinleme sayfası (ortak `kio.css`, `kio.js`, `kio-dinle.js`) |
| `kio/party/static/kio-dinle.js` | **yeni** | `KIO.dinle`: saat eşitleme, ortak saate hizalı çalma, HYPE düğmesi ve durumları, tablo (FLIP kayma, akan sayı, +100 çipi, yön oku), genel puan sayacı, efektler (sol alttan HYPE yazısı, alttan emoji yağmuru), bitiş ekranı. Üç mod da kullanır. Çekirdek parçalar §9.3 |
| `kio/party/static/kio.css` | ekleme (Güven'in) | `.dn-*` sınıfları: tablo satırı, düğme, nokta göstergesi, halka, dalga bandı |
| `kio/party/server.py` | 1 satır (Güven'in) | Ortak dosya rotası `kio-dinle.js`'i de sunar (§9.4 T4) |
| `kio/modes/dublaj/server.py` | 3 takma (§9.4) | T1: `final_yap` kaydına `bolumler`. T2: `handle()`'da iletileri adaptöre ver. T3: `/o/{kod}/dinle/` rotası |
| `kio/modes/dublaj/static/index.html` | Emircan'ın mix ekranı | Final satırında 🎧 düğmesi + "Dinlemeye katıl" bandı. Biz dokunmayız, sözleşmeyle Emircan koyar (§6) |
| `tools/test_dinleme.py` | **yeni** | Çekirdek birim sınaması (sunucu, şarkı gerekmez). Kod §10.1 |
| `tools/test_dinleme.py --ws` | **yeni** | Gerçek sunucu + 3 WS istemcisi + sahte final (sinüs mp3). Adımlar §10.2 |
| `tools/test_dublaj.py` | ekleme | Playwright: iki telefon, A basar, B'de tablo 300 ms içinde değişir, sıra kayar (§10.3) |
| H6: `kio/party/server.py`, `phone.html` / `host.html`; `kio/modes/sirayla/*` | sonra | Hep birlikte (Güven) ve Sırayla (Emircan'a sorarak) adaptörleri (§6.3) |

---

## 4. Puan, sınırlar, sıralama (Güven'in cevaplarıyla, 2026-10-20)

| Kural | Değer (sabit adı) | Neden |
|---|---|---|
| Kabul edilen Hype | bölüm sahibine **+100** (`HYPE_PUAN`) | "Puanlar yüksek olsun" (Güven). İzlerken verilen tepki +10'da kalır; Hype dinlemenin asıl puanı |
| Kişi başına, bölüm başına | en çok **3** (`BOLUM_SINIR`), final başına; birden çok bölüm söyleyenin her bölümüne ayrı 3 hak | Spam olmaz. Uzun bölüm kendiliğinden kazanmaz; puan beğeniyi ölçer, basma hızını değil. Tekrar dinlemede sınır sürer, puan şişmez; kaçıran kişi hakkını kullanabilir |
| İki basış arası | **bekleme yok** ("saniye aralığına gerek yok") | Sınır zaten 3; art arda üç basış serbest. Sırayla'nın uzun bölümleri için ayrı kural teyit bekliyor (§11.4) |
| Kendi bölümü | basılamaz | Değerlendirme birbirine; düğmede "🎤 Senin bölümün" |
| Kimse söylemiyorken | basılamaz | "🎵 Şu an kimse söylemiyor"; bölüm bitiminden sonra **0,8 sn** (`GEC_PAY`) o bölüme sayılır, çünkü insan güzel anı duyduktan sonra basar |
| İç içe bölümler | kısa olan | Düet içindeki kısa çıkış belirgin olandır |
| **Hype dalgası** | 3 sn içinde (`DALGA_SURE`, sunucu duvar saati) **3 farklı oyuncu** (`DALGA_KISI`) aynı bölüme: üçüncü basışa **+50** (`DALGA_EK`), ekranda 🔥 bandı | Birlikte coşmayı ödüllendirir, sınırı delmez (yine 3 hak) |
| Çok kişili bölüm (düet) | her sahibe tam puan (karar) | Paylaştırmak küsurat çıkarır; düet ikisinin |
| Emoji Hype | `EMOJI` (🔥 😍 👏 🤩 😂 💯); aynı hak, aynı puan; bilinmeyen emoji 🔥 olur | Görünüş farkı: emoji ekranın altından yağar |
| İzleyici (ileride) | `rol="izleyici"`: bölüm başına 3, günlüğe ve bölümün `iz` sayısına girer, oyuncuya puan vermez, dalgaya sayılmaz | "İçerik için kullanılacak"; çekirdekte yeri hazır, izleyici girişi yok |

**Sıralama:**
- **Kişiler:**
  1. puan (büyükten küçüğe);
  2. eşitlikte o puana **önce ulaşan** üstte (son puan alma anı küçük olan); tablo eşitlikte titremez;
  3. sonra bölüm haritasındaki ilk görünme sırası.
- Tabloda bölümü olan herkes 0 puanla da yer alır. Yalnız dinleyen (bölümü olmayan) tabloda yok; bitişte "en cömert" rozetine girebilir.
- **Bölümler:**
  1. puan;
  2. Hype veren farklı kişi sayısı;
  3. bölüm başlangıcı.
- Tabloda ilk 10 bölüm gösterilir; her biri zaman, ad, sahibi ve 🔥 sayısıyla. Bölüme dokununca o ana sarılır (yalnız duraklatılmışken).
- **Kapsam:** tablo **final başına**. Ayrıca her kabul edilen Hype'ın puanı odanın **genel puanına** (`players.score`) eklenir (karar §11.1). Sayfa genel puanı sayaç gibi akarak gösterir; tekrar dinlemede sınır sürdüğü için şişmez.

**Düğme durumları** (istemci sunucuyla aynı kuralları uygular; düğme reddedilecek basışa izin vermez):

| Durum | Görünüm |
|---|---|
| Hazır | `🔥 HYPE · Ali` sahibinin renginde, altında `● ● ●` (kalan hak); yanında emoji şeridi (aynı hakkı kullanır) |
| 1 hak kullanıldı | `● ● ○`; basınca bir nokta söner ve küçülerek düğmeye "akar" |
| Sınır doldu | `✓ Ali'ye 3/3 verdin`, soluk; bölüm değişince yeniden canlanır |
| Kendi bölümün | `🎤 Senin bölümün`; arkada gelen Hype'lar 🔥 olarak yükselir |
| Boş an / duraklatıldı | `🎵 Şu an kimse söylemiyor` / `⏸ Dinleme duraklatıldı` |

---

## 5. Gerçek zamanlı senkron

**İlke:** sunucu tek doğru kaynaktır. İstemci yalnız "bastım" der. Hangi bölüm, hangi sahip, kabul mü, kaç puan, sunucu karar verir. Kabul edilen her basış o anda, tek başına herkese yayılır; toplu güncelleme ya da dinleme sonu beklenmez.

### 5.1 İletiler (oda WS'i, `/o/{kod}/ws`; dinleme sayfası aynı `hello` ile bağlanır)

| Yön | İleti | İçerik |
|---|---|---|
| → | `dinle_ac` | `{n}`: odanın açık videosunun n. finalini dinlemeye aç (oturum değişir, herkese) |
| → | `dinle_iste` | Açık oturumun anlık görüntüsünü bana yolla (sayfa açılınca, yeniden bağlanınca) |
| → | `dinle_oynat` / `dinle_durdur` | `{ft}`: final zamanı; herkeste olur (sarma = durdur + oynat yeni `ft`) |
| → | `hype` | `{ft, e?}`: basanın **duyduğu** an (`çalma anı − actx.outputLatency`), `e` emoji (yoksa 🔥) |
| ← | `dinle` | Kişiye özel anlık görüntü: `{vid, n, url, calma, bolumler, tablo, benim, kural}`; `benim` = `{bölüm: verdiğim sayı}`, `kural` = sabitler (düğme aynı kuralı uygulasın) |
| ← | `dinle_calma` | `{calma: {playing, ft, at, sure}, by}`: `at` sunucu ms |
| ← | `hype` | `{seq, b, to, from, ft, at, p, d, e, tablo, genel}`: herkese, hemen. `genel` = `{sahip: odadaki genel puanı}` (sayaç). `tablo` bütün (≤ 12 kişi + ilk 10 bölüm, ~1 KB), böylece kaçan ileti tabloyu bozmaz |
| ← | `hype_red` | Yalnız basana: `{neden: bos / kendi / sinir / calmiyor, b, kalan}` |

### 5.2 Zaman

- **Ortak çalma saati:** `Calma {playing, ft, at}`. An = `ft + (şimdi − at)` (çalıyorsa). Bugünkü `playback` ile aynı biçim, yalnız final zamanında.
- **İstemci:** `clockOffset` ile sunucu saatini bilir (bugünkü ping / pong). `AudioBufferSourceNode.start(t, an)` ile hizalı başlar. Tek kaynak çaldığı için kayma olmaz. `dinle_calma` gelince yeniden başlar.
- **Hype'ın anı:**
  - sunucu kendi saatinden `ft_s` hesaplar;
  - istemcinin yolladığı `ft` `ft_s`'den en çok 1,5 sn sapıyorsa o kullanılır (Bluetooth kulaklık gecikmesi ~0,2–0,3 sn ve ağ gecikmesi telafi edilir);
  - daha fazla saparsa `ft_s` kullanılır (bozuk saat ya da hile).
  - Bölümün bitişinden sonraki 0,8 sn o bölüme sayılır.

### 5.3 "Anında hissetme" ve doğruluk birlikte

1. **Basışta, yerelde, 0 ms:** düğme basılma animasyonu, bir nokta söner. Tabloda sahibinin satırında soluk bir `+100` hayaleti belirir.
   - **HYPE yazısı dalgası:** sol alttan, TikTok canlı yayınındaki gibi "HYPE" yazıları hafif dalgalanarak yukarı süzülür ve solar (basanın ve sahibinin renginde).
   - **Emoji yağmuru:** emoji ile atılan Hype'ta o emoji ekranın altından yukarı doğru yağar (birkaç tane, rastgele yatay konum ve hız).
2. **Sunucu kabul edince (~RTT, Wi-Fi'de 30–80 ms):**
   - hayalet katılaşıp satırın puanına akar (sayı 400 ms'de sayarak artar); genel puan sayacı da aynı şekilde döner;
   - satır sahibinin renginde parlar;
   - sıra değiştiyse satır FLIP ile eski yerinden yeni yerine kayar ve yanında `↑2` belirir;
   - 1. sıraya çıkanın tacı geçer (👑 sıçrar);
   - şeritte o ana 🔥 izi düşer.
3. **Başkasının Hype'ı** da aynı iletiyle gelir: kim bastı (küçük avatar uçar), kime gitti, tablo kayar. HYPE yazısı dalgası ve emoji yağmuru herkeste çıkar. Seslendiren kişinin ekranında kendi kartından 🔥 yükselir.
4. **Reddedilirse:** hayalet sarsılıp kaybolur, nokta geri yanar, düğmenin altında neden yazar ("3/3 verdin", "Senin bölümün"). Düğme aynı kuralları önceden uyguladığı için bu nadir olur; saat sapması ya da aynı anda iki sekme gibi durumlarda görülür.
5. **Dalga:** `d: true` gelen basışta ekranın üstünden 🔥 HYPE DALGASI bandı geçer. O bölümün kutusu şeritte yanar, tabloda +150 çipi çıkar.

**Sıra ve kayıp:**
- WS tek bağlantıdır, iletiler sırayla gelir. `seq` yalnız denetim içindir: atlama görülürse `dinle_iste`.
- Yeniden bağlanınca `hello` → `dinle_iste` → anlık görüntü gelir, tablo ondan yeniden çizilir (animasyonsuz).
- Animasyon sürerken yeni ileti gelirse FLIP o anki konumdan ölçer, sıçramaz.

**Yük:**
- Bekleme yok ama kişi başına bölüm başına 3 hak: 12 kişi bir bölümde en çok 33 basış → en kötü anda bir iki saniyede ~33 ileti × 12 alıcı ≈ 400 küçük gönderim (~1 KB). Küçük sunucuda önemsiz.
- `state` (büyük) yayınlanmaz, yalnız `hype`.
- Disk: günlük 1 sn gecikmeli yazılır (`call_later`); her basışta `state.json` yazılmaz.

**Kalıcılık:**
- Günlük `hype/<video>-<n>.json`'dadır: `[{b, to, from, ft, at, p, d}]`. Tablo her zaman günlükten yeniden kurulur. Sunucu yeniden başlarsa puanlar yerinde kalır.
- Genel puan (`players.score`) odanın `state.json`'ında; Hype başına değil, günlükle birlikte 1 sn gecikmeli yazılır.
- Final silinince (son 3 kuralı) eşleşen günlük de silinir. Oda kapanınca klasörüyle gider.

---

## 6. Mix ekranından alınacak veriler (Emircan'la sözleşme)

### 6.1 Final kaydı

Bugünkü alanlar adları değişmeden kalır: `n`, `url`, `saniye`, `kim`, `at`. Eklenecek bölüm haritası (final yapıldığı anki bölümler, **final zamanında**):

```json
{"n": 2, "url": "final/<vid>/final-2.mp3", "saniye": 184.2, "kim": "Ali", "at": 1760950000000,
 "bolumler": [{"id": "12", "s": 31.2, "e": 38.9, "kim": ["<pid>"], "ad": "Nakarat"}]}
```

- Dublaj'da final zamanı = video zamanı. `s` / `e` bölüm sınırlarıdır (kayıt bölüme kırpılıyor). `kim` = kaydın sahibi (`take.pid`; yoksa `sec.p`).
- Yalnız kaydı olan bölümler girer.
- Kod: §9.4 T1. `final_yap`'taki `kayitlar` listesinin yanına üç satır.

### 6.2 Mix ekranının yapacakları

1. Final satırında 🎧 **Birlikte dinle**: `send({t: 'dinle_ac', n})`, ardından `location = 'dinle/'`.
2. `dinle` iletisi gelince "🎧 Dinlemeye katıl" bandı. İsteğe bağlı; sohbet duyurusu zaten var.
3. Finaller listesinin biçimine (`st.finaller`) dokunmamak. Ek alan eklemek serbest.

**Yedek yol** (T1 gelmeden önce ve eski finaller için): kayıtta `bolumler` yoksa adaptör haritayı bugünkü `sections` + `takes`'ten çıkarır. Sayfada küçük bir uyarı çıkar: "bölümler finalden sonra değişmiş olabilir". Böylece H2–H3 Emircan'ı beklemez.

### 6.3 Öteki modlarda harita (H6)

| Mod | Final zamanı | Bölümler | Sahip |
|---|---|---|---|
| Hep birlikte | Kısa turda `t_şarkı − beg/SR` (`topla` pencerenin başından keser), uzun turda şarkı zamanı | Turun penceresiyle kesişen `song.parts` (pencereye kırpılmış) | O parçadaki solistleri (`singers`) söyleyen ve kaydı gelmiş oyuncular |
| Sırayla | Şarkı zamanı (`topla` bütün şarkıyı yazar) | Kaydı olan parçalar: `windows[i]` | `takes[i].pid`. Dikkat: istemciye `pid[:8]` gidiyor, harita da aynı kimliği kullanmalı |

---

## 7. Çakışma çözümlemesi: paralel olur mu?

| Dosya | Biz | Emircan (mix ekranını taşıma) | Çakışma |
|---|---|---|---|
| `kio/dinleme.py`, `dublaj/dinleme.py`, `dinle.html`, `kio-dinle.js`, `tools/test_dinleme.py` | yeni | — | **yok** |
| `kio.css` (`.dn-*` ekleme), `party/server.py` rota satırı | ekleme | büyük olasılıkla yok | yok / çok düşük |
| `dublaj/server.py` `handle()` + rota (T2, T3) | 4 satır, dosyanın sonunda ve `elif` zincirinin başında | Mix ekranı için yeni rota ya da ileti ekleyebilir | **düşük**: ayrı satırlar, git kendiliğinden birleştirir |
| `dublaj/server.py` `final_yap` (T1) | 3 satır | Final akışını taşırken buraya dokunabilir | **orta**: onunla konuşarak ya da onun işi girdikten sonra |
| `dublaj/static/index.html` | **dokunmayız** | mix ekranını taşıyor | yok (🎧 düğmesi sözleşmeyle onda) |
| `kio.js` `KIO.miks` | dokunmayız | taşıyabilir | yok |
| `sirayla/*` (H6) | sonra | Emircan'ın alanı | sorarak |

**Sonuç:** paralel ilerlemek mümkün.
- H1–H3'ün tamamı yeni dosyalarda.
- Dublaj'a tek dokunuş T2 + T3. Ayrı satırlar oldukları için erken girebilir; Emircan'a "handle'ın başına iki satır ekledim" demek yeter.
- T1 ve 🎧 düğmesi H4'te birlikte girer. O zamana kadar yedek yol çalışır.
- Emircan'ın işi gecikirse T1 ve T2 + T3 bu notta kod bloğu olarak hazır (§9.4), sınamaları da (§10).

---

## 8. Uygulama sırası

| Faz | İş | Bağlı | Sınama | Kim |
|---|---|---|---|---|
| **H0** | Sözleşme: §6.1 alanları, §6.2 düğmesi, `dinle_ac` iletisi; Emircan'a haber | — | — | Güven + Emircan |
| **H1** ✅ 2026-10-20 | `kio/dinleme.py` (§9.1) | — | `tools/test_dinleme.py` (§10.1): bölüm bulma, geç pay, iç içe, kendi / sınır reddi, bekleme yok, düet, emoji, izleyici, istemci anı kıskacı, dalga, sıralama ve eşitlik, günlükten yeniden kurma: GEÇTİ | Güven |
| **H2** ✅ 2026-10-20 | `dublaj/dinleme.py` (§9.2) + T2 (§9.4); yedek yol; genel puan; silinmiş finallerin günlüğünü temizleme. T3 ve T4 H3'e (rota sayfasız anlamsız) | H1 | `test_dinleme.py --ws` (§10.2): 4 istemci, yayın en geç ~1 ms (yerel), red iletileri yalnız basana, genel puan artar ve diske yazılır, yeniden bağlanma görüntüsü, yeniden başlatmadan sonra tablo aynı, oda dinlerken kapanmaz: GEÇTİ; `test_dublaj` GEÇTİ | Güven |
| **H3** ✅ 2026-10-20 | T3 (`/o/{kod}/dinle/` rotası) + T4 (ortak rota) + `dinle.html` + `kio-dinle.js` + `.dn-*` stilleri: katıl, hizalı çalma, düğme durumları, emoji şeridi, tablo (FLIP, akan sayı, +100, ↑, taç), genel puan sayacı, sol alttan HYPE yazısı dalgası, alttan emoji yağmuru, dalga bandı, telefon şeridi + çekmece, azaltılmış hareket | H2 | `test_dinleme.py --sayfa` (§10.3; `test_dublaj`'a eklemek yerine ayrı, sahte oda + final): GEÇTİ; ekran görüntüleri 1280 ve 390 px | Güven |
| **H4** (🎧 düğmesi ✅ 2026-10-21, Emircan: Final ekranında) | T1 (`final_yap` bölüm haritası) + mix ekranında 🎧 düğmesi ve bant | H3 + Emircan'ın mix ekranı | `test_dublaj.py`: final → 🎧 → dinleme sayfası haritası finaldekiyle aynı; finalden sonra bölüm taşınsa da Hype eski sahibine | Güven (T1) + Emircan (düğme) |
| **H5** | Bitiş ekranı (podyum, en iyi 5 bölüm, en cömert, Tekrar dinle / Miks'e dön); yalnız ses (video yok, karar §11.5) | H3 | Playwright: süre dolunca podyum, Tekrar dinle'de sınır sürüyor | Güven |
| **H6** | Hep birlikte (`Party.final` → harita, `phone.html` / `host.html`'de 🎧) ve Sırayla adaptörleri; Sırayla'nın uzun bölümlerinde ek hak (teyit sonrası, §11.4) | H5 | `test_party --limit 10`, `test_sirayla --fake` dinleme adımı | Güven / Emircan |

Her fazdan sonra her zamanki düzen:
1. ilgili sınamalar;
2. not ve günlük;
3. commit, push;
4. gönderim: önce `GET /dublaj/durum` ve Hep birlikte lobisine bakılır, oynayan yoksa `gonder.py`;
5. yayında `test_dublaj --url`.

---

## 9. Kod blokları (taslak; uygulanırken sınamayla birlikte gözden geçirilir)

### 9.1 `kio/dinleme.py` (çekirdek) ✅ uygulandı

Kod depoda: `kio/dinleme.py` (H1, 2026-10-20). Taslaktan farkları (Güven'in cevapları):
- `ARA` ve bekleme reddi kalktı; `HYPE_PUAN` 10 → **100**, `DALGA_EK` 5 → **50**.
- `hype(pid, ft_sunucu, ft_istemci, *, e, rol, at)`: `e` emoji (`EMOJI`, bilinmeyen → 🔥), günlüğe `e` yazılır.
- `rol="izleyici"`: bölüm başına 3, `p: 0`, `to: []`, günlükte `r: "izleyici"`; tabloda bölümün `iz` sayısı ve `izleyici` toplamı; dalgaya ve "en cömert"e girmez.
- `KURAL` = `{puan, sinir, gec, dalga_ek, emoji}` (düğme aynı kuralı uygular).
- Sayı olmayan istemci anı (ör. `true`) sunucu anına düşer.

### 9.2 `kio/modes/dublaj/dinleme.py` (adaptör) ✅ uygulandı

Kod depoda (H2, 2026-10-20). Aşağıdaki taslaktan farkları:
- `goruntu(room, pid)` ayrıca `genel` (haritadaki kişilerin oda puanı) taşır; sayfa sayacı ondan başlatır.
- `kaydet(room)`: günlük + `room.save()` (genel puan) + `room.broadcast()` (odanın "Puan" listesi), hepsi 1 sn gecikmeli tek seferde.
- `dinle_ac`'ta `temizle()`: son 3'ten düşen finallerin `hype/<video>-<n>.json`'ı silinir (`final_yap`'a dokunmadan).
- Bozuk günlük dosyası boş defter sayılır; bozuk `n` "final bulunamadı" hatası verir.
- Bilinen: sunucu kapanırken son 1 sn'nin yazılmamış Hype'ları kaybolabilir (günlük ve genel puan).

Taslak (tarihçe için):

```python
"""Dublaj'da final dinleme ve Hype (kio/dinleme.py çekirdeğinin oda bağlantısı).

Oda başına tek açık dinleme oturumu (bellekte; Room'a dokunmadan WeakKeyDictionary).
Günlük _dublaj/odalar/<KOD>/hype/<video>-<n>.json (1 sn gecikmeli yazılır); tablo
ondan kurulur. Final kaydında "bolumler" yoksa (eski final) harita bugünkü
bölümlerden çıkarılır ve sayfa uyarır.
"""
from __future__ import annotations

import asyncio
import json
import weakref

from aiohttp import web

from ...dinleme import KURAL, Calma, Defter

MESAJLAR = {"dinle_ac", "dinle_iste", "dinle_oynat", "dinle_durdur", "hype"}
_oturum: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()   # Room → Oturum


def harita(v: dict) -> list[dict]:
    """Yedek yol: bugünkü kayıtlı bölümler (final sonrası değişmiş olabilir)."""
    return [{"id": sec["id"], "s": sec["s"], "e": sec["e"], "kim": [tk.get("pid") or sec["p"]], "ad": sec.get("ad", "")}
            for sec in v["sections"] if (tk := v["takes"].get(str(sec["id"])))]


class Oturum:
    def __init__(self, room, vid: str, f: dict):
        self.vid, self.n, self.url = vid, f["n"], f["url"]
        self.yedek = "bolumler" not in f
        self.bolumler = f.get("bolumler") or harita(room.videos[vid])
        self.calma = Calma(f["saniye"])
        self.dosya = room.root / "hype" / f"{vid}-{f['n']}.json"
        kayit = json.loads(self.dosya.read_text(encoding="utf-8")) if self.dosya.exists() else []
        self.defter = Defter(self.bolumler, kayit)
        self._yaz: asyncio.TimerHandle | None = None

    def kaydet_sonra(self, room=None) -> None:
        if self._yaz is None:
            self._yaz = asyncio.get_running_loop().call_later(1.0, self._kaydet, room)

    def _kaydet(self, room=None) -> None:
        self._yaz = None
        if room is not None:                      # genel puan: odanın state.json'ı ve sol "Puan" listesi
            room.save()
            asyncio.ensure_future(room.broadcast())
        self.dosya.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.dosya.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.defter.kayit, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.dosya)

    def goruntu(self, pid: str | None) -> dict:
        return {"t": "dinle", "vid": self.vid, "n": self.n, "url": self.url, "yedek": self.yedek,
                "calma": self.calma.view(), "bolumler": self.defter.bolumler, "tablo": self.defter.tablo(),
                "benim": self.defter.benim(pid) if pid else {}, "kural": KURAL}


async def yayinla(room, o: Oturum) -> None:
    for ws, pid in list(room.sockets.items()):
        if not ws.closed:
            await ws.send_json(o.goruntu(pid))


def _sayi(x) -> float | None:
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None


async def handle(room, ws: web.WebSocketResponse, m: dict, pid: str) -> None:
    t, o = m["t"], _oturum.get(room)
    if t == "dinle_ac":
        v = room.vid
        f = next((x for x in (v or {}).get("finaller", []) if x["n"] == int(m.get("n", 0))), None)
        if not f:
            await ws.send_json({"t": "error", "text": "Bu final bulunamadı (son 3 final saklanır)."})
            return
        if o and o.vid == room.current and o.n == f["n"]:      # zaten açık: yalnız katıl
            await ws.send_json(o.goruntu(pid))
            return
        if o and o._yaz:
            o._yaz.cancel()
            o._kaydet()
        _oturum[room] = o = Oturum(room, room.current, f)
        await room.say(f"🎧 {room.name(pid)} Final #{f['n']}'i birlikte dinlemeye açtı.")
        await yayinla(room, o)
    elif t == "dinle_iste":
        await ws.send_json(o.goruntu(pid) if o else {"t": "dinle", "yok": True})
    elif not o:
        await ws.send_json({"t": "hype_red", "neden": "calmiyor"} if t == "hype" else
                           {"t": "error", "text": "Açık dinleme yok."})
    elif t in ("dinle_oynat", "dinle_durdur"):
        o.calma.ayarla(t == "dinle_oynat", _sayi(m.get("ft")) if _sayi(m.get("ft")) is not None else o.calma.an())
        await room.send_all({"t": "dinle_calma", "calma": o.calma.view(), "by": room.name(pid)})
    elif t == "hype":
        if not o.calma.caliyor():
            await ws.send_json({"t": "hype_red", "neden": "calmiyor"})
            return
        r = o.defter.hype(pid, o.calma.an(), _sayi(m.get("ft")), e=m.get("e"))
        if not r["ok"]:
            await ws.send_json({"t": "hype_red", **{k: x for k, x in r.items() if k != "ok"}})
            return
        genel = {}
        for to in r["k"]["to"]:                   # odanın genel puanı da (karar §11.1); sayfa sayaç gibi gösterir
            if to in room.players:
                room.players[to]["score"] = genel[to] = room.players[to].get("score", 0) + r["k"]["p"]
        await room.send_all({"t": "hype", "seq": len(o.defter.kayit), **r["k"], "tablo": o.defter.tablo(),
                             "genel": genel})
        o.kaydet_sonra(room)                      # günlük + room.save() + room.broadcast(), 1 sn gecikmeli
```

> [!note] Bilinçli seçimler
> - Dinleme sayfası odanın WS'ini kullanır. Böylece kimlik ve `hello` aynı kalır, oda dinlerken kapanmaz, sohbet duyurusu odanın sayfasına da düşer.
> - Odanın sayfası bilmediği `dinle*` / `hype` iletilerini yok sayar (`onMsg` `else if` zinciri).
> - Video değişince (`set_video`) oturum yerinde kalır; dinleme kendi `vid`'ini taşır.
> - Kayıt sırasında dinlemeyi kesmez (iki ayrı saat).

### 9.3 `kio/party/static/kio-dinle.js` (çekirdek parçalar) ✅ uygulandı

Kod depoda (H3, 2026-10-20). `KIO.dinle(kok, {send, me, kisi, avHtml, taban, finaller})` bütün arayüzü `kok`'a kurar; sayfa yalnız WS'i bağlar ve her iletiyi `dn.mesaj(m)`'e verir (Hep birlikte ve Sırayla aynı şekilde takacak). Taslaktan farkları:
- **Katıl:** ses bağlamı "🎧 Katıl" dokunuşunda açılır; katılmadan düğme "Önce 🎧 Katıl".
- **Çalma:** ortak saate hizalı tek kaynak; saniyede bir kayma denetimi, 0,15 sn'yi aşarsa yeniden hizalar.
- **Düğme:** sunucunun kuralıyla aynı (`bolum`, `dugme`); basılıp yanıtı beklenenler (`bekleyen`) hakkı önceden düşer, dördüncü basış hiç ileti yollamaz.
- **Efektler:** sol alttan "HYPE · Ayşe → Ali" yazısı (rastgele yatay / dikey kayma, en çok 8), alttan emoji yağmuru (🔥 düğmesinde 3, emoji Hype'ta 7 tane; en çok 60), dalga bandı, seslendirenin kartından 🔥 yükselir.
- **Tablo:** `KIO.dinle.sirala` (FLIP), `KIO.dinle.say` (akan sayı, yarıda yeni hedef gelirse oradan devam); satırda final puanı ve altında genel puan sayacı ("toplam …"), `+100` çipi (önce soluk, kabul edilince parlar), `↑n`, 👑.
- **Şerit:** bölüm kutuları sahibinin renginde, `izler` (görüntüdeki eski Hype anları) ve canlı 🔥; dokununca sarar (herkeste).
- **Bitiş (H5'in ilk hali):** süre dolunca "Dinleme bitti", ilk 3 podyum, ↻ Tekrar dinle.
- `yenile()`: oda durumu (`state`) değişince adlar, renkler ve final listesi.
- Telefon (≤ 899 px): sağda 88 px şerit (avatar + puan), dokununca tam tablo çekmecesi; HYPE paneli altta sabit; bildirimler üstte.
- `prefers-reduced-motion`: yağmur, yazı ve kayma yok; yalnız sayı ve renk.
- Hata ayıklama: sayfada `window.dnDebug` (`durum()`, `yonet(playing, ft)`).

Taslak (tarihçe için):

```js
// KIO.dinle: final dinleme + Hype (ortak; Dublaj, Hep birlikte, Sırayla). Sunucu tek doğru kaynak.
(function () {
  const ACTX = window.AudioContext || window.webkitAudioContext;
  KIO.dinle = function (kok, { send, me, kisi }) {      // kisi(pid) → {name, c, foto, av}
    const actx = new ACTX();
    let s = null, buf = null, src = null, ofs = 0, enIyi = Infinity;
    const sunucu = () => performance.now() + ofs;
    const an = () => { const c = s.calma; return Math.min(c.sure, c.ft + (c.playing ? (sunucu() - c.at) / 1000 : 0)); };
    const duyulan = () => an() - (actx.outputLatency || actx.baseLatency || 0);

    function saat() {                                     // bugünkü Dublaj ping / pong eşlemesi
      let n = 0; const tik = () => { send({ t: 'ping', c: performance.now() }); if (++n < 8) setTimeout(tik, 120); };
      enIyi = Infinity; tik();
    }
    function cal() {                                      // ortak saate hizalı; tek kaynak, kayma yok
      if (src) { try { src.stop(); } catch {} src = null; }
      if (!buf || !s.calma.playing) return;
      const from = an() + 0.05; if (from >= buf.duration) return;
      src = actx.createBufferSource(); src.buffer = buf; src.connect(actx.destination);
      src.start(actx.currentTime + 0.05, from);
    }
    function bolum(ft) {                                  // sunucudaki bolum_bul ile aynı
      const ic = s.bolumler.filter(b => b.s <= ft && ft <= b.e);
      if (ic.length) return ic.reduce((a, b) => (b.e - b.s < a.e - a.s ? b : a));
      const gec = s.bolumler.filter(b => ft - b.e > 0 && ft - b.e <= s.kural.gec);
      return gec.length ? gec.reduce((a, b) => (b.e > a.e ? b : a)) : null;
    }
    function dugme() {                                    // → {kapali, yazi, kalan}
      if (!s || !s.calma.playing) return { kapali: true, yazi: '⏸ Dinleme duraklatıldı' };
      const b = bolum(duyulan());
      if (!b) return { kapali: true, yazi: '🎵 Şu an kimse söylemiyor' };
      if (b.kim.includes(me.pid)) return { kapali: true, yazi: '🎤 Senin bölümün', b };
      const kalan = s.kural.sinir - (s.benim[b.id] || 0);
      if (kalan <= 0) return { kapali: true, yazi: `✓ ${kisi(b.kim[0]).name} için ${s.kural.sinir}/${s.kural.sinir}`, b, kalan };
      return { kapali: false, yazi: `🔥 HYPE · ${kisi(b.kim[0]).name}`, b, kalan };
    }
    function bas(e = s.kural.emoji[0]) {                  // büyük düğme 🔥, emoji şeridi kendi emojisi
      const d = dugme();
      if (d.kapali) return sars();
      hypeDalgasi(d.b.kim); if (e !== s.kural.emoji[0]) emojiYagmuru(e);   // yerelde, 0 ms
      hayalet(d.b.kim, s.kural.puan);                     // soluk +100
      send({ t: 'hype', ft: duyulan(), e });
    }
    function mesaj(m) {
      if (m.t === 'pong') { const rtt = performance.now() - m.c; if (rtt < enIyi) { enIyi = rtt; ofs = m.s - (m.c + rtt / 2); } }
      else if (m.t === 'dinle') { s = m; if (!m.yok) { yukle(m.url); tabloCiz(m.tablo, false); } }
      else if (m.t === 'dinle_calma') { s.calma = m.calma; cal(); }
      else if (m.t === 'hype') {
        if (m.from === me.pid) { s.benim[m.b] = (s.benim[m.b] || 0) + 1; hayaletKatilas(m); }
        else { ucanAvatar(m.from, m.to); hypeDalgasi(m.to); if (m.e !== s.kural.emoji[0]) emojiYagmuru(m.e); }
        izBirak(m.ft); if (m.d) dalgaBandi(m.b);
        tabloCiz(m.tablo, true);                          // hemen: toplu güncelleme yok
        for (const p in m.genel) sayac(p, m.genel[p]);    // genel puan: akarak artar (KIO.dinle.say)
      } else if (m.t === 'hype_red') { hayaletSil(); nedenGoster(m); }
    }
    // … yukle (fetch + decodeAudioData), tabloCiz, hayalet*, izBirak, dalgaBandi, sars, sayac: H3'te
    // hypeDalgasi: sol alttan "HYPE" yazıları dalgalanarak süzülür (TikTok gibi); emojiYagmuru: emoji ekranın altından yağar
    return { mesaj, bas, saat, katil: () => actx.resume() };
  };

  // FLIP: yer değiştiren satır eski yerinden kayarak gelir; yeni ileti animasyon ortasında gelirse o anki konumdan ölçülür
  KIO.dinle.sirala = function (liste, satirlar) {
    const once = new Map([...liste.children].map(el => [el.dataset.id, el.getBoundingClientRect().top]));
    satirlar.forEach(el => liste.appendChild(el));
    for (const el of liste.children) {
      const t0 = once.get(el.dataset.id); if (t0 == null) continue;
      const dy = t0 - el.getBoundingClientRect().top; if (Math.abs(dy) < 1) continue;
      el.getAnimations().forEach(a => a.cancel());
      el.animate([{ transform: `translateY(${dy}px)` }, { transform: 'none' }],
                 { duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 450, easing: 'cubic-bezier(.2,.8,.2,1)' });
    }
  };
  // Sayı akarak artar (400 ms, yavaşlayarak)
  KIO.dinle.say = function (el, hedef) {
    const bas = +el.dataset.v || 0, t0 = performance.now(); el.dataset.v = hedef;
    const adim = now => { const k = Math.min(1, (now - t0) / 400); el.textContent = Math.round(bas + (hedef - bas) * (1 - (1 - k) ** 3)); if (k < 1) requestAnimationFrame(adim); };
    requestAnimationFrame(adim);
  };
})();
```

### 9.4 Takma blokları (Dublaj ve ortak sunucu; çakışma noktaları)

**T1:** `kio/modes/dublaj/server.py`, `final_yap` içinde. Finaller kaydına bölüm haritası (H4):

```python
                kayitlar = [...]                                   # bugünkü satır, değişmez
                bolumler = [{"id": sec["id"], "s": sec["s"], "e": sec["e"], "ad": sec.get("ad", ""),
                             "kim": [tk.get("pid") or sec["p"]]}
                            for sec in v["sections"] if (tk := v["takes"].get(str(sec["id"])))]
                ...
                v["finaller"] = (v.get("finaller", []) + [{"n": n, "url": f"final/{vid}/{out.name}", "kim": kim,
                                                          "at": now_ms(), "bolumler": bolumler, **rapor}])[-FINAL_TUT:]
```

Bölüm haritası birleştirme başlamadan, kayıtlarla aynı anda alınır. Birleştirme sürerken biri bölümü taşırsa harita yine dosyayla uyuşur.

**T2** ✅ (H2): `handle()` içinde `if not pid: return` satırından hemen sonra, öteki `elif`'lerden önce:

```python
    if t in dinleme.MESAJLAR:                 # final dinleme ve Hype (dinleme.py)
        return await dinleme.handle(room, ws, m, pid)
```

Üstteki içe aktarma: `from . import dinleme, final`.

**T3** ✅ (H3; ayrıca `/dinle` → `/dinle/`, küçük harfli kod düzelir): sayfa ve rota (`make_app` içinde, `page`'in yanında; rotaların sonuna):

```python
    async def dinle_sayfa(request: web.Request) -> web.FileResponse:
        try:
            oda(request)
        except web.HTTPNotFound:
            raise web.HTTPFound(f"{request.path[:request.path.rindex('/o/')]}/?yok={norm(request.match_info['kod'])}")
        return web.FileResponse(STATIC / "dinle.html", headers={"Cache-Control": "no-store"})

    app.router.add_get("/o/{kod}/dinle/", dinle_sayfa)
```

`dinle.html` içindeki adresler bir üst klasöre göreli: `../ws`, `../final/...` (final `url`'i `final/<vid>/…` olduğundan `'../' + url`), `../foto/<pid>.jpg`.

**T4** ✅ (H3): `kio/party/server.py`, ortak dosya rotası (Güven'in dosyası):

```python
    app.router.add_get(r"/{name:kio(?:-dinle)?\.(?:css|js)}", shared)
```

---

## 10. Sınama blokları

### 10.1 `tools/test_dinleme.py` (birim; sunucu ve şarkı gerekmez) ✅ GEÇTİ (2026-10-20)

Kod depoda. Taslaktaki "ara" sınaması kalktı, yerine "bekleme yok: art arda üç basış kabul" geldi. Adımlar:
- **bölüm bulma:** içinde, iç içe (kısa olan), geç pay, boş an;
- **sınırlar:** kendi bölümü, art arda üç, 3/3, başka bölümde ayrı hak, boş an, `benim`;
- **düet ve emoji:** iki sahibe de +100, iki sahip de kendi bölümüne basamaz, emoji günlüğe girer, bilinmeyen emoji 🔥;
- **izleyici:** bölüm başına 3, puan vermez, bölümde `iz`, yeniden kurmada aynı;
- **istemci anı:** pay içinde istemcinin, dışında ve sayı değilse sunucunun anı;
- **dalga:** 3 sn'de 3 oyuncu → +50 (150), izleyici sayılmaz, aynı kişilerle tekrar yok, süre aşımı yok;
- **tablo:** sıra, eşitlikte önce ulaşan, bölüm sırası, günlükten yeniden kurma, en cömert.

### 10.2 `test_dinleme.py --ws` (H2; gerçek sunucu, tarayıcısız) ✅ GEÇTİ (2026-10-20, ~1 dk)

Uygulanan hali: 4 istemci (Ali, Ayşe, Can bölüm sahibi, Dem yalnız dinler), `KIO_ODA_BOS=5`, odayı `POST /oda` ile kurup sunucu kapalıyken `state.json` + iki sahte final (sinüs mp3; Final 2 haritasız) yazılır. Adımlar aşağıdaki gibi; Can'ın emojili basışı (😍) herkese `e` ile gider, toplam 7 Hype, Ali'nin genel puanı 400, Can'ınki 350.


1. Sunucu açılır (`test_dublaj.py` gibi geçici `KIO_DUBLAJ_DIR`, `KIO_ODA_BOS=20`). `POST /oda` ile oda kurulur.
2. Ali, Ayşe ve Can `aiohttp` WS ile `hello` yollar.
3. Sahte video ve final hazırlanır:
   - sunucu kapalıyken `state.json`'a bir video, 3 bölüm (Ali, Ayşe, Can) ve kayıtlar, ayrıca `finaller: [{n: 1, url, saniye: 20, bolumler}]` yazılır;
   - `final-1.mp3` ffmpeg sinüs olarak üretilir;
   - sunucu açılır.
4. Ali `dinle_ac {n: 1}` → üçü de `dinle` görüntüsü alır, `tablo.kisi` 3 satır, puanlar 0.
5. `dinle_oynat {ft: 0}`. Ayşe Ali'nin bölümündeyken `hype` yollar → üçü de `hype` alır. Yollama ile alma arası < 300 ms; tabloda Ali 100, `genel` Ali'nin oda puanı; 1 sn sonra `state.json`'da da.
6. Red durumları, her biri **yalnız** basana gider, ötekiler hiçbir ileti almaz:
   - Ali kendi bölümüne basar → `hype_red kendi`;
   - Ayşe art arda üç kez basar → üçü de kabul (bekleme yok); dördüncüye `sinir`.
7. Dalga: üç kişi 3 sn içinde Can'ın bölümüne basar → üçüncüde `d: true`, `p: 150`. Emojiyle basış (`e: "😍"`) herkese `e` ile gider.
8. Can'ın bağlantısı kesilip yeniden bağlanır → `dinle_iste` → görüntü, `benim` doğru.
9. Sunucu yeniden başlatılır → `dinle_ac {n: 1}` → tablo aynı (günlük diskten).
10. Dinleme açıkken sokete dokunulmaz, 30 sn beklenir → oda kapanmadı. Sokete kapatılınca 20 sn sonra kapanır (mevcut davranış).
11. Yedek yol: `bolumler`'i olmayan final → `yedek: true`, harita bugünkü bölümlerden.

### 10.3 Tarayıcı sınaması (H3–H5) ✅ `test_dinleme.py --sayfa` GEÇTİ (2026-10-20)

Uygulanan hali `test_dublaj`'a değil `test_dinleme.py --sayfa [--shots klasör]`'a girdi (aynı sahte oda ve final, YouTube gerekmez). Ali PC'de (1280), Ayşe telefonda (390):
- final listesi → 🎧 Birlikte dinle → iki cihaz Katıl → ▶: ikisinde çalıyor, saat farkı ~6 ms;
- Ayşe Ali'nin bölümünde HYPE: Ali'nin satırı PC'de ~40 ms'de 100, genel sayaç 100, Ayşe'de ●●○, Ali'de "Senin bölümün";
- art arda iki basış daha, düğme 3/3, dördüncü tık ileti yollamaz;
- Can'ın bölümünde Ali 3, Ayşe 😍 → Can birinciliğe kayar (transform animasyonu), taç geçer, PC'de 😍 yağar;
- azaltılmış hareket (telefon): yağmur ve yazı yok, puan anında;
- telefonda çekmece; iki ekranda yatay taşma yok; sayfa hatası yok;
- bitiş: podyum; Tekrar dinle → hak yine 3/3.

Taslak:

- **İki telefon (390 px):**
  - A: final → 🎧 → `dinle/`. B: sohbetteki banttan katılır.
  - İkisi "Katıl"a basar.
  - A ▶ → B'de çalma saati 0,15 sn içinde (`kioDebug`).
- **Hype:**
  - B, A'nın bölümünde HYPE'a basar. B'de düğmenin noktaları `●●○` olur. A'nın sayfasında A'nın satırı 300 ms içinde `100` gösterir, genel puan sayacı artar; sol altta HYPE yazısı çıkar.
  - B emoji şeridinden 😍 seçer: iki sayfada da alttan 😍 yağar.
  - Sıra değişince satırın `getAnimations()`'ında transform animasyonu var. Azaltılmış harekette (`emulateMedia`) yok.
- **Düğme durumları:**
  - A kendi bölümünde: düğme `🎤 Senin bölümün` ve devre dışı.
  - B üç hakkı kullanınca `✓ … 3/3`, dördüncü tık hiçbir WS iletisi yollamaz.
- **Bitiş:** süre dolunca podyum. "Tekrar dinle" sonrası B'nin düğmesi aynı bölümde hâlâ `3/3`.
- **Ekran görüntüleri:** 1280 px (tablo sağda) ve 390 px (dar şerit + çekmece); taşma yok.

---

## 11. Açık sorular: Güven'in cevapları (2026-10-20)

1. **Odanın genel puanı:** Hype puanı `players.score`'a da eklenir, **sayaç** gibi akarak artar. Güven: "Güzel fikir." → §4, §9.2.
2. **Sınır ve puan:** kişi başına **bölüm başına 3 Hype**; birden çok bölüm söyleyen kişinin her bölümü için ayrı 3 hak. **Saniye aralığına (1,2 sn) gerek yok.** **Puanlar yüksek:** +100, dalga +50.
   - İleride **izleyici sistemi:** izleyiciler de bölüm başına 3 Hype verir (içerik için). Çekirdekte `rol="izleyici"` yeri hazır.
   - **Görsel:** TikTok'taki gibi sol alttan gelen "Hype" yazısı dalgası. Emoji olarak da Hype atılabilsin, emojiler ekranın altından yağsın.
3. **Dinlemeyi yönetmek:** herkes.
4. **Düet:** iki sahibe de tam puan. Ek not (aynen): "bu sıralı mod için söyleniyorsa, senin dediğin sn sistemi mantıklı olur. her 1.2sn de bir hype hakkı verilsin, uzun bölümlerde. bunu anladım".
   - **Anlaşılan (TEYİT BEKLİYOR):** genel kural bölüm başına 3 hak ve bekleme yok. Yalnız **Sırayla** modunda uzun bölümlerde, 3 hakka ek olarak bölüm çalarken her 1,2 sn'de bir ek hak birikir. H6'da, Güven teyit edince uygulanır; o zamana kadar çekirdekte yok.
5. **Dublaj'da dinlerken video:** yok, yalnız ses.

## 12. Riskler

| Risk | Önlem |
|---|---|
| Bekleme olmadığı için oto-tıklama | Sınır bölüm başına 3; oto-tıklama en çok 3 Hype verir |
| iPhone sesi dokunuşsuz başlatmaz | "🎧 Katıl" dokunuşunda `actx.resume()`; katılmamış cihazda düğme "Önce Katıl" |
| Bluetooth kulaklık gecikmesi Hype'ı bir sonraki bölüme kaydırır | `outputLatency` düşülür; ±1,5 sn pay; bölüm sonunda 0,8 sn geç pay |
| Finalden sonra bölüm değişir, Hype yanlış kişiye gider | T1 haritası finalle birlikte saklanır; yedek yolda uyarı |
| Aynı kişi iki sekmede (iki soket) basar | Sınır `pid` başınadır, iki sekme hak kazandırmaz |
| Animasyon yığılması (çok hızlı ileti) | FLIP her seferinde o anki konumdan ölçer ve eskiyi iptal eder; sayı animasyonu hedefi günceller |
| Emircan'ın mix ekranıyla çakışma | §7: yeni dosyalar, küçük takmalar, T1 sözleşmeyle ve sonra |
| Final silinir (son 3 kuralı) ama oturum açık | Oturum dosyayı bellekte tutmaz; `url` 404 olursa sayfa "Final silinmiş" der. Final silerken eşleşen `hype/*.json` de silinir |
