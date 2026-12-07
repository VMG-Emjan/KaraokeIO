---
tags: [karaokeio, kalite, test, android]
guncelleme: 2026-10-23
---
# KIO Android Test Turu

Proje: [[KaraokeIO]]. Dublaj'ın telefonda (Android, mobil Chrome) sınanması: 2026-10-23. Genel sınamalar [[KIO Test ve Doğrulama]], kararlar [[KIO Karar Günlüğü]], günlük [[LogKareoke]].

> [!important]
> Taklit (bilgisayarda Pixel 7 / 360 / 390 px, dokunmatik, sahte mikrofon) gerçek telefonun yerini tutmaz: gerçek mikrofon ve kulaklık gecikmesi, Bluetooth, ekran kilidi / arka plan, Android indirme davranışı ancak telefonda görülür (aşağıda "Gerçek telefonda 15 dakika").

## Nasıl yapıldı
- Kullanıcı (aynen): "Şöyle yapalım geniş bir iyileştirme paketi yapalım çok fazla kullanmadım android' de yaptığımız siteyi bunun için test edilmesi gerekiyor bu test sürecini alt agent' lara yaptırsak vede testlerin nasıl olması gerektiği konusunu gpt ile tartışsan ve beraber bu süreci yönetseniz olur mu ?"
- Tasarım Claude + ChatGPT (sohbet: "Mobil Web Mi Android App"): önce mobil Chrome, sonra PWA, uygulama ancak ölçüm bir sorun gösterirse ([[KIO Fikir İstasyonu]] → "Telefon: web mi, Android uygulaması mı?").
- 4 alt ajan paralel, her biri kendi portunda yerel sunucu, kodun sabit bir kopyasında (git worktree); kodu değiştirmez, ortak şablonla rapor yazar (adım, beklenen, gözlenen, ölçüm, kanıt, önem P0 – P3). Claude düzeltir, ajanlar yeniden sınar. 3 tur: `934ca8e` → `1bb71be` → `3e66288`.
  - **A** dokunmatik + düzen · **B** kayıt, ses zinciri, senkron · **C** çok kişi + ağ · **D** yaşam döngüsü, Hype, İndirme.
- Önem: P0 veri kaybı / başkasının kaydının silinmesi / akışı engelleme · P1 temel özellik bozuk · P2 geçici çözümü olan · P3 kozmetik.

