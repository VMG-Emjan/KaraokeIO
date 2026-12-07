---
tags: [karaokeio, kalite, test, sunucu]
guncelleme: 2026-11-04
---
# KIO Sunucu Testi

İnternetteki oyunun (https://karaoke.vmnotebook.cloud) mekanik parçalarını sırayla kontrol etme listesi. Proje: [[KaraokeIO]]. Kurulum ve kurallar: `deploy/oyun/README.md`, [[KIO Çalıştırma ve Ortam]] → "İnternet sitesi". Kod sınamaları: [[KIO Test ve Doğrulama]].

**Ne zaman:** her `gonder.py` sonrası (A + B), aile oyunundan önce (A + C), haftada bir (A + D).
**Süre:** A ~5 dk, B ~10 dk, C ~20 dk (iki kişi, iki telefon), D ~5 dk.
**Kim:** A1–A4, B herkes yapabilir. A5–A7 ve D sunucuya SSH ister: anahtar Güven'in PC'sinde ve (2026-10-13'ten beri) Emircan'ın PC'sinde var → [[KIO Çalıştırma ve Ortam]] → "Sunucu erişimi".
**Sonuç:** [[LogKareoke]]'ye `### YYYY-MM-DD · Ad (sunucu testi)` başlığıyla, kalan maddeler ve çıktılarıyla yazılır.

Komutlar PowerShell, depo kökünde çalıştırılır.

---

## Sunucunun parçaları (neyi sınıyoruz)

| Parça | Nerede | Görevi | Bozulursa belirti |
|---|---|---|---|
| DNS kaydı | OVH DNS zone, `karaoke` → `<SUNUCU_IP>` | Adresi sunucuya götürür | Site hiç açılmaz |
| Caddy (ortak) | ortak Caddyfile, son blok | HTTPS, sertifika yenileme, yönlendirme: kök → oyun, `/taslak/` → prototipler | "Güvenli değil", 502, yanlış sayfa |
| Oyun konteyneri `karaokeio-oyun` | `/opt/karaokeio/oyun/` | Hep birlikte, Dublaj; kayıt yükleme, birleştirme | Sayfa açılır ama bağlanmaz, kayıt gitmez |
| Prototip konteyneri `karaokeio-web` | `/opt/karaokeio/` | `/taslak/` sayfaları | `/taslak/` 502 |
| Şarkılar ve kayıtlar | `/opt/karaokeio/songs/` | Hazır şarkılar, `_party/` tur kayıtları, `_dublaj/` oda durumu | Şarkı sesi gelmez, dublaj bölümleri kaybolur |
| WebSocket (`/ws`) | Caddy üstünden oyun | Lobi, eşitleme, bölümler, sohbet | "Bağlantı koptu" döngüsü |
| YouTube gömme | Telefonun tarayıcısı ↔ YouTube | Dublaj videosu | Siyah kutu, "oynatılamıyor" |
| Sunucudaki öteki projeler | Aynı makine | Bizden etkilenmemeli | Öteki projeler çalışmaz |

---

## A. Otomatik kontroller (PC'den)

### A1. DNS
```powershell
foreach ($s in "1.1.1.1","8.8.8.8") { Resolve-DnsName karaoke.vmnotebook.cloud -Type A -Server $s -DnsOnly | Where-Object Type -eq 'A' | Select-Object -ExpandProperty IPAddress }
```
- [ ] İki satır da `<SUNUCU_IP>`

### A2. HTTPS sertifikası
```powershell
$h="karaoke.vmnotebook.cloud"; $t=New-Object Net.Sockets.TcpClient($h,443); $s=New-Object Net.Security.SslStream($t.GetStream(),$false,{$true}); $s.AuthenticateAsClient($h); (New-Object Security.Cryptography.X509Certificates.X509Certificate2($s.RemoteCertificate)).NotAfter; $t.Close()
```
- [ ] Bitiş tarihi bugünden en az 14 gün sonra (Caddy 30 gün kala kendisi yeniler; yaklaştıysa yenileyemiyor demektir → D3)

### A3. Bütün yollar cevap veriyor
```powershell
foreach ($p in "/","/birlikte/","/host","/info","/modes","/song","/qr.svg","/instrumental.mp3","/guide.mp3","/dublaj/","/taslak/","/taslak/duzeltme-istasyonu.html") { try { "$p -> " + (Invoke-WebRequest "https://karaoke.vmnotebook.cloud$p" -UseBasicParsing -Method Head -TimeoutSec 30).StatusCode } catch { "$p -> HATA " + $_.Exception.Response.StatusCode.value__ } }
```
- [ ] Hepsi `200`
- [ ] `/info` çalan şarkının adını veriyor: `(Invoke-WebRequest https://karaoke.vmnotebook.cloud/info -UseBasicParsing).Content`

### A4. Öteki projeler etkilenmemiş
```powershell
try { Invoke-WebRequest <öteki projenin adresi> -UseBasicParsing } catch { $_.Exception.Response.StatusCode.value__ }
```
- [ ] `401` (anahtarsız istek kapıda kesiliyor; Caddy ve öteki projeler ayakta demek). 502 ya da zaman aşımı = acil, bkz. "Sorun olursa".

### A5. Konteynerler (SSH)
```powershell
ssh -i <ANAHTAR> <HEDEF> "docker ps --format '{{.Names}} | {{.Status}}'; docker inspect -f '{{.Name}} {{.HostConfig.RestartPolicy.Name}} {{.HostConfig.Memory}}' oyun-karaokeio-oyun-1 karaokeio-karaokeio-web-1; docker port oyun-karaokeio-oyun-1; docker port karaokeio-karaokeio-web-1"
```
- [ ] 5 konteyner `Up`: `oyun-karaokeio-oyun-1`, `karaokeio-karaokeio-web-1`, sunucudaki öteki projelerin kapları
- [ ] İkimizinki `unless-stopped`; oyunun bellek sınırı `1073741824` (1 GB)
- [ ] `docker port` satırları **boş** (dışarı açık port yok; açık olursa ufw'yi delip geçer)

### A6. Kaynaklar (SSH)
```powershell
ssh -i <ANAHTAR> <HEDEF> "docker stats --no-stream --format '{{.Name}} {{.MemUsage}}'; free -m; df -h /; du -sh /opt/karaokeio/songs /opt/karaokeio/songs/*/_party /opt/karaokeio/songs/_dublaj 2>/dev/null"
```
- [ ] Oyun boşta < 200 MB, birleştirme sırasında < 900 MB (sınır 1 GB)
- [ ] `free -m` → available > 1000 MB
- [ ] Disk kullanımı < %80
- [ ] `_party` ve `_dublaj` toplamı < 5 GB (büyürse D2)

### A7. Güvenlik (SSH)
```powershell
ssh -i <ANAHTAR> <HEDEF> "ufw status | head -1; systemctl is-active <SSH engel hizmeti> unattended-upgrades"
```
- [ ] `Status: active`, iki kez `active`

### A8. Uçtan uca, sahte telefonlarla
```powershell
.venv\Scripts\python.exe tools\test_party.py --url https://karaoke.vmnotebook.cloud --limit 20
.venv\Scripts\python.exe tools\test_dublaj.py --url https://karaoke.vmnotebook.cloud
```
- [ ] İkisi de `GEÇTİ`. Hep birlikte'de "hizalanamadı" satırı **beklenen** (sahte mikrofon bip çalar).
- [ ] Dublaj sınaması yayındaki odanın videosunu değiştirir ve "Ali", "Ayşe" oyuncularını bırakır. Odada biri varken koşma; sonra temizle:
  `ssh -i <ANAHTAR> <HEDEF> "cd /opt/karaokeio/oyun && docker compose stop && rm -rf /opt/karaokeio/songs/_dublaj && docker compose start"`

---

## B. Tarayıcıdan bakış (bilgisayar, 10 dk)

- [ ] https://karaoke.vmnotebook.cloud açılıyor, kilit simgesi var, uyarı yok
- [ ] Ana sayfanın "Katıl" ekranının altında **Dublaj** bağlantısı var
- [ ] `/host` sayfasında QR görünüyor; QR telefonla okutulunca `https://karaoke.vmnotebook.cloud/` açılıyor (ev IP'si değil)
- [ ] `/dublaj/`: giriş → avatar okları çalışıyor → OYNA → oda açılıyor, "Puan" listesinde kendin varsın
- [ ] Gömmeye açık bir link yapıştır (ör. `https://youtu.be/M7lc1UVf-VE`): başlık üstte görünüyor, video gömülü
- [ ] Gömmeyi kapatmış bir resmî müzik videosu dene: "Video sahibi başka sitelerde oynatılmasını kapatmış" mesajı çıkıyor, sayfa bozulmuyor
- [ ] `/taslak/` birleşik taslak, `/taslak/duzeltme-istasyonu.html` Emircan'ın prototipi
- [ ] Tarayıcı konsolunda (F12) kırmızı hata yok

---

## C. Gerçek telefonlarla (iki kişi, mümkünse farklı evlerden, kulaklıkla)

Hazırlık: iki telefon, ikisinde de kulaklık. En az biri **iPhone** olursa en iyisi (en çok sorun orada beklenir). Wi-Fi'da ve mobil veride ayrı ayrı denemek değerli.

### C1. Hep birlikte (kök sayfa)
- [ ] İki telefon da katıldı, farklı Solist seçti, "Hazırım"
- [ ] Biri "Başlat"a bastı; ikisinde de geri sayım ve müzik **aynı anda** başladı (kulakla: 0,5 sn'den az fark)
- [ ] "Orijinal ses de çalsın" açıkken vokal duyuluyor
- [ ] Şarkı bitince ya da "Bitir"le kayıt gönderildi; `/host`'ta sonuç tablosu çıktı
- [ ] Tablo: her oyuncu için **güven** ve **gecikme**. Hedef: güven ≥ 0.15 (hizalandı). Ev turunda 0.497 / 470 ms idi; internetteki değerleri buraya not et
- [ ] Birleşik şarkı çalıyor, iki ses de doğru yerde

### C2. Sırayla
Sırayla modu 2026-10-29'da kaldırıldı; bu bölüm boş.

### C3. Dublaj (`/dublaj/`)
- [ ] İki telefon aynı odada, ikisi de "Puan" listesinde
- [ ] Link yapıştırıldı, iki telefonda da video gömülü; **ilk dokunuşla** video açıldı ("Videoya bir kez dokun" kayboldu)
- [ ] Çekim'de oynatma cihaza özel (2026-10-23): birinde "Baştan izle" / oynat / sar → öteki telefonun videosu yerinde kalıyor
- [ ] Hype'ta "Baştan birlikte izle": ikisinde aynı yerden oynuyor; biri durdurunca öteki de duruyor; sarınca öteki de sarıyor (fark < 1 sn)
- [ ] Kendi şeridinde boş yere dokun → oradan 4 sn'lik bölüm, öteki telefonda anında; şeridi parmakla kaydırınca bölüm açılmıyor (2026-10-16'dan önce "+ Şu andan bölüm aç" düğmesiydi)
- [ ] Ayrı ses hazırken video altında 🎤 ve 🎵 var (altyazı varsa yanında altyazı düğmesi); tıklayınca %0, bir daha tıklayınca eski düzey (2026-11-04)
- [ ] Altyazı (2026-10-16; işçi açık olmalı): YouTube altyazısı olan videoda video altında sitenin görünümünde altyazı, YouTube'un kendi altyazısı görünmüyor; yazı konuşmayla aynı anda (1 sn'den çok geç / erken satır var mı, dakikasıyla not et); "Altyazıyı kapat" gizliyor, "Altyazıyı aç" geri getiriyor; sesi önceden hazır videoda da altyazı birkaç sn içinde geliyor (yalnız altyazı işi)
- [ ] Altyazısı olmayan videoda oyun bozulmuyor (düğme yok, YouTube'un altyazısı varsa o kalıyor)
- [ ] Müzik videosunda solda "Şarkı sözleri" (konuşma videosunda panel yok): kıta araları boşlukla ayrık; çalan satır kalın, sarı zeminli ve panel kendiliğinden kayıyor (sayfa kaymıyor); bölüm işaretli satırlar sahibinin renginde; satıra dokununca iki telefon da oraya sarıyor; dar ekranda (telefon) panel taşmıyor
- [ ] "Başı = şimdi" / "Sonu = şimdi" çalışıyor
- [ ] Kaydet: mikrofon izni istendi, "Hazırlan… 3" → "Sıra sende!", bölümde video sesi kısıldı, bölüm sonunda durdu, "Kaydın yüklendi"; altyazı varsa "Sıra sende!" altında bölümün repliği
- [ ] Öteki telefonda bölüm 🎙 işaretli; birlikte izlerken o bölümde video sesi kısılıp kayıt duyuluyor, bölüm bitince ses geri geliyor
- [ ] Ses görüntüden kaymışsa ± ms ile düzeltildi; **kaç ms gerektiğini telefon modeliyle not et** (cihaz gecikmesi ölçümü)
- [ ] Tepki: seslendirilmiş bölüm çalarken öteki telefondan 👏 → bölüm sahibine +10 puan
- [ ] Sayfayı yenile: aynı isimle geri geliyor, bölümler ve kayıtlar duruyor

### C4. Bağlantı kopması
- [ ] Bir telefonda Wi-Fi'ı kapat-aç (ya da uçak modu 5 sn): "Bağlantı koptu, yeniden bağlanıyor…" sonra kendiliğinden dönüyor
- [ ] Hep birlikte'de şarkı ortasında sayfayı kapatan oyuncu turu kilitlemiyor (tur kalanlarla bitiyor ya da iptal)

---

## D. Dayanıklılık ve bakım (SSH, haftada bir)

### D1. Yeniden başlatmadan sağ çıkma
```powershell
ssh -i <ANAHTAR> <HEDEF> "cd /opt/karaokeio/oyun && docker compose restart && sleep 5 && docker compose logs --tail 3"
```
- [ ] Günlükte `Şarkı: …`, `Adres: https://karaoke.vmnotebook.cloud/`
- [ ] `/dublaj/` odasındaki video, bölümler ve puanlar yerinde (diskten geri yüklenir)
- [ ] Açık bir Hep birlikte turu varsa kaybolur: **beklenen** (tur bellekte tutuluyor)

### D2. Biriken kayıtlar
```powershell
ssh -i <ANAHTAR> <HEDEF> "ls -d /opt/karaokeio/songs/*/_party/* | wc -l; du -sh /opt/karaokeio/songs/*/_party"
```
- [ ] Gerekirse eski turları sil (önce istenen birleşik mp3'ler indirilir): `rm -rf /opt/karaokeio/songs/<klasör>/_party/<tarih>`

### D3. Caddy ve sertifika günlüğü
```powershell
ssh -i <ANAHTAR> <HEDEF> "cd <ortak Caddy klasörü> && docker compose logs caddy --since 168h 2>&1 | grep -iE 'karaoke|error' | tail -10"
```
- [ ] `karaoke.vmnotebook.cloud` için hata yok; sertifika yenilemesi varsa `certificate obtained successfully`

### D4. Kod ve şarkılar güncel mi
- [ ] Depoda `git log -1` ile sunucuya en son gönderilen sürüm aynı (gönderim: `deploy\oyun\gonder.py`; gönderilen kod `/opt/karaokeio/oyun/app/`)
- [ ] Sunucudaki şarkılar: `ssh … "ls /opt/karaokeio/songs"` → şu an `gotye-somebody-that-i-used-to-know`, `manga-dursun-zaman-ft-gksel`

---

## Sorun olursa

| Belirti | Önce buna bak | Çözüm |
|---|---|---|
| Site hiç açılmıyor | A1 DNS, A5 Caddy konteyneri | DNS kaydını OVH'de kontrol et |
| Her port (22/80/443) zaman aşımı, ping yok, herkes için | OVH panelinde sunucu durumu ve **fatura** (2026-10-13: ödeme gecikince sunucu kapatılmıştı) | Ödeme sonrası sunucu açılır; konteynerler kendiliğinden kalkar, A3–A5 ile doğrula |
| 502 Bad Gateway | A5: oyun konteyneri `Up` mu | `ssh … "cd /opt/karaokeio/oyun && docker compose up -d && docker compose logs --tail 30"` |
| Sertifika hatası | D3 | 80/443 açık mı (`ufw status`), DNS doğru mu |
| "Bağlantı koptu" döngüsü | Oyun günlüğü | `docker compose logs --tail 50` (oyun klasöründe) |
| Kayıt yüklenemedi | Oyun günlüğü, disk (A6) | ffmpeg hatası günlükte görünür |
| Dublaj videosu siyah | Telefonda bir kez videoya dokunuldu mu | Gömme kapalı videoda mesaj çıkar, başka link |
| **Öteki projeler çalışmıyor** (A4 ≠ 401) | Caddy günlüğü | Son Caddyfile yedeğine dön (aşağıdaki komut; yedekler `Caddyfile.bak-<tarih>`, şu an 2 tane) |

Caddyfile'ı son yedeğe döndürmek (tek tırnak şart: çift tırnakta PowerShell `$(…)`'ı kendisi çalıştırır):
```powershell
ssh -i <ANAHTAR> <HEDEF> 'cd <ortak Caddy klasörü> && cat $(ls -t Caddyfile.bak-* | head -1) > Caddyfile && docker compose exec -T caddy caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile && docker compose exec -T caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile'
```
Bu, karaoke bloğunu da geri alabilir (yedek hangi andan ise). Sonra A3 ve A4'ü yeniden koş.

Kurallar (unutma): ortak Caddy **yeniden başlatılmaz**, `caddy validate` sonrası `caddy reload`. Caddyfile `cat >` ile yazılır (`sed -i` ya da `mv` bind mount'u koparır). Yeni konteynerde `ports:` değil `expose:`.

---

## Son koşu

| Tarih | Kim | A | B | C | D | Not |
|---|---|---|---|---|---|---|
| 2026-10-13 | Güven (Claude) | ✓ A3, A4, A5, A6 | – | Hep birlikte 1 tur (Güven) | – | **Kesinti:** OVH ödemesi gecikti, sunucu kapandı (12 Ekim'de Emircan'dan her port zaman aşımı); ödemeden sonra 5 konteynerin hepsi kendiliğinden kalktı, veriler yerinde. Emircan'ın IP'si SSH engeli'de yok. `test_party --url --kisa` GEÇTİ |
| 2026-10-10 | Güven (Claude) | ✓ A1–A8 | – | – | – | DNS 2/2; sertifika 2027-01-08'e kadar; 13 yol 200; öteki projeler sağlam; 5 konteyner Up, ikimizinki `unless-stopped`, oyun 1 GB sınırlı, açık port yok; ufw + SSH engeli aktif; oyun boşta 34 MB, songs 231 MB; test_party --url ve test_dublaj --url GEÇTİ (sınama verisi temizlendi) |
