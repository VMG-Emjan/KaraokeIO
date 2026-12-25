// Ayırıcı ekranı sınaması (Playwright, Electron). tools/test_uygulama.py --arayuz çağırır:
//   node test/arayuz.test.js <ses.mp3> <sozler.lrc>
// KIO_TEST=1: pencere gizli, sürükle-bırak yerine testEkle / testSoz, dışa aktarma KIO_TEST_DISA'ya.
// Ekran görüntüsü: KIO_TEST_GORUNTU klasörüne (verilirse).
const { _electron: electron } = require('playwright');
const path = require('path');
const fs = require('fs');
const os = require('os');

const [mp3, lrc] = process.argv.slice(2);
const gecici = fs.mkdtempSync(path.join(os.tmpdir(), 'kio-arayuz-'));
const disa = path.join(gecici, 'disa');
const goruntu = process.env.KIO_TEST_GORUNTU;
let hata = 0;
const bak = (kosul, ad) => { console.log((kosul ? '  ✓ ' : '  ✗ ') + ad); if (!kosul) hata++; };

(async () => {
  // KIO_TEST_EXE: paketlenmiş uygulama (dist/win-unpacked/KaraokeIO.exe). O zaman PATH yalnız Windows klasörleri:
  // sistemdeki Python ve ffmpeg görünmez, uygulama yalnız kendi getirdikleriyle çalışmalı.
  const exe = process.env.KIO_TEST_EXE;
  const ortam = { ...process.env, KIO_TEST: '1', KIO_KUTUPHANE: path.join(gecici, 'kutuphane'), KIO_TEST_DISA: disa, KIO_LRCLIB: '0' };
  if (exe) { delete ortam.KIO_APP_PY; ortam.PATH = `${process.env.SystemRoot}\\System32;${process.env.SystemRoot}`; }
  const app = await electron.launch(exe ? { executablePath: exe, args: ['--mute-audio'], env: ortam } : { args: ['--mute-audio', path.join(__dirname, '..')], env: ortam });
  const sayfa = await app.firstWindow();
  const konsol = [];
  sayfa.on('console', (m) => { if (m.type() === 'error') konsol.push(m.text()); });
  sayfa.on('pageerror', (e) => konsol.push(String(e)));
  try {
    await sayfa.waitForSelector('#cihaz:not(:text("…"))', { timeout: 30000 });
    const cihaz = await sayfa.textContent('#cihaz');
    bak(/^(CPU|GPU: .+)$/.test(cihaz), `cihaz rozeti: ${cihaz}`);
    bak(await sayfa.isVisible('#bos'), 'boş kütüphane yazısı');
    bak(await sayfa.isVisible('#bosEkran') && !(await sayfa.isVisible('#calar')), 'çalar şarkı seçilmeden kapalı');

    // köprü dar mı: Node yok, yol yazıp dosya okutan işlev yok
    const kopru = await sayfa.evaluate(() => ({ require: typeof require, process: typeof process, ekle: typeof kioApp.ekle, anahtarlar: Object.keys(kioApp).sort() }));
    bak(kopru.require === 'undefined' && kopru.process === 'undefined', 'sayfada Node yok');
    bak(kopru.ekle === 'undefined', 'sayfa elle yol veremez (ekle yok, yalnız ekleDosyalar)');
    const sahte = await sayfa.evaluate(() => kioApp.ekleDosyalar([new File(['x'], 'sahte.mp3')]));
    bak(sahte[0] && /yolu yok/.test(sahte[0].hata || ''), 'sayfanın ürettiği File reddedilir');

    // sürükle-bırakın yerine: dosyayı köprünün sınama kancasıyla ekle, sonra ekranı yeniden yükle (açılışta liste okunur)
    await sayfa.evaluate((y) => kioApp.testEkle(y), mp3);
    await sayfa.reload();
    await sayfa.waitForSelector('.oge', { timeout: 15000 });
    const ilk = await sayfa.textContent('.oge .durum');
    bak(/Sırada|ayrılıyor|Kaydediliyor|·/.test(ilk), `kütüphanede görünür: "${ilk}"`);
    await sayfa.waitForSelector('.oge.hazir', { timeout: 180000 });
    bak(true, 'ayrıldı, "hazır" oldu');
    bak((await sayfa.textContent('.oge .ad')) === 'Deneme Şarkı', 'ad etiketten');
    const kucukKapak = await sayfa.$eval('.oge .kucuk', (e) => e.style.backgroundImage);
    bak(/kapak\.jpg/.test(kucukKapak), 'listede kapak resmi');

    await sayfa.click('.oge.hazir');
    await sayfa.waitForSelector('body[data-hazir]', { timeout: 30000 });
    bak((await sayfa.textContent('#ad')) === 'Deneme Şarkı' && (await sayfa.textContent('#sanatci')) === 'KIO Sınama', 'çalar: ad ve sanatçı');
    bak(await sayfa.$eval('#kapak', (e) => e.classList.contains('resimli')), 'çalar: kapak resmi');
    const kapakYuklendi = await sayfa.evaluate(() => fetch(`../kutuphane/${document.body.dataset.hazir}/kapak.jpg`).then((r) => r.ok && r.headers.get('content-type')));
    bak(/image\/jpeg/.test(kapakYuklendi || ''), `kio://app kapak: ${kapakYuklendi}`);
    const kasitliOnce = konsol.length;   // aşağıdaki iki istek bilerek 404 alır
    const disari = await sayfa.evaluate(() => fetch('kio://app/kutuphane/%2e%2e/%2e%2e/Windows/win.ini').then((r) => r.status).catch(() => 'hata'));
    bak(disari === 404 || disari === 'hata', `kio:// kökten dışarı çıkılamaz (${disari})`);
    const baska = await sayfa.evaluate((id) => fetch(`../kutuphane/${id}/bilgi.json`).then((r) => r.status).catch(() => 'hata'), await sayfa.evaluate(() => document.body.dataset.hazir));
    bak(baska === 404 || baska === 'hata', 'kio:// yalnız izinli dosyaları verir (bilgi.json yok)');
    await sayfa.waitForTimeout(100);
    konsol.splice(kasitliOnce, konsol.length - kasitliOnce);
    bak(await sayfa.isVisible('#sozYok'), 'söz yokken bilgi yazısı');

    await sayfa.click('#oynat');
    await sayfa.waitForTimeout(1600);
    const saat = await sayfa.textContent('#saat');
    bak(/^0:0[1-9] \/ 0:12$/.test(saat), `çalıyor: ${saat}`);
    await sayfa.click('#kipKaraoke');
    bak((await sayfa.inputValue('#vokal')) === '0' && (await sayfa.$eval('#kipKaraoke', (e) => e.classList.contains('sel'))), 'karaoke: vokal 0');
    await sayfa.click('#oynat');
    const dur1 = await sayfa.textContent('#saat'); await sayfa.waitForTimeout(600);
    bak(dur1 === (await sayfa.textContent('#saat')), 'duraklatınca zaman durur');

    const id = await sayfa.evaluate(() => document.body.dataset.hazir);
    await sayfa.evaluate(([i, y]) => kioApp.testSoz(i, y), [id, lrc]);
    await sayfa.click('.oge.hazir');
    await sayfa.waitForFunction(() => document.getElementById('sozYok').hidden, null, { timeout: 10000 });
    await sayfa.fill('#konum', '500');
    await sayfa.dispatchEvent('#konum', 'input');
    await sayfa.waitForTimeout(200);
    const satir = await sayfa.textContent('#sozSimdi');
    bak(/^satır [56]$/.test(satir), `sözler zamanla: 6. sn'de "${satir}"`);
    bak(/eklediğin dosyadan/.test(await sayfa.textContent('#sozKaynak')), 'söz kaynağı yazar');

    if (goruntu) { fs.mkdirSync(goruntu, { recursive: true }); await sayfa.setViewportSize({ width: 1120, height: 780 }).catch(() => {}); await sayfa.screenshot({ path: path.join(goruntu, 'ayirici.png') }); }

    await sayfa.click('#disa');
    await sayfa.waitForSelector('#toast:not([hidden])', { timeout: 30000 });
    const kayitli = fs.existsSync(disa) ? fs.readdirSync(disa).sort() : [];
    bak(kayitli.length === 2 && kayitli.every((f) => f.endsWith('.wav')), `dışa aktarma: ${kayitli.join(', ')}`);

    await sayfa.click('.oge .islem button');
    await sayfa.waitForSelector('#bos:not([hidden])', { timeout: 10000 });
    bak(!(await sayfa.isVisible('#calar')), 'silince çalar kapanır, kütüphane boş');
    bak(konsol.length === 0, `konsolda hata yok${konsol.length ? ': ' + konsol.join(' | ').slice(0, 300) : ''}`);
  } catch (e) {
    bak(false, 'beklenmeyen: ' + e.message.split('\n')[0]);
    if (goruntu) await sayfa.screenshot({ path: path.join(goruntu, 'hata.png') }).catch(() => {});
  } finally {
    await app.close();
    fs.rmSync(gecici, { recursive: true, force: true });
  }
  console.log(hata ? `KALDI: ${hata}` : 'GEÇTİ');
  process.exit(hata ? 1 : 0);
})();
