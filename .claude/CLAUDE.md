# KaraokeIO: Claude Code talimatı

Ortak depo (Güven + Emircan). Kod ve notlar aynı depoda; notlar kodun tek doğru kaynağıdır.
2026-11-23'ten beri işi yalnız Güven ilerletiyor (Emircan projede; ona sorulacaklar Güven'e sorulur). Hedef sitenin herkese açılması: `06 Kararlar/KIO Herkese Açılış Devri.md`.
Bu dosya kısa tutulur: ayrıntı notlarda durur, burada yalnız "önce neye bak" ve çiğnenmeyecek kurallar var.

## İşe başlamadan önce oku

Yeni oturumda tek giriş noktası `yeni_context.md`: okuma sırası, işe göre notlar, başlangıç kontrolü. Aşağıdakiler onun kısa hali.

- `KaraokeIO.md` (merkez not): nereden başlanır.
- `01 Genel Bakış/KIO Çalıştırma ve Ortam.md`: çalışma düzeni, **kimin bilgisayarında ne kurulu** (Python ortamı, GPU, şarkılar, sunucu anahtarı), yerelde çalıştırma. Ortam kurmadan ya da paket yüklemeden önce buraya bak: gereken ortam büyük olasılıkla zaten var.
- `05 Kalite/KIO Değişmezler.md`: çiğnenmeyecek kurallar.
- `Günlük İlerleme/LogKareoke.md`: son yapılanlar, en yeni en üstte.

## Çalışma düzeni

1. Önce çek: `git pull`.
2. Yerelde çalış ve dene.
3. `git push origin main`. Reddedilirse tekrar çek, birleştir, sonra gönder. **Zorla gönderim (force push) yapılmaz.**
4. Yerel kopya GitHub'daki `main` ile aynıyken sunucuya yaz: `python deploy\oyun\gonder.py`. Betik denetim yapmaz (çalışma klasöründe ne varsa gönderir) ve oyunu yeniden başlatır; göndermeden önce kimsenin oynamadığına bak.

## Kurallar

- Her mod kendi klasöründe durur: `kio/modes/<ad>/` ve `kio/modes/__init__.py`'deki `MODES` satırı. Ortak sayfalara (`kio/party`, `kio.css`, `kio.js`) Güven'e sorulmadan dokunulmaz; görünüm için ortak `/kio.css` + `/kio.js` kullanılır.
- Commit, push ve sunucuya gönderim Güven'in açık onayıyla yapılır. Gizlilik ve Kullanım Koşulları sayfalarındaki sarı boşluklar (`Verilecek Kararlar/Bekleyen Kararlar.md` 2.5) dolmadan `gonder.py` çalıştırılmaz: boşluklar herkese açık sayfada görünür.
- Sunucuda kod elle düzenlenmez. Sunucudaki öteki projelere ve ortak Caddy'ye dokunulmaz. Sunucu adresi ve anahtar yolu depoda değil, her PC'de `~\.kio_sunucu`'da. Ayrıntı: `deploy/oyun/README.md`.
- Düz `pip install -r requirements.txt` yapılmaz (CUDA torch'u bozar).
- Gizli değerler (`.env`, SSH anahtarı) depoya ve notlara girmez. Anahtar dosyasının içeriği okunmaz; yalnız yolu kullanılır.
- Gizli anahtar dosyası sohbete `@` ile eklenmez (eklenirse içerik oturuma girer; 2026-10-20'de oldu, yenileme kararı Güven'in).
- SSH reddedilirse (`Permission denied`) en çok bir kez daha dene, sonra dur: sunucuda birkaç hatalı denemede geçici engel. Önce Güven'e sor: anahtar değişmiş olabilir.
- Notlar: adlar `KIO …` önekli, dil Türkçe, bağlantı `[[Not Adı]]`, tek günlük `LogKareoke.md`. Kod değiştiyse ilgili not ve günlük aynı işte güncellenir.

## Sınama

Site yalnız Dublaj (Hep birlikte 2026-11-02'de kalktı); sınamalar şarkı istemez.

- `python tools/test_dublaj.py`
- `python tools/test_oylama.py --ws`, `python tools/test_sira.py --ws`, `python tools/test_dinleme.py --ws`
- `python tools/test_ceviri.py` (altyazı dili ve çevirisi; ağ ve anahtar gerekmez)
- `python tools/test_saklama.py` (oda kapanınca ses ve altyazı silinir, erişim günlüğü; ağ gerekmez)
- `python tools/test_hukuk.py` (hukuk sayfaları, metin sürümü altı yerde aynı, İngilizce çeviri, rapor düğmeleri; ağ gerekmez)
- `python tools/test_sunucu_ayar.py` (gönderme betiklerinin sunucu ayarı `~\.kio_sunucu`; bağlanmaz)
- `python tools/test_hesap.py` (üyelik çekirdeği `kio/hesap`; ağ gerekmez, `argon2-cffi` gerekir)
- `python tools/test_uygulama.py [--arayuz]` (masaüstü uygulaması `app/`: yerel ayırıcı ve Electron ekranı; uygulamanın kendi ortamı `app/.venv-app` gerekir, depodaki `.venv`'e paket kurulmaz)

Ayrıntı ve son sonuçlar: `05 Kalite/KIO Test ve Doğrulama.md`.

## Bu bilgiyi güncel tut

Bir oturumda ortamla ilgili sürpriz çıkarsa (kurulu sanılan yok, yok sanılan var), `KIO Çalıştırma ve Ortam` notuna tarihle yaz. Bu dosyaya yalnız kural ya da "önce şuna bak" niteliğinde şeyler eklenir.

Büyük bir değişiklikten sonra (yeni mod, site yapısı, çalışma düzeni, ortam) `01 Genel Bakış/KIO Bağlam Başlangıcı.md`'yi de güncelle: proje başka sohbetlere o dosyayla tanıtılıyor.
