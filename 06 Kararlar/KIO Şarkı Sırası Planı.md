---
tags: [karaokeio, plan, tasarim]
guncelleme: 2026-11-04
---
# KIO Şarkı Sırası Planı

Bu not, Dublaj odasında **oyuncuların sıraya şarkı (YouTube videosu) eklemesinin** planıdır.

İstek 2026-11-02 (Güven, aynen): "we are going to add list option where players can que up to 3 songs, we need to discuss that".
**Durum (2026-11-02):** uygulandı (§5). Dört temel karar seçeneklerden (§2); §3'teki ayrıntılar rehberdeki tıklanabilir taslak denendikten sonra onaylandı (Güven, aynen: "taslak guzel bunu uygulamaya gecirelim").
Proje: [[KaraokeIO]] · yol haritası [[KIO Plan]] (madde 19) · ilgili: [[KIO Raporlama ve Oylama Planı]] (uygunsuz şarkı için oylama).

> [!important] Kısa özet
> - Her oyuncu sıraya **en çok 3** şarkı ekler.
> - Sıradakiler **oyla öne alınır**: herkes beğendiği şarkıya 👍 verir, en çok 👍 alan önde.
> - Sıradakine **İndirme'de herkes hazır olunca** geçilir.
> - Üstteki link kutusu artık **sıraya ekler**; oda boşsa ilk şarkı hemen açılır.
> - Şarkıyı sıradan yalnız **ekleyen** çıkarır.

## 1. Bugün ne var
- **Link kutusu:** üst çubukta "YouTube linki yapıştır → Aç". Biri basınca video herkeste hemen değişir (`set_video`).
- **Video geçmişi:** odanın her videosu `room.videos`'ta bölüm ve kayıtlarıyla kalır. Geri açılan video kaldığı yerden devam eder.
- **Bölümler:** Çekim → Hype → İndirme (`ASAMA`). Bir sonraki bölüm, çevrimiçi herkes "Hazırım / Devam" deyince açılır.

## 2. Kararlar (Güven, 2026-11-02, seçeneklerden)

| Soru | Cevap |
|---|---|
| Sıra düzeni | **Oyla öne al:** herkes sıradaki şarkılara 👍 verir, en çok oy alan önde |
| Ne zaman geçilir | **İndirme'de herkes hazır** (önerilen): İndirme'de "⏭ Sıradaki şarkı"; çevrimiçi herkes basınca sıradaki açılır |
| Link kutusu | **Sıraya ekler** (önerilen): oda boşsa ilk eklenen hemen açılır, sonrası sıraya girer |
| Kim çıkarır / değiştirir | **Yalnız ekleyen** (önerilen): uygunsuz şarkı için oylama (raporlama sistemi) |

## 3. Kurallar (onaylandı 2026-11-02)
1. **Oy:**
   - kişi başına, şarkı başına bir 👍; geri alınabilir;
   - kendi eklediği şarkıya oy veremez.
2. **Eşitlik:** oyları eşit olan şarkılardan önce eklenen önde.
3. **Hak:** sıradaki ve çalan şarkılar 3'e sayılır. Şarkı çalıp bitince (sıradakine geçilince) ya da ekleyen çıkarınca hak geri gelir.
4. **Aynı video:** sırada ya da çalıyorsa tekrar eklenemez. Daha önce çalmışsa eklenebilir (kayıtları yerinde kalır).
5. **Sıra boşken:** İndirme'de "⏭ Sıradaki şarkı" düğmesi görünmez; oda son videoda kalır. 2026-12-25'ten beri kart gizlenmez, "Sırada şarkı yok" der ve uygulamada "🎵 Dosya ekle" düğmesi gösterir (nasıl geçileceği anlaşılmıyordu). Kart İndirme'de sağ sütunun en üstünde.
6. **Ayrı ses:** sıraya eklenen her video için ayrı ses işçiye hemen gönderilir (`ses.iste`), sırası gelince hazır olur.
7. **Uygunsuz şarkı:** ekleyen dışındakiler "🗳️ Sıradan çıkarılsın mı?" oylaması açabilir; [[KIO Raporlama ve Oylama Planı]]'ndaki kurallarla, yeni tür `sira`.
8. **Görünüm:** sağ sütunda "Sıradakiler" kartı. Her satırda küçük resim, başlık, ekleyenin avatarı, 👍 sayısı; kendi şarkılarında ✕ işareti. Kart başlığında "senin hakkın 2/3" (2026-11-04, Emircan: "N hakkın kaldı" / "hakkın doldu" oldu, kural aynı).
9. **Kalıcılık:** sıra `state.json`'a girer, sunucu yeniden başlarsa yerinde kalır. Oda kapanınca sıra da gider.

