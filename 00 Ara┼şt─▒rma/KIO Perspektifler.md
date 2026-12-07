---
tags: [karaokeio, arastirma]
---
# Pipeline'ı sınırların ötesine taşımak: kullanılacak perspektifler

Kaynak: `%USERPROFILE%\Desktop\Skills\agency-agents` (326 ajan tanımı).
Bu dosya, o ajanlardan KaraokeIO pipeline'ına gerçekten yarayanları seçer ve
her birinin kurallarını bu projenin somut sorunlarına çevirir. Ajan metinleri
genel amaçlı (web, SaaS, kurumsal); burada sadece bizim işimize dokunan kısım var.

Plan aşamasında her iş kalemi, aşağıdaki sınırlardan (S1…S9) birine ve en az
bir perspektife bağlanmalı.

---

## 1. Çözülecek sınırlar (limit testi, 14 dosya, 2026-09-29)

Test: `KaraokeIO-Test\Yapilmayanlar` → `KaraokeIO-Test\Limit-Test`, sadece
`prepare.py --lang auto --max-seconds 60`, elle müdahale yok. 14/14 üretildi.

| # | Sınır | Kanıt |
|---|---|---|
| S1 | Küçük ve dikey videoda yazı ekrandan taşıyor | Super Idol 208×360, Arapça klip 192×144, Rusça 480×360. Yazı boyutu sadece yüksekliğe bağlı (`height*0.068`, en az 36px), yan boşluklar sabit 90px. |
| S2 | Latin alfabesi kuralı sadece Çincede işliyor | ja, ar, ru orijinal yazıyla kaldı (`romanize.SUPPORTED = {"zh"}`). |
| S3 | Arapça (RTL) metinde `\kf` dolumu soldan sağa | Arapça klip karesi: vurgu satırın yanlış ucunda. |
| S4 | Karışık yazıda kelime sınırları bozuk | Çince içinde "S u p e r I d o l", "1 0 5 du". Japonca içinde "IwishI wereabird". |
| S5 | Whisper'ın sessiz hataları elle bulunuyor | Tekrar döngüsü (Gotye nakaratı), şarkı sonunda ipucunu kopyalama (sıfır süreli kelimeler), sesli bölgede kelime yok (Ezhel 25 sn, Eminem iki boşluk). Bugün hepsini ben gözle bulup pencere pencere yeniden dinlettim. |
| S6 | Dil algılama güvensizken kör gidiyor | videoplayback.mp4: %39 güvenle "ja", çıktı anlamsız. |
| S7 | Konuşma, gülme ve anlamsız seslerde kapsam düşük | ATMA TÜRKÜ 17–50 sn neredeyse boş. "Hello Everynyan" yanlış. |
| S8 | Videoda gömülü altyazı varsa üst üste biniyor | Attack on Everynyan. |
| S9 | Etiketli söz yoksa solist ataması yok | Söz bulma, etiket çıkarma ve sansür açma bugün elle yapıldı. Etiket yoksa tını kümeleme elle yapıldı (maNga). |

---

## 2. Seçilen perspektifler

### 🎙️ Voice AI Integration Engineer — ana perspektif
`engineering/engineering-voice-ai-integration-engineer.md` · Sınırlar: **S5, S6, S7, S9**

Bize uyarlanmış kurallar:
- **Düşük güven silinmez, işaretlenir.** Bugün `no_speech_prob > 0.8` segmentleri sessizce atılıyor. Şüpheli segment `lyrics.json`'da bayrakla kalmalı, rapora düşmeli.
- **Girdiyi doğrula, sonra modele ver.** `ffprobe` ile yazı/ses akışı, süre ve sessizlik oranı. SNR ve kırpılma ölçümü "bu kayıttan iyi sonuç çıkmaz" uyarısı üretmeli, sessizce kötü çıktı vermemeli.
- **Dil değişimi algılama.** Tek bir global dil yerine pencere pencere dil tespiti. %39 gibi düşük güvende tek karar vermek yerine pencerelerin çoğunluğu, gerekirse işaret.
- **Diarization ayrı bir aşama.** `pyannote` (bilinen solist sayısı verilirse çok daha iyi) ya da bugün elle yaptığımız ECAPA tını kümelemesi. Şarkıcı etiketi her aşamada korunmalı.
- **Zaman damgası asla atılmaz.** Mevcut tasarımla uyumlu. Kelime zamanlarına dokunan her düzeltme yeni zaman üretmeli, eskisini `lyrics.whisper.json`'da saklamalı.

