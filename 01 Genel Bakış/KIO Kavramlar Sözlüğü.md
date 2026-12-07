---
tags: [karaokeio, sozluk]
guncelleme: 2026-10-29
---
# KIO Kavramlar Sözlüğü

Proje: [[KaraokeIO]]. Rapor alanları için ayrıca `README.md` → "Kalite raporu".

| Terim | Anlamı |
|---|---|
| **Kapsama** | Vokal kanalında ses olan sürenin ne kadarını bir kelime kapsıyor. Kıyas içindir; nefes ve arka vokal de sesli sayıldığı için %100 olmaz. |
| **Boşluk** | 2 sn'den uzun, sesli ama sözsüz bölge. |
| **Sızıntı (bleed)** | Onarımın ipucusuz dinleyip hiçbir şey duymadığı boşluk: vokal kanalına sızmış enstrüman (distorsiyonlu gitar, çığlık). Söz eksiği değil. "Sızıntı hariç kapsama" bunları saymaz. |
| **Nida** | Boşlukta yalnız nida / gülme duyulması ("Uh…", "Ooh"); raporda boşluk türü "nida". |
| **İşaretli (flagged)** | Onarımın düzeltemediği pencere. Kelime uydurulmaz, elle yayılmaz. |
| **Sıfır süreli kelime** | Whisper'ın ipucunu kopyalayıp uydurduğu kelimelerin izi. |
| **Uzamış kelime** | > 4 sn, olasılığı < 0.5 kelime; arkasındaki boşluğu örter (Fight "Kulüp" 25 sn). |
| **Döngü** | Aynı satırın art arda ≥ 3 kez duyulması (Gotye nakaratı). |
| **İpucu (hotwords)** | Whisper'a verilen kaynak sözler; `temperature=0` ile. |
| **Kaynak söz** | `lyrics.source.txt`: doğru yazım; zamanlama Whisper'dan gelir. |
| **Solist** | Şarkıcı; "Solist 1, 2, 3…" ilk duyuluş sırasıyla. Gerçek ad `look` alanında. |
| **Parça (part)** | `singers.json`'da bir zaman aralığı + söyleyen solist(ler). Oyunun girdisi. |
| **Segment** | `song.json` → sözler arasındaki 2.5 sn'den uzun enstrümantal boşluklara göre bölüm. |
| **Korpus** | Test şarkılarının tamamı; her değişiklikten sonra koşulup önceki koşuyla kıyaslanır. |
| **Limit-Test** | 14 dosyalık, elle müdahalesiz sınır testi; S1–S9 buradan çıktı ([[KIO Perspektifler]]). |
| **S1–S9** | Pipeline sınırları (ör. S2 Latin alfabesi, S5 sessiz Whisper hataları) → [[KIO Perspektifler]] §1. |
| **K1–K8** | Kullanıcı kararları → [[KIO Karar Günlüğü]]. |
| **Güven (mixdown)** | Telefon kaydının orijinal vokalle hizalama güveni. `MIN_CONF = 0.15` altı "hizalanamadı". İlk gerçek tur 0.497. |
| **Rehber vokal** | `guide.mp3` = enstrümantal + vokal×0.6; şarkıyı ezbere bilmeyen için. |
| **"?"** | Arayüzde uzun açıklamanın yerine duran yuvarlak soru işareti (2026-10-29, Güven: "Bunun bir ismi olsun ''?'' olarak ifade edeceğim"). Fareyle üstüne gelince (telefonda dokununca) açıklama ekranın ortasındaki ayrı panelde açılır. Dublaj'da miks kartında ve Ayarlar'da; kodda `bilgiBtn(başlık, ...paragraflar)`, panel `#bilgi-panel`. |
| **Ev sahibi (host)** | PC'deki QR + sonuç sayfası. PC oyuncu değildir. |
| **ECAPA** | speechbrain ses parmak izi modeli; satır başına parmak izi, 2–4 küme. |
| **LRCLIB** | lrclib.net, anahtarsız açık söz API'si; solist etiketi yok. |
| **Zorlamalı hizalama (forced alignment)** | Metni bilinen sese kelime kelime oturtmak (torchaudio `MMS_FA`); yazıya dökmez, yalnız zaman verir. 6:15'lik videoda 6.3 sn (Whisper 108 sn) → [[KIO YouTube Ses Tasarımı]] "Altyazı ve kim konuşuyor". |