## 4. Mimari (taslak)
- **Sunucu** (`kio/modes/dublaj/server.py` veya yeni `sira.py`):
  - durum: `room.sira = [{id, vid, kim, at, oy: [pid]}]`;
  - WS: `sira_ekle {url}`, `sira_cikar {id}`, `sira_oy {id, evet}`, `sira_gec` (İndirme'de "Hazır" ile birlikte, `asama` akışına bağlanır);
  - `state` iletisine `sira` (sıralanmış) eklenir;
  - `set_video` yalnız oda boşken ve sıradan geçişte çağrılır.
- **İstemci** (`index.html`): link kutusu `sira_ekle` yollar; "Sıradakiler" kartı; İndirme'de "⏭ Sıradaki şarkı".
- **Sınama:** `tools/test_sira.py` (ağsız sıralama kuralları + `--ws`), `test_dublaj` link adımı sıraya göre güncellenir.

## 5. Uygulama (2026-11-02)
- **Sunucu:** `kio/modes/dublaj/sira.py` (`HAK = 3`, `sirali`, `hak`, `view`, `gecis_bak`, `handle`). `Room.sira = [{id, vid, title, kim, at, oy}]` ve `Room.calan_kim` state.json'da; `Room.gecen` ("⏭" diyenler) bellekte. Durum yayınında `sira: {liste (sıralı), calan_kim, gecen, hak}`.
- **Geçiş:** `gecis_bak` İndirme'deki çevrimiçi herkes "⏭" deyince en öndekini açar; çıkanın ve İndirme'den dönenin basışı düşer. Bağlantı kopunca (`ws_handler`) ve aşama değişince (`asama`) de bakılır. Açılış `set_video(..., title, duyuru)` ile: oda Çekim'e döner, önceki videonun bölümleri ve kayıtları yerinde.
- **Oylama:** çekirdekte yeni tür `sira` (`kio/oylama.py` `TURLER`); hedef şarkı kimliği, oy veremeyen ekleyen. Geçince şarkı sıradan çıkar ve ceza hemen geri alınır (aynı video yeniden eklenebilir). Şarkı bu arada çıkarılır ya da açılırsa oylama sonuçsuz kapanır.
- **Sayfa:** "+ Sıraya ekle" düğmesi; sağ sütunda oylama bandının altında "Sıradakiler" kartı; 🗳️ yalnız odada 3+ kişi çevrimiçiyken (daha azında oylama açılamıyor); İndirme'de geçiş kartı (`#hazirkart`) "Sıradaki şarkı" olur, telefonda kopyası İndirme panelinde. Kapak resmi `i.ytimg.com/vi/<video>/mqdefault.jpg`.
- **Plandan küçük farklar:** (1) Açık videonun linki yeniden gelince uyarıyla birlikte `ses.iste` yine çağrılır: eksik ses / altyazı istenir, eski "Aç"ın yaptığı buydu. (2) Ses sınırına takılıp "hata"da kalan şarkının sesi sırası gelince bir kez daha istenir. (3) Sohbete "X sıraya bir şarkı ekledi." yazılır; başlık o an henüz gelmemiş olabileceği için duyuruda yok, kartta var.
- **Sınama:** `tools/test_sira.py`: birim; `--ws` (ekleme, 3 hak, aynı / açık video, bozuk link, 👍 sırası, kendi şarkına oy yok, yalnız ekleyen çıkarır, `sira` oylaması, ⏭ yalnız İndirme'de, dönenin basışı düşer, basmayan çıkınca geçiş, kalıcılık, boş odada ilk şarkı hemen); `--sayfa` (üç tarayıcı: kutu, kart, 👍 ile öne geçme, ✕, İndirme'de ⏭, telefonda kart taşmıyor).
