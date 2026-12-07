---
tags: [karaokeio, kalite, degismez]
guncelleme: 2026-12-07
---
# KIO Değişmezler

Bozulursa sessiz ve pahalı hataya yol açan kurallar. Kaynak: [[KIO Plan]] ("Kalıcı kurallar", "Ortam"), [[KIO Perspektifler]] §4, [[LogKareoke]].
Hatalar: [[KIO Hata Günlüğü]]. Kararlar: [[KIO Karar Günlüğü]]. Proje: [[KaraokeIO]].

## Kullanıcı kuralları
1. **Altyazı şarkının orijinal dilinde, ama her zaman Latin alfabesiyle** (`--script latin` varsayılan).
   - **Dublaj (2026-11-04, Emircan):** kural Dublaj altyazısında da uygulanıyor (`ses_iscisi.py` `latinle`): `t` Latin, `o` asıl yazı; cihaz başına çark → 🔤 Altyazı yazısı Orijinal seçilebilir. Varsayılan orijinal dil; 💬 yanındaki menüden cihaz başına başka dil seçilir (kendi çevirimiz, Latin dışı hedef yine Latin harfleriyle). Önceden kaydedilmiş altyazılar kendiliğinden Latinleşmez → [[KIO YouTube Ses Tasarımı]].
2. **Şarkıcılar Solist 1, 2, 3…** diye adlanır; sıra ilk duyuluşa göre, her solist ayrı yanar.
3. **Sözler webden bulunur;** kim hangi bölümü söylüyor işaretlenir.

## Pipeline ilkeleri
4. **AI karar verir, pipeline uygular.** Model çıktısı yapılandırılmış veri (JSON); zamanlama ve metin dönüşümü deterministik kod.
5. **Hata silinmez, işaretlenir. Kelime uydurulmaz, elle yayılmaz.** Onarılamayan pencere `flagged` olur.
6. **`lyrics.json` ham kalır.** Onarım `lyrics.repair.json`'a yazılır; her otomatik düzeltme `edits`'e sebebiyle girer.
7. **Kanıt pipeline'ın ürünüdür:** her çalıştırmada `report.json` + `qa.png`.
8. **Tek şarkıya bakıp ayar değiştirilmez;** korpus önce / sonra kıyaslanır. Şanslı Whisper tohumu kovalanmaz (`ctranslate2.set_random_seed(0)`).
9. **Küçük değişiklik:** sınır başına bir değişiklik, kendi doğrulamasıyla. Varsayımsal bayrak eklenmez.
10. **Önbellek anahtarında sürüm:** kural değişince `VERSION` artar (`repair.py` 14, `voices.py` 2, istem sürümü `llm.json` anahtarında).
11. **Solist önceliği:** elle `singers.json` > `[Ad]` etiketleri > ses (ECAPA). Elle yazılan hiç ezilmez; `"auto": true` her çalıştırmada yeniden üretilir.

