---
tags: [karaokeio, plan, tasarim]
guncelleme: 2026-10-23
---
# KIO Oda ve Final Miks Planı

İki geliştirmenin uygulama planı: **oda sistemi** (kodla katılma) ve **final ses miksi** (seviye ayarı, önizleme, uygulamada dinleme).
İstek 2026-10-20 (Güven). **Durum (2026-10-20):** plan onaylandı ("başla"), kararlar §5'te. **Faz A1 yapıldı:** Dublaj'da oda kur / kodla katıl, boş oda kapanır (`kio/modes/dublaj/odalar.py`). **Faz B yapıldı (2026-10-20):** Dublaj'da 🎚️ miks paneli, önizleme, mp3 final, "Finali izle" (`kio/modes/dublaj/final.py`; uygulanan hali §3.7). **Faz C1 + C2 yapıldı (2026-10-20):** `mixdown` `hazirla` / `topla` diye ayrıldı, Hep birlikte'de miks masası (§3.8). **Faz C3 yapıldı (2026-10-20):** Sırayla'da miks masası (§3.9; kullanıcı "devam", Emircan'ın haberi var). Faz C bitti; sıradakiler isteğe bağlı: A2, D, E. **2026-10-21 (Emircan): Dublaj sayfasındaki 🎚️ miks paneli kaldırıldı** ("sağ üstteki miks yeri silinecek"; Final oluştur / izle / indir düğmeleri de; kullanıcı "Tamamen kaldır" dedi). Sunucu tarafı (`final.py`, WS `miks` / `final`, `final/` ucu, `st.miks`) duruyor; oda miksi yalnız finalde geçer, çekimde herkes kendi cihazında 🎤 🎵 sürgüsüyle ayarlar. Hype'a giriş ("Mix ekranındaki final satırı") sayfada yok → Güven'e haber. **Aynı gün (2026-10-21, Emircan): Final ekranı** geldi: sohbetin altındaki "Final'e geçiş" kartında çevrimiçi herkes Hazır deyince oda Final'i açar; Final ekranında oda miksi (eski paneldeki sürgüler, önizleme), Finali oluştur, finaller (🎧 Birlikte dinle, İndir), Çekime dön (yalnız o kişi; "Devam → Final" ile beklemeden geri). Sunucu: WS `hazir`, durumda `hazir` / `final_acik` (bellekte). Sonra (aynı gün): "Finali oluştur" ve finaller listesi kalktı; tek "🎬 Dublaj" satırı: ▾ kişi kişi seslendirilen bölümler (zamana tıkla → video oraya), "▶ Dinle" (videoyla, odada, oda miksiyle), "İndir" (o an mp3 hazırlanır, yalnız basan indirir). Sonra: her seslendiren ayrı kart ("Hepsini indir" + ok → bölümler, her birinde "İndir"); uçlar `indir/bolum/<id>`, `indir/kisi/<oyuncu>` (kırpılmış kayıt / sırayla birleşik mp3). **Sonra (aynı gün): Final ekranı kalktı, oda üç bölüm oldu** (Çekim → Hype → İndirme; [[KIO Karar Günlüğü]]): odanın miksi Çekim'de "🎚️ Çıkacak videonun sesi" kartında (açıkken önizleme; **2026-10-23'ten beri önizleme yok**: Çekim'de herkes kendi 🎤 🎵 ayarıyla duyar, kişi sürgüsü ve "Kayıtlar" her aşamada herkeste geçerli), Hype ve İndirme oda miksiyle çalar; İndirme'de kişi kartları (▶ Dinle + Hepsini indir, bölümlerde ▶ Dinle + İndir) ve en altta "Dublajı indir (mp3)".
Proje: [[KaraokeIO]] · yol haritası [[KIO Plan]] (madde 11 ve 12) · ayrı ses tasarımı [[KIO YouTube Ses Tasarımı]].

> [!important] Kısa özet
> - **Oda:** önce Dublaj'a. Dublaj'ın `Room` sınıfı zaten kendi içinde kapalı; tek oda yerine koda göre oda sözlüğü olur. Sayfa `/dublaj/o/<KOD>/` adresinde açılır; sayfadaki bütün adresler göreli olduğu için istemcide değişiklik az. Hep birlikte ve Sırayla'da oda, "telefondan şarkı seçme"ye bağlı (her oda kendi şarkısı); o yüzden sonra.
> - **Final miks:** üç parça (müzik, orijinal vokal, eklenen kayıtlar) için ayrı seviye. Önizleme telefonda Web Audio ile anında; final sunucuda aynı formülle hesaplanır ve uygulamada çalar. Önce Dublaj (ayrı ses hazırsa), sonra Hep birlikte ve Sırayla. Bölüm bölüm kısma ikinci aşama.
> - **Sıra:** A (Dublaj'da oda) → B (Dublaj'da final miks) → C (Hep birlikte ve Sırayla'da final miks) → D (bölüm bölüm kısma, isteğe bağlı) → E (Hep birlikte ve Sırayla'da oda, şarkı seçmeyle).

