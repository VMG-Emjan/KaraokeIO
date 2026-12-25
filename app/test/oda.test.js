// Uygulama köprüsü sınaması (oda.js, preload-oda.js, sec.html). tools/test_uygulama.py --oda çağırır; yerel sunucu
// (KIO_P2P=1) ve sahte kütüphane hazır gelir:
//   node test/oda.test.js <oda kodu> <ses.mp3> <hazır şarkı kimliği> <uzun şarkı kimliği>
// Ortam: KIO_SITE (izinli yerel köken, ör. http://127.0.0.1:8591), KIO_KUTUPHANE, KIO_TEST_IZINSIZ (aynı sunucunun
// izinsiz kökeni, ör. http://localhost:8591), KIO_TEST_CHROME (alıcı tarayıcı; yoksa Playwright'ın kendi Chromium'u).
// Bakılanlar: "Odaya katıl" penceresi siteyi açar; köprü yalnız odayaSarki + surum; Node ve kio:// yok; seçim
// penceresi (vazgeç → null, uzun şarkı seçilemez, hazır şarkı → iki tampon, doğru boyut ve özet, yol yok; ayrılmakta
// olan şarkı bekletilir); "🎵 Şarkı ekle" ile sıraya girer, Playwright tarayıcısı aynı odada P2P ile alır;
// izinsiz kökene geçiş engellenir, izinsiz kökende kioApp yok.
// KIO_TEST_EXE: paketlenmiş uygulama (dist/win-unpacked/KaraokeIO.exe ya da kurulmuş KaraokeIO.exe); PATH yalnız Windows
// klasörleri, uygulama kendi Python'u ve ffmpeg'iyle çalışmalı (arayuz.test.js'teki gibi).
const { _electron: electron, chromium } = require('playwright');
const crypto = require('crypto');
const path = require('path');
const fs = require('fs');
const os = require('os');

const [kod, mp3, hazirId, uzunId] = process.argv.slice(2);
const SITE = process.env.KIO_SITE, IZINSIZ = process.env.KIO_TEST_IZINSIZ, KUT = process.env.KIO_KUTUPHANE;
const ODA = `${SITE}/dublaj/o/${kod}/`;
const SURUM = require('../package.json').version;
const gecici = fs.mkdtempSync(path.join(os.tmpdir(), 'kio-oda-'));
const goruntu = process.env.KIO_TEST_GORUNTU;
let hata = 0;
const bak = (kosul, ad) => { console.log((kosul ? '  ✓ ' : '  ✗ ') + ad); if (!kosul) hata++; };
const ozet = (f) => crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const GIRIS = ([pid, ad]) => { localStorage.setItem('kio-dub-pid', pid); localStorage.setItem('kio-dub-name', ad); localStorage.setItem('kio-dub-av', '1');
  sessionStorage.setItem('kio-dub-giris', '1'); localStorage.setItem('kio-aydinlatma', '2026-12-07'); localStorage.setItem('kio-mik-bilgi', '2026-12-07'); };
// Sayfada: köprüden şarkı iste, sonucu düz bilgiye çevir (tamponların boyutu ve SHA-256'sı)
const ISTE = async () => {
  const v = await window.kioApp.odayaSarki();
  if (!v) return null;
  const hex = async (b) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', b))].map((x) => x.toString(16).padStart(2, '0')).join('');
  return { anahtar: Object.keys(v).sort(), ad: v.ad, sure: v.sure, soz: v.soz, tampon: v.muzik instanceof ArrayBuffer && v.vokal instanceof ArrayBuffer,
    video: v.video instanceof ArrayBuffer ? v.video.byteLength : null, muzik: v.muzik.byteLength, vokal: v.vokal.byteLength, muzikOzet: await hex(v.muzik), vokalOzet: await hex(v.vokal), json: JSON.stringify({ ad: v.ad, soz: v.soz }) };
};

async function secimPenceresi(app, tetik) {
  const [sec] = await Promise.all([app.waitForEvent('window', { timeout: 15000 }), tetik()]);
  await sec.waitForLoadState('domcontentloaded');
  await sec.waitForSelector('.oge', { timeout: 15000 });
  return sec;
}

