---
tags: [karaokeio, uygulama, p2p, webrtc, tasarim]
guncelleme: 2026-12-07
durum: tasarım tartışıldı (ChatGPT + bağımsız inceleyici, 2 tur); 2.2–2.7 kodlandı ve sınandı (2026-12-03; commit `a58319b`, §7; 2.5'in ve 2.7'nin gerçek cihaz / ağ sınaması yok); 2026-12-07 yön kararı: yalnız masaüstü uygulaması, 2.1 (telefon) ertelendi
---
# KIO Oda ve P2P Tasarımı

[[KIO Masaüstü Uygulama Planı]] Aşama 2'nin (oda ve P2P) ayrıntılı tasarımı. Planın §3 (akış) ve §5 (sunucu) bölümlerini açar; ikisi çelişirse bu not günceldir ve plan düzeltilir.

Emircan (2026-12-03, aynen): "oda ve p2p işini gpt ile tartışarak devam et obsidian kasasına yaz ekstradan alt agent' ada sorabilirsin süreç devam ederken."

**Nasıl çıktı:** Claude bir taslak yazdı. ChatGPT (sohbet "Tasarım Eleştirisi", orta akıl yürütme) ve kaynaklara bakan bağımsız bir alt ajan taslağı ayrı ayrı eleştirdi. İki noktada ayrıldılar (kayma düzeltmesi, alternatif kaynak); ikinci turda ChatGPT'ye alt ajanın gerekçeleri götürüldü, iki noktada da ona katıldı. Adım sırasında ChatGPT'nin önerisi kaldı (önce mobil oynatıcı). Aşağıdakiler bu uzlaşma.

> [!important] Yön kararı (2026-12-07): yalnız masaüstü uygulaması
> Emircan (aynen): "Sunucuda olursa bizim cihazlarımız çalışır ses ayırma işlemi için onun yerine tarayıcı tarafını boşveriyoruz sadece uygulama olarak yönelicez". Kararlar Güven'le ortak → [[KIO Karar Günlüğü]] "Yön: yalnız masaüstü uygulaması".
> - Ses ayırma her oyuncunun kendi bilgisayarındaki uygulamada; sunucu yalnız oda, sinyal ve TURN kimliği.
> - Tarayıcı odası (YouTube ile) uygulama yayınlanana dek açık; sonra odaya yalnız uygulamadan girilir, tarayıcıda "uygulamayı indir" sayfası ("Uygulama gelince kapansın").
> - Telefon: "İleride ayrı uygulama". Mobil tarayıcı desteği yapılmaz. **Ertelendi:** 2.1 (mobil oynatıcı), telefonun kaynak olması, 10 MB mobil uyarı, mobil bellek (çözülmüş ses). Aşağıda bunlardan söz eden satırlar (D1'de telefon, D4'te 10 MB, 2.1, §5 madde 7) telefon uygulamasına dek askıda.
> - Sınırlar aynen (Emircan: "uygun gördüğün gibi"): parça ≤ 20 MB, şarkı ≤ 10 dk, sayfa bütçesi 64 MB; sınırlar sunucuyu değil indiren oyuncunun cihazını koruyor.