---

## 1. Bugünkü yapı (2026-10-20)

| | Hep birlikte (`kio/party`) | Sırayla (`kio/modes/sirayla`) | Dublaj (`kio/modes/dublaj`) |
|---|---|---|---|
| Oda | Sunucu başına **tek** `Party`; şarkı açılışta verilir (`tools/party.py <şarkı>`) | Tek `Relay`, durum `<şarkı>/_party/sirayla/state.json` | Tek `Room(root)`, durum `_dublaj/state.json`; video odada değişir |
| Oyuncu kimliği | `pid` (tarayıcıda), takma ad + avatar (`KIO.me`) | Aynı | Aynı + profil fotoğrafı |
| Kaynak sesler | `instrumental.wav`, `vocals.wav` (şarkı hazırlanmış) | Aynı | Video sesi erişilemez (YouTube); ayrı ses hazırsa `_dublaj/ses/<video>/{muzik,vokal}.m4a` |
| Final | Sunucuda `kio/mixdown.mix`: hizalama, otomatik seviye, kapı, tepe sınırı → mp3; telefonda ve `/host`'ta çalar | Sunucuda `sirayla/mix.py` → mp3 + mp4 | **Yok.** Ses tarayıcıda canlı karışır: video sessiz + müzik/vokal açık-kapalı + kayıtlar; cihaz başına video sesi (%0–100) ve oyuncu başına kayıt sesi (%0–200) |
| Kullanıcının seviye ayarı | Yok (otomatik) | Yok (otomatik) | Var ama yalnız o cihazda, finale girmez |

Ses deposu ve işçi (`ses.py`, `tools/ses_iscisi.py`) **videoya göre**: odaya bağlı değil, odalar ortak kullanır.

---

## 2. Oda sistemi

### 2.1 Davranış
- Girişte iki düğme: **Oda kur** ve **Koda katıl**. Kuran odaya girer, ekranda kod (`K7Q-F3M`), "Bağlantıyı kopyala" ve QR görünür.
- Katılan kodu yazar ya da bağlantıyı (`…/dublaj/o/K7QF3M/`) açar. Takma ad + avatar her zamanki gibi (`KIO.me`).
- Hesap yok: **kod odanın tek anahtarı.** Kodu bilen girer, bilmeyen odanın var olup olmadığını bile öğrenemez (her yanlışa aynı 404).
- Son girilen odalar cihazda hatırlanır ("Son odaların"), sunucuda oda listesi yok.

UnshapedX D&D'den alınanlar (`UNSHAPEDxDND/SUNUCU_SOZLESMESI.md` §3, `app/hesap.js`): 6 karakter, karışan harfler yok (`ABCDEFGHJKMNPQRSTUVWXYZ23456789`, 31⁶ ≈ 887 milyon), gösterimde `XXX-XXX`, girerken büyük harfe çevirip harf/rakam dışını atma, yanlış koda sınır, "yok" ile "üyesi değilsin" aynı yanıt.
Farklı olan: D&D'de hesap ve üyelik var (SQLite); burada hesap yok, yanlış kod sınırı **IP başına**, oda dosyada.