### 🧬 AI Data Remediation Engineer — kendini onaran pipeline
`engineering/engineering-ai-data-remediation-engineer.md` · Sınırlar: **S5**, S7

Bugün elle yaptığımız "hatayı gör → o pencereyi yeniden dinlet → kopyayı sil" döngüsü bu ajanın tarif ettiği katman.
- **Önce deterministik tespit, sonra onarım.** Anomali aileleri belli ve azdır:
  1. Sesli bölgede kelime yok (vokal RMS var, kelime yok).
  2. Aynı kaynak satırın art arda ≥3 kez eşleşmesi (tekrar döngüsü).
  3. Sıfır ya da neredeyse sıfır süreli kelime zinciri (ipucu kopyası).
  4. Kaynak satırının hiç duyulmaması.
  5. Pencere sınırında çift kelime.
- **Aileye göre sabit onarım.** Pencereyi daraltıp ipucuyla yeniden dinlet (`rewindow.py` → pipeline aşaması), zinciri sil, sınırı tekilleştir. AI kelime uydurmaz, sadece hangi onarımın uygulanacağına karar verebilir.
- **Kayıp yok kuralı:** `sesli süre = kapsanan süre + işaretli süre`. Hesap tutmuyorsa şarkı "tamam" sayılmaz. Bugünkü `hint_sha` ve `edits` alanları bu denetim izinin başlangıcı. Her otomatik düzeltme `edits`'e sebebiyle yazılmalı.
- **Onarılamayan karantinaya.** İki denemede de duyulmayan bölüm (Fight Kulüp 0:58–1:02 gibi) elle yayılmaz, işaretlenir ve raporda görünür.

### 🌍 Internationalization Engineer — yazı sistemleri
`engineering/engineering-i18n-engineer.md` · Sınırlar: **S2, S3, S4**, S1

- **"Sadece Çincede çalışıyorsa, neredeyse çalışıyor demektir."** Latin harfine çevirme dil başına bir eklenti olmalı:
  - zh: pypinyin (var)
  - ja: kana/kanji → Hepburn (ör. pykakasi/cutlet)
  - ru: tablo tabanlı transliterasyon
  - ar: harekesiz yazıdan okunuş belirsiz, kalite sınırı açıkça söylenmeli
  - ko ve diğerleri: sonra
- **Grafem ve yazı-sistemi farkındalığı.** Tokenler yazı sistemine göre bölünmeli: CJK karakteri tek tek, Latin/rakam dizisi bütün. S4 buradan çözülür (`errors=lambda s: list(s)` Latin dizisini harflere bölüyor).
- **RTL mimari bir karar, sonradan yama değil.** Latin alfabesi kuralı Arapçayı zaten LTR'ye çeviriyor. Orijinal yazı modu (`--script orig`) için ya dolum yönü tersine çevrilmeli ya da RTL'de kelime kelime vurgu yapılmalı.
- **Metin genişlemesi için tasarla.** Satır uzunluğu karakter sayısıyla değil, render edilen genişlikle sınırlanmalı. Bu da S1'in kök nedeni.
- **Her özellik bir RTL ve bir CJK örneğiyle doğrulanır.** Limit korpusunda ikisi de var.

### 🎬 Video Streaming Engineer — render ve görüntü
`engineering/engineering-video-streaming-engineer.md` · Sınırlar: **S1, S8**

