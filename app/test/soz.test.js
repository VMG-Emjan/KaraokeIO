// Sözleri sesten yazma düğmesi (app/py/kio_app/dok.py). tools/test_uygulama.py (--yalniz-soz) çalıştırır.
//   node test/soz.test.js <kütüphane: içinde sözsüz, konuşmalı tek şarkı>
const { _electron: electron } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path');
const kut = process.argv[2], veri = fs.mkdtempSync(path.join(os.tmpdir(), 'kio-soz-'));
let hata = 0;
const bak = (k, ad) => { console.log((k ? '  ✓ ' : '  ✗ ') + ad); if (!k) hata++; };
(async () => {
  const env = { ...process.env, KIO_TEST: '1', KIO_TEST_VERI: veri, KIO_KUTUPHANE: kut, KIO_LRCLIB: '0' }, exe = process.env.KIO_TEST_EXE;
  if (exe) { delete env.KIO_APP_PY; env.PATH = `${process.env.SystemRoot}\\System32;${process.env.SystemRoot}`; }
  const app = await electron.launch(exe ? { executablePath: exe, args: ['--mute-audio'], env } : { args: ['--mute-audio', path.join(__dirname, '..')], env });
  try {
    const w = await app.firstWindow();
    await w.waitForSelector('#cihaz:not(:text("…"))', { timeout: 40000 });
    await w.click('.oge.hazir');
    await w.waitForSelector('#sozYaz', { state: 'visible', timeout: 10000 });
    bak(await w.isVisible('#sozYok') && /Söz yok/.test(await w.textContent('#sozKaynak')), 'sözsüz şarkıda "Sözleri sesten yaz" düğmesi');
    await w.click('#sozYaz');
    bak(await w.waitForSelector('.oge .durum:has-text("Sözler yazılıyor")', { timeout: 10000 }).then(() => true, () => false) && !await w.isVisible('#sozYaz'), 'yazılırken "Sözler yazılıyor…", düğme gizli');
    bak(await w.waitForFunction(() => /sesinden yazıldı/.test(document.querySelector('#sozKaynak').textContent), null, { timeout: 90000 }).then(() => true, () => false)
      && await w.waitForFunction(() => document.querySelector('#sozYok').hidden && document.querySelector('#sozSonra').textContent.length > 3, null, { timeout: 5000 }).then(() => true, () => false), 'bitince sözler açık şarkıda kendiliğinden göründü');
  } catch (e) { bak(false, String(e).slice(0, 300)); }
  await app.close().catch(() => {});
  await fs.promises.rm(veri, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 }).catch((e) => console.log(`  (geçici klasör silinemedi: ${e.code})`));   // rmSync, klasör hâlâ kullanımdayken node'u sessizce çökertiyor
  process.exit(hata ? 1 : 0);
})();