// Seçim penceresi tıklamadan hemen sonra kapanır; Playwright tıklamanın ardından sayfayı beklerken "kapandı" diyebilir
const tikla = (sec, secici) => sec.click(secici, { noWaitAfter: true }).catch((e) => { if (!/closed/.test(e.message)) throw e; });

async function kopru(app, oda) {
  const k = await oda.evaluate(() => ({ tur: typeof window.kioApp, anahtar: window.kioApp ? Object.keys(window.kioApp).sort() : [],
    surum: window.kioApp && window.kioApp.surum(), require: typeof require, process: typeof process }));
  bak(k.tur === 'object' && k.anahtar.join() === 'odayaSarki,surum', `izinli kökende köprü dar: ${k.anahtar.join(', ')}`);
  bak(k.surum && k.surum.uygulama === SURUM && k.surum.kopru === 1, `sürüm: ${JSON.stringify(k.surum)}`);
  bak(k.require === 'undefined' && k.process === 'undefined', 'site sayfasında Node yok');
  const kio = await oda.evaluate((id) => Promise.all([`kio://app/kutuphane/${id}/vokal.m4a`, 'kio://app/arayuz/ayirici.html']
    .map((u) => fetch(u).then((r) => r.status, () => 'hata'))), hazirId);
  bak(kio.every((x) => x === 'hata' || x === 404), `site kio:// ile kütüphaneye ulaşamaz (${kio.join(', ')})`);
  bak((await oda.evaluate(() => Notification.requestPermission())) === 'denied', 'oda oturumunda bildirim izni yok (yalnız mikrofon, pano, tam ekran)');

  // vazgeç → null; seçim penceresinin kendi köprüsü; uzun şarkı seçilemez
  let sonuc;
  const sec = await secimPenceresi(app, () => { sonuc = oda.evaluate(ISTE); });
  const s = await sec.evaluate(() => ({ kioApp: typeof window.kioApp, anahtar: Object.keys(window.kioSec).sort() }));
  bak(s.kioApp === 'undefined' && s.anahtar.join() === 'dosyaSec,sarkilar,tamam,testEkle,vazgec', `seçim penceresinin köprüsü: ${s.anahtar.join(', ')}`);
  const uzun = await sec.$eval(`.oge[data-id="${uzunId}"]`, (e) => ({ kapali: e.classList.contains('kapali'), yazi: e.querySelector('.durum').textContent }));
  bak(uzun.kapali && /10 dakikadan uzun/.test(uzun.yazi), `10 dk'dan uzun şarkı seçilemez: "${uzun.yazi}"`);
  if (goruntu) { fs.mkdirSync(goruntu, { recursive: true }); await sec.screenshot({ path: path.join(goruntu, 'secim.png') }); }
  await tikla(sec, '#vazgec');
  bak((await sonuc) === null, 'vazgeçince odayaSarki() null döner');

  // hazır şarkı → iki tampon, dosyayla aynı boyut ve özet; yol, klasör, kaynak dosya adı yok
  const sec2 = await secimPenceresi(app, () => { sonuc = oda.evaluate(ISTE); });
  await tikla(sec2, `.oge.hazir[data-id="${hazirId}"]`);
  const v = await sonuc;
  const dosya = (p) => path.join(KUT, hazirId, `${p}.m4a`);
  bak(v && v.anahtar.join() === 'ad,muzik,soz,sure,video,vokal' && v.tampon, `dönen: ${v && v.anahtar.join(', ')} (ArrayBuffer)`);
  bak(v && v.muzik === fs.statSync(dosya('muzik')).size && v.vokal === fs.statSync(dosya('vokal')).size, `boyutlar dosyayla aynı (müzik ${v && v.muzik}, vokal ${v && v.vokal} bayt)`);
  bak(v && v.video === fs.statSync(path.join(KUT, hazirId, 'video.webm')).size, `görüntünün sessiz kopyası geldi (${v && v.video} bayt)`);
  bak(v && v.muzikOzet === ozet(dosya('muzik')) && v.vokalOzet === ozet(dosya('vokal')), 'SHA-256 dosyayla aynı');
  bak(v && v.ad === 'KIO Sınama - Oda Şarkısı' && v.sure === 20 && v.soz && v.soz.satirlar.length === 3, `ad, süre, sözler: ${v && v.ad}, ${v && v.sure} sn, ${v && v.soz && v.soz.satirlar.length} satır`);
  const sizinti = [KUT, KUT.replace(/\\/g, '/'), 'gizli-kaynak', hazirId, '\\\\', 'C:'].filter((x) => v && v.json.includes(x));
  bak(v && !sizinti.length, `sayfa dosya yolu, klasör, kimlik ya da kaynak dosya adı görmez${sizinti.length ? ': ' + sizinti.join(', ') : ''}`);

  // ayrılmakta olan şarkı: seçim penceresi bekletir, ayırma bitince gönderir (gerçek ayırma)
  const sec3 = await secimPenceresi(app, () => { sonuc = oda.evaluate(ISTE); });
  const t0 = Date.now();
  await sec3.evaluate((y) => window.kioSinama.ekle(y), mp3);
  await sec3.waitForSelector('.durum.bekle', { timeout: 10000 });
  const bekleYazi = await sec3.textContent('.durum.bekle');
  const v2 = await sonuc;
  const yeniId = crypto.createHash('sha256').update(fs.readFileSync(mp3)).digest('hex').slice(0, 16);
  bak(v2 && !('video' in v2 && v2.video), 'görüntüsü olmayan şarkı görüntüsüz döner');
  bak(/Ayrılınca odaya eklenecek/.test(bekleYazi) && v2 && v2.vokal === fs.statSync(path.join(KUT, yeniId, 'vokal.m4a')).size && v2.ad === 'KIO Sınama - Deneme Şarkı',
    `ayrılmakta olan şarkı bekletildi ("${bekleYazi.split('·')[0].trim()}"), ${((Date.now() - t0) / 1000).toFixed(1)} sn sonra geldi`);
}