- **Kaynağı profille, sonra karar ver.** Çözünürlük, en-boy oranı (dikey, kare, yatay), gömülü altyazı. Tek tip ayar ("height × sabit") yerine içeriğe göre.
- **Küçük kaynakta tuval büyütülür.** 192×144'ü olduğu gibi kodlamak yerine en az ~720p tuvale ölçekle ya da dolgu yap. Altyazı ölçüsü tuvale göre yazılır (bugün sadece sesli kaynakta `BG_SIZE` kullanılıyor).
- **Yazı boyutu `min(genişlik, yükseklik)` ve satır başına hedef karakterden** türetilmeli. Yan boşluklar orantılı olmalı.
- **Gömülü altyazı tespiti.** Alt bantta kareler arası metin benzeri kenar yoğunluğu var mı bakılır. Varsa sözler üste alınır ya da yarı saydam zemin bandı eklenir.
- **Ölçümü en kötü durumda yap.** Doğrulama korpusunda en küçük ve en dikey video her zaman bulunur.

### 🧬 Prompt Engineer — yapay zeka API'si girerse
`engineering/engineering-prompt-engineer.md` · Sınırlar: **S9**, S5, S6, S7

Karar gerektiren işler (söz sayfası bulma, etiket normalizasyonu, sansür açma, solist yargısı, hatalı bölüm sınıflandırma) bir LLM'e verilecekse:
- **Çıktı biçimi önce tanımlanır.** JSON şeması, örneğin `{"labels":[{"line":12,"singers":["Ceza"]}], "confidence":0.8}`. Serbest metin yok.
- **Prompt'lar sürümlenir** (`prompts/*.md` + changelog), `temperature=0` ile test edilir.
- **Her prompt en az 3 test vakasıyla gelir.** Mutlu yol (etiketli Fight Kulüp), kenar durum (etiketsiz maNga), hata durumu (sözü olmayan meme sesi).
- Bu, Data Remediation'daki **"AI mantık üretir, veriye dokunmaz"** kuralıyla birleşir. LLM "şu satırlar Ceza'nın" der, zamanlamayı pipeline hesaplar.

### 📸 Evidence Collector + 🧐 Reality Checker — doğrulama
`testing/testing-evidence-collector.md`, `testing/testing-reality-checker.md` · Tüm sınırlar

- **Kanıt yoksa çalışmıyor.** Her şarkıda otomatik `qa.png` kontak sayfası: her solist değişiminden ve her bölümden kare. Bugün bunu elle `ffmpeg` ile yapıyorum, pipeline aşaması olmalı.
- **Varsayılan durum "EKSİK VAR".** İlk uygulamada 3–5 sorun beklenir. "Sıfır sorun" raporu şüphe sebebidir.
- **Limit korpusu regresyon setidir.** 14 dosya + 8 tam şarkı her değişiklikten sonra yeniden koşulur, önce/sonra kareleri yan yana konur.

### 📐 Statistician — ölçüm disiplini
`academic/academic-statistician.md` · S5, S6, S7

- **Ölçütler önceden belirlenir.** Sesli süre kapsama %, kaynakla eşleşen kelime %, işaretli bölüm sayısı, dil güveni. Varsa referans sözle WER.
- **Tek şarkıya bakıp karar verilmez.** Bunu zaten yaşadık: `condition_on_previous_text` bir şarkıda iyi görünüp Eminem'i çökertmişti. Her ayar değişikliği en az korpus alt kümesinde matrisle ölçülür.
- **Belirsizlik raporlanır.** "Düzeldi" değil, "22 şarkının 19'unda kapsama arttı, 2'sinde değişmedi, 1'inde düştü".

### 🗺️ Workflow Architect — hata yolları
`specialized/specialized-workflow-architect.md` · S5, S9 ve API entegrasyonu

- **Sadece mutlu yol tasarlanmaz.** Her aşama için şu yollar tanımlanır:
  - Söz bulunamadı
  - Site 403 döndü
  - API zaman aşımına uğradı ya da kota bitti
  - GPU belleği doldu
  - Dil belirsiz
- **Her aşamanın görünür durumu olur.** Kullanıcı ne görüyor (log satırı / `report.json`), diskte ne var, yeniden çalıştırınca ne olur (bugünkü adım atlama mantığı).

### 🪡 Minimal Change Engineer — uygulama disiplini
`engineering/engineering-minimal-change-engineer.md` · Tüm işler