> [!important] Henüz karar değil (2026-12-03'teki hali)
> Bu bir tasarım önerisi. Sayılar (eşikler, bellek bütçeleri, süreler) gerçek cihazda ölçülmedi. Güven'in onayı ve 2.1'in gerçek iPhone / Android sonucu olmadan kod yazılmaz. (2026-12-03: Emircan'ın isteğiyle 2.2 ve 2.3 yerelde, bayrak arkasında yazıldı; commit edilmedi, §7.)

---

## 1. Değişmeyenler (taslaktan kalanlar)

- **Sunucu şarkı sesini görmez.** Yalnız oda, sıra, oylama, sinyal, skor ve oyuncu kayıtları. Sinyal odanın mevcut WS'inden: `{t:"rtc", to, d}`.
- **WebRTC veri kanalı**, sıralı ve güvenilir; **16 KB blok**, SHA-256 ile doğrulama.
- **İki ayrı AAC parça** (müzik 128k stereo, vokal 64k mono, `.m4a`; 4 dk ≈ 5,8 MB). Mobil sınamayı geçme şartıyla.
- **Yıldız topoloji:** şarkıyı ekleyen gönderir. Parça parça çok kaynaklı (torrent benzeri) dağıtım yok.
- **Cloudflare Realtime TURN**, sunucu kısa ömürlü kimlik üretir. Önce doğrudan bağlantı, olmazsa TURN.

## 2. Değişenler (tartışmanın sonucu)

| # | Konu | Taslakta | Yeni hali | Neden |
|---|---|---|---|---|
| D1 | **Alternatif kaynak** | Yalnız ekleyen gönderir; alıcılar sonra | **İlk sürüme girer.** Öncelik ekleyende; o yoksa sunucu, iki parçayı da doğrulayıp bellekte tutan bir oyuncuyu kaynak seçer. Bir aktarım tek kaynaktan. Telefonlar varsayılan olarak kaynak olmaz, masaüstü tercih edilir. Ayrı durum: `canServe` (decode edilmiş olmak ≠ dağıtabilmek) | Ekleyen ayrılınca ve geç katılan oyuncuda sorunu az karmaşıklıkla çözüyor; parçalar zaten özetli |
| D2 | **Kayma düzeltmesi** | Sunucunun bugünkü eşzamanlaması aynen | `playbackRate` **kullanılmaz** (`AudioBufferSourceNode` perdeyi de değiştirir, karaokede duyulur). 0–30 ms dokunma, 30–50 ms izle, **50 ms üstü 3 ardışık ölçümde** ya da **150 ms üstü hemen**: iki parça birlikte, 10–20 ms geçişle yeniden başlar. `applySync`'in YouTube eşikleri (0,35 / 0,8 sn) kalkar | İki inceleyici bunda birleşti (ChatGPT ilk önerisini geri çekti) |
| D3 | **Saat** | `getCurrentTime` taklidi | Hedef zaman `getOutputTimestamp()` ile `performance.now` saatine çevrilir, iki parça aynı `start(when, offset)` ile başlar; başlangıç ~1,5 sn ileriye planlanır. `outputLatency` yoksa 0. Saat farkı 5–10 ping örneği, düşük gecikmeliler ağır basar | Web Audio'nun saati YouTube oynatıcısınınkinden farklı |
| D4 | **Bellek** | "Çalmadan önce decode" | **Yalnız çalan şarkı** decode edilir, ötekiler kodlu kalır, biten hemen bırakılır. Decode'a **`buf.slice(0)`** verilir (girdi tamponu decode sırasında ayrılıyor; yoksa parça yeniden çözülemez, başkasına aktarılamaz). Bütçe: şarkı başına en çok 6 dk / 10 MB, oyuncu başına 32 MB kodlu ses | 48 kHz'lik bağlamda iki parça ~144 MB tutuyor (taslaktaki 120 MB'ın üstü) |
| D5 | **Hazırlık durumu** | `hazir {id, yuzde}` | Şarkı × oyuncu başına durum: bekliyor → iniyor → indi → çözüldü → hazır, her aşamadan `hata`. Herkes hazırsa başlar; değilse **20 sn** sonra hazır olanlarla başlar, tek oyuncu odayı kilitleyemez | "İndi" ile "çalmaya hazır" ayrı şeyler |
| D6 | **Geç katılan, kopan** | Yazılmamıştı | Katılan önce oda anlık görüntüsünü alır (sıra, çalan, konum, sunucu saati, sürüm), önce çalan şarkıyı alır, decode bitince o andan katılır. WS kopunca P2P hemen kapanmaz, **60 sn** dönüş süresi. Aktarım kopunca son doğrulanan bloktan sürer. Sayfa yenilenirse bellekteki parçalar gider, durum sıfırlanır | Taslakta eksikti |
| D7 | **Aktarım sırası** | Herkese birden | Aynı anda en çok 2–3 alıcı; önce çalan, sonra sıradaki şarkı. Bütün sıra değil, yalnız çalan + sonraki dağıtılır | Ekleyenin yükleme hızı darboğaz (7 alıcı × 5,8 MB ≈ 41 MB; 5 Mbit/sn'de ~66 sn) |
| D8 | **Şarkı kimliği** | Kaynak dosyanın özeti | Kaynak özetinin yanında sıra satırının kendi kimliği ve parçaların **değişmez manifest**'i (boyut, süre, iki parçanın SHA-256'sı). Alıcı bildirilen boyutu aşan aktarımı keser | Aynı dosya iki kez sıraya girebilir; manifest bütünlüğü sabitler |

## 3. Güvenlik

- **Sinyal:** `from`'u sunucu yazar; `to` aynı odada ve bağlı olmalı; `d.type` yalnız offer / answer / candidate; bağlantı kimliği ve nesli (eski bağlantının iletisi düşer). Boyut **`json.loads`'tan önce** ölçülür, ayrıca aiohttp `max_msg_size` (bugün WS 4 MB öntanımlıyla açılıyor). Oyuncu başına hız sınırı.
- **TURN:** kimlik yalnız `hello` + oyuncu anahtarıyla doğrulanmış oyuncuya, kısa TTL, `Cache-Control: no-store`, üretim kotası. Oyuncu **atılınca** ya da odadan kesin çıkınca kimlik iptal edilir (geçici kopmada değil). Süre aşılırsa `setConfiguration()` ile yenilenir. Uç: `POST https://rtc.live.cloudflare.com/v1/turn/keys/{KEY_ID}/credentials/generate-ice-servers`, iptal `.../credentials/{username}/revoke` (alt ajan, Cloudflare belgesi). Ücretsiz kota ayda 1.000 GB.
- **"IP'mi gizle" seçeneği:** isteyen oyuncu için `iceTransportPolicy: "relay"`. Varsayılan doğrudan bağlantı; IP'nin odadakilere görünmesi aydınlatma metnine yazılır.
- **Sahte parça:** SHA-256 bütünlüğü sağlar, içeriği değil. Kötü niyetli ekleyen yanlış içeriğin doğru özetini yollayabilir. Sunucuda sesin kopyası olmadığı için rapor ve kaldırma aracı burada kanıtsız kalır: **ayrı karar ister** (§5).
- **Sahte "hazır":** sunucu durum geçişlerini denetler.
- **Electron:** `contextIsolation` ve `sandbox` açık, `nodeIntegration` kapalı, dar köprü (Aşama 1'de böyle). Güvenilmeyen ses çözüldüğü için Electron güncel tutulur.

## 4. Adımlar ve bitti sayılma ölçütü

Sıra ChatGPT'nin: **önce mobil oynatıcı.** Gerekçe: iPhone Safari'de iki parça ve mikrofon birlikte kararlı çalışmazsa bütün dağıtım yeniden düşünülür; bunu P2P yazmadan öğrenmek ucuz. Alt ajan önce sinyal + TURN öneriyordu.

| # | Adım | Bitti sayılır |
|---|---|---|
| 2.1 | **Mobil oynatıcı** (`KIO.sesOynatici`, P2P yok, yerel iki AAC). **Ertelendi (2026-12-07): telefon ileride ayrı uygulama** | Gerçek iPhone ve Android'de 10 ardışık şarkı, sarma, vokal aç / kapa, mikrofon kaydı; ekran kilidinden ve uygulama değiştirmeden dönüş; bellek sürekli büyümüyor. AAC'nin baştaki gecikmesi (~48 ms) tıklama sesli parçayla ölçülmüş |
| 2.2 | **Sinyal + TURN** | Doğrudan ve zorunlu TURN bağlantısı kuruluyor; başka oda, sahte `from`, boyut, hız ve iptal sınamaları geçiyor (`test_sinyal.py`). TURN önce taklitle, sonra gerçek hesapla |
| 2.3 | **Dosya aktarımı** | 16 KB blok, SHA-256, geri basınç (üst eşik ~1 MB, alt ~256 KB; `send()` hatası yakalanıyor), iptal, kaldığı yerden sürme; bozuk ve fazla büyük dosya reddediliyor |
| 2.4 | **Oda + sıra** | 8 oyuncuda hazırlık durumları, ön yükleme, sıra değişikliği ve 20 sn zaman aşımı çalışıyor |
| 2.5 | **Eşzamanlama** | Gerçek ses çıkışında cihazlar arası medyan ≤30 ms, P95 ≤80 ms, 4 dk sonunda ek kayma ≤30 ms; kayıt hizalaması (vt0) yeniden ölçülmüş |
| 2.6 | **Alternatif kaynak** | Ekleyen ayrılınca başka oyuncu gönderebiliyor; geç katılan çalan şarkıyı alıyor |
| 2.7 | **Kopma ve güvenlik** | Wi-Fi ↔ mobil veri, sayfa yenileme, ekran kilidi, oyuncu atma, bellek sınırı sınamaları geçiyor |
| 2.8 | **Uçtan uca** | Temiz Windows'ta kurulum, CPU / GPU ayırma, 8 gerçek istemciyle karma ağda 60 dk'lık oda |

Playwright'taki WebKit sınaması gerçek iPhone Safari'nin yerini tutmaz. 2.8'in kurulum kısmı plandaki Aşama 6 ile örtüşüyor.

**Süre:** önceki tahmin (4–6 gün) bu ölçütlerle **6–9 gün**e çıkıyor; en belirsiz kısım 2.1 ve 2.5'in gerçek cihaz denemeleri. Tahmin, ölçülmedi.

## 5. Açık noktalar (karar ister)

1. **Gerçek cihazlar:** ~~2.1 için en az bir iPhone ve bir Android,~~ (2.1 ertelendi, 2026-12-07) 2.8 için 8 istemci (Windows). Kimde ne var?
2. **Cloudflare hesabı:** planda Güven açıyor; 2.2'nin gerçek kısmı buna bağlı. **Açıldı (2026-12-07):** Emircan'ın hesabında Realtime TURN, anahtar oluşturuldu, gerçek kimlik alındı (201, 8 adres). Gizli dosyalar Emircan'ın PC'sinde `~\.kio_turn\`; sunucuya taşınmadı. **Hazırlık (2026-12-07):** `gonder.py --turn-gizli` onları `/opt/karaokeio/turn-gizli/`'ye koyar, `--p2p 1|0` sunucudaki `oyun/.env`'e `KIO_P2P` yazar; compose varsayılanı kapalı. Kontrol listesi `deploy/oyun/README.md` "Canlı P2P açılışı"; gönderim sarı boşluklar (Bekleyen Kararlar 2.5) dolunca → [[KIO Çalıştırma ve Ortam]].
3. **Sahte / uygunsuz şarkı:** sunucuda ses yok, rapor kanıtsız kalıyor. Oylamayla sıradan çıkarma yeterli mi, yoksa raporlayan oyuncunun elindeki parçanın bir kesiti rapora mı eklensin? (Hukuki tarafı [[KIO Ses Modeli ve Hukuki Mantık]] ile birlikte.)
4. **YouTube yolu:** ChatGPT "bayrakla yalnız geliştirme / sınama ortamında kalsın" diyor. Kararlar 8.4 (a) ise siteyi uygulama hazır olana dek aile içinde video sesiyle açık tutuyor. İkisi uzlaştırılmalı. **Karar verildi (2026-12-07, Emircan: "Uygulama gelince kapansın"):** tarayıcı odası uygulama yayınlanana dek açık, sonra kapanır; yerinde "uygulamayı indir" sayfası.
5. **Telif:** ChatGPT'nin uyarısı: P2P ve davetli oda, müzik dağıtımını kendiliğinden hukuken sorunsuz yapmaz. Hukukçu sorularına ([[KIO Herkese Açılış Devri]] B2) eklenmeli.
6. **Atılanın geri girmesi** (kod incelemesi, 2026-12-03): atılan bellekte ve kimliğe göre tutulur; anahtarını silen yeni kimlikle aynı oda koduyla geri girebilir. IP'ye mi, oda kodunu yenilemeye mi bağlanmalı? **Karar verildi (2026-12-07, Emircan: "Kicklenen kişi invite ile girebilsin sadece")**: atma bayraktan bağımsız oda özelliği oldu, kimlik + IP özeti engellenir, oda ömrü boyunca `state.json`'da; atılan yalnız tek kullanımlık davetle girer → aşağıda "Atma ve davet".
7. **Çözülmüş ses bütçeye sayılmıyor** (kod incelemesi, 2026-12-03): `P2P_BUTCE` (64 MB) yalnız kodlu sesi sayar; çözülmüş PCM ayrı: 10 dk stereo ≈ 420 MB (48 kHz, 32 bit float). Masaüstünde katlanılır, telefonda değil. 2.1 (mobil oynatıcı) ile birlikte ele alınacak. **Ertelendi (2026-12-07):** telefon ileride ayrı uygulama; o zaman ele alınır.

## 6. Kaynaklar (alt ajanın verdiği, doğrulama onun)

- Cloudflare TURN kimlik üretimi: https://developers.cloudflare.com/realtime/turn/generate-credentials/ · fiyat: https://developers.cloudflare.com/realtime/pricing/
- Veri kanalı boyutları: https://developer.mozilla.org/en-US/docs/Web/API/WebRTC_API/Using_data_channels · geri basınç: https://developer.mozilla.org/en-US/docs/Web/API/RTCDataChannel/bufferedAmountLowThreshold
- `decodeAudioData` örnekleme hızı: https://developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/decodeAudioData
- Çıkış zamanı: https://developer.mozilla.org/en-US/docs/Web/API/AudioContext/getOutputTimestamp · gecikme: https://developer.mozilla.org/en-US/docs/Web/API/AudioContext/outputLatency
- Safari'de arka plandan dönüş: https://bugs.webkit.org/show_bug.cgi?id=263627, https://bugs.webkit.org/show_bug.cgi?id=291892

Doğrulanamayanlar (alt ajan): Safari iOS ve Android'e özgü veri kanalı hatası; arka planda veri kanalının davranışı; tarayıcıların AAC başlangıç gecikmesini farklı kırpıp kırpmadığı; iPhone sekme bellek sınırı.

## 7. Uygulama durumu

Emircan (2026-12-03, aynen): "mobil sonraki aşamada olsun diğerlerini uygula". 2.1 (mobil oynatıcı) sonraya kaldı; 2.2, 2.3, 2.4 ve 2.5 yerelde kodlandı (2.4 / 2.5 aşağıda). **Commit, push ve gönderim yok** (Güven'in onayı bekleniyor). Her şey sunucuda `KIO_P2P=1` ile açılır; yokken uçlar 404, `rtc` iletisi yok sayılır, WS sınırı aiohttp'nin öntanımlısı: bugünkü site aynı.

### 2.2 Sinyal + TURN (sunucu)

| Dosya | Ne |
|---|---|
| `kio/modes/dublaj/sinyal.py` (yeni) | `{t:"rtc", to, d}` → alıcıya `{t:"rtc", from, d}`. `from`'u sunucu yazar. `to` aynı odada, bağlı, kendisi değil. `d` yeniden kurulur: `type` (offer / answer / candidate), `sdp` (`v=0` ile başlar) ya da `candidate` (bilinen dört alan, aday ≤ 1024 karakter), `bag` (gönderenin bağlantı kimliği, zorunlu), `hedef` (alıcının bilinen bağlantı kimliği). Boyut `json.loads`'tan önce: `{"t":"rtc"` ile başlayıp 16 KB'ı aşan ayrıştırılmadan düşer; `t` sonda olsa da ayrıştırmadan sonra bayt olarak ölçülüp düşer. Oyuncu başına kova (120 ileti, saniyede 30 dolar). Her ihlal sessiz, bağlantı kopmaz |
| `kio/modes/dublaj/turn.py` (yeni) | `GET /dublaj/o/{kod}/turn`, başlıklar `X-Pid` + `X-Anahtar`; yalnız bağlı ve anahtarı tutan oyuncuya (yoksa 403), `Cache-Control: no-store`. Cloudflare `generate-ice-servers` (`ttl` 3600). Gizli dosyalar `KIO_TURN_GIZLI` dizininde `anahtar_kimligi` ve `belirtec` (her istekte okunur, içerik hiçbir yere yazılmaz); taban `KIO_TURN_URL`. Dosya yoksa, Cloudflare hata verirse ya da saatlik üretim kotası (300) dolarsa yalnız STUN (`stun.cloudflare.com:3478`), `turn: false`. Oyuncu başına önbellek (10 dk'dan çok ömrü kaldıysa aynı kimlik) ve dakikada 10 istek (429). İptal (`revoke`): oyuncunun bağlantısı `KIO_P2P_DONUS` (60) sn içinde dönmezse, oda kapanınca (boş kalınca ya da `yonetim/.../kapat`). `birak(kod, pid)` atma için hazır |
| `kio/modes/dublaj/server.py` | `KIO_P2P` bayrağı; WS `max_msg_size` 256 KB (yalnız bayrakla; en büyük oyun iletisi ~30 KB; aşan bağlantıyı aiohttp kapatır); `rtc` iletisi `handle`'dan önce `sinyal.py`'ye; `/o/{kod}/turn`, `/o/{kod}/p2p.js`; kopmada ve oda kapanınca TURN iptali |

**Atma:** odada oyuncu atma özelliği bugün yok. İptal ona `turn.birak` ile bağlanacak (2.7); sınama şimdilik "kopup dönmeyen" ve "oda kapandı" yollarına bakıyor.

### 2.3 Dosya aktarımı (istemci): `kio/modes/dublaj/static/p2p.js` (yeni)

Oda sayfasına henüz bağlanmadı (2.4). `window.KIOP2P`:

| API | Ne |
|---|---|
| `KIOP2P.ag({ben, yolla, iceServers, yalnizRelay, esZaman=3, enCok=10 MB})` | Ağ nesnesi. `yolla(m)` WS'e yazar; `yalnizRelay` → `iceTransportPolicy:"relay"` ("IP'mi gizle") |
| `ag.gelen(m)` | WS'ten gelen `{t:"rtc"}` |
| `KIOP2P.manifest(id, sure, {muzik, vokal})` | Değişmez manifest `{id, sure, parcalar:{muzik:{boyut, sha256}, vokal:{…}}}` |
| `ag.sun(manifest, {muzik, vokal})`, `ag.birak(id)` | Kaynak olarak sun / bırak |
| `ag.al(kaynakPid, manifest, {sure})` → `{muzik, vokal}` (ArrayBuffer) | Hata `e.neden`: `manifest`, `ozet`, `boyut`, `bozuk-blok`, `eksik`, `yok`, `iptal`, `zaman-asimi`, `kapandi` |
| `ag.iptal(id)`, `ag.kapat(pid?)`, `ag.iceGuncelle(iceServers, yalnizRelay)`, `ag.baglan(pid)`, `ag.durum()` | Vazgeç, bağlantıyı kapat, TURN yenile (`setConfiguration`), anlık durum |
| `ag.on('ilerleme' \| 'gonderim' \| 'baglanti' \| 'hata', fn)`, `KIOP2P.turnAl(adres, pid, anahtar)` | Olaylar; TURN ucunu çağırır (olmazsa boş liste) |

- **Bağlantı:** perfect negotiation, iki tarafta aynı `negotiated` kanal (`id:0`, sıralı, güvenilir). ICE `disconnected` 3 sn sürerse ya da `failed` olursa `restartIce`; 10 sn'de düzelmezse bağlantı baştan kurulur. `bag` / `hedef` ile eski bağlantının iletisi düşer; karşı taraf baştan kurunca (yeni `bag`, `hedef` boş, offer) bizimki de yenilenir.
- **Kanal protokolü:** JSON `{k:"iste", no, id, parca, bas}`, `{k:"sirada", no, sira}`, `{k:"yok"}`, `{k:"bitti"}`, `{k:"iptal"}`; ikili ileti 16 384 bayt = 8 bayt başlık (aktarım no, blok no) + 16 376 bayt veri.
- **Gönderen:** geri basınç (`bufferedAmount` 1 MB'ı aşınca `bufferedamountlow`'u, eşik 256 KB, bekler); `send()` hatası aktarımı durdurur; aynı anda en çok `esZaman` (3) alıcı, ötekiler kuyrukta ve sıralarını alır.
- **Alıcı:** parçalar yalnız bellekte (manifestteki boyutta önceden ayrılır). Sıra dışı blok `bozuk-blok`, manifestteki boyutu aşan `boyut`, SHA-256 tutmayan `ozet` ile reddedilir. Kanal kopunca 1 sn sonra yeniden bağlanır ve son alınan bloktan (`bas`) sürer.

### Sınama

| Sınama | Sonuç (2026-12-03, Emircan'ın PC'si) |
|---|---|
| `python tools/test_sinyal.py` (yeni; gerçek sunucu, WS istemcileri, taklit Cloudflare, ~20 sn) | GEÇTİ: bayrak yokken `/turn` ve `/p2p.js` 404, `rtc` iletilmiyor; sahte `from` eziliyor, `d` süzülüyor; başka oda, bilinmeyen, kendine, yanlış `type`, SDP olmayan, kimliksiz, 16 KB üstü (karakter ve bayt) düşüyor, bağlantı açık; hello'suz bağlantı iletemiyor; 300 iletinin 120'si geçiyor; ses deposu boş, ses ucu istenmedi; `/turn` 403 (anahtarsız, yanlış, bilinmeyen, bağlı olmayan), doğru oyuncuya taklit Cloudflare listesi, `no-store`, önbellek, 11. istek 429; Cloudflare 500 ve gizli dosya yokken STUN; 1 sn içinde dönen iptal edilmedi, dönmeyenin ve oda kapanınca kimlik iptal edildi; belirteç ve parola erişim günlüğünde yok |
| `python tools/test_p2p.py [--goster]` (yeni; Playwright, 4 Chromium bağlamı, gerçek WebRTC yerel adayla, ~10 sn + açılış) | GEÇTİ (son 5 koşu; kuyruk adımı ilk biçiminde bir kez KALDI: alıcılar farklı anlarda bağlandığı için hep boş yer vardı, sınama bütün kanalların açılmasını bekleyecek biçimde düzeltildi): 6 MB ~3 sn (13–16 Mbit/sn), iki özet tutuyor; 3 alıcıda (`esZaman=2`) aynı anda 2 gönderim, biri kuyrukta, üçü de tamam, aktarım sürerken `restartIce` bozmadı; önce gönderen sonra alıcı kapatınca son bloktan sürdü; iptalde gönderen durdu; bozuk içerik, sıra dışı blok, büyük parça, 10 MB üstü manifest reddedildi; `yalnizRelay` → `relay`; sinyalde toplam ~11 KB geçti (aktarılan 24 MB); sunucuda ses dosyası ve ses ucu yok |
| Mevcut sınamalar (bayrak kapalı) | GEÇTİ: `test_dublaj.py`, `test_oylama.py` ve `--ws`, `test_sira.py --ws`, `test_dinleme.py --ws`, `test_ceviri.py`, `test_saklama.py`, `test_hukuk.py` |

**Sınanmadı:** gerçek Cloudflare hesabıyla kimlik ve iptal (hesap yok); TURN üzerinden ve zorunlu `relay` ile gerçek bağlantı (2.2'nin "bitti" ölçütünün bu kısmı açık); farklı ağlar, NAT, mobil veri; Firefox, Safari, telefon; Electron penceresi; 8 oyuncu.

**Açık / not:** TURN ve P2P siteye açılmadan önce aydınlatma güncellenir (#34: P2P'de IP'nin odadakilere görünmesi, Cloudflare satırı). **Yapıldı (2026-12-07, metin sürümü 2026-12-07):** gizlilikte P2P, Cloudflare STUN/TURN (m.9 dayanağı sarı boşluk), atma, uygulama ve LRCLIB satırları; koşullarda uygulama, atma. "IP'mi gizle" (`yalnizRelay`) arayüzde yok; metin "şimdilik yok" diyor. `.claude/CLAUDE.md` sınama listesine `test_sinyal.py` ve `test_p2p.py` eklenmesi önerildi (kural dosyası, Güven'e).
**"IP'mi gizle" arayüzde (2026-12-07, Güven'in kararı, yerelde, commit yok):** çark → Bu cihaz, yalnız P2P açıkken; varsayılan Kapalı (`all`), Açık → `relay`, oyun sırasında değişince kurulu bağlantılar baştan; aktarıcı yoksa doğrudan bağlantıya düşülmez, uyarı. Sınama `tools/test_ip_gizle.py`. Gizlilikteki "şimdilik yok" cümlesinin yenisi onay bekliyor.

### 2.4 Oda + sıra (2026-12-03, yerelde, commit yok)

Emircan'ın aynı isteğiyle ("mobil sonraki aşamada olsun diğerlerini uygula"). Bayrak (`KIO_P2P=1`) yokken durum yayınında `p2p` alanı yok, `sarki_ekle` / `hazirlik` yok sayılır, `ses-oynatici.js` 404; YouTube yolu birebir aynı.

| Dosya | Ne |
|---|---|
| `kio/modes/dublaj/sarki.py` (yeni) | P2P şarkı: `sarki_ekle {man:{sure, parcalar:{muzik, vokal:{boyut, sha256}}}, ad, soz, istek}` → ekleyene `{t:"sarki_eklendi", istek, id}`. Kimlik sıra satırının kendisi `p2p-<12 hex>` (D8; YouTube'un 11 karakterlik kimliğiyle karışmaz, `room.current` ve `takes/<id>/` olarak video kimliğinin yerini tutar). Sınır: şarkı ≤ 10 dk, parça ≤ 20 MB, SHA-256 64 hex; hata iletisi `istek`'i taşır. Sıra kuralları `sira.py`'den (kişi başına 3, 👍, yalnız ekleyen çıkarır, oylama; #32). Kaynak: ekleyen, çevrimiçiyse (D1'in kalanı 2.6). **Hazırlık** `{t:"hazirlik", id, durum}`: `bekliyor → iniyor → indi → cozuldu → hazir`, bir basamak ileri; `hata` ve `bekliyor`a her yerden; `cozuldu` / `hazir` yalnız açılan ya da çalan şarkıda (D4); uymayan `{t:"hazirlik_ret", id, durum}` alır. **Açılış:** sıradan açılacak P2P şarkı önce `acilis`'te bekler; çevrimiçi herkes `hazir` olunca ya da `KIO_HAZIR_SURE` (20) sn dolunca hazır olanlarla açılır; açılış `state.json`'a girer (yeniden başlamada süre baştan, bakımda `sure_bak`). **Dağıtım (D7):** yayındaki `p2p.dagit` = açılan (yoksa çalan) + sıranın başı; manifestler yalnız onlar için yayında. Durum yayınında `p2p: {sarkilar: {id: {man, ad, kim, kaynak, soz}}, dagit, hazirlik, acilis: {id, son}, sinir}` |
| `kio/modes/dublaj/sira.py` | Liste satırında `p2p: true`; `_ac` P2P satırı için `sarki.acilis_baslat`; açılış sürerken ⏭ ve "oda boş, ilk şarkı hemen" yolu beklenir |
| `kio/modes/dublaj/server.py` | `Room.p2p`, `acilis`, `hazirlik`; `Room.ac` (açma ortak: `set_video` de kullanır); durumda `video.p2p`, `video.kim`, çalan P2P'de `ses: null`; P2P'de `ses.iste`, `ses_tekrar`, `altyazi_dil` yok, `final` uyarı verir; `take/` ve `oda-altyazi/` P2P kimliğini kabul eder; ortak oynatmada P2P şarkının `play` / `seek`'i `BASLA_ILERI` (1500 ms) ileriye planlanır; kopan oyuncuda açılış yeniden bakılır; `/o/{kod}/ses-oynatici.js` |
| `static/index.html` | Bayrakla `p2p.js` + `ses-oynatici.js` yüklenir, ağ (`KIOP2P.ag`, TURN ucu) kurulur. Ekleyen parçaları sunar (`ag.sun`), ötekiler yalnız dağıtımdakini alır (`ag.al`), sıradan çıkan / biten şarkı bellekten gider; yalnız açılan / çalan şarkı çözülür; durum sunucuya basamak basamak bildirilir (yeniden bağlanınca, sunucu yeniden başlayınca kendiliğinden eşlenir). P2P şarkıda YouTube oynatıcısı kurulmaz: görüntü alanında kapak (ad, ekleyen, o anki ve sonraki söz satırı; söz kaynağı oda altyazısı), açılışta "⏳ Hazırlanıyor · 2/3 hazır · N sn"; sıra kartında YouTube kapağı yerine ♪ ve bu cihazın durumu (⬇ %, ✓). Ses satırında "Şarkı geliyor: %…" / "çözülüyor" / "ekleyen bağlı değil". İndirme'de mp3 düğmesi kapalı (sunucuda ses yok) |
| `kio/party/static/kio-dil.js` | Yalnız yeni Türkçe metnin İngilizcesi (#31) |

**Şarkı ekleme arayüzü (Electron köprüsünün sayfadan beklediği):** `window.kioApp.odayaSarki()` → `Promise<{ ad, sure, soz, muzik: ArrayBuffer, vokal: ArrayBuffer } | null>` (iki parça `.m4a`, `soz` var / yok). Varsa üst çubukta "🎵 Şarkı ekle" çıkar; sayfa manifesti (`KIOP2P.manifest`) kendisi hesaplar. Köprü yazılmadı (sonraki adım). Tarayıcıda sınama kancası: `window.kioSarkiEkle(aynı nesne)` → şarkı kimliği.

### 2.5 Eşzamanlama (2026-12-03, yerelde, commit yok)

| Dosya | Ne |
|---|---|
| `kio/modes/dublaj/static/ses-oynatici.js` (yeni, `window.KIOSesOynatici`) | Web Audio üstünde, `index.html`'in `player`'dan kullandığı YouTube arayüzü: `getCurrentTime`, `seekTo`, `playVideo`, `pauseVideo`, `getPlayerState` (−1 / 0 / 1 / 2 / 3 = başlamak üzere), `getDuration`; `mute` vb. boş. `yukle(id, {muzik, vokal})` kopyayı çözer (`buf.slice(0)`, D4), `bosalt()`. İki parça aynı `start(when, off)`; düğümler `gm` (müzik), `gv` (vokal) → `out`. Saat: duyulan bağlam zamanı `getOutputTimestamp()` ile `performance.now()`'a, yoksa `currentTime − outputLatency`. `planla(konum, perf)`; `esle(hedef, baslaPerf)`: D2 eşikleri (≤30 ms dokunma, 30–50 izle, 50 üstü 3 ardışık ölçüm ya da 150 üstü hemen; iki parça 15 ms geçişle yeniden başlar; `playbackRate` yok); henüz duyulmayan başlangıç sessizce yeniden planlanır |
| `static/index.html` | P2P şarkıda `player` ses oynatıcı; ortak oynatmada `applySync` yerine `p2pSync` (250 ms'de bir ölçüm; YouTube'da 0,35 / 0,8 sn eşikleri aynen). Oynat / sar sunucunun planladığı ana göre (iyimser yerel başlatma yok). Müzik / vokal / çıkış düzeyleri ve vokal kapısı ayrı sesle ortak `kapilar()` (eski `stemTick`'ten ayrıldı, davranış aynı) üstünden oynatıcının düğümlerine; kayıtlar aynı bağlamda oynatıcının işlenen konumuna (`renderKonum`) göre planlanır, P2P'de 30 ms'den çok kayan kayıt yeniden başlar (YouTube'da 150 ms). Kayıt `vt0`'ı oynatıcının duyulan konumu (`getCurrentTime`) |

### Sınama (2.4 + 2.5)

| Sınama | Sonuç (2026-12-03, Emircan'ın PC'si) |
|---|---|
| `python tools/test_p2p_oda.py [--goster]` (yeni; yerel sunucu `KIO_P2P=1`, `KIO_HAZIR_SURE=4`; 3 gerçek oda sayfası + 1 "hileci" WS istemcisi; ffmpeg'le 40 sn sahte müzik 128k stereo + vokal 64k mono AAC; YouTube istekleri engelli; ~40 sn) | GEÇTİ: boş odada ilk şarkı açılışa girdi, üç oyuncu `iniyor → indi → cozuldu → hazir`, 0,3–0,4 sn'de (süre dolmadan) açıldı; kapak var, YouTube oynatıcısı ve kapak resmi isteği yok. Hype'ta ortak oynatma: üç oynatıcının aynı mutlak andaki konum farkı başlangıçta 0,1–0,5 ms, ~20 sn sonra 0,2–0,5 ms, hedeften ≤ 1 ms, kendiliğinden yeniden başlatma yok (`getOutputTimestamp` var). Yapay kayma: 20 ms'de dokunulmadı, 70 ms'de 0,6–0,76 sn'de (3 ölçüm), 200 ms'de ~0,22 sn'de yeniden başladı, sonra fark < 1 ms. Kayıt (vt0 2 sn) 2–6 sn'de üç sayfada çaldı, vokal orada kısıldı, sonra açıldı; odanın müzik düzeyi (%50) oynatıcıya geçti; duraklatınca üçü aynı konumda. Sıranın başı önceden alındı (`indi`, çözülmedi, çalan çözülü), sıradaki ikinci dağıtılmadı; 👍 ile baş değişince eskisi bırakıldı (ekleyende kaldı), yenisi alındı. Reddedilenler: `bekliyor → hazir`, sıradakinde `cozuldu`, çalanda `indi`'siz `cozuldu`, açılandaki sahte `hazir`; 10 dk, 20 MB, bozuk manifest, başkasının şarkısını çıkarma, dördüncü şarkı. ⏭'de hazır olmayan (hileci) varken 4,0 sn sonra hazır olanlarla açıldı ("1 kişi hazır değildi"); biten şarkı bellekten gitti, sıranın yeni başı yeniden alındı. Sunucuda ses dosyası ve ses ucu yok. Bayrak kapalı: durumda `p2p` yok, `ses-oynatici.js` 404, `sarki_ekle` yok sayıldı |
| `python tools/test_dublaj.py` (bayrak kapalı) | **Kararsız:** 5 koşunun 1'i GEÇTİ, 4'ü Çekim'deki YouTube sarma / oynatma beklemesinde (`miks_final`, satır 387 ve 730) KALDI. Aynı sınama değişikliksiz `HEAD`'in kopyasında da 2 / 2 aynı adımda (satır 387) KALDI: sorun gerçek YouTube gömmesinde / ortamda, bu değişiklikte değil. Değişikliğin dokunduğu adımlar (ayrı ses, miks, kayıt, sıra, altyazı) GEÇEN koşuda geçti |
| Öteki mevcut sınamalar (bayrak kapalı) ve 2.2 / 2.3 | GEÇTİ: `test_oylama.py` ve `--ws`, `test_sira.py` ve `--ws`, `test_dinleme.py --ws`, `test_ceviri.py`, `test_saklama.py`, `test_hukuk.py`, `test_sinyal.py`, `test_p2p.py`; `node --check` (sayfa betiği, `ses-oynatici.js`, `kio-dil.js`) |

**Sınanmadı / doğrulanmadı:**
- **Gerçek ses çıkışında cihazlar arası fark (2.5'in "bitti" ölçütü: medyan ≤ 30 ms, P95 ≤ 80 ms, 4 dk'da ek kayma ≤ 30 ms) doğrulanmadı.** Sınamadaki < 1 ms, aynı makinede aynı saat ve aynı ses aygıtıyla oynatıcıların kendi hesabıdır; farklı cihazların saat farkı (ping kestirimi), ses kartı saat kayması ve AAC baştaki gecikmesinin tarayıcılar arası farkı ölçülmedi. Ölçmek için iki cihazın sesini tek mikrofonla kaydetmek gerekir.
- Kayıt hizalaması (vt0) gerçek mikrofon ve hoparlörle yeniden ölçülmedi.
- 8 oyuncu (2.4'ün ölçütü): sınama 3 sayfa + 1 WS istemcisiyle.
- Telefon, Safari, Firefox, Electron penceresi; TURN / farklı ağ; 4 dk'lık şarkı.

**Bilinen sorunlar / sonraki adımlara kalan:**
- Ekleyen sayfayı yenilerse parçaları gider; sunamaz (yeniden sunma köprüyle, alternatif kaynak 2.6). Ekleyen açılış sırasında çıkarsa şarkı süre dolunca sessiz açılır ("ekleyen bağlı değil").
- Sözler P2P gitmez, oda sunucusuna metin olarak gider (**2026-12-25'ten beri şarkıyla birlikte**): ekleyen `POST altyazi/<pid>?sarki=<sid>` ile yollar (yalnız ekleyen, en çok 1 MB, `A.dogrula`), odanın altyazısı olur, oda kapanınca silinir. Çevirisi yok, dil seçimi bu şarkılarda gizli.
- ~~Final mp3, "Birlikte dinle" ve "Dublajı indir" P2P şarkıda yok~~ → **yapıldı (2026-12-07, aşağıda "P2P final")**.
- YouTube'un `iframe_api` betiği sayfa açılışında yine istenir (bayrak açıkken de; oynatıcı kurulmaz). YouTube'suz sürümde kalkacak.
- Manifest sınırı görevdeki gibi parça başına 20 MB; D4'teki şarkı başına 10 MB bütçesiyle çelişiyor. Sayfa, sunucunun kabul ettiğini reddetmesin diye `p2p.js`'e `enCok = 2 × 20 MB` veriyor. Hangisi esas, karar ister. **Karar (2026-12-07, Emircan: "uygun gördüğün gibi"):** 20 MB ve 10 dk esas, aynen kaldı.
- `hazirlik` iletisi her geçişte durum yayınlar; oyuncu başına hız sınırı yok (öteki oda iletileri gibi).

### Uygulama köprüsü (2026-12-03, yerelde, commit yok)

Emircan'ın aynı isteğiyle. Yalnız `app/` ve `tools/test_uygulama.py` değişti; oda sayfası (`index.html`) olduğu gibi, köprüyü 2.4'teki arayüzle buluyor.

| Dosya | Ne |
|---|---|
| `app/oda.js` (yeni) | **Oda penceresi:** ayırıcıdaki "🎤 Odaya katıl / Oda kur" siteyi (`<köken>/dublaj/`) ayrı pencerede açar; oturum ayrı (`persist:oda`): `kio://` orada yok, site kütüphane dosyalarına adresle ulaşamaz. **İzinli köken:** `https://karaoke.vmnotebook.cloud`, ayrıca `KIO_SITE` (geliştirmede her adres; paketli uygulamada yalnız `127.0.0.1` / `localhost`). Başka kökene geçiş (`will-navigate`, `will-redirect`) engellenir, `https` bağlantıları sistem tarayıcısında açılır, yeni pencere yok, `webview` yok. İzinler: mikrofon ve pano yalnız izinli kökende, tam ekran her yerde (YouTube gömmesi), ötekiler (bildirim, konum…) kapalı. **Seçim penceresi** (`kio://app/arayuz/sec.html`, oda penceresine bağlı, kipli): kütüphane listesi, "Yeni dosya seç" (dosya penceresi → ayırma sırasına), ayrılmakta olan şarkı seçilirse ayırma bitince kendiliğinden gönderilir, 10 dk'dan uzun seçilemez, "Vazgeç" / pencereyi kapatma → `null`. Ana süreç her çağrıda göndereni denetler (oda penceresinin ana çerçevesi + izinli köken; YouTube çerçevesi sayılmaz); seçim kanalları yalnız seçim penceresinden, ayırıcı kanalları yalnız ayırıcıdan |
| `app/preload-oda.js` (yeni) | Köprü yalnız izinli kökende (`location.origin`, ana sürecin verdiği listeyle; ikinci kat). `window.kioApp`: **`odayaSarki()`** → `Promise<{ ad, sure, soz, muzik: ArrayBuffer, vokal: ArrayBuffer } \| null>` (`ad` = "Sanatçı - Ad"; `soz` = `{ kaynak, satirlar: [{ s, e, t, o? }] }` ya da `null`; parçalar kütüphanedeki `muzik.m4a` / `vokal.m4a`'nın birebir içeriği, ≤ 20 MB) ve **`surum()`** → `{ uygulama, kopru: 1 }`. Sayfa şarkı kimliği, dosya adı ya da yol veremez ve görmez |
| `app/preload-sec.js`, `app/arayuz/sec.html`, `sec.js`, `sec.css` (yeni) | Seçim penceresinin köprüsü (`kioSec`: liste, dosya seç, tamam, vazgeç) ve ekranı |
| `app/main.js`, `preload.js`, `arayuz/ayirici.*`, `package.json` | `odaAc`, düğme, ayırıcı kanallarında gönderen denetimi, sınamada ayrı profil (`KIO_TEST_VERI`), yeni dosyalar pakette |

| Sınama | Sonuç (2026-12-03, Emircan'ın PC'si) |
|---|---|
| `python tools/test_uygulama.py --oda` (yeni `app/test/oda.test.js`; yerel sunucu `KIO_P2P=1`, sahte kütüphane, Electron + Playwright Chromium alıcı, ~40 sn) | GEÇTİ (son 6 koşu; ilk 6 koşunun 4'ü KALDI: 3'ünde seçim penceresi tıklamadan hemen sonra kapandığı için Playwright "sayfa kapandı" dedi, sınama düzeltildi; 1'inde Electron'daki oda sayfası 20 sn içinde hazır olmadı, nedeni bulunamadı, yinelenmedi): düğme siteyi açıyor; izinli kökende köprü yalnız `odayaSarki`, `surum`; sayfada Node yok, `kio://` ulaşılamıyor, bildirim izni yok; seçim penceresinde 10 dk'lık şarkı kapalı, vazgeçince `null`; hazır şarkıda iki `ArrayBuffer`, boyut ve SHA-256 dosyayla aynı, ad / süre / 3 söz satırı, dönen veride yol, klasör, kimlik, kaynak dosya adı yok; ayrılmakta olan şarkı bekletildi, gerçek ayırmadan sonra ~4,5 sn'de geldi; "🎵 Şarkı ekle" → seçim → sıraya girdi, tarayıcıdaki oyuncu P2P ile aldı (~2 sn, özet doğrulandı), şarkı odada açıldı; tarayıcıda köprü ve düğme yok; izinsiz kökene (`localhost`) geçiş engellendi, o kökende açılan sayfada `kioApp` yok; sunucuda ses dosyası ve ses ucu yok |
| `python tools/test_uygulama.py --arayuz --oda` (uç, sözler, ayırıcı ekranı, köprü; `KIO_APP_PY` = `C:\venvs\karaokeio`, CUDA) | GEÇTİ: 93 madde, 0 hata |

**Sınanmadı:** gerçek siteyle (`https://karaoke.vmnotebook.cloud`, bayrak sunucuda kapalı); paketli uygulama (`dist/`, yeni dosyalar `package.json`'a eklendi, derlenmedi); dosya penceresiyle seçim (sınama kancayla); mikrofon izni ve kayıt uygulama penceresinde; seçim penceresinin görünür hâli yalnız ekran görüntüsüyle.

**Bilinen / sayfa tarafına kalan (Güven'e):**
- (Çözüldü, 2026-12-25) Köprünün verdiği sözler odada görünmüyordu ("Sözler yok"); artık `p2pSozYolla` odaya yolluyor.
- Ekleyen oda sayfasını yenilerse parçalar gider; köprüde yeniden sunma (`kioApp.yenidenSun(id)` gibi) yok, çünkü sayfa kütüphane kimliğini bilmiyor. 2.6 ile birlikte karar ister.
- Köprü 20 MB'a kadar parça veriyor (sunucunun sınırı); D4'ün 10 MB bütçesi kararı bekliyor. **Kapandı (2026-12-07):** 20 MB kaldı.

### 2.6 Alternatif kaynak, 2.7 Kopma ve güvenlik (2026-12-03, yerelde, commit yok)

Emircan'ın aynı isteğiyle. Hepsi `KIO_P2P=1` arkasında; bayrak yokken yeni iletiler yok sayılır, atma ucu 404, sayfa davranışı aynı.

| Dosya | Ne |
|---|---|
| `kio/modes/dublaj/sarki.py` | **canServe** (`Room.sunar`: şarkı → verebilen → an): ekleyen eklerken girer; öteki oyuncu `{t:"sunabilir", id, evet}` der (iki parça doğrulanmış ve bellekte), yalnız dağıtımdaki şarkıda ve hazırlığı `indi` / `cozuldu` / `hazir` iken kabul (sahte "evet" yok sayılır); bırakınca `evet:false`. **Kaynak seçimi** (`kaynak()`, durumda `sarkilar[id].kaynak`, `Room.kaynaklar`'da kalır): bağlı ekleyen → bağlı masaüstü (önce seçili olan, sonra en önce verebilir olan) → WS'i kısa kopmuş seçili olan → bağlı telefon (son çare) → dönüş süresindeki herhangi biri → yok. Telefon olduğunu sayfa `{t:"p2p_merhaba", sayfa, mobil}` ile bildirir. **Verebileni kalmayan** sıradaki şarkı düşer (oylaması kapanır), açılmayı bekleyen açılmaz; sohbete `♪ "Ad" sıradan düştü: şarkıyı verebilecek kimse kalmadı.` Çalan şarkı kalır. **Kopma:** WS kopunca kaynaklık düşmez; `KIO_P2P_DONUS` (60) sn içinde dönmezse oyuncu gitmiş sayılır: verebildikleri ve hazırlığı silinir, herkese `{t:"p2p_birak", pid}`. **Sayfa yenileme:** `p2p_merhaba`'daki `sayfa` (sayfa yüklenişinin rasgele kimliği) değiştiyse hazırlığı ve verebildikleri sıfırlanır (ekleyen yenilediyse kaynak başkasına geçer). **Atma:** `at()`: WS `4003` koduyla kapanır, aynı kimlik + anahtarla `hello` reddedilir (`Bu odadan çıkarıldın.`; bellekte), sohbete satır, `p2p_birak` (`atildi: true`). Atılanın şarkıları öteki gidenlerinki gibi: başka verebilen varsa kalır. Durumda `p2p.saat` (sunucu ms; geç katılan ping'e dek bununla) |
| `kio/modes/dublaj/server.py` | `Room.sunar`, `kaynaklar`, `p2p_oy`, `atilan`; kopmada `sarki.koptu` (yayından önce, kaynak seçimi kopuşu bilsin); `hello`'da atılan reddi; **`POST /dublaj/yonetim/oda/{kod}/at/{pid}`** (yönetim belirteci; yalnız bayrakla): `sarki.at` + `turn.birak` (TURN kimliği hemen iptal). Odada oyuncu atma özelliği yoktu, oylamada da yok: kurala uygun en küçük yol yönetim ucu (bildirim üzerine içerik kaldırma uçlarının yanında) |
| `static/p2p.js` | `ag.kaynakDegis(id, pid)`: yarım parça kaldığı bloktan yeni kaynaktan sürer (eskiye `iptal`, aktarım no sıfırlanır, eski artıklar düşer; parça bitince SHA-256 yine denetlenir). `ag.kapat(pid, true)` + `ag.engel`: gitmiş / atılmış oyuncuyla bağlantı kapanır, `serbest(pid)`'e dek yenisi kurulmaz, sinyali yok sayılır. `ag.gecikme` (yalnız sınama: blok başına bekleme) |
| `static/index.html` | Her bağlanışta `p2p_merhaba`; elindeki her şarkı için `sunabilir` (hazırlıktan sonra), bırakınca `evet:false`. Alınan şarkı dağıtımdayken, çalarken ya da **ekleyeni bağlı olmayan sıradaki şarkıysa** tutulur ve sunulur. Kaynak değişince süren alım `kaynakDegis` ile sürer. **Önce çalan / açılan** alınır, sıranın başı ondan sonra (geç katılan; çözünce ortak konumdan katılır). **Bellek bütçesi** `P2P_BUTCE` 64 MB (alınan + eklenen kodlu ses): aşacak şarkı için önce tutulan yetim şarkılar bırakılır, yetmezse alınmaz (durum `hata`, neden `bellek`, 5 sn sonra yeniden bakılır, bir kez uyarı), ekleme reddedilir. `p2p_birak` → o oyuncuyla P2P kapanır; dönerse (çevrimiçi görünür, atılmadıysa) serbest. WS `4003` ile kapanınca yeniden bağlanmaz, parçalar bırakılır; oda yoksa (kapandı) parçalar bırakılıp çıkılır. Sınama kancaları `kioSinama.yavas / butce / wsKopar / ws / baglan`, `kioDebug().p2p.gunluk` |
| `kio/party/static/kio-dil.js` | Yalnız yeni metinlerin İngilizcesi (#31) |

| Sınama | Sonuç (2026-12-03, Emircan'ın PC'si) |
|---|---|
| `python tools/test_p2p_kaynak.py [--goster]` (yeni; yerel sunucu port 8595, `KIO_P2P_DONUS=3`, taklit Cloudflare; 4 oda sayfası, biri Android kimliğiyle; 120 sn sahte AAC; aktarım sınamada yavaşlatılır; ~40 sn) | GEÇTİ (son 3 koşu; önceki koşular sınamanın kendi hatalarında KALDI ve bir sunucu hatası buldu: kopan oyuncunun yayını kopuş kaydedilmeden gidiyordu, kaynak kısa WS kopmasında telefona geçiyordu, düzeltildi). Geç katılan (Ayşe) önce çalanı sonra sıranın başını aldı, çözünce ortak konumdan katıldı (hedefe ≤ 0,1 ms). Ekleyen (Ali) Can'ın aktarımı %16'dayken sayfayı kapattı: kaynak Ayşe'ye geçti (S1'i ondan önce almış telefon Tel'e değil), aktarım müziğin 28. bloğundan sürdü, ~5 sn'de bitti, özet tuttu, Can ortak konumdan katıldı. 3 sn sonra yalnız Ali'de olan S3 sıradan düştü (sohbete satır), dağıtılmış S2 kaldı, herkese `p2p_birak`. Ayşe'nin WS'i aktarım sürerken kapandı, ~1,5 sn'de döndü: aynı P2P bağlantısı, kaynak hep Ayşe. Ayşe sayfayı yeniledi: sunucuda hazırlığı silindi, eklediği S4'ün ve çalan S1'in kaynağı Can oldu, S1'i Can'dan yeniden aldı; ekleyeni gitmiş S2 Can ve Tel'de kaldı. S4 aktarım sürerken sıradan çıkarıldı: iki uçta 0,1 sn'de durdu, herkesin belleğinden gitti. Bütçe yalnız S1'e yetecek kadar: sıranın başı S2 alınmadı (`bellek`, sunucuda `hata`), ekleme reddedildi; bütçe açılınca alındı. Tel atıldı: taklit Cloudflare'de kimliği iptal, Ayşe ve Can onunla bağlantıyı kapattı (`engel`), Tel'in sayfası yeniden bağlanmadı, parçaları gitti, aynı kimlik + anahtarla `hello` reddedildi. Oda kapatıldı: sayfalar çıktı, kalan iki kimlik iptal. Bayrak kapalı: atma ucu 404 |
| Mevcut sınamalar | GEÇTİ (bayrak kapalı): `test_sinyal`, `test_p2p`, `test_p2p_oda`, `test_oylama` ve `--ws`, `test_sira --ws`, `test_dinleme --ws`, `test_ceviri`, `test_saklama`, `test_hukuk`; `node --check` (sayfa betiği, `p2p.js`, `kio-dil.js`). **`test_dublaj` kararsız, bu değişiklikle ilişkisi görülmedi:** çalışma ağacında 7 koşunun 7'si KALDI (YouTube sarma beklemesi satır 387 / 730, "kenarda imleç ↔" satır 872, "boş oda kapanmadı" satır 237); bu oturumun değişikliği geri alınmış kopya 5'te 2 GEÇTİ, `HEAD` kopyası 4'te 3 GEÇTİ. Aynı anda sırayla koşulan son 4 koşuda (şimdiki / öncesi dönüşümlü) ikisi de 2'de 2 KALDI, aynı türden adımlarda. Bayrak kapalıyken bu değişikliğin sayfada çalışan kısmı yalnız WS kapanışı (oda yoksa parçaları bırakma, `4003`); öteki adımlara dokunmuyor. Makinede aynı anda öteki ajanın uygulama sınamaları koşuyordu |

**Sınanmadı / doğrulanmadı:** gerçek telefon (telefon yalnız kullanıcı aracısı ile taklit), gerçek Wi-Fi ↔ mobil veri geçişi ve ekran kilidi (2.7'nin "bitti" ölçütünün bu kısmı açık; sınamada WS sayfadan kapatıldı), TURN üzerinden aktarım ve gerçek Cloudflare iptali, farklı ağlar, 8 oyuncu, Electron penceresi, 4 dk'dan uzun şarkı ve bütçenin gerçek bellek kullanımına denk gelişi.

**Bilinen / karar isteyen:**
- **Telefon kaynağı:** "telefonlar varsayılan kaynak olmaz" son çare olarak yorumlandı (masaüstü verebilen yoksa telefon verir; yoksa şarkı düşerdi). Hiç kaynak olmasın denirse `kaynak()`'tan bir satır. **Ertelendi (2026-12-07):** telefon ileride ayrı uygulama; kod olduğu gibi duruyor.
- **Bütçe:** 64 MB, D4'ün 32 MB'ı değil (sunucu şarkı başına 2 × 20 MB kabul ediyor; 32 MB'la üç şarkılık ekleyen sınıra takılırdı). §7'deki 10 / 20 MB kararıyla birlikte verilmeli. **Karar (2026-12-07):** 64 MB kaldı.
- **Atma** ~~yalnız yönetim ucuyla; atılan bellekte tutulur ve anahtarını silen yeni kimlikle girebilir~~ → 2026-12-07'de değişti, aşağıda "Atma ve davet". Atılanın sıradaki şarkıları başka verebilen varsa kalır.
- **Sunucu yeniden başlayınca** verebilenler bilgisi (bellekte) boştur; sayfalar yeniden bağlanınca `sunabilir`'i yeniden yollar, ama o arada biri şarkı bırakırsa ekleyeni henüz dönmemiş şarkı düşebilir.
- Kaynak bütün alıcılar için şarkı başına tek (D1: bir aktarım tek kaynaktan); verebilenler arasında yük paylaşımı yok.
- Ekleyen sayfayı yenilerse kendi şarkısını başkasından geri alır (köprüde yeniden sunma yok); kimse yoksa şarkı düşer.

### Kod incelemesi düzeltmeleri (2026-12-03, yerelde, commit yok)

Emircan'ın aynı isteğiyle; bir kod incelemesinin bulguları. Hepsi `KIO_P2P=1` arkasında; bayrak kapalıyken davranış aynı (yalnız NaN / sonsuz artık hiçbir yoldan JSON'a yazılmaz, aşağıda).

| # | Bulgu | Düzeltme |
|---|---|---|
| 1 (yüksek) | `manifest()` NaN / Infinity süreyi geçiriyordu (`NaN <= 0` yanlış); Python `json.loads` kabul eder, durum yayını tarayıcıda her iletide `JSON.parse` hatası verir, `state.json`'a da yazılırdı | `sarki._sayi` sonlu sayı ister (`math.isfinite`), yuvarlamadan sonra `0 < sure <= 600`. Savunma: `server.json_yaz` (yayın, ilk durum, `Room.save`) `allow_nan=False`; yine de NaN sızarsa o değer `null` yazılır, yayın kesilmez |
| 2 | Bayrak kapatılınca kalıcı P2P veri (açılış, sıradaki P2P satır, çalan P2P şarkı) odayı kilitliyordu: YouTube linki sıraya giriyor ama hiç açılmıyordu | `Room._load` bayrak kapalıyken `_p2p_at`: açılış, `p2p-` satırları ve çalan P2P şarkı düşer, `calan_kim` boşalır, kaydedilir. Bölümleri ve kayıtları `videos`'ta kalır. `sira.py` değişmedi (temizlik yüklemede) |
| 3 | `sinyal.ilet`'te kapanan hedefe `send_str` istisnası göndericinin WS'ini düşürüyordu | Yakalanır (`ConnectionError`, `RuntimeError`), ileti düşmüş sayılır |
| 4 | TURN kimlik üretimini tek kişi her yeni oyuncu kimliğiyle genel kotaya (saatte 300) dek tüketebiliyordu | Ek kota: IP başına saatte 30 (`KIO_TURN_IP_SAATTE`), oda başına saatte 40 (`KIO_TURN_ODA_SAATTE`). Gerekçe: bir evden 8 kişi × saatlik yenileme + yeniden girişler; odada en çok 8 oyuncu, gelip gidenlerle. Önbellekten verilen sayılmaz. Aşılınca hata değil STUN listesi |
| 5 | `Turn.istek` (dakikalık sınır kaydı) hiç temizlenmiyordu | Oda kapanınca ve dönüş süresinde dönmeyende (kimliği olmasa da) silinir |
| 6 | `sarki_ekle`, `hazirlik`, `sunabilir`, `p2p_merhaba` hız sınırsızdı, her biri odaya yayın tetikliyordu (`p2p_merhaba` değişiklik yokken de; `bekliyor` ↔ `hata` sonsuz) | Ayrı kova: oyuncu başına anlık 60, saniyede 10 (`sinyal.izin_sarki`); taşan sessizce düşer. Sayfa düşeni yeniden yollamadığı için sınır geniş (bir eşlemede en çok ~12 ileti). Değişiklik getirmeyen `p2p_merhaba` yayınlamaz |
| 7a | Atmada `p2p_birak`'ta `atildi` yoktu (sayfadaki `P2P.atilan` hiç dolmuyordu) | `ayrildi(..., atildi=True)` |
| 7b | "Bellek dolu" yazısı ölü kod | Sıra düzeldi: `bellek` önce |
| 7c | Bütün baytı gelmiş parçanın `bitti`'si kaybolursa yeniden istek son bloğu tekrar getiriyordu (boyut 16 KB katı değilse `bozuk-blok`) | `p2p.js _iste`: parça tamsa istemeden özet denetimine geçer |
| 7d | Kütüphane yüklenemezse her durum iletisinde yeniden deniyor, uyarı yineleniyordu | Tek uyarı; yeniden deneme 2, 4, 8 … en çok 60 sn arayla |
| 7e | `window.kioSinama` / `kioSarkiEkle` her sayfada | Yalnız sunucu `KIO_P2P_SINAMA=1` ile açıldıysa (durumda `p2p.sinama`). Sınamaların ortak `Sunucu`'su (`tools/test_sinyal.py`) bunu açar; `app/` değişmedi |
| 7f | Oda kapanınca kopma / açılış zamanlayıcıları sürüyor, silinmiş klasöre `save` deniyordu | `Room.p2p_gorev`; oda kapanınca (bakım ya da yönetim) `sarki.kapandi` iptal eder |

Yapılmayan (karar bekliyor, §5 madde 6 ve 7): atılanın yeni kimlikle geri girmesi, çözülmüş sesin bütçeye sayılmaması.

Yeni sınamalar: `test_sinyal.py` (birim: kapanan hedef, şarkı kovası, istek temizliği, zamanlayıcı iptali; sunucuyla üretim kotası: oda başına ve IP başına aşımda STUN, önbellek sayılmaz). `test_p2p_oda.py` (ham WS ile süre `NaN` / `Infinity` / `-Infinity` / `1e999` reddi; aynı `p2p_merhaba` yayınsız; 300 `hazirlik` iletisinden ~60'ı yayına döner, bağlantı açık; bayrak açıkken P2P veriyle iki oda, bayrak kapalı yeniden başlayınca iki odada YouTube linki açılır, `state.json`'da P2P kalmaz; `KIO_P2P_SINAMA` yokken sayfada kanca yok).

**Sonuç (2026-12-03, Emircan'ın PC'si, sırayla):** GEÇTİ: `test_p2p_kaynak` (manifest son düzeltmesinden sonra bir kez daha), `test_sinyal`, `test_p2p`, `test_p2p_oda`, `test_oylama --ws`, `test_sira --ws`, `test_dinleme --ws`, `test_ceviri`, `test_saklama`, `test_hukuk`, `test_dublaj` (bir koşu). `test_uygulama --arayuz --oda`: oda kısmı her koşuda GEÇTİ; `arayuz.test.js`'in yerel çalar adımı bir koşuda KALDI, sonraki koşu tamamen GEÇTİ (93 madde). `test_hesap` atlandı (`argon2` yok).

**Sınanmadı:** 3 gerçek kapanan bağlantıyla (birimde taklit WS), 7c (bitti iletisinin kaybı tarayıcıda üretilmedi), 7d (betik yüklenemeyen sayfa), 7f yalnız birimde.

### Atma ve davet (2026-12-07, bayraktan bağımsız)

Emircan (aynen): "Kicklenen kişi invite ile girebilsin sadece". Tasarım onayı: "düşündüğün gibi". Kod `kio/modes/dublaj/atma.py` (yeni).

| Konu | Davranış |
|---|---|
| Kim atar | **Oda sahibi** (odaya ilk giren; oda kurulunca kuran hemen girer; eski kayıtta oyuncu listesindeki ilk kişi; durumda `sahip`) oyuncu menüsünden "🚪 Odadan at" (iki adımlı onay) → WS `{t:"at", pid}`. **Yönetim** `POST /dublaj/yonetim/oda/{kod}/at/{pid}` (artık bayrak gerekmez). Sahip kendini atamaz; sahip atılırsa sahiplik bağlı en eski oyuncuya geçer |
| Engel | Kimlik (`pid`) ve son bilinen IP'nin özeti. Özet: HMAC-SHA256(sunucu tuzu, `<oda kodu>|<IP>`), 32 hex; tuz `KIO_ATMA_TUZ` ya da `_dublaj/atma_tuz` (oda klasöründe değil). Düz IP diske yazılmaz; oyuncu → IP özeti yalnız bellekte. Engel `state.json` `engel` alanında, oda kapanınca klasörle silinir |
| Kim giremez | Atılan kimlik (hangi IP'den olursa olsun); odaya ilk kez giren yeni kimlik atılmış IP'den. Aynı IP'den daha önce girmiş, atılmamış oyuncu döner (aynı evden ötekiler cezalanmaz). Ret: `{t:"error", text:"Bu odadan çıkarıldın; yalnız davetle girebilirsin.", atildi:true}` + WS 4003 |
| Davet | Sahip çark → Oda → "🎟️ Davet bağlantısı" → WS `{t:"davet"}` → `{t:"davet", davet, son}`; yönetim `POST /dublaj/yonetim/oda/{kod}/davet` → `{davet, son, yol}`. Bağlantı `/dublaj/o/<KOD>/?davet=<belirteç>`, tek kullanımlık, 24 saat (`KIO_DAVET_SURE`), odada en çok 20 geçerli; diskte yalnız belirtecin SHA-256'sı. Yalnız engelli girişte harcanır; davetle girenin kimlik ve IP engeli kalkar. Sayfa davetle girince `?davet`'i adresten siler. Kısa / küçük harfli kodla gelen davet bağlantısı yönlendirmede korunur |
| Sayfa | Atılan ya da engelli: giriş kartına döner, kalıcı kırmızı yazı, yeniden bağlanmaz. P2P'de ayrıca `sarki.ayrildi(atildi)` + `turn.birak` (eski `sarki.at` kalktı) |

**Sınama:** yeni `tools/test_atma.py` (ağ gerekmez; `--arayuz` Playwright). Sonuç [[KIO Test ve Doğrulama]].

**Bilinen sınır:** yeni kimlik + yeni IP (ör. mobil veriye geçip anahtarı silen) yine girer; IP özeti yalnız atılanın o odadaki son bağlantısının. Gizlilik metnine "atılanın IP özeti oda ömrü boyunca" satırı eklenecek (hukuk metni; sarı boşluk eklenmedi, #34).

### P2P final: Dublajı indir (mp3) ve Birlikte dinle (2026-12-07, yerelde, commit yok)

**Karar (Güven, aynen):** "WAV olarak değil, MP3 olarak indirirsin. Sonuçta host olan kişi aslında torrent mantığında asıl kişi oluyor, yayını yapan ve sunucu sahibi oluyor. Yani o işlesin, o göndersin. Birlikte dinle kısmında da zaten otomatikman aynı engele takıldığımız için önceki cevabım bunda çözüyor olması lazım. Çünkü indirebilmek için öncelikle bir dosyanın hazırlanmış olması lazım." → final'i **oda sahibinin tarayıcısı** üretir, **P2P ile** odaya gönderir; **sunucuya yüklenmez**.

| Parça | Dosya | Ne yapar |
|---|---|---|
| İstek | `server.py` `final_p2p_iste` | P2P şarkıda `{t:"final"}` → hazırlayan (`final_uretici`) seçilir: oda sahibi çevrimiçiyse o, değilse odada **en uzun süredir bağlı** oyuncu (`bagli_at`, her girişte yenilenir). Durumda `final_istek`: n, kim, `uretici`, kayıtların adresi / zamanı + `final_durum`. Hazırlayan odadan çıkarsa istek hemen düşer; 240 sn'de gelmezse de düşer |
| Üretim | `static/final-p2p.js` (`KIOFinal.uret`) | `final.py`'nin kurallarının birebir JS karşılığı (müzik, vokal, bölümde vokal kapama, 20 ms kenar, tepe 0,97, mono kaydın ffmpeg gibi 1/√2 açılması); lamejs ile 44,1 kHz stereo mp3, 192 kb/sn |
| Kodlayıcı | `static/lame.min.js` (lamejs 1.2.1, LGPL-3.0, değiştirilmemiş, `lame-LICENSE.txt`) | Yalnız P2P bayrağı açıkken sunulur (`p2p.js` ile aynı yol). `THIRD_PARTY_NOTICES.md`'de |
| Kayıt | `server.py` `final_p2p_kaydet` | Yalnız hazırlayan oyuncudan ve istenen `n` için; manifest (id `final:<video>:<n>`, tek parça "final", boyut ≤ 20 MB, SHA-256) ve süre doğrulanır; `finaller`'e `p2p: true`, `url: "p2p:<n>"`, `kaynak`, `man`, `bolumler` ile girer. Sunucuda mp3 dosyası yok |
| Dağıtım | `static/p2p.js` | Manifest parça kümesi genelleşti: `{muzik, vokal}` (şarkı) ya da `{final}` (en çok 20 MB). Alan kişi dosyayı kendi de sunar (oda sahibi çıkarsa kaynak olur) |
| İndirme | `index.html` `p2pFinalIndir` | İsteyen kişiye P2P ile gelir, tarayıcı indirmesi başlar; oda sahibi kendi basınca yerelden |
| Birlikte dinle | `index.html` `dinleAc`, `dinle.html` (gömülü kip) | İndirme panelinde 🎧 düğmesi (final yoksa önce hazırlatır). `dinle/` sayfası odanın üstünde iframe: odanın WS'ini kullanır (ikinci bağlantı yok), mp3 `p2p:<n>` adresiyle odanın belleğinden gelir. Her zaman en son final açılır |
| Gizlilik | | mp3 yalnız oyuncu cihazlarında bellekte durur, sunucuya gelmez, diske yazılmaz (indiren kişinin kendi indirmesi hariç): `gizlilik.html`'deki şarkı satırıyla uyumlu, metin değişmedi |

**Sınama:** `python tools/test_p2p_final.py [--goster] [--png klasör] [--dbg]` (3 gerçek oda sayfası, ~25–55 sn): sahibi olmayan indirir (SHA-256 manifestle aynı, sunucuda mp3 yok); ses `final.py` çıktısıyla bant bant ≤ 1 dB (440 / 300 / 660 Hz, bölümde vokal kapalı); oda sahibi kendi basınca iner; final yokken Birlikte dinle önce hazırlatır; iki oyuncu aynı finalde ortak oynatır (mp3 P2P'den); sahte `final_p2p` yok sayılır; oda sahibi çıkınca istek reddedilir.

**Sınanmadı / sınırlar:**
- Gerçek ses çıkışı (hoparlör) ve cihazlar arası senkron ölçülmedi (yalnız çözümlenen mp3 ve oynatıcı saati).
- Oda sahibi odada yokken mp3'ü odada en uzun süredir bağlı olan oyuncu hazırlar (Güven'in kararı, 2026-12-07); `test_p2p_final.py` adım 6 bunu sınar.
- Oda sahibi mp3'ü üretirken sekmeyi kapatırsa istek 240 sn'de düşer. Üretim ana iş parçacığında parça parça (sayfa donmaz); 10 dk'lık şarkıda yaklaşık 30 sn sürebilir, telefonda ölçülmedi (bellek ~250 MB).
- Alınan mp3 yalnız sayfa açıkken bellekte; sayfa yenilenirse yeniden istenir (kaynak: o an çevrimiçi olan ve dosyayı tutan oyuncu).
- **İngilizcede dinle sayfası takılıyordu (eskiden var; düzeltildi, 2026-12-07):** `kio.js` çeviri gözlemcisi boş (`""`) `aria-label` / `title` / `placeholder` değerini çevrilmiş sayıp aynı değeri geri yazıyor, yazma yeni gözlem kaydı doğuruyor, sonsuz döngü; `kio-dinle.js` "Katıl"dan sonra `.dn-nokta`'ya `aria-label=""` yazdığı için dinle sayfası İngilizce arayüzde çöküyordu. Düzeltme gözlemcide: `v && cevir(v)` yerine `v ? cevir(v) : null` (`kio.js`, `izle`). `dugum` içindeki aynı kalıp (satır 208) değişmedi; yalnız ekleme anında bir kez boş değeri geri yazar, gözlemci bunu artık çevirmediği için döngü kalmaz. `test_p2p_final.py --en` örtü, Katıl ve ortak oynatmayı İngilizce arayüzde sınar.
- Yeni metinlerin İngilizcesi `kio/party/static/kio-dil.js` sözlüğüne eklendi (dosyanın kendi kuralı: "yeni Türkçe metin eklenince buraya da eklenir"); yalnız satır ekleme, mevcut satır değişmedi.

### Ev odası: site olmadan iki bilgisayar (2026-12-25, uygulama 0.3.0)

**İstek (Güven, aynen):** "amacimiz web sitesini kullanmadan 2 bilgisayar arasinda bunu cozmek zaaten". Oda, kuranın bilgisayarında açılır; canlı site ve sunucu işe karışmaz.

| Parça | Dosya | Ne yapar |
|---|---|---|
| Sunucu | `app/py/kio_app/oda_sunucu.py` | Ayrı Python işlemi: sitenin oda sunucusu (`kio/party` `make_app`, `KIO_P2P=1`) yalnız `127.0.0.1`'de boş bir portta. cloudflared geçici tüneli açar (hesap, modem ayarı gerekmez; adres her açılışta değişir), 1.1.1.1 ile adresin yayıldığını bekler, dışarıdan 200 aldığını doğrular. Durumu stdout'a JSON satırı yazar, stdin kapanınca biter |
| Uyarlama | aynı dosya, `uyarla` / `bagla` | Site dosyaları değişmez; verilirken bağlantılar tünel adresine, sitenin sunucusunu anlatan cümleler ev odasının gerçeğine çevrilir (TR + EN), Gizlilik / Koşullar yerine "Bu oda hakkında". Bir metin bulunamazsa açılışta hata; `test_hukuk` bunu denetler |
| Sınırlar | `bagla` | Başka `Host` 403; tünelden gelen oda kuramaz (403), `isci` ve `yonetim` uçları 404 |
| Uygulama | `app/ev.js`, `app/oda.js`, `ayirici.*` | "Oda kur" paneli (hazırlanıyor, oda kodu + Kopyala, Odaya gir, Odayı kapat, hata) ve "Odaya katıl". **Oda kodu** (0.4.0): `<tünelin adı>-<altı harflik kod>`; altı harf tek başına yetmez, çünkü tünel adresini bulduracak ortak bir sunucu yok. Köprü izni o an açık tek kökene verilir: kendi odası `127.0.0.1:<port>` ya da yapıştırılan kodun / `https://….trycloudflare.com/dublaj/…` bağlantısının kökeni; başka adres reddedilir |
| Kapanış | `oda_sunucu.py`, `ev.js` | Oda verisi `<userData>/oda-verisi`: kapanışta silinir, çökmeden kalan sonraki açılışta. Tünel iş nesnesine bağlı, sunucuyla birlikte ölür |

- **Boş oda** 6 saat açık kalır (sitede 5 dk): ev sahibi bağlantıyı gönderip beklerken kapanmasın.
- **Sitenin odası** bağlantısı yapıştırılırsa açılır; ana ekranda siteye giden düğme artık yok.
- **TURN yok:** yalnız STUN. İki tarafın NAT'ı da katıysa ses ve görüntü geçmez; oda, sohbet ve kayıt yine çalışır (tünelden gider). Çözüm gerekirse: ev sahibinin sunucusundan aktarma ya da TURN kimliği; ölçülmeden yapılmadı.
- **2026-12-07 kararıyla ilişkisi:** "odaya yalnız uygulamadan girilir" kararı siteyi anlatıyor; ev odasına tarayıcıdan da girilir ama dosya eklenemez (ayırma uygulamada yapılır).

**Sınama:** `python tools/test_uygulama.py --exe <KaraokeIO.exe> --yalniz-ev [--tunel]`: iki ayrı uygulama; iki yönde şarkı, görüntü (kayma ≤ 23 ms), ses kaydı (paketteki ffmpeg ile), dışarıya kapalı uçlar, kapatma, çökme. Gerçek tünelle GEÇTİ: oda 8–28 sn'de açıldı, şarkı 1–3 sn'de geçti (aynı bilgisayar). **Sınanmadı:** ayrı ağlardaki iki bilgisayar.

### Şarkının görüntüsü (2026-12-25; GitHub'da, canlıda değil)

**İstek (Güven, aynen):** "Peki ben videoyu MP4 olarak indirmiştim. Görselleri niye gözükmüyor? Onu da ayarlayabilir miyiz?" Masaüstü planının Aşama 4'ü ve S3 (a). Yeni düğme ya da ayar yok.

| Parça | Dosya | Ne yapar |
|---|---|---|
| Kopya | `app/py/kio_app/medya.py` `video_yap` | Ayırmadan sonra sessiz kopya: `video.webm`, VP9 (paketteki LGPL ffmpeg'de x264 yok), en çok 854x480 ve 30 kare, en çok 700 kb/sn; küçük karede ve uzun şarkıda düşer. 10 dk ve 20 MB sınırı. Üretilemezse şarkı görüntüsüz "hazır" olur |
| Eski şarkı | `kutuphane.py` `_video_gerek`, `yalniz_video` | Kaynak saklanmadığı için görüntüsü alınmamış şarkıda aynı dosya yeniden eklenir: ses yeniden ayrılmaz, yalnız görüntü hazırlanır |
| Köprü | `app/oda.js`, `preload-oda.js` | `odayaSarki()` sonucunda isteğe bağlı `video` (ArrayBuffer) |
| Manifest | `sarki.py` `manifest` | İsteğe bağlı `video: {boyut, sha256}` (`parcalar`'ın dışında; en çok 20 MB). Hazırlığa (D5) girmez: şarkı görüntüyü beklemez |
| Dağıtım | `static/p2p.js` | Yeni parça kümesi `{video}`, kimlik `video:<şarkı>`. Gönderen aynı anda en çok 2 görüntü yollar; ses giderken görüntü bekler |
| Sayfa | `index.html` `p2pVideo*`, `#p2p-video` | Ses indikten sonra ekleyenden, olmazsa görüntüyü almış başka oyuncudan alınır; alan da sunar. `<video muted>` ses oynatıcının saatini izler (küçük kayma hızla, 0,4 sn'den büyüğü sarmayla kapanır). Görüntü gelince kapak kalkar, sözler altta kalır. Çalınamazsa kapak. Telefonda yalnız çalan şarkınınki alınır |

**Sınama:** `python tools/test_p2p_video.py [--goster]` (3 gerçek oda sayfası, ~50 sn) GEÇTİ: kayma çalarken 26 ms, sarınca 30 ms (ölçüt < 100 ms). Paketli uygulama ve gerçek Cloudflare tüneliyle (aynı PC'de iki uç) Güven'in kendi videosu: iki tarafta 3 sn'de göründü, kayma en çok 29 ms.

**Sınanmadı / sınırlar:**
- Gerçek ikinci cihaz ve ağ, gerçek telefon (yalnız telefon boyutunda pencere), Safari, Firefox; 480p'den büyük ve uzun videonun odadaki aktarımı (dönüştürme 1080p60, 60 sn'de denendi: 6,4 sn).
- "Dublajı indir" yalnız mp3 kalır.
- `P2P_BUTCE` (64 MB) yalnız sesi sayar; görüntüler ayrıca bellekte durur (şarkı başına en çok 20 MB).
- **Canlıya çıkmadan önce:** Gizlilik sayfası yalnız "ses dosyası"ndan söz ediyor; görüntünün de oyunculara gittiği yazılmalı (Bekleyen Kararlar 2.5).
