---
tags: [karaokeio, baglam]
guncelleme: 2026-11-23
---
# Yeni context: önce bunu oku

> [!important] Claude için
> Bu dosya yeni bir Claude Code oturumunun **tek giriş noktasıdır**. Kullanıcı yalnız bunu verir; aşağıdaki sırayı sen izlersin.
> İçerik burada tekrar edilmez, notlara yönlendirir: notlar kodun tek doğru kaynağıdır.
> Okumayı bitirince kullanıcıya 5–8 satırlık özet ver (son yapılan, açık işler, sunucu durumu), sonra isteğini sor. Okurken kod değiştirme, sunucuya bağlanma.

## 1. Sırayla oku

| # | Dosya | Neden | Nasıl |
|---|---|---|---|
| 1 | `.claude/CLAUDE.md` | Çiğnenmeyecek kurallar, çalışma düzeni | Tamamı (kısa) |
| 2 | `KaraokeIO.md` | Merkez not: proje nedir, notlar nerede | Tamamı |
| 3 | `05 Kalite/KIO Değişmezler.md` | Numaralı kurallar | Tamamı |
| 4 | `01 Genel Bakış/KIO Çalıştırma ve Ortam.md` | Kimin PC'sinde ne kurulu, Python ortamı, sunucu erişimi, SSH | Tamamı; ortam kurmadan / paket yüklemeden önce mutlaka |
| 5 | `Günlük İlerleme/LogKareoke.md` | Son yapılanlar (en yeni en üstte) | Yalnız **en üstteki 4–5 kayıt** (dosya uzun) |
| 6 | `01 Genel Bakış/KIO Plan.md` | Durum ve yol haritası | Yalnız "1. Durum (şu an)" bölümü |

## 2. İşe göre ayrıca oku

| İş | Oku |
|---|---|
| Dublaj modu, ayrı ses, altyazı, ses işçisi | `06 Kararlar/KIO YouTube Ses Tasarımı.md`, kod `kio/modes/dublaj/`, `tools/ses_iscisi.py` |
| Telefon (Android): ne sınandı, ne kaldı, gerçek telefon listesi | `05 Kalite/KIO Android Test Turu.md` |
| Ses işçisi ev PC'si kapalıyken (bulut: proxy + Replicate, sunucuda `karaokeio-isci`) | `06 Kararlar/KIO YouTube Ses Tasarımı.md` → "Bulut ses işçisi", `deploy/oyun/README.md`; tartışma ve ölçümler `Fikir İstasyonu/KIO Fikir İstasyonu.md` → "Ses işçisi ev PC'si kapalıyken" |
| Mimari / yeni mod | `01 Genel Bakış/KIO Mimari.md`, `kio/modes/__init__.py` |
| Sınama | `05 Kalite/KIO Test ve Doğrulama.md` (komutlar ve son sonuçlar) |
| Hata ayıklama | `05 Kalite/KIO Hata Günlüğü.md` (benzer eski hata var mı) |
| Bir şey neden böyle? | `06 Kararlar/KIO Karar Günlüğü.md` |
| Herkese açılış: yol haritası, hukuk, üyelik ve rapor planları | `06 Kararlar/KIO Herkese Açılış Devri.md`; açık sorular `Verilecek Kararlar/Bekleyen Kararlar.md` |
| Sunucu / yayın | `05 Kalite/KIO Sunucu Testi.md`, `deploy/oyun/README.md` |
| Terim belirsiz | `01 Genel Bakış/KIO Kavramlar Sözlüğü.md` |

## 3. Okuduktan sonra (salt okunur kontrol)

