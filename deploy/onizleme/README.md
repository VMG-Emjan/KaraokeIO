# Önizleme sitesi (sunucu)

Fikir İstasyonu'ndaki tıklanabilir prototipleri internette açar:
`https://karaoke.vmnotebook.cloud/taslak/`. Gerçek oyun değil; sayfalar örnek
veriyle çalışır, her açan kendi kopyasını görür. Sitenin kökünde gerçek oyun
var (`deploy/oyun`); Caddy site bloğu da orada (`deploy/oyun/Caddyfile.site`).

Sunucu Güven'in VPS'i. Aynı makinede sunucudaki öteki projeler de çalışıyor, o
yüzden:
- Konteyner portu dışarı açmaz (`expose`), istek sunucunun ortak Caddy'sinden gelir.
  Caddy'nin docker ağı depoda yazmaz: `KIO_WEB_AG` (sunucuda `docker compose up` öncesi verilir).
- Sunucu adresi ve anahtar depoda yok: `KIO_SUNUCU` / `KIO_ANAHTAR` ya da `~\.kio_sunucu`
  (`deploy/oyun/README.md` → "Sunucu ayarı").
- Caddy **yeniden başlatılmaz**, `caddy reload` ile ayar yüklenir; önce `caddy validate`.
- Caddyfile'ın yedeği alınır (`Caddyfile.bak-<tarih>`).

## Dosyalar

| Burada | Sunucuda |
|---|---|
| `docker-compose.yml` | `/opt/karaokeio/docker-compose.yml` |
| `../oyun/Caddyfile.site` | ortak Caddyfile'ın sonunda (`/taslak/*` buraya) |
| (üretilir) | `/opt/karaokeio/site/index.html` ← `Fikir İstasyonu/parti-arayuzu.html` |
| (üretilir) | `/opt/karaokeio/site/duzeltme-istasyonu.html` ← aynı adlı prototip |

`parti-arayuzu.html` doctype'sız yazılıyor (claude.ai yayını kendisi sarıyor);
sunucuya giderken başına `<!doctype html>` ve `noindex` eklenir.

## Prototip değişince güncelleme

`git pull` sonrası, Güven'in PC'sinde:

```powershell
.venv\Scripts\python.exe deploy\onizleme\yayinla.py
```

Betik iki prototipi hazırlayıp `scp` ile `/opt/karaokeio/site/`'a koyar.
Konteyner yeniden başlatılmaz, dosyalar hemen görünür.