## Ortam ve güvenlik
12. **Global torch ezilmez:** venv `--system-site-packages`, demucs `--no-deps`; düz `pip install -r requirements.txt` yok.
13. **API anahtarı yalnız `.env` / ortam değişkeninde;** loglanmaz, `song.json`'a ve `.env.example`'a yazılmaz, komut satırı argümanı olmaz. Pipeline anahtarsız da çalışır (adım atlanır, raporda yazar).
    - **Ses işçisinde (2026-11-04):** anahtarlar `.env` yerine ev klasöründe tek tek dosyada da durabilir: `~\.kio_replicate`, `~\.kio_proxy`, `~\.kio_deepseek` (sunucuda `/opt/karaokeio/isci/`, 600; #27). Kural aynı: içerik okunmaz, loglanmaz, depoya ve notlara girmez (değer de uzunluk da). Anahtarsız işçi de çalışır: DeepSeek anahtarı yoksa çeviri işi almaz.
14. **Python kaynağı Bash heredoc ile yazılmaz:** `\b`, `\\` kaçışları bozulur (iki kez yaşandı). Edit / Write aracı ya da `chr(92)`.
15. **Medya ve şarkı klasörleri depoya girmez** (`songs/`, `_party/`, `_corpus/`, ses / video uzantıları `.gitignore`'da).

## Parti modu
16. **Telefon mikrofonunda** echoCancellation, noiseSuppression, autoGainControl kapalı (şarkı için). **Dublaj'da istisna (2026-10-22):** çark → Bu cihaz → "🎙️ Gürültü engelleme" Yok (varsayılan) / Tarayıcı (yalnız `noiseSuppression`) / RNNoise; echoCancellation ve autoGainControl her durumda kapalı.
17. ~~**Kayıtsız dönen / sayfadan çıkan oyuncu turu kilitlemez** (`Party.drop()`)~~ (Hep birlikte 2026-11-02'de kaldırıldı); kimse kalmazsa tur iptal.
18. ~~**Seviye yalnız kaydın kapsadığı bölümlerde ölçülür**~~ (Hep birlikte'nin `kio/mixdown.py`'si 2026-11-02'de kaldırıldı) (`--limit`'te kapsanmayan bölüm sıfır sayılmaz).
19. **Oyun modları kendi klasöründe** (`kio/modes/<ad>/`): site sunucusuna (`kio/party`) dokunuş yalnız `mount(app, veri)` satırı (2026-11-02'den beri tek mod Dublaj). Görünüm için modlar ortak `/kio.css` + `/kio.js`'i kullanır (gartic.io tarzı, 2026-10-13); sayfada yalnız moda özgü stil yazılır. Bir modun ihtiyacı için `kio/party` değiştirilmez; gerekirse modun içinde yazılır.
20. ~~**Sırayla modunda bir bölümde tek kayıt:**~~ (Sırayla modu 2026-10-29'da kaldırıldı) yenisi gelince eskisinin dosyaları silinir (Emircan: "silinmezse üst üste biner").
21. **Site `/`'tan Dublaj giriş ekranına (`/dublaj/`) açılır** (2026-10-29; Hep birlikte'nin `/birlikte/` girişi 2026-11-02'de kalktı). Site yapısı ve ortak sayfalar (`kio/party`, `kio.css`, `kio.js`) Güven'in sürümü esas alınarak korunur; yeni mod yalnız kendi klasörüyle (`kio/modes/<ad>/`) ve `MODES` satırıyla eklenir (2026-10-13).
22. ~~**Sırayla sınaması şarkının geçici kopyasında çalışır**~~ (Sırayla modu 2026-10-29'da kaldırıldı) (`test_sirayla.py`): gerçek oturumun `_party/sirayla/` kayıtlarına dokunmaz.

## Ortak depo ve sunucu
Sıra ve gerekçeler: [[KIO Çalıştırma ve Ortam]] → "Çalışma düzeni" (2026-10-13, Emircan onayladı).
23. **Önce çek, zorla gönderme.** İşe `git pull` ile başlanır. `git push origin main` reddedilirse tekrar çekilir, birleştirilir, sonra gönderilir; zorla gönderim (force push) hiçbir zaman yapılmaz (2026-10-13: Güven'in 11 commit'i uzak `main`'den düştü).
24. **Sunucuya yalnız GitHub'daki `main` ile aynı kopya gider** (`deploy\oyun\gonder.py`): sunucudaki kod her zaman bir commit'e karşılık gelir. `gonder.py` bunu denetlemez, çalışma klasörünü yollar; sıra elle tutulur. Göndermeden önce oyunda kimse olmadığına bakılır (oyun yeniden başlar, açık tur kaybolur).
25. **Sunucuda doğrudan kod yazılmaz.** VS Code Remote-SSH / WinSCP yalnız bakmak için. `gonder.py` `oyun/app`'i her gönderimde silip yerine koyar, sunucuda yedek yok.
26. **Sunucudaki öteki projelere ve ortak Caddy'ye dokunulmaz.** Sunucu adresi ve anahtar yolu depoya yazılmaz (`~\.kio_sunucu`, 2026-12-07). Caddy kuralları: [[KIO Sunucu Testi]] → "Sorun olursa".
27. **Sunucu YouTube'dan indirmez** (2026-10-15). Veri merkezi IP'si engelleniyor ve sunucudaki öteki projelerle paylaşılıyor; ses ev internetindeki işçiden gelir (`tools/ses_iscisi.py`); YouTube altyazısı da (2026-10-16) aynı işçiden gelir. İşçi belirteci (`_dublaj/isci_token`, `~/.kio_isci_token`) depoya ve notlara girmez → [[KIO YouTube Ses Tasarımı]].
    - **Düzeltme (2026-10-27):** sunucunun **kendi IP'si** yine YouTube'dan indirmez. Sunucudaki bulut işçisi (`karaokeio-isci`) yalnız ev tipi proxy'den indirir (`--proxy`, her iş kendi sticky portu); proxy'siz yt-dlp sunucuda çalıştırılmaz. **Proxy parolası komut satırına, günlüğe, hata iletisine girmez:** yt-dlp'ye alt sürecin `HTTP(S)_PROXY` ortamıyla verilir (`yt_ortam`); ekrana yalnız proxy sunucu adı yazılır. Gizli dosyalar (`.kio_proxy`, `.kio_replicate`, 2026-11-04'ten beri `.kio_deepseek`) `.env`'de değil sunucuda `/opt/karaokeio/isci/`'de → [[KIO Hata Günlüğü]] #26.
    - **YouTube çeviri izi (2026-11-04):** sunucudan proxy'le de çekilmez (25 denemede 19'u HTTP 429); altyazı çevirisi kendi çevirimizle (DeepSeek), yalnız metin gider → [[KIO YouTube Ses Tasarımı]].
28. **Dublaj odası geçicidir ve kodu tek anahtarıdır** (2026-10-20, Güven: "odada aktif oyuncu yoksa oda kapanır"). Bağlı kimse kalmayınca 5 dk sonra oda kapanır, bölümleri ve kayıtları silinir. Odanın var olup olmadığı koddan başka yolla öğrenilemez: oda listesi yok, yanlış koda hep 404, `/dublaj/durum` yalnız sayı verir (2026-10-27'den beri `oda`, `oyuncu`, `etkin` (son 20 dk'da sayfaya dokunmuş bağlı oyuncu), `isci`; yine kod yok; hareketsiz oyuncu yüzünden oda kapanmaz). Ayrı ses deposu videoya göredir ama yalnız açık bir odanın kullandığı videolar için durur (#33) → [[KIO Oda ve Final Miks Planı]].
29. **Dublaj'da oyuncu işlemi kimlikle değil anahtarla yapar** (2026-10-23). Kimlik (`pid`) herkese görünür; gizli oyuncu anahtarı yalnız o cihazda (`localStorage` `kio-dub-anahtar`) ve sunucuda özeti. Yeni bir yükleme / değiştirme ucu eklenirse `room.dogrula(pid, X-Anahtar)` denetler; bölüme dokunan işlem izni `izinli_sec` (sahip ve kaydı yapan) ile bakılır. Anahtar notlara, günlüğe, `kioDebug()`'a girmez → [[KIO Android Test Turu]].
30. **Oylamayla çıkarılan / susturulan kayıt hiçbir yoldan çalmaz** (2026-10-24). Bir kaydı çalan, karıştıran, indiren ya da ona puan yazan her yeni yol `oylama.calar(room, sec, tk)` ile süzer (sunucu) ya da istemcide `state.ceza` ile aynı kuralı uygular. Kimin ne oy verdiği yayına, notlara, günlüğe girmez; rapor içerikleri de (yalnız sayı) → [[KIO Raporlama ve Oylama Planı]].
31. **Arayüz Türkçe yazılır, İngilizcesi `kio/party/static/kio-dil.js`'te** (2026-10-29, Güven: sağ üstte bayraklı Türkçe / İngilizce geçişi). Sayfaya ya da sunucunun sohbet / hata iletilerine yeni Türkçe metin eklenince aynı işte `kio-dil.js`'e de eklenir (sabit metin `sozluk`, ad / süre / sayı içeren `kaliplar`). Eksikleri bulmak: İngilizcedeyken konsolda `KIO_EN.eksik()`. Çevrilmemesi gereken öğe `data-cevirme` alır. Varsayılan dil Türkçe (sınamalar Türkçe metne bakar).
32. **Dublaj'da video yalnız sıradan açılır** (2026-11-02, Güven: şarkı sırası). `Room.set_video` yalnız `sira.py`'den çağrılır: oda boşken ilk eklenen ve İndirme'de çevrimiçi herkes "⏭ Sıradaki şarkı" deyince en öndeki. Herkeste videoyu hemen değiştiren yeni bir yol eklenmez; sıra kuralları (kişi başına 3, yalnız ekleyen çıkarır, kendi şarkına oy yok) sunucuda denetlenir, sayfa yalnız gösterir → [[KIO Şarkı Sırası Planı]].
33. **Oda kapanınca sunucuda o odadan veri kalmaz** (2026-11-09, Güven ve Emircan, `Verilecek Kararlar/Bekleyen Kararlar.md` 1.2: "Emir ile konustum seslerin ve altyazilarin silinmesini onayladi"). Oda klasörü (kayıtlar, fotoğraflar, emojiler, finaller, yüklenen altyazı) kapanınca silinir; videonun ayrılmış sesi, altyazısı ve çevirileri hiçbir açık odada (videoları, çalanı, sırası) geçmiyorsa bakımda (15 sn) silinir (`ses.py` `temizle`, `server.py` `ses_temizle`; işlenen video iş bitince). **Yazılı istisnalar yalnız iki:** raporlar 30 gün (kanıt, `kio/rapor.py`; raporlanan içeriğin kopyasıyla birlikte: fotoğraf, sohbet mesajı, kayıt, emoji, altyazı; 2026-11-23) ve erişim günlüğü (5651, `_dublaj/log/`, `KIO_LOG_GUN`, varsayılan 365). Yeni bir kalıcı dosya ekleyen özellik ya bu kurala uyar ya da buraya istisna olarak yazılır ve aydınlatmaya (#34) girer. Bedel: aynı şarkı her yeni odada yeniden hazırlanır (~1.5–2 dk).
34. **Kişisel veri toplayan her yeni şey aydınlatmaya girer** (2026-11-09, [[KIO Hukuki Uyum Planı]]). Yeni bir veri, saklama süresi ya da alıcı (yurt dışı hizmet dahil) eklenirse `static/gizlilik.html` tablosuna satır eklenir ve sürüm **altı yerde birlikte** artırılır: `giris.html` ve `index.html` `AYDIN_SURUM`, `gizlilik.html`, `kosullar.html` ve İngilizceleri (`gizlilik.en.html`, `kosullar.en.html`) `#surum` (herkes bandı yeniden görür). Türkçe sayfada değişen metin İngilizcesinde de değişir; bağlayıcı olan Türkçesidir (2026-11-23). Erişim günlüğü dışında IP dosyaya yazılmaz (raporlar IP'siz). Odadan atmada (2026-12-07, `atma.py`) yalnız sunucu tuzlu HMAC özeti, oda ömrü boyunca `state.json`'da; düz IP değil (gizlilik metnine 2026-12-07'de girdi; P2P'de IP'nin odadakilere görünmesi, Cloudflare STUN/TURN ve LRCLIB de).
35. **Ayrılmış ses ve altyazı oda kodu olmadan verilmez** (2026-11-23, Güven, Y1 (a); [[KIO Hukuki Uyum Planı]] M1). Vokal, müzik, altyazı ve çeviriler yalnız `/dublaj/o/<KOD>/ses/...` altından ve video o odanın `videos` ya da `sira` listesindeyse verilir (`server.py` `ses_vid`); önbellek `private`. Kök `/dublaj/ses/...` yoktur. Ses işçisi aynı dosyaları belirteçle `/dublaj/isci/ses/...` altından alır. Bu dosyaları oda kodu ya da işçi belirteci istemeden veren yeni bir uç eklenmez → `tools/test_saklama.py`.
36. **Üyelik bayrağı yasal ön koşullar dolmadan açılmaz; hesap verisinde IP ve düz belirteç yok** (2026-11-23, Güven, 4.8 (a); [[KIO Herkese Açılış Devri]] §4.2). `KIO_HESAP=1` değilse `/hesap/` bağlanmaz (404). Yayında açmak için: sarı boşluklar (2.5), Brevo için KVKK m.9, aydınlatma tablosundaki hesap satırları (Aşama 3, #34) ve `/hesap/` isteklerinin erişim günlüğüne girmesi. Hesap verisi (`hesap.db`) #33'ün dışındadır: `_dublaj` dışında ayrı klasörde kalıcı durur, süreleri `kio/hesap/sureler.py`'de tek yerdedir (silme 30 gün, olay 90 gün, oturum 30 gün, doğrulanmamış hesap 7 gün, onay kaydı 3 yıl). Hesap tablolarında IP yok; oturum ve bağlantı belirteçlerinin yalnız SHA-256 özeti, parolanın yalnız argon2id özeti saklanır. Kayıt, giriş ve sıfırlama bir e-postanın kayıtlı olup olmadığını söylemez. Yazan her istek `X-KIO` başlığı ve Origin denetiminden geçer.

## Değişiklik kontrol listesi
| Değişiklik | Bak |
|---|---|
| Pipeline (transcribe, repair, align, voices…) | `python tools/corpus.py` → taban tabloyla kıyas; hatasız koşu, kapsama / boşlukta gerileme yok |
| Altyazı / render | `python tools/corpus.py --force render`; `qa.png` karelerinde taşma yok (dikey, küçük, RTL) |
| Kural değişikliği | ilgili `VERSION` arttı mı (#10) |
| DeepSeek istemi | `python tools/test_prompts.py` (6/6), istem sürümü arttı mı |
| Oyun (`kio/modes`, `kio/party`) | `python tools/test_dublaj.py` + `python tools/test_oylama.py --ws` + `python tools/test_dinleme.py --ws` (şarkı gerekmez) |
| Bağımlılık | #12; README kurulum sırası ve `requirements.txt` güncel mi. faster-whisper ya da PyAV (`av`) değiştiyse `faster_whisper.decode_audio("<gerçek ses>")` hata vermeden çalışıyor mu ([[KIO Hata Günlüğü]] #23: av 19.0.1 + faster-whisper 1.2.1 uyumsuz) |
| Dublaj: ayrı ses / altyazı (`kio/modes/dublaj`, `tools/ses_iscisi.py`) | `python tools/test_altyazi.py` (ağsız) + `python tools/test_ceviri.py` (ağ ve anahtar gerekmez; dil seçimi, çeviri işi) + `python tools/test_dublaj.py` (yerel; ayrı ses, devralma, altyazı adımları). İşçinin iş biçimi değiştiyse (`isci/is` yanıtı) gönderimden sonra işçi yeniden başlatılır |
| Yeni kalıcı dosya, yeni kişisel veri ya da dış hizmet | #33, #34: oda kapanınca siliniyor mu ya da istisna yazıldı mı; aydınlatma tablosu ve sürüm; `python tools/test_saklama.py` |
| Gizlilik, Koşullar, aydınlatma bandı ya da oda sayfasındaki bir metin | #34: sürüm altı yerde aynı, iki dilde boşluklar aynı, İngilizcede çevrilmemiş metin yok: `python tools/test_hukuk.py` |
| Ayrılmış sesi ya da altyazıyı veren uçlar (`ses_dosya`, `altyazi_dosya`) | #35: `python tools/test_saklama.py` (kök adres ve başka odanın videosu 404) + `python tools/test_ceviri.py` (işçi altyazıyı belirteçle alır) |
| Üyelik (`kio/hesap/`): uç, tablo, süre, e-posta | #36: `python tools/test_hesap.py` (bayrak kapalı 404, CSRF, aynı yanıt, sınırlar, silme ve bakım, veritabanında IP ve düz parola yok); misafir yolu için öteki sınamalar |
| Sunucuya gönderim (`gonder.py`) | #23–#25: çekildi mi, commit edilmemiş değişiklik yok mu, yerel `main` = GitHub'daki `main` mi, oyunda kimse yok mu; sonra [[KIO Sunucu Testi]] A + B. Gönderim bulut ses işçisini de yeniden kurar: `/dublaj/durum` → `isci` (ev işçisi kapalıysa `"Bulut"`) |
| Ses işçisinin dış çağrıları (yt-dlp, Replicate, proxy, DeepSeek) | #13, #27: komut satırında / günlükte gizli değer yok (çalıştırıp `docker compose logs karaokeio-isci`'de yalnız proxy sunucu adı); Replicate isteklerinde User-Agent var; Dockerfile.isci'deki deno yt-dlp'nin istediği en düşük sürümün üstünde mi (günlükte "JS runtimes: deno-…", "unsupported" yok) |