async function ucUca(app, oda, alici) {
  // "🎵 Şarkı ekle" → seçim → sıraya girer; tarayıcıdaki oyuncu P2P ile alır
  await oda.waitForFunction(() => !document.querySelector('#p2p-ekle').hidden, null, { timeout: 20000 });
  bak(true, '"🎵 Şarkı ekle" düğmesi uygulamada görünür');
  bak(await alici.evaluate(() => typeof window.kioApp === 'undefined' && document.querySelector('#p2p-ekle').hidden), 'tarayıcıda köprü ve düğme yok');
  const sec = await secimPenceresi(app, () => oda.click('#p2p-ekle'));
  await tikla(sec, `.oge.hazir[data-id="${hazirId}"]`);
  const id = await oda.waitForFunction(() => kioDebug().p2p.benim[0], null, { timeout: 15000 }).then((h) => h.jsonValue());
  bak(/^p2p-[0-9a-f]{12}$/.test(id), `şarkı sıraya girdi (${id})`);
  const t0 = Date.now();
  await alici.waitForFunction((i) => ['indi', 'cozuldu', 'hazir'].includes(kioDebug().p2p.durum[i]), id, { timeout: 30000 });
  const d = await alici.evaluate((i) => kioDebug().p2p.durum[i], id);
  bak(true, `tarayıcı şarkıyı P2P ile aldı, özet doğrulandı (${d}, ${((Date.now() - t0) / 1000).toFixed(1)} sn)`);
  await alici.waitForFunction((i) => kioDebug().p2p.video === i, id, { timeout: 15000 }).then(() => bak(true, 'şarkı odada açıldı (iki oyuncu)'), () => bak(false, 'şarkı odada açılmadı'));
  await alici.waitForFunction((i) => { const g = kioDebug().p2p.goruntu; return g.id === i && g.gorunur && g.en === 320; }, id, { timeout: 20000 })
    .then(() => bak(true, 'şarkının görüntüsü tarayıcıdaki oyuncuda göründü'), () => bak(false, 'görüntü gelmedi'));
  if (goruntu) await oda.screenshot({ path: path.join(goruntu, 'oda.png') });
}