- Her sınır ayrı, küçük bir değişiklik. "Hazır dokunmuşken" genişletme yok.
- Varsayımsal bayrak eklenmez. `--max-seconds` gibi bayraklar gerçek bir ihtiyaçtan doğar.
- Kapsam dışı görülen şey not edilir, sessizce eklenmez.

### 🔐 Secrets & Credential Engineer — API anahtarı
`security/security-secrets-credential-engineer.md` · API entegrasyonu

- Anahtar ortam değişkeninde ya da `.env`'de durur. `.env` git'e girmez.
- Anahtar loglanmaz, `song.json`'a yazılmaz. `run()` komut satırını basıyor, anahtar asla argüman olarak geçmez.
- İleride çok cihazlı oyunda anahtar sadece sunucuda durur, tarayıcıya asla inmez.

---

## 3. Sınır × perspektif matrisi

| Sınır | Ana perspektif | Destek |
|---|---|---|
| S1 küçük/dikey video | Video Streaming | i18n (genişleme), Evidence |
| S2 Latin alfabesi | i18n | Evidence |
| S3 RTL dolum | i18n | Video Streaming |
| S4 karışık yazı | i18n | — |
| S5 sessiz Whisper hataları | Data Remediation | Voice AI, Statistician, Prompt |
| S6 düşük dil güveni | Voice AI | Statistician |
| S7 konuşma/anlamsız ses | Voice AI | Prompt (API), Statistician |
| S8 gömülü altyazı | Video Streaming | Evidence |
| S9 solist/söz otomasyonu | Voice AI (diarization) | Prompt, Workflow, Secrets |

## 4. Tüm işlerde geçerli ortak ilkeler

1. **AI karar verir, pipeline uygular.** Model çıktısı yapılandırılmış veri (JSON) olur. Zamanlama ve metin dönüşümü deterministik koddur.
2. **Hata silinmez, işaretlenir.** Her şarkı bir `report.json` ile çıkar: kapsama, işaretli bölümler, yapılan otomatik düzeltmeler.
3. **Kanıt pipeline'ın ürünüdür.** `qa.png` her çalıştırmada üretilir.
4. **Korpus regresyonu.** `Limit-Test` + tam şarkılar, önce/sonra karşılaştırması.
5. **Küçük değişiklikler.** Sınır başına bir değişiklik, her birinin kendi doğrulaması olur.

## 5. Plan aşamasında kararı sana ait sorular

1. **Yapay zeka API'si:** S9 ve S5'in yargı kısmı bir LLM API'siyle mi yapılsın, yoksa önce tamamen yerel mi kalalım (pyannote, yerel küçük model)? API seçilirse hangi sağlayıcı?
2. **Latin alfabesi kapsamı:** Hangi diller öncelikli? Önerim ja, ru, ar, ko.
3. **Gömülü altyazı (S8):** Sözler üste mi taşınsın, yoksa alta zemin bandı mı eklensin?
4. **Konuşma içerikleri (S7):** Şarkı olmayan meme sesleri de karaoke'ye girsin mi, yoksa pipeline "bu şarkı değil" diye işaretleyip geçsin mi?
5. **pyannote:** HuggingFace hesabı ve token gerektiriyor. Kabul mü, yoksa bugünkü ECAPA kümelemesini mi otomatikleştirelim?

---

## Ek: bakılıp alınmayanlar

- **Game Audio Engineer:** FMOD/Wwise ve oyun içi ses motoru odaklı, bizim ayrıştırma ve ASR işimize dokunmuyor.
- **UI Designer / UX Architect:** Web bileşen sistemleri. Altyazı okunabilirliği Video Streaming ve i18n altında ele alındı.
- **AI Engineer:** Genel ML listesi, Voice AI daha spesifik.
- **Model QA:** Reality Checker'la örtüşüyor. "Kendi yaptığını denetleme" ilkesi ileride bağımsız bir denetim ajanıyla uygulanabilir.
- **Oyun aşaması için sonra:** Game Designer, Realtime Collaboration Engineer, Backend Architect. Çok cihazlı kayıt ve birleştirme sistemi başladığında.
