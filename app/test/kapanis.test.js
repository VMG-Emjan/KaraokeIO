// Kapanış: pencere kapanınca ana süreç ve Python biter, ayar diske yazılmış olur (2026-12-25: süreç bazen açık kalıyordu).
//   node test/kapanis.test.js [tur sayısı]       tools/test_uygulama.py (--yalniz-kapanis, --arayuz) çalıştırır.
const { _electron: electron } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path');
const veri = fs.mkdtempSync(path.join(os.tmpdir(), 'kio-kapanis-')), TUR = +process.argv[2] || 3, SURE = 8000;
let hata = 0;
const bak = (k, ad) => { console.log((k ? '  ✓ ' : '  ✗ ') + ad); if (!k) hata++; };
const bekle = (ms) => new Promise((r) => setTimeout(r, ms));
const var_mi = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };
(async () => {
  const env = { ...process.env, KIO_TEST: '1', KIO_TEST_VERI: veri, KIO_KUTUPHANE: path.join(veri, 'kut'), KIO_LRCLIB: '0', KIO_WHISPER: '0' }, exe = process.env.KIO_TEST_EXE;
  if (exe) { delete env.KIO_APP_PY; env.PATH = `${process.env.SystemRoot}\\System32;${process.env.SystemRoot}`; }
  let onceki = null;
  for (let i = 1; i <= TUR; i++) {
    let pidler = [];
    try {
      const app = await electron.launch({ ...(exe ? { executablePath: exe, args: ['--mute-audio'] } : { args: ['--mute-audio', path.join(__dirname, '..')] }), env, timeout: 60000 });
      const w = await app.firstWindow({ timeout: 60000 });
      await w.waitForSelector('#cihaz:not(:text("…"))', { timeout: 60000 });
      pidler = await app.evaluate(() => [process.pid, ...process.getActiveResourcesInfo().length ? process._getActiveHandles().filter((h) => h.spawnfile).map((h) => h.pid) : []]);
      const okunan = await w.evaluate(() => localStorage.getItem('kio-sinama'));
      await w.evaluate((n) => localStorage.setItem('kio-sinama', `tur ${n}`), i);
      const t = Date.now();
      app.close().catch(() => {});                                  // beklenmez: takılırsa süreyi biz ölçeriz
      while (pidler.some(var_mi) && Date.now() - t < SURE) await bekle(50);
      const kalan = pidler.filter(var_mi);
      bak(pidler.length === 2 && !kalan.length, `${i}. kapanış: uygulama ve Python bitti (${((Date.now() - t) / 1000).toFixed(1)} sn${kalan.length ? `, açık kalan ${kalan.length}` : ''}, ${pidler.length} süreç)`);
      bak(okunan === onceki, `${i}. açılış: kapanmadan hemen önce yazılan ayar duruyor (${okunan})`);
      onceki = `tur ${i}`;
    } catch (e) { bak(false, `${i}. tur: ${String(e.message).slice(0, 1500)}`); }
    for (const p of pidler.filter(var_mi)) try { process.kill(p, 'SIGKILL'); } catch { /* bitmiş */ }
  }
  // açıkken ikinci kez açmak: ikinci kopya hemen kapanır, ilki çalışmayı sürdürür
  try {
    const ac = () => electron.launch({ ...(exe ? { executablePath: exe, args: ['--mute-audio'] } : { args: ['--mute-audio', path.join(__dirname, '..')] }), env, timeout: 60000 });
    const ilk = await ac(), w = await ilk.firstWindow({ timeout: 60000 });
    await ilk.evaluate(({ app }) => { global.ikinci = 0; app.on('second-instance', () => global.ikinci++); });
    const t = Date.now(), acildi = await ac().then((a) => a.firstWindow({ timeout: 20000 })).then(() => true, () => false);
    bak(!acildi && !w.isClosed() && await ilk.evaluate(() => global.ikinci) === 1, `açıkken ikinci kez açılmaz, açık olana haber gider (${((Date.now() - t) / 1000).toFixed(1)} sn)`);
    await ilk.close();
  } catch (e) { bak(false, `ikinci kopya: ${String(e.message).slice(0, 600)}`); }
  await fs.promises.rm(veri, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 }).catch((e) => console.log(`  (geçici klasör silinemedi: ${e.code})`));
  process.exit(hata ? 1 : 0);
})();