async function izinsiz(ana, oda) {
  await oda.evaluate((u) => { location.href = u; }, `${IZINSIZ}/dublaj/`);
  await oda.waitForTimeout(1500);
  bak(oda.url().startsWith(SITE), `izinsiz kökene geçiş engellendi (${oda.url()})`);
  await ana.evaluate((u) => window.kioApp.testOdaAc(u), `${IZINSIZ}/dublaj/`);
  await oda.waitForURL(`${IZINSIZ}/**`, { timeout: 15000 });
  await oda.waitForLoadState('domcontentloaded');
  const k = await oda.evaluate(() => ({ koken: location.origin, kioApp: typeof window.kioApp, govde: document.body ? document.body.children.length : 0 }));
  bak(k.koken === IZINSIZ && k.govde > 0 && k.kioApp === 'undefined', `izinsiz kökende (${k.koken}) sayfa açıldı, kioApp yok`);
}

(async () => {
  const ortam = { ...process.env, KIO_TEST: '1', KIO_TEST_VERI: path.join(gecici, 'veri'), KIO_LRCLIB: '0' };
  const exe = process.env.KIO_TEST_EXE;
  if (exe) { delete ortam.KIO_APP_PY; ortam.PATH = `${process.env.SystemRoot}\\System32;${process.env.SystemRoot}`; }
  const app = await electron.launch(exe ? { executablePath: exe, args: ['--mute-audio'], env: ortam } : { args: ['--mute-audio', path.join(__dirname, '..')], env: ortam });
  const tarayici = await chromium.launch({ executablePath: process.env.KIO_TEST_CHROME || undefined,
    args: ['--autoplay-policy=no-user-gesture-required', '--disable-features=WebRtcHideLocalIpsWithMdns,LocalNetworkAccessChecks'] });
  const hatalar = [];
  try {
    const ana = await app.firstWindow();
    await ana.waitForSelector('#cihaz:not(:text("…"))', { timeout: 30000 });
    bak(await ana.isVisible('#odaKur') && await ana.isVisible('#odaKatil'), '"Oda kur" ve "Odaya katıl" düğmeleri');
    await ana.click('#odaKatil'); await ana.fill('#katilLink', `${SITE}/dublaj/`);
    const [oda] = await Promise.all([app.waitForEvent('window'), ana.click('#odaKatilForm button.go')]);
    oda.on('pageerror', (e) => hatalar.push(String(e)));
    await oda.waitForLoadState('domcontentloaded');
    bak(oda.url() === `${SITE}/dublaj/`, `oda penceresi siteyi açtı: ${oda.url()}`);
    await oda.evaluate(GIRIS, ['e5'.repeat(16), 'Uygulama']);
    await Promise.all([oda.waitForURL(ODA, { timeout: 15000 }), oda.evaluate((u) => { location.href = u; }, ODA)]);
    await oda.waitForFunction(() => window.kioDebug && kioDebug().pid && kioDebug().p2p, null, { timeout: 20000 });
    bak(true, 'izinli kökende oda sayfasına geçildi');

    const ctx = await tarayici.newContext();
    await ctx.addInitScript(GIRIS, ['f6'.repeat(16), 'Tarayıcı']);
    await ctx.route(/youtube\.com|ytimg\.com|googlevideo/, (r) => r.abort());
    const alici = await ctx.newPage();
    alici.on('pageerror', (e) => hatalar.push('tarayıcı: ' + String(e)));
    await alici.goto(ODA);
    await alici.waitForFunction(() => typeof window.kioSarkiEkle === 'function' && kioDebug().pid, null, { timeout: 20000 });

    await kopru(app, oda);
    await ucUca(app, oda, alici);
    await izinsiz(ana, oda);
    bak(!hatalar.length, `sayfa hatası yok${hatalar.length ? ': ' + hatalar.join(' | ').slice(0, 300) : ''}`);
  } catch (e) {
    bak(false, 'beklenmeyen: ' + e.message.split('\n')[0]);
    if (goruntu) {
      fs.mkdirSync(goruntu, { recursive: true });
      for (const [i, w] of app.windows().entries()) await w.screenshot({ path: path.join(goruntu, `hata-${i}.png`) }).catch(() => {});
    }
  } finally {
    await tarayici.close().catch(() => {});
    await app.close().catch(() => {});
    fs.rmSync(gecici, { recursive: true, force: true });
  }
  console.log(hata ? `KALDI: ${hata}` : 'GEÇTİ');
  process.exit(hata ? 1 : 0);
})();