1. `git pull`, sonra `git status -sb`: yerel GitHub'la eşit mi, yarım değişiklik var mı.
2. Dublaj odaları ve ses işçisi (oyuncu olarak katılmadan; odalar 2026-10-20'den beri kodlu, kodlar verilmez):
   ```
   curl -s https://karaoke.vmnotebook.cloud/dublaj/durum
   ```
   `{"oda": açık oda sayısı, "oyuncu": bağlı oyuncu sayısı, "etkin": son 20 dk'da sayfaya dokunmuş bağlı oyuncu sayısı, "isci": aktif ses işçisinin adı ya da null}`. `oyuncu` 0 değilse biri oynuyor: göndermeden önce bekle / sor (`etkin` 0 olsa bile sayfa açık olabilir). Bulut işçisi yalnız `etkin` > 0 iken Replicate'i ısıtır.
3. Özeti ver: son 2–3 iş, açık kalanlar (LogKareoke'deki "Açık" / "Kalan" satırları), açık oda ve bağlı oyuncu sayısı, işçi açık mı.

## 4. Unutma

- Gizli anahtar dosyasının (`~\.ssh\<anahtar>`) içeriği okunmaz, sohbete eklenmez; yalnız yolu kullanılır. Aynısı `~\.kio_isci_token`, `~\.kio_proxy` (DataImpulse), `~\.kio_replicate` (Replicate) ve `~\.kio_deepseek` (DeepSeek, altyazı çevirisi) için: içerik okunmaz, notlara / depoya girmez.
- Sunucuya gönderim: `env -u KIO_ANAHTAR PYTHONIOENCODING=utf-8 /c/venvs/karaokeio/Scripts/python.exe deploy/oyun/gonder.py` (oturumdaki `KIO_ANAHTAR` eski anahtarı gösterebiliyor; doğrusu `~\.kio_sunucu`'daki `anahtar=`; sunucu adresi ve Caddy ağı da orada, depoda değil; bağlanmadan denetim `--kuru`). Sonra `/dublaj/` ve `/` 200, öteki projeler sağlam, `sha1sum` karşılaştırması. Gönderim ses işçisi kabını (`karaokeio-isci`) da günceller (`up -d --build` + `restart`); işçinin anahtar dosyaları (`~\.kio_proxy`, `~\.kio_replicate`, `~\.kio_deepseek`) değişince bir kez `--isci-gizli` eklenir.
- Dublaj'da oyuncu işlemleri gizli oyuncu anahtarıyla yapılır (Değişmez #29); yeni yükleme / değiştirme ucu `room.dogrula` ve `izinli_sec` ister.
- SSH reddedilirse en çok bir kez daha dene, sonra dur (birkaç hatalı denemede geçici engel).
- Ortak sayfalar (`kio/party`, `kio.css`, `kio.js`) Güven'e sorulmadan değişmez. Sunucudaki öteki projelere ve ortak Caddy'ye dokunulmaz.
- Commit, push ve sunucuya gönderim (`deploy/oyun/gonder.py`) Güven'in açık onayıyla (2026-11-23; 2026-10-20'deki "otomatik, sormadan" kuralı Emircan'ın oturumları içindi). Zorla gönderim asla. **Gizlilik ve Kullanım Koşulları sayfalarındaki sarı boşluklar dolmadan sunucuya gönderilmez** (`Verilecek Kararlar/Bekleyen Kararlar.md` 2.5). Gönderimden önce oda boş mu bak (başkası oynuyorsa bekle / sor), sonra yayın denetimi.
- İş bitince: LogKareoke (kullanıcının cümleleri aynen), ilgili notlar; büyük değişiklikte `KIO Bağlam Başlangıcı`.

## 5. Yarım kalan iş (2026-11-04; herkese açılış 2026-11-23)

**2026-11-23:** hedef sitenin herkese açılması; işi yalnız Güven ilerletiyor (Emircan'a sorulacaklar Güven'e sorulur). Sıradaki işler `06 Kararlar/KIO Herkese Açılış Devri.md` §2'de. Hukuki uyum kodu (`ecb31c4`) `main`'de, **sunucuda değil**. Proje temiz bir klasöre geçti; eski kopya `Projeler\KareokeIO-V0`.

Yayında:
- Site yalnız Dublaj (Hep birlikte 2026-11-02'de kalktı, Güven).
- Şarkı sırası: kişi başına 3, 👍 ile öne geçer, İndirme'de herkes ⏭ deyince sıradaki açılır (`11bbd46`, Güven).
- Bulut ses işçisi çalışıyor (sunucuda kap `karaokeio-isci`, adı "Bulut"; ev PC'si açıkken iş ona gider) → `06 Kararlar/KIO YouTube Ses Tasarımı.md` → "Bulut ses işçisi".
- Emircan'ın revizeleri, Aşama 1 (`e21600b`): orijinal vokal varsayılan %100, 🎤 🎵 tıkla %0 / eski düzey, ses yazıları, "N hakkın kaldı".
- Emircan'ın revizeleri, Aşama 2 (`ab365eb`, `0bf5998`): altyazı yoksa Whisper, Latin harfleri, 💬 yanında kişiye özel dil, kendi çevirimiz (DeepSeek) → `06 Kararlar/KIO YouTube Ses Tasarımı.md` "Altyazıda dil seçimi, çeviri ve Whisper yedeği".

Açık:
- **Aşama 2'de sınanmayan:** Whisper'ın yayında gerçek altyazısız videoda uçtan uca işi; gerçek telefon; evde faster-whisper yolu → `01 Genel Bakış/KIO Plan.md` madde 20.
- **YouTube yanlış dil etiketi** (Türkçe video en-US) düzeltilmedi; Arapça Latin kaba → `05 Kalite/KIO Hata Günlüğü.md` "Açık / bilinen".
- **Sonraya bırakılan:** akıllı ısıtma, paralel m4a → `Fikir İstasyonu/KIO Fikir İstasyonu.md`, `KIO Plan` madde 10.
- **Telefonda yatay taşma:** oda sayfası 390 px'te 13 px, 360 px'te 43 px yana taşıyor (`.mk-ok`) → `05 Kalite/KIO Hata Günlüğü.md` "Açık / bilinen".
- **Altyazıyı yeniden isteme düğmesi** bekliyor → `KIO Plan` madde 15.
- **Kullanıcıya açık soru:** Dublaj'da izinleri yalnız odayı kuran mı değiştirsin, herkes eşit mi kalsın?
- Gerçek telefon denemesi ve öteki maddeler: `KIO Plan` → "Yol haritası". 2026-10-27 ayrıntıları: `Günlük İlerleme/LogKareoke.md`.

## 6. Bu dosyayı güncel tut

Okuma listesine yeni bir not girerse ya da bir not taşınır / adı değişirse buraya da yaz. İçerik buraya kopyalanmaz, yalnız yönlendirme.