### 2.2 Sunucu değişiklikleri (Dublaj, Faz A)
| Dosya | Değişiklik |
|---|---|
| `kio/modes/dublaj/odalar.py` (yeni) | `Odalar`: `kod → Room` sözlüğü (açık odalar bellekte, durumları diskte), kod üretimi (`secrets.choice`, sapmasız), `kur()`, `bul(kod)`, `kapat()` (boş oda 5 dk sonra). Oda klasörü `_dublaj/odalar/<KOD>/` (`state.json`, `takes/`, `foto/`) |
| `kio/modes/dublaj/server.py` | `Room(root)` aynen kalır; `Ses` odanın dışına çıkar (tek ortak `Ses`, işçi uçları ortak). Rotalar `/o/{kod}/` altına: `/`, `/ws`, `/upload/…`, `/take/…`, `/foto/…`; `/o/{kod}/ses/…` ortak depoya gider. İşçi duyuruları (`isci_bak`, `izle`) bellekteki bütün odalara. `POST /oda` (kur), `GET /oda/{kod}` (var mı; yoksa 404). `/dublaj/` giriş ekranı olur |
| Sınırlar | IP başına saatte 5 oda kurma; 15 dk'da 10 yanlış kod → 15 dk kilit (429); aynı anda en çok 30 açık oda, odada en çok 12 bağlı oyuncu. IP `X-Forwarded-For`'un son değerinden (istek yalnız Caddy'den gelir: konteyner `expose`, `ports` yok) |
| Geçiş | **Yapılmadı** (karar §5.1): her oda kurulurken yeni kod alır. Odalardan önceki `_dublaj/state.json`, `takes/`, `foto/` sunucuda olduğu gibi durur, kullanılmaz. `/dublaj/` artık giriş ekranı |
| Oda kapanır | Bağlı kimse kalmayınca 5 dk sonra (`KIO_ODA_BOS`) oda kapanır, klasörü silinir (karar §5.2). Bekleme: ekranı kilitlenen ya da sayfayı yenileyen telefon odayı kaybetmesin. Sunucu yeniden başlarsa açık odalar diskten geri gelir, bekleme baştan başlar. Kapanmış odanın bağlantısı giriş ekranına "oda yok" iletisiyle döner |
| Gönderim denetimi | `GET /dublaj/durum` → `{oda, oyuncu, isci}`: kodsuz, yalnız sayılar (gönderimden önce "oynayan var mı") |
| Kurucu (isteğe bağlı, A2) | Kurucunun `pid`'i: kodu yenileme (eski kod geçersiz, içerdekiler kalır), oyuncu çıkarma, odayı silme |

### 2.3 İstemci değişiklikleri
- `kio/modes/dublaj/static/index.html`: sayfa `/dublaj/o/<KOD>/` adresinde açılır. Bugün `ws`, `upload/`, `take/`, `foto/`, `ses/` adreslerinin hepsi sayfanın yoluna göreli (`location.pathname` + `ws`), yani odaya göre kendiliğinden ayrılır; yalnız ses depolama anahtarları (`kio-dub-*`) oda başına gerekiyorsa ayrılır. Üst çubukta kod, "Kopyala", "QR".
- Giriş ekranı (`/dublaj/`, `static/giris.html`, ortak `kio.css`): "ODA KUR", "Koda katıl" (kod kutusu `K7Q-F3M` biçimini kendisi yazar), "Son odaların" (cihazda en çok 3; kapanmış oda listeden düşer).
- Oyuncu kimliği (`pid`) cihazda kalır, odadan odaya aynıdır (profil fotoğrafı ve kayıt sesi ayarı onunla eşleşir).
- **Ortak `kio.js`'e** `KIO.oda` yardımcıları (kodu düzeltme ve biçimleme, son odalar): Hep birlikte ve Sırayla sonra aynısını kullanır. Ortak dosya → Güven'in onayı (bu planın sahibi Güven).

### 2.4 Hep birlikte ve Sırayla'da oda (Faz E)
Bugün sunucu tek şarkıyla açılıyor; oda başına ayrı şarkı gerekir. Yani önce yol haritası 1 (**telefondan şarkı seçme**): sunucudaki hazır şarkılar listelenir, oda kurulurken seçilir. Sonra `Party` ve `Relay` her odaya bir tane olur (`Party(song_dir)` zaten şarkı klasörüyle kuruluyor). Ortak sayfalar (`kio/party`) değişir: Güven'in alanı. Sırayla Emircan'ın alanı: onunla birlikte.

### 2.5 Riskler
- **Sunucu küçük** (2 çekirdek, 4 GB; sunucudaki öteki projelerle ortak). Birden çok oda aynı anda birleştirme isterse sıra: bütün odalar için tek birleştirme kuyruğu (`asyncio.Semaphore(1)`), odada "sırada" yazısı.
- **Disk:** kayıtlar oda başına birikir; 14 gün kuralı + `df` denetimi ([[KIO Sunucu Testi]]'ne bir satır).
- **Dublaj'da aynı anda çalışma:** Dublaj sayfası Emircan'ın her gün değiştirdiği dosya (`index.html` 1.500+ satır). Faz A'ya başlamadan Emircan'la konuşulur; sunucu değişikliği tek ve kısa bir commit olmalı.

---

## 3. Final ses miksi ve dinleme

### 3.1 Davranış
- Tur ya da dublaj bitince **Miks masası** açılır: üç ana sürgü, her biri %0–150 ve "sustur":
  - 🎵 **Müzik** (vokalsiz eşlik)
  - 🎤 **Orijinal vokal** (varsayılan Hep birlikte'de %0, Dublaj'da "Orijinal vokal" ayarına göre)
  - 🎙️ **Eklenen kayıtlar**: hepsi için bir ana sürgü + her kayıt (ya da oyuncu) için ayrı sürgü. Varsayılan: otomatik seviye (bugünkü `mixdown`'ın orijinal vokale göre ayarı) = %100.
- **Önizle:** sürgüyü oynatırken ses anında değişir (çalarken). İleri/geri sarma, "kaydın olduğu yere git".
- **Finali oluştur:** seçilen dengeyle sunucuda tek dosya. Bitince uygulamada çalar: Hep birlikte ve Sırayla'da oynatıcıda, Dublaj'da **sessiz videoyla eşli** ("Finali izle"). İndirme ikinci planda (düğme kalır).
- Odada herkes miksi görür; biri değiştirince ötekilerde de değişir (oda ayarı gibi, son yazan geçerli, sohbete "Güven müziği %70 yaptı"). Final kimin bastığıyla birlikte saklanır; son 3 final tutulur.

### 3.2 Neden "önizleme tarayıcıda, final sunucuda"
| Seçenek | Artı | Eksi |
|---|---|---|
| **Önizleme Web Audio, final sunucu (önerilen)** | Sürgü anında duyulur; iPhone'da da çalışır (Web Audio ses düzeyi iOS'ta çalışıyor, yalnız video ses düzeyi çalışmıyor); final herkese aynı dosya | Önizleme ile final aynı formülü kullanmalı (aşağıda) |
| Her değişiklikte sunucuda yeniden birleştir | Önizleme = final | Her sürgüde 3–8 sn bekleme; küçük sunucu yorulur |
| Final de tarayıcıda (OfflineAudioContext) | Sunucu yükü yok | 4 dk'lık WAV'ı telefondan yüklemek (~40 MB) ya da tarayıcıda mp3 kodlamak; zayıf telefonda yavaş |

**Aynı sonuç kuralı:** sunucu önce kayıtları **işler** (hizalama, otomatik seviye, kapı) ve işlenmiş kaydı dosya olarak bırakır; önizleme de final de bu dosyaları kullanır. Böylece iki taraf yalnız "parça × kazanç, topla" yapar.
- Kazanç: sürgü yüzdesi doğrusal çarpan (`%70 → 0.70`); iki tarafta aynı.
- Tepe: sunucu toplamı ölçer, 0.97'yi aşarsa hepsini kısar (bugünkü `PEAK`). Önizlemede çıkışa bir sınırlayıcı (`DynamicsCompressorNode`) konur, kırpılma duyulmasın; finalde bu kısma raporda yazar ("−2.1 dB"). Fark küçük; asıl dinlenen final.

### 3.3 Veri: miks tarifi
Oda (Dublaj'da video, Hep birlikte'de tur, Sırayla'da tur) başına:
```json
{"surum": 1,
 "muzik": 1.0, "vokal": 0.0, "kayitlar": 1.0,
 "kayit": {"<kayıt kimliği>": 0.8},
 "sessiz": ["vokal"],
 "otomasyon": []}
```
`otomasyon` Faz D içindir (§3.6); Faz B ve C'de boş. Final dosyasının yanına tarif ve rapor yazılır (`final-<n>.json`): hangi tarifle, kim, ne zaman, tepe kısması.

### 3.4 Moda göre değişiklikler

**Dublaj (Faz B, ilk; ayrı ses hazırsa)**
| Yer | Değişiklik |
|---|---|
| `kio/modes/dublaj/final.py` (yeni) | Müzik + vokal m4a'yı ve bölüm kayıtlarını (mp3) ffmpeg ile 44.1 kHz float'a çözer. Her kaydı tarayıcının çaldığı yere koyar: başlangıç `vt0 + nudge_ms/1000`, yalnız bölüm içinde (`sec.s`–`sec.e`), kenarlarda 20 ms geçiş (tarayıcıdaki `linearRampToValueAtTime(…, at + 0.02)` ile aynı). Tarife göre kazançlar, toplam, tepe, AAC m4a (`_dublaj/odalar/<KOD>/final/<video>/final-<n>.m4a`) |
| `server.py` | WS: `{"t": "miks", …}` (tarif değişikliği, kalıcı, herkese), `{"t": "final"}` (oluştur; ortak birleştirme kuyruğu, `run_in_executor`); durumda `miks` ve `final` (son 3). `GET final/<video>/<dosya>` |
| `static/index.html` | Miks masası paneli (çark gibi açılır). Önizleme bugünkü motorun üstüne kurulur: `gm` (müzik), `gv` (vokal) ve kayıt başına `gain` düğümleri zaten var; açık/kapalı yerine tarifteki değer + ana kayıt düğümü. "Finali izle": final m4a tek parça gibi videoya bağlı çalar (bugünkü `startStems` / `stemTick` eşlemesiyle aynı yol), video sessiz |
| Bugünkü cihaz ayarları | Video sesi (%0–100) ve oyuncu başına kayıt sesi (%0–200) **dinleme** ayarı olarak kalır, finale girmez; miks masası ayrı ve odanındır. Arayüzde ikisi karışmasın diye ayrı yerde |
| Ayrı ses yoksa | Final yapılamaz (video sesi erişilemez): "Final için ayrı ses gerekiyor" + işçi durumu |

**Hep birlikte (Faz C)**
| Yer | Değişiklik |
|---|---|
| `kio/mixdown.py` | `mix()` ikiye ayrılır: `hazirla()` (hizalama, otomatik seviye, kapı → kayıt başına işlenmiş dosya `turN/<pid>.m4a` + rapor) ve `topla(tarif)` (müzik + vokal + işlenmiş kayıtlar × kazanç). Bugünkü `mix()` = `hazirla()` + varsayılan tarifle `topla()`: davranış değişmez, `test_party` aynen geçer. 30 sn turundaki `trim_from` `topla()`'ya taşınır |
| `kio/party/server.py` | Tur bitince işlenmiş kayıtlar sunulur; WS `miks` / `final`; sonuç ekranında miks masası (telefon ve `/host`) |
| `phone.html`, `host.html` | Miks masası; orijinal vokal sürgüsü (bugün finalde orijinal vokal hiç yok) |

**Sırayla (Faz C, Emircan'ın alanı)**
`sirayla/mix.py` kendi `mix()`'ini aynı ikiye ayırır (kayıt penceresi, `placed_at`); mp4 de finalle yeniden üretilir. Telefonda düzenleyicinin yanına miks masası.

### 3.5 Bağımlılıklar
- **Yeni paket yok.** Sunucuda numpy, soundfile, ffmpeg zaten var; tarayıcıda Web Audio (`GainNode`, `DynamicsCompressorNode`) her yerde var.
- Dublaj finali **ayrı sese bağlı** (yol haritası 10, işçi). İşçi kapalıyken yeni videoda final olmaz.
- Telefon belleği: önizlemede parçalar çözülmüş tutulur (4 dk stereo ≈ 90 MB). Dublaj bugün de müzik + vokali böyle tutuyor; kayıtlar kısa. Hep birlikte'de tam şarkı + 5 kişi ≈ 300 MB: iPhone'da riskli. Önlem: işlenmiş kayıt yalnız kişinin ilk bölümünden son bölümüne kadar; 30 sn turu (varsayılan) zaten küçük. Gerçek iPhone'da ölçülür.
- Sunucu süresi (tahmin, ölçülmedi): 4 dk'lık final ~3–6 sn (çözme + toplama + AAC). Ortak kuyrukla aynı anda tek birleştirme.

### 3.6 İkinci aşama (Faz D, isteğe bağlı): belirli yerlerde kısma
- Tarifte `otomasyon`: `[{"parca": "vokal" | "muzik" | "kayit:<id>", "s": 12.4, "e": 18.0, "kazanc": 0.2}]`. Kenarlarda 50 ms geçiş.
- Tarayıcı: `setValueAtTime` / `linearRampToValueAtTime` ile önceden kurulur (Dublaj'daki vokal kapısı `stemTick` bugün aynısını 0.3 sn önceden yapıyor). Sunucu: aynı zarf numpy dizisi olarak.
- Dublaj'da kolay yol: bölümler zaten çizelgede. Bölüm panelinde "Bu bölümde: müzik %…, vokal %…" (bölümün zamanına otomasyon yazılır). Hep birlikte'de solist bölümleri (`song.json` `parts`) aynı işi görür.
- Teknik olarak mümkün, yeni bağımlılık yok. Asıl iş arayüz: dar telefonda çizelge üstünde zarf çizmek zor; önce "bölüme göre" seçenek, serbest çizim sonra.

### 3.7 Dublaj'da uygulanan (Faz B, 2026-10-20)
- **Panel:** üst çubukta çarkın yanında 🎚️ (yalnız 🎚️ ya da Esc kapatır; açıkken oynatıp dinlenebilsin diye dışarı tıklamak kapatmaz). Sürgüler %0–150: 🎵 Müzik, 🎤 Orijinal vokal, 🎙️ Kayıtlar ve kaydı olan her kişi; "Bölümde orijinal vokal: Kapalı / Açık" (kaydı olan bölümlerde orijinal vokal). Varsayılan: müzik %100, vokal %0, kayıtlar %100, bölümde vokal kapalı. Ayrı ses hazır değilse panel nedenini yazar.
- **Tarif:** video başına `videos[vid]["miks"]`, WS `{"t": "miks", "k": "muzik" | "vokal" | "kayit" | "kisi" | "bolum_vokal", "v", "p"}`; sürgü bırakılınca gider, sohbete "🎚️ Ayşe: müzik %50.". Sürüklerken yalnız o cihazda anında duyulur.
- **Önizleme:** panel açıkken ses motoru cihaz ayarları (vokal / müzik açık-kapalı, video sesi, oyuncu başına kayıt sesi, "başkalarının kayıtlarını duy") yerine tarifi kullanır (`mixOn()`, `muzikHedef`, `vokalSeviye`, `kayitHedef`); panel kapalıyken bugünkü dinleme ayarları aynen.
- **Final:** `{"t": "final"}` → `final.olustur()` (`run_in_executor`, bütün odalarda aynı anda tek birleştirme: `asyncio.Semaphore(1)`). Müzik + vokal m4a ve bölüm kayıtları ffmpeg ile 44.1 kHz float'a çözülür; kayıt bölüm içinde, 0. örneği `vt0 + nudge_ms/1000`'de, kenarlarda 20 ms; toplam 0.97'yi aşarsa hepsi aynı oranda kısılır (`kisma_db`, panelde "kısıldı −3.8 dB"); `libmp3lame -q:a 2`. Dosya `_dublaj/odalar/<KOD>/final/<video>/final-<n>.mp3`, video başına son 3; oda kapanınca silinir. Durumda `finaller` (n, url, kim, saniye, kisma_db, tarif) ve `final` ("sırada" / "hazırlanıyor").
- **Finali izle:** ▶ İzle → final mp3 Web Audio'da çözülür, oda baştan oynar (video herkeste oynar), bu cihazda video sessiz, kayıtlar ve ayrı ses durur, yalnız final çalar (ayrı sesle aynı eşleme: video ana saat). ■ Kapat ile çıkılır. "İndir" bağlantısı yanında.
- **Bilinen:** önizlemede tepe kısması yok (final kısılırsa önizleme biraz daha yüksek duyulur); tarif için geri alma (Ctrl+Z) yok; iPhone'da denenmedi.
- **Sınama:** `final.olustur` yapay seslerle (müzik %50, vokal %30, bölümde vokal 0, kayıt %80 → ölçülen 0.50 / 0.30 / 0.00 / 0.76). `test_dublaj.py` miks adımı: tarif öteki telefona gider; panel açık telefonda müzik 0.5 ve çıkış 1 (cihaz video sesi %40 yok sayıldı), panel kapalı telefon kendi ayarıyla; final 180 sn, tepe kısması −3.7 dB düzeltilince müzik 0.50, vokal 0.30; "Finali izle"de video sessiz, yalnız final.

### 3.8 Hep birlikte'de uygulanan (Faz C1 + C2, 2026-10-20)
- **`kio/mixdown.py`:** `mix()` = `hazirla()` + `topla()`. `hazirla`: hizalama, otomatik seviye, kapı (değişmedi) → kayıt başına işlenmiş kayıt `<ad>.k<i>.flac` (24 bit, yalnız sesli kısım, şarkıdaki yeri `bas`; tepe 1'i aşarsa ölçekli, `olcek`), turun penceresi kadar `<ad>.muzik.mp3` / `<ad>.vokal.mp3` (telefon önizlemesi; bütün şarkıyı çözmek telefon belleğini zorlar), rapora `hazir`. `topla(tarif)`: müzik × muzik + orijinal vokal (stereo) × vokal + işlenmiş kayıtlar × kayit × kisi[key] × olcek, pencere / kenar geçişleri ve tepe sınırı eskisi gibi; raporda `tarif`. `Take.key` (parti: oyuncu kimliği). Varsayılan `TARIF`: müzik %100, **orijinal vokal %15** (karar §5.5), kayıtlar %100. WAV ara dosyası kalktı, ffmpeg'e boru.
- **Eşdeğerlik:** aynı benzetim kayıtlarıyla (`sim_takes.py`) yeni motor vokal %0 iken: hizalama / seviye raporu birebir aynı, ses farkı ortalama 0.00016 (en büyük 0.019: eski 16 bit WAV + mp3 kodlama). Vokal %100'de orijinal vokale benzerlik 0.05 → 0.52.
- **`kio/party/server.py`:** tur bitince `hazirla` + varsayılan / odanın tarifiyle `topla` → `turN.mp3`. Lobide `miks` (tarif, önizleme parçaları, `durum`). WS `miks` (telefon ya da PC, herkes) ve `final` → yalnız `topla` yeniden → `turN-K.mp3`, sonuç onu gösterir ("Final K"). Tarif turdan tura kalır.
- **Ortak `kio.js` `KIO.miks(el, gonder)`:** sürgüler (müzik, orijinal vokal, kayıtlar, kişi başına), ▶ Önizle (pencereyi Web Audio'da aynı kazançlarla çalar; sürgü çalarken anında), Finali oluştur. `kio.css` `.mk`. Telefonda sonuç kartının altında, `/host`'ta sonuç tablosunun altında; yalnız tur bitmişken.
- **Sınama:** `test_party --kisa` ve `--limit 10` miks adımıyla GEÇTİ (varsayılan vokal %15; telefonda %100 → PC'de de; önizleme çaldı; PC'den Finali oluştur → `tur1-1.mp3`, raporda vokal 1.0, kısa turda pencere aynı), `sim_takes` (+ `--swap`) ve `test_sirayla --fake` GEÇTİ. Ekran görüntüleri telefon (390 px) ve PC.
- **Bilinen:** önizlemede tepe kısması yok; gerçek telefonda (özellikle iPhone, FLAC çözme) denenmedi.

### 3.9 Sırayla'da uygulanan (Faz C3, 2026-10-20)
- **`kio/modes/sirayla/mix.py`:** `mix()` = `hazirla()` + `topla()` (Hep birlikte deseni). `hazirla`: kayıt `placed_at`'e konur, kendi penceresinde seviyelenir ve kapılanır (değişmedi) → `birlesikN.k<bölüm>.flac` (yalnız sesli kısım, `bas` / `son`, `olcek`, `key` = oyuncu kimliğinin ilk 8 karakteri, durumda zaten görünen); önizleme için kayıtların kapsadığı aralık ± 2 sn müzik / vokal mp3. `topla(tarif)`: bütün şarkı, müzik × muzik + orijinal vokal × vokal + kayıtlar × kayit × kisi × olcek, tepe sınırı → mp3, videoyla mp4. **Varsayılan orijinal vokal %0** (Sırayla'nın bugünkü sonucu değişmesin; karar §5.5 yalnız Hep birlikte için).
- **Eşdeğerlik:** sahte şarkıda 3 kayıtla eski `mix()` ile: yerleşim ve seviye raporu birebir, ses farkı ortalama 0.000185 (en büyük 0.021: eski 16 bit WAV + mp3). Bir kişi %0 + vokal %100: o bölümde çıktı = müzik + vokal (fark 0.00009).
- **`server.py`:** "Birleştir" `hazirla` + odanın tarifiyle `topla` → `birlesikN.mp3/.mp4`; önceki birleştirmenin ara dosyaları silinir. Durumda `miks` (yalnız sonuç güncelken: işaret, kaydırma, yeni kayıt sonucu düşürür, masa kapanır). WS `miks` (oyuncu ya da ekran; kişi anahtarı yalnız bu birleştirmedekiler) ve `final` → yalnız `topla` → `birlesikN-K.mp3` + mp4 (aynı video). Tarif, ara rapor ve video `state.json`'da: yeniden açılışta masa geri gelir; tarif "Yeni tur"dan sonra da kalır.
- **Sayfalar:** telefonda ve `/sirayla/host`'ta Birleştir kartının altında miks masası; sonuçta "Final K" / "Birleşik". Sırayla düzenleyicisinin kendi `.mk` sınıfı ortak `.mk`'yi ezdiği için telefon sayfasında `#miks .mk` ile geri alındı.
- **Ortak `KIO.miks`:** sürgü kişi başına bir tane (Sırayla'da bir kişinin birden çok bölümü olur); önizlemede her kayıt ayrı ses düğümü (`k<sıra>`).
- **Sınama:** `test_sirayla --fake` yeni adımla GEÇTİ (Ali 2 bölüm → tek sürgü; Ali vokal %100, Ayşe %50 → öteki telefonda ve PC'de; önizleme çaldı; PC'den Finali oluştur → `birlesik5-1.mp3` + mp4, raporda tarif; yeniden açılışta tarif ve Final 1 geri). `test_party` (sahte şarkı, `--limit 10`) miks adımıyla GEÇTİ.
- **Bilinen:** düzenleyicinin oynatıcısı ile miks önizlemesi aynı anda çalabilir (ayrı ses bağlamları); önizlemede tepe kısması yok; eski `birlesik*.mp3/.mp4` dosyaları eskisi gibi birikir (yalnız "Yeni tur" arşivler).

---

## 4. Uygulama sırası

| Faz | İş | Bağlı olduğu | Sınama | Kimin alanı |
|---|---|---|---|---|
| **A1** ✅ 2026-10-20 | Dublaj'da oda: `odalar.py`, rotalar `/o/{kod}/`, ortak `Ses`, giriş ekranı, `KIO.oda`, boş oda kapanır | — | `test_dublaj.py`: iki oda yalıtımı (A'nın bölümü B'de yok, sohbet ayrı), yanlış kod 404 + kilit, bağlantıyla giriş, eski oda taşındı, işçi duyurusu iki odaya | Güven (Dublaj) + Emircan'a haber |
| A2 | Kurucu yetkileri (kod yenileme, oyuncu çıkarma); sınırlar ve boş oda kapanması A1'de yapıldı | A1 | kod yenileme sonrası eski kod 404 | Güven |
| **B1** ✅ 2026-10-20 | Dublaj miks tarifi (WS, kalıcı) + miks masası + önizleme | A1 (tarif odanın içinde) | sürgü → `kioDebug()`'da kazanç; öteki telefonda aynı tarif | Güven |
| **B2** ✅ 2026-10-20 | `dublaj/final.py` + ortak birleştirme kuyruğu + "Finali izle" | B1, ayrı ses | sahte müzik/vokal (880/220 Hz) + bilinen kayıt: final dosyasında kayıt doğru yerde (±10 ms), müzik %0 iken müzik enerjisi yok, tepe ≤ 0.97 | Güven |
| **C1** ✅ 2026-10-20 | `mixdown.hazirla()` / `topla()` ayrımı, davranış aynı | — | `test_party --limit 10`, `--kisa`, `sim_takes.py` aynen geçer | Güven |
| C2 ✅ 2026-10-20 | Hep birlikte miks masası + final | C1 | `test_party`'ye miks adımı (vokal %100 → finalde vokal enerjisi var) | Güven |
| C3 ✅ 2026-10-20 | Sırayla miks masası + final | C1 deseni | `test_sirayla --fake`'e miks adımı | Güven (Emircan'ın haberiyle) |
| D | Belirli yerlerde kısma (otomasyon) | B veya C | bölümde müzik %0 → o aralıkta müzik enerjisi yok, dışında var | — |
| E | Hep birlikte ve Sırayla'da oda | Yol haritası 1 (şarkı seçme), A deseni | `test_party`, `test_sirayla` iki odayla | Güven + Emircan |

Her faz: yerelde sınama → GitHub → sunucu ([[KIO Değişmezler]] #23–#25), sonra [[KIO Sunucu Testi]].

---

## 5. Kararlar (Güven, 2026-10-20, aynen)
| # | Soru | Cevap |
|---|---|---|
| 1 | Eski Dublaj odasının kodu | "oda kurma seçeneği olacak, her kurulan yeni oda için bir bağlantı kodu olacak" → eski oda taşınmadı |
| 2 | Boş oda ne zaman silinsin | "Odada aktif oyuncu yoksa oda kapanır" → 5 dk bekleme, sonra klasörüyle silinir |
| 3 | Miksi kim değiştirir | "Herkes" (sohbete duyuru) |
| 4 | Final biçimi | "mp3" (§3'teki m4a önerisi yerine; Dublaj'ın "Finali izle"si de mp3 çalar) |
| 5 | Hep birlikte'de orijinal vokalin varsayılanı | "~%15" |
| 6 | Hep birlikte ve Sırayla'da oda | "şarkı seçme gelince" (Faz E, yol haritası 1'den sonra) |