## Senkron ölçümü (B)
Düzenek: getUserMedia, Web Audio akışıyla değiştirildi; videonun bilinen anlarında tık; beklenen an YouTube iframe'indeki `<video>.currentTime`'dan (vt0'ı üreten değerden bağımsız); hata e = vt0 + kayıttaki konum − gerçek video anı (artı: kayıt geç oturuyor). 20 kayıt × 3 tık.

| Kod | Normal CPU medyan / P95 | CPU ×4 medyan / P95 |
|---|---|---|
| `934ca8e` (vt0 MediaRecorder `onstart`'ta) | +76.8 / +112.1 ms | +104.4 / +208.8 ms |
| `1bb71be` (vt0 `start()` öncesi, ara değerli `vNow`) | +15.7 / +59.9 ms | +9.5 / +22.2 ms |
| `3e66288` (vt0 `start()` öncesi, `curVt()`) | **+13.9 / +26.3 ms** (aralık +2.8…+39.5) | **+10.8 / +16.3 ms** (−0.5…+16.9) |

Kalan ~+12 ms sabit: dosya `start()`'tan biraz önceki sesi de içeriyor (istenirse sabit −12 ms; gerçek telefon ölçülmeden yapılmadı). Son turda 40/40 kayıt yüklendi. Kayıt içinde kayma yok (2 dk'da −0.8 ms); sunucunun mp3'ü ham kayıtla aynı (0.0 ms). Ölçülen yalnız yazılım zinciri; gerçek mikrofon / hoparlör gecikmesi telafisiz, elle ± ms kalır (ChatGPT ile ortak karar: otomatik kalibrasyon ancak gerçek telefonda tutarlı bir sapma görülürse).

## Bulgular ve sonuç
| Bulgu | Önem | Düzeltme | Son tur |
|---|---|---|---|
| C-01 yükleme ucu sahip / izin denetlemiyordu (başkasının kaydının üstüne yazılıp eskisi siliniyordu) | P0 | yalnız kendi bölümüne; başkasının kaydının üstüne = silme izni | PASS |
| C-02 aynı açık, taşıma yoluyla | P0 | izin sahibe VE kaydı yapana bakar | PASS |
| C-11 kimliğe bürünme (pid herkese görünür, hello ile başkası olunuyordu) | P0 (ChatGPT) | oyuncu anahtarı (aşağıda) | PASS |
| A-01 telefonda bölümün üstünden kaydırma bölümü başkasına taşıyordu | P1 | bölüm 0.35 sn basılı tutunca taşınır | PASS |
| B-01 kayıt ~77 ms geç oturuyordu | P1 | vt0 `start()` öncesi | PASS |
| C-03 adı geri almak kaydı kaydırıyordu | P1 | yalnız ad geri alınır | PASS |
| C-05 yükleme ağ hatasında kayıt kayboluyordu | P1 | 2 / 5 / 10 sn yeniden dener, "⤴ Tekrar yükle" | PASS |
| C2-01 iki bekleyen kayıttan biri kayboluyordu (2. tur) | P1 | bekleyenler bölüm başına | PASS |
| A-02 Hazırım çift dokunuş, A-03 kayıtta video ekran dışında, A-04 kenarda çizelge kaymıyordu, A-11 bildirim Hazırım'ı örtüyordu | P2 | 800 ms; videoya kaydır; kenarda kayar; bildirim dokunuş geçirir | PASS |
| B-02 yavaş cihazda kayıt başlamıyordu, B-03 kayıtta ▶ / gösterge / Kaydet kaydı atıyordu, B-04 kaydı süren bölüm silinebiliyordu | P2 | başlama koşulu; uyarı; silinmez | PASS |
| C-04 geri alma başkasını eziyordu, C-06 13. kişi takılıyordu, C-07 kopukken işlem kayboluyordu, C-08 yeniden kayıt geri alınamıyordu, C2-02, C2-03 | P2 | "değişmiş" denetimi; dolu odada bekler; uyarı + Durdur kuyruğu; durum adımı | PASS |
| D-01 kopan oyuncu Hype'tan Çekim'e düşüyordu, D-02 tepki puanı sınırsız, D-05 telefonda Hype'ta tepki ekran dışında, D-08 | P2 | aşama korunur; 2 sn'de bir, yalnız Hype; tepki + Devam videonun altında | PASS |
| D-04 Hype'a girer girmez ilk duruk sarma bir cihaza gitmiyor (2/65) | P2 | **açık** (kök neden belli değil) | FAIL seyrek |

**Açık P3'ler:** A-06 yatay ekranda video ekrandan uzun, A-08 küçük dokunma hedefleri, A-09 klavyede `enterkeyhint` yok, A-12 parmak kenarda dururken çizelge kaymaz, B-05 RNNoise ~+35 ms gecikme ekler, C-09 / C-10 yarım gövde ve boş oda süresi, C2-04 yanıtı kaybolan yükleme ikinci kayıt yapar, C2-05 / C2-08, 12 kişiye 6 renk. **Bilerek açık (kullanıcıya soruldu):** izinleri odadaki herkes değiştirebilir, bölüm adı izne bağlı değil.

## Oyuncu anahtarı (C-11)
- Sunucu, oyuncuya odaya ilk girişte gizli anahtar verir (`welcome.anahtar`, yalnız ona); sayfa `localStorage` `kio-dub-anahtar` (`{oda: anahtar}`) içinde tutar, `hello`'da gönderir. Sunucuda yalnız SHA-256 özeti (`anahtar_h`), durum yayınına girmez.
- Anahtarı tutmayan `hello` başkasının kimliğini alamaz, yeni kimlik alır. Yükleme uçları (`upload`, `foto` POST / DELETE, `emoji`, `altyazi`) `X-Anahtar` başlığı ister, yoksa 403.
- Anahtar silinirse (tarayıcı verisi) o odada yeni oyuncu olunur.

## Gerçek telefonda 15 dakika (ChatGPT ile güncellendi)
| Süre | Dene | Bak |
|---|---|---|
| 0 – 3 dk | Çizelgede dikey kaydırma, bölümü 0.35 sn basılı tutup taşıma, kenara sürükleme | Yanlış kişiye taşınıyor mu? |
| 3 – 6 dk | Telefonun mikrofonuyla 3 kısa kayıt, dinle | Ses videoya oturuyor mu, her seferinde aynı kadar mı kayık (± ms kaç)? |
| 6 – 8 dk | Bluetooth kulaklıkla kayıt, sonra telefonun mikrofonuna dönüş | Boğuk ses, kayıttan sonra müzik düzeliyor mu? |
| 8 – 10 dk | Kayıtta ▶ / göstergeye dokun, ekranı kilitle, geri dön | Uyarı çıkıyor mu, kilitte kayıt iptal ve uyarı |
| 10 – 12 dk | Yükleme sırasında Wi-Fi'yi kapat / aç | Kayıt korunuyor mu, kendiliğinden ya da "⤴ Tekrar yükle" ile gidiyor mu? |
| 12 – 15 dk | Hype: tepki çubuğu, Devam, ses düzeyi; İndirme: dosyayı indir ve aç | Video ile tepkiler aynı ekranda mı, dosya açılıyor mu? |

Not al: telefon modeli, Android ve Chrome sürümü, kulaklık modeli.

## Raporlar
Ajan raporları oturumun geçici klasöründeydi (`android-test/A-D/RAPOR*.md`); kalıcı olan bu not ve [[LogKareoke]].
