# Oyun sunucusu (internet)

Gerçek oyun (yalnız "Dublaj"; "Hep birlikte" 2026-11-02'de kalktı) internette:
`https://karaoke.vmnotebook.cloud`. Prototipler `/taslak/` altında
(`deploy/onizleme`).

## Neden şarkı hazırlama sunucuda değil

Sunucu 2 çekirdek, 4 GB bellek, GPU yok; sunucudaki öteki projeler de orada.
Vokal ayırma (demucs) ve söz çıkarma (Whisper large-v3) GPU'suz burada bir
şarkı için çok uzun sürer. Ayrıca YouTube veri merkezi adreslerinden indirmeyi
sık sık "bot musun" diye engelliyor. O yüzden:

- **Ayrı ses:** ses işçisi (ev PC'si ya da sunucudaki "Bulut" kabı: proxy + Replicate).
- **Oyun:** sunucu. Odaları tutar, kayıtları alır, finali birleştirir (CPU yeter).

"Herhangi bir YouTube linki" hedefi için ileride: site linki alır, işi kuyruğa
koyar, Güven'in PC'sindeki bir işçi hazırlayıp sonucu sunucuya gönderir
(Düzeltme İstasyonu'nun "Hazırlama" adımı; [[KIO Fikir İstasyonu]]).

## Sunucudaki düzen

```
/opt/karaokeio/
├── oyun/                 docker-compose.yml, Dockerfile, Dockerfile.isci, app/ (kod)
├── isci/                 ses işçisinin gizli dosyaları (700 / 600): .kio_isci_token, .kio_proxy, .kio_replicate, .kio_deepseek
├── songs/_dublaj/        Dublaj'ın verisi: odalar (odalar/<KOD>/), ayrı ses (ses/<video>/), raporlar/, isci_token
│                         (songs/ adı Hep birlikte'den kaldı; oradaki şarkı klasörleri artık okunmaz)
├── site/                 prototipler (deploy/onizleme)
└── docker-compose.yml    prototip sitesi
```

- Konteyner `karaokeio-oyun`, port dışarı açılmaz; sunucunun ortak Caddy'si
  kökü buraya, `/taslak/`'ı prototip sitesine yönlendirir (`Caddyfile.site`).
- Bellek sınırı 1 GB.
- **Ses işçisi** `karaokeio-isci` (2026-10-27, Dublaj'ın ayrı sesi, ev PC'si kapalıyken):
  aynı `docker-compose.yml`'de, `--yedek` (ev PC'sindeki işçi açıkken iş ona gider), odada adı
  "Bulut". İndirme ev tipi proxy'den (DataImpulse, her iş kendi sticky portu), ayırma Replicate'te;
  kalıpta torch / demucs yok (ffmpeg, yt-dlp, yt-dlp-ejs, deno; Latin harfleri için pypinyin, cutlet,
  unidic-lite, korean-romanizer, kalıp 1.34 GB). Altyazı yoksa Whisper Replicate'te, altyazı çevirisi DeepSeek'te
  (2026-11-04). Oyuna içeriden bağlanır
  (`http://karaokeio-oyun:8080`, yalnız `ic` ağı; Caddy'nin ağına girmez), bellek 512 MB.
  Açılışta yt-dlp güncellenir. Gizli değerler `.env`'de değil `../isci/`'de; koymak / yenilemek: `gonder.py --isci-gizli` (Emircan'ın PC'sindeki `~\.kio_proxy`,
  `~\.kio_replicate`, varsa `~\.kio_deepseek`; içerik okunmadan kopyalanır). Günlük: `docker compose logs -f karaokeio-isci`.
  Durdurmak: `docker compose stop karaokeio-isci` (ses yine ev PC'sindeki işçiyle çalışır).
  **2026-11-23:** ayrılmış ses ve altyazı artık yalnız oda koduyla veriliyor; işçi bu dosyaları belirteçle
  `/dublaj/isci/ses/...` altından alır. Bu değişiklik sunucuya gidince ev PC'sindeki işçi de güncel kodla
  (`git pull`) yeniden başlatılmalı: eski kodlu işçi çeviri ve "sesi hazır videoda Whisper" işlerinde 404 alır.
- Oyun `tools/party.py --veri /songs/_dublaj --public https://karaoke.vmnotebook.cloud/` ile çalışır:
  sertifika üretmez, düz HTTP dinler; HTTPS Caddy'de.

## Kullanım (Güven'in PC'sinden)

Göndermeden önce sıra: çek → yerelde dene → GitHub'a gönder → sunucuya yaz
([[KIO Çalıştırma ve Ortam]] → "Çalışma düzeni"). Emircan'ın PC'sinden de
gönderilebilir (2026-10-13): `python deploy\oyun\gonder.py`.

```powershell
# kod değişti: gönder, oyunu yeniden başlat
.venv\Scripts\python.exe deploy\oyun\gonder.py
# bağlanmadan ayarı göster
.venv\Scripts\python.exe deploy\oyun\gonder.py --kuru
```

### Sunucu ayarı

Sunucu adresi, SSH anahtarının yolu ve Caddy'nin docker ağı depoda yazmaz (depo herkese açık).
Gönderen her PC'de ev klasöründe `~\.kio_sunucu` dosyası olur (depoya girmez):

```
hedef=<kullanıcı>@<SUNUCU_IP>
anahtar=C:/Users/<ad>/.ssh/<anahtar dosyası>
ag=<Caddy'nin docker ağı>
```

Ortam değişkenleri (`KIO_SUNUCU`, `KIO_ANAHTAR`, `KIO_WEB_AG`) dosyanın önüne geçer. `hedef` ve `ag`
yoksa betik bağlanmadan açık bir hatayla durur; `anahtar` yoksa ssh kendi varsayılanını kullanır.
Anahtarın içeriği okunmaz, yalnız yolu ssh'a verilir. Okuyan kod: `deploy/sunucu.py`
(sınama: `python tools/test_sunucu_ayar.py`). `docker-compose.yml`'deki dış ağ adı `${KIO_WEB_AG}`;
`gonder.py` sunucuda `docker compose` komutlarına bu değeri verir.

Şarkı gönderme (`--sarki`, `--cal`) Hep birlikte'yle 2026-11-02'de kalktı.

## Bilinen sınırlar

- Site şifresiz: linki olan girer, kayıt yükleyebilir.
- Dublaj odası boş kalınca 5 dk sonra kendini siler. Ayrı ses deposunda (`ses/<video>/`) yalnız açık bir odanın kullandığı videolar kalır; öteki videoların sesi, altyazısı ve çevirileri bakımda silinir (2026-11-09).
- Erişim günlüğü `songs/_dublaj/log/YYYY-MM-DD.log` (zaman, IP, yöntem, yol, sonuç); `KIO_LOG_GUN` günden (varsayılan 365) eskiler silinir. Raporlar yine IP'siz (2026-11-09).
