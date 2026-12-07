---
tags: [karaokeio, moc, proje]
durum: aktif
asama: Faz 0–4 bitti (2026-09-29); Faz 5 (parti modu) sürüyor — ilk gerçek telefon turu başarılı (2026-10-05)
baslangic: 2026-09-28
proje_klasoru: depo kökü (bu notun klasörü) — Emircan'da %USERPROFILE%\…\claudesidian\01_Projects\KaraokeIO
github: https://github.com/VMG-Emjan/KaraokeIO
github_eski: https://github.com/MyNameStartsWithG/KaraokeIO (gizli, arşiv; push yok)
ekip: Güven (MyNameStartsWithG, ortak), Emircan (VMG-Emjan, açık deponun sahibi)
alan: yok — bağımsız kişisel proje
guncelleme: 2026-12-07
---
# KaraokeIO — Başlangıç

> [!todo] Sonraki oturum buradan başlar
> 1. **Durum ve sıradaki iş:** [[KIO Herkese Açılış Devri]] §2 (2026-11-23'ten beri sıradaki işler orada); genel durum [[KIO Plan]] → "1. Durum".
> 2. **Son yapılanlar:** [[LogKareoke]] (en yeni en üstte).
> 3. **Yazmadan önce `git pull`, bitince commit + `git push`.** Bir işi almadan önce yol haritasında satıra `(alan: Ad)` yaz.

Aile içi, çok telefonlu karaoke oyunu. İki parça:
1. **İçerik hazırlama** (`prepare.py`): müzik videosu → vokalsiz enstrümantal, kelime kelime zamanlı sözler, solist bölümleri, karaoke videosu.
2. **Oyun** (`tools/party.py`): web uygulaması, **yalnız Dublaj** (2026-11-02; Hep birlikte ve Sırayla kalktı). Oda kurulur, YouTube videosu gömülü oynar, herkes kendi bölümünü seslendirir.

Kapsam (2026-11-23): site herkese açılacak; işi yalnız Güven ilerletiyor. Yol haritası [[KIO Herkese Açılış Devri]]; karar [[KIO Karar Günlüğü]]. Önceki kapsam "kişisel, aile içi kullanım; hukuk konusu kapsam dışı" idi.
Kod depo kökünde: `prepare.py`, `kio/`, `kio/party/`, `tools/`, `prompts/` → [[KIO Mimari]].

## Aşamalar
| Faz | Konu | Durum |
|---|---|---|
| 0 | Ölçüm ve kanıt altyapısı (`report.json`, `qa.png`, korpus) | ✅ 2026-09-29 |
| 1 | Deterministik düzeltmeler (S1–S4, S8) | ✅ 2026-09-29 |
| 2 | Kendini onaran söz çıkarma (`repair.py`) | ✅ 2026-09-29 |
| 3 | Söz bulucu (LRCLIB), sesten solist (ECAPA), DeepSeek | ✅ 2026-09-29 |
| 4 | Şarkı olmayan içerik (konuşma, nida) | ✅ 2026-09-29 |
| 5 | Oyun: birleştirme motoru, parti modu, gerçek telefon | ⏳ sürüyor (tek telefon ✅ 2026-10-05) |

Ayrıntı ve ölçümler: [[KIO Plan]] → "2. Plan".

## Nereden başlamalı
| Soru | Not |
|---|---|
| **Şu an neredeyiz, sırada ne var?** | [[KIO Plan]] |
| Herkese açılış: yol haritası, hukuk, üyelik | [[KIO Herkese Açılış Devri]] · açık sorular `Verilecek Kararlar/Bekleyen Kararlar.md` |
| Projeyi yeni bir sohbete / başka bir araca tanıtmak | [[KIO Bağlam Başlangıcı]] (tamamını yapıştır) |
| Dün / geçen hafta ne yapıldı? | [[LogKareoke]] |
| Hangi dosya ne yapar, veri nasıl akar? | [[KIO Mimari]] |
| Nasıl kurulur, nasıl çalıştırılır? | [[KIO Çalıştırma ve Ortam]] · `README.md` |
| İki kişi hangi sırayla çalışır, sunucuya nasıl gönderilir / bağlanılır? | [[KIO Çalıştırma ve Ortam]] → "Çalışma düzeni", "Sunucu erişimi" |
| Neyi asla bozmamalı? | [[KIO Değişmezler]] |
| Daha önce hangi hatalar yaşandı? | [[KIO Hata Günlüğü]] |
| Değişiklikten sonra ne koşulur? | [[KIO Test ve Doğrulama]] |
| İnternetteki sunucu sağlam mı? | [[KIO Sunucu Testi]] |
| Telefonda (Android) ne sınandı, ne kaldı? | [[KIO Android Test Turu]] |
| Neden böyle? (K1–K8 ve kullanıcı kararları) | [[KIO Karar Günlüğü]] |
| Tasarım ilkeleri, S1–S9 sınırları | [[KIO Perspektifler]] |
| Terimler (kapsama, sızıntı, solist, güven…) | [[KIO Kavramlar Sözlüğü]] |
| Her YouTube linki: ayrı ses tasarımı (bel kemiği) | [[KIO YouTube Ses Tasarımı]] |
| Oda sistemi ve final ses miksi (plan) | [[KIO Oda ve Final Miks Planı]] |
| Plana girmemiş fikirler, prototipler | [[KIO Fikir İstasyonu]] |

## Klasör düzeni
| Klasör | İçerik |
|---|---|
| `00 Araştırma/` | perspektifler, S1–S9 sınırları |
| `01 Genel Bakış/` | plan ve durum, mimari, çalıştırma ve ortam, sözlük |
| `05 Kalite/` | değişmezler, hata günlüğü, test ve doğrulama |
| `06 Kararlar/` | karar günlüğü |
| `Günlük İlerleme/` | `LogKareoke.md` — tek günlük, `merge=union` |
| `Fikir İstasyonu/` | plana girmemiş fikirler ve tıklanabilir prototipleri (`.html`, tarayıcıda açılır) |

Kod klasörleri (`kio/`, `tools/`, `prompts/`) not içermez. `02 Gereksinimler/`, `03 Veri Modeli/`, `04 Akışlar/` gerekince açılır (boş klasör tutulmaz).

## Kasa kuralları
- **Bağımsız proje:** ESEM ve kasadaki diğer projelerle (Teklif, Hakediş, Esem Yapı Websitesi) bağlantısı yok. Notlar yalnız kendi içinde bağlanır; başka projeye `[[bağlantı]]` verilmez, alan (`02_Areas`) yok.
- **İki kişi aynı depoda:** önce `git pull`, sonra yaz, bitince commit + `git push`. Ayrıntı [[KIO Plan]] başındaki "İki kişi çalışırken". Kod ve sunucu için sıra (çek → yerelde dene → GitHub'a gönder → sunucuya yaz; zorla gönderim yok): [[KIO Çalıştırma ve Ortam]] → "Çalışma düzeni".
- **Tek günlük:** her anlamlı adım [[LogKareoke]]'nin en üstüne, başlık `### YYYY-MM-DD · Ad (konu)`. Ayrı günlük dosyası açılmaz. Aynı anda eklenen kayıtlar `merge=union` ile ikisi de kalır.
- **Not adları `KIO …` önekli** ve benzersiz: Emircan'ın kasası tek bir ad alanı, ilgisiz projelerin `Mimari`, `Karar Günlüğü` notlarıyla ad çakışmasın diye. Bağlantı `[[Not Adı]]`.
- Kasaya medya, şarkı klasörü, `.venv` konmaz; `songs/`, `_party/`, `_corpus/` zaten `.gitignore`'da. Yalnız yol ve özet yazılır.
- Sayılar (kapsama, boşluk, güven, sürüm) koddaki / son korpus koşusundaki duruma göre; değişince [[KIO Plan]] ve ilgili not birlikte güncellenir.
- Doğrulanmamış bilgi "doğrulanmadı" diye işaretlenir. Eski kayıt silinmez, düzeltme notu düşülür.
- **Emircan'ın kasasında:** bu klasör kasanın git deposunda yok sayılır (`claudesidian/.gitignore`). Not değişiklikleri **bu depoya** commit edilir; `hafiza` agent'ı da öyle yapar.
