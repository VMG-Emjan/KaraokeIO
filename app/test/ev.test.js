// Ev odası (app/ev.js, py/kio_app/oda_sunucu.py): iki ayrı uygulama, site yok. Biri "Oda kur" der, öteki oda kodunu
// yapıştırıp katılır; iki yönde şarkı gider; kayıttan sonra Hype → İndirme → sıradaki şarkı → boş sıra. tools/test_uygulama.py --ev çalıştırır.
//   node test/ev.test.js <kütüphane A> <kütüphane B> <hazır şarkı kimliği> <kayıt.wav> [--tunel]
// --tunel: gerçek Cloudflare geçici tüneli (ağ gerekir); yoksa dış adres http://localhost:<port> (KIO_EV_TUNELSIZ=1).
const { _electron: electron } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path');
const [kutA, kutB, SARKI, KAYIT] = process.argv.slice(2);
const TUNEL = process.argv.includes('--tunel');
const goruntu = process.env.KIO_TEST_GOSTER === '1' && process.env.KIO_TEST_GORUNTU;   // gizli pencerenin görüntüsü alınamaz
let hata = 0;
const bak = (k, ad) => { console.log((k ? '  ✓ ' : '  ✗ ') + ad); if (!k) hata++; };
const gecici = fs.mkdtempSync(path.join(os.tmpdir(), 'kio-ev-'));
const bekle = (ms) => new Promise((ok) => setTimeout(ok, ms));
const tikla = (w, s) => w.click(s, { noWaitAfter: true }).catch((e) => { if (!/closed/.test(e.message)) throw e; });
const iste = (adres, s) => fetch(adres, { redirect: 'manual', signal: AbortSignal.timeout(8000), ...s }).then(async (r) => ({ kod: r.status, metin: await r.text() }), () => ({ kod: 0, metin: '' }));

async function uygulama(ad, kut, ek = {}) {
  const veri = path.join(gecici, ad);
  const env = { ...process.env, KIO_TEST: '1', KIO_TEST_VERI: veri, KIO_KUTUPHANE: kut, KIO_LRCLIB: '0', KIO_P2P_SINAMA: '1', ...(TUNEL ? {} : { KIO_EV_TUNELSIZ: '1' }), ...ek };
  const exe = process.env.KIO_TEST_EXE;
  if (exe) { delete env.KIO_APP_PY; env.PATH = `${process.env.SystemRoot}\\System32;${process.env.SystemRoot}`; }
  const app = await electron.launch(exe ? { executablePath: exe, args: ['--mute-audio'], env } : { args: ['--mute-audio', path.join(__dirname, '..')], env });
  const ana = await app.firstWindow();
  await ana.waitForSelector('#cihaz:not(:text("…"))', { timeout: 40000 });
  return { ad, app, ana, veri };
}
async function gir(u, dugme, ad) {        // oda penceresi açılır, takma ad yazılır, OYNA
  const [oda] = await Promise.all([u.app.waitForEvent('window', { timeout: 20000 }), u.ana.click(dugme)]);
  u.hatalar = []; oda.on('pageerror', (e) => u.hatalar.push(String(e)));
  oda.on('websocket', (w) => w.on('framereceived', (c) => { try { const m = JSON.parse(c.payload); if (m.t === 'state') u.durum = m; } catch { /* ikili ileti */ } }));
  await oda.waitForSelector('#nick', { state: 'visible', timeout: 30000 });
  u.band = await oda.textContent('#aydin');
  if (goruntu) await oda.screenshot({ path: path.join(goruntu, `ev-giris-${u.ad}.png`) });
  await oda.fill('#nick', ad);
  await oda.click('#aydin-ok').catch(() => {});
  await oda.click('button:has-text("OYNA")');
  await oda.waitForFunction(() => window.kioDebug && kioDebug().pid && kioDebug().p2p, null, { timeout: 30000 });
  u.oda = oda;
}
async function sarkiEkle(kim, alan, SAY) {
  await kim.oda.waitForSelector('#p2p-ekle', { state: 'visible', timeout: 20000 });
  const [sec] = await Promise.all([kim.app.waitForEvent('window', { timeout: 15000 }), kim.oda.click('#p2p-ekle')]);
  await sec.waitForSelector(`.oge.hazir[data-id="${SARKI}"]`, { timeout: 15000 });
  const t0 = Date.now();
  await tikla(sec, `.oge.hazir[data-id="${SARKI}"]`);
  const id = await kim.oda.waitForFunction((n) => kioDebug().p2p.benim[n - 1], SAY, { timeout: 20000 }).then((h) => h.jsonValue());
  await alan.oda.waitForFunction((i) => ['indi', 'cozuldu', 'hazir'].includes(kioDebug().p2p.durum[i]), id, { timeout: 40000 });
  return [id, ((Date.now() - t0) / 1000).toFixed(1)];
}

(async () => {
  let A, B;
  if (goruntu) fs.mkdirSync(goruntu, { recursive: true });
  try {
    A = await uygulama('A', kutA);
    bak(await A.ana.isVisible('#odaKur') && await A.ana.isVisible('#odaKatil') && !await A.ana.isVisible('#odaPanel'), '"Oda kur" ve "Odaya katıl" düğmeleri; panel kapalı');
    const t0 = Date.now();
    await A.ana.click('#odaKur');
    bak(await A.ana.waitForSelector('#odaAciliyor', { state: 'visible', timeout: 5000 }).then(() => true, () => false), '"Oda hazırlanıyor" yazısı');
    await A.ana.waitForSelector('#odaAcik, #odaHata', { state: 'visible', timeout: 120000 });
    const kod = await A.ana.inputValue('#odaLink'), link = await A.ana.evaluate(() => kioApp.evKopyala(true)).catch(() => ''), kok = link ? new URL(link).origin : '';
    bak((TUNEL ? /^[a-z0-9]+(-[a-z0-9]+)+-[A-Z0-9]{6}$/ : /^localhost-\d+-[A-Z0-9]{6}$/).test(kod) && kod === await A.ana.evaluate(() => kioApp.evKopyala()) && !/https?:/.test(kod),
      `kopyalanan yalnız kod: ${kod.replace(/^.*-/, '…-').replace(/[A-Z0-9]{6}$/, '<KOD>')}`);
    bak((TUNEL ? /^https:\/\/[a-z0-9-]+\.trycloudflare\.com\/dublaj\/o\/[A-Z0-9]{6}\/$/ : /^http:\/\/localhost:\d+\/dublaj\/o\/[A-Z0-9]{6}\/$/).test(link),
      `oda ${((Date.now() - t0) / 1000).toFixed(0)} sn'de açıldı, bağlantı: ${link.replace(/\/\/[^/]+\/(.*)o\/.*/, '//…/$1o/<KOD>/')} ${await A.ana.textContent('#odaHataYazi')}`);
    bak(!await A.ana.isVisible('#odaDisari'), 'bağlantı dışarıdan açılıyor');
    if (goruntu) await A.ana.screenshot({ path: path.join(goruntu, 'ev-ana.png') });
    await A.ana.click('#odaKopyala');
    bak(await A.ana.waitForSelector('#toast:has-text("Oda kodu kopyalandı")', { timeout: 3000 }).then(() => true, () => false), 'Kopyala düğmesi');

    // tünelden gelen yabancı
    const [kur, yon, isci, giz, kos, oda, yok] = await Promise.all([iste(`${kok}/dublaj/oda`, { method: 'POST' }), iste(`${kok}/dublaj/yonetim/odalar`), iste(`${kok}/dublaj/isci/is`),
      iste(`${kok}/dublaj/gizlilik`), iste(`${kok}/dublaj/kosullar.en`), iste(link), iste(`${kok}/dublaj/o/AAAAAA/`)]);
    bak(kur.kod === 403 && yon.kod === 404 && isci.kod === 404 && yok.kod !== 200 && !/s-room/.test(yok.metin), `dışarıdan oda kurulamaz, yönetim ve işçi uçları kapalı, yanlış kod girmez (${[kur, yon, isci, yok].map((x) => x.kod)})`);
    bak([giz, kos].every((x) => x.kod === 200 && /Bu oda hakkında/.test(x.metin) && !/class="bos"/.test(x.metin)), 'Gizlilik / Koşullar yerine "Bu oda hakkında" sayfası, boşluk yok');
    bak(oda.kod === 200 && !/Sunucumuz/.test(oda.metin) && !/location\.origin/.test(oda.metin), 'oda sayfası ev odasına uyarlandı');

    await gir(A, '#odaGir', 'Ev');
    bak(/bilgisayarında açık/.test(A.band) && /127\.0\.0\.1/.test(A.oda.url()), 'ev sahibi kendi odasına girdi, bilgilendirme doğru');

    // ikinci bilgisayar: başka uygulama
    B = await uygulama('B', kutB, TUNEL ? {} : { KIO_SITE: kok });
    await B.ana.click('#odaKatil');
    await B.ana.fill('#katilLink', 'https://ornek.com/dublaj/o/ABCDEF/');
    await B.ana.click('#odaKatilForm button.go');
    bak(await B.ana.waitForSelector('#toast:has-text("oda kodu değil")', { timeout: 3000 }).then(() => true, () => false) && B.app.windows().length === 1, 'başka sitenin bağlantısı reddedilir');
    await B.ana.fill('#katilLink', kod.slice(-6));
    await B.ana.click('#odaKatilForm button.go'); await bekle(400);
    bak(B.app.windows().length === 1, 'yalnız altı harf yetmez: kodun tamamı istenir');
    await B.ana.fill('#katilLink', `  ${kod.toLowerCase()} `);
    await gir(B, '#odaKatilForm button.go', 'Arkadaş');
    bak(B.oda.url() === link && await B.oda.evaluate(() => typeof kioApp.odayaSarki) === 'function', 'ikinci uygulama kodla odaya girdi, "Dosya ekle" köprüsü açık');
    await B.oda.evaluate(() => { window.kopya = null; navigator.clipboard.writeText = async (x) => { window.kopya = x; }; });
    await B.oda.click('#copy');
    bak(await B.oda.evaluate(() => window.kopya) === kod, 'odadaki 📋 Oda kodu düğmesi aynı kodu kopyalar');

    const [s1, sn1] = await sarkiEkle(A, B, 1);
    bak(true, `A → B: şarkı ${sn1} sn'de karşıya geçti`);
    const alt = (u) => u.oda.waitForFunction(() => kioDebug().alt === 3 && kioDebug().altKaynak === 'dosya', null, { timeout: 10000 }).then(() => true, () => false);
    bak(await alt(A) && await alt(B), 'şarkının sözleri de gitti: iki uygulamada 3 satır');
    bak(await B.oda.evaluate(async (id) => { const an = JSON.parse(localStorage.getItem('kio-dub-anahtar') || '{}')[location.pathname.split('/o/')[1].split('/')[0]];
      return (await fetch(`altyazi/${kioDebug().pid}?sarki=${id}`, { method: 'POST', headers: { 'X-Anahtar': an }, body: JSON.stringify({ satirlar: [{ s: 0, e: 1, t: 'x' }] }) })).status; }, s1) === 404, 'başkasının şarkısına söz yazılamaz');
    for (const u of [A, B]) await u.oda.mouse.click(5, 400);
    for (const u of [A, B]) await u.oda.waitForFunction((i) => { const g = kioDebug().p2p.goruntu; return g.id === i && g.gorunur && g.en > 0; }, s1, { timeout: 30000 });
    bak(true, 'görüntü iki uygulamada da göründü');
    if (goruntu) await B.oda.screenshot({ path: path.join(goruntu, 'ev-oda-B.png') });
    await B.oda.click('#play');
    await B.oda.waitForFunction(() => { const p = kioDebug().p2p; return p.goruntu.caliyor && p.oyn.konum > 1.5; }, null, { timeout: 15000 });
    const f = await B.oda.evaluate(async () => { let m = 0; for (let i = 0; i < 15; i++) { m = Math.max(m, Math.abs(kioDebug().p2p.goruntu.fark)); await new Promise((r) => setTimeout(r, 100)); } return m; });
    bak(f <= 0.1, `B çalarken görüntü ile ses arası en çok ${(f * 1000).toFixed(0)} ms`);
    const [, sn2] = await sarkiEkle(B, A, 1);
    bak(true, `B → A: şarkı ${sn2} sn'de karşıya geçti`);

    // kayıt: ev sahibinin bilgisayarındaki sunucu paketteki ffmpeg ile mp3'e çevirir
    const wav = fs.readFileSync(KAYIT).toString('base64');
    await B.oda.evaluate(() => kioSinama.yolla({ t: 'sec_add', s: 2, e: 6 }));
    for (let i = 0; i < 40 && !(B.durum && B.durum.sections.length); i++) await bekle(100);
    const sid = B.durum.sections[0].id;
    const yuk = await B.oda.evaluate(async ([id, b]) => { const kod = location.pathname.split('/o/')[1].split('/')[0], pid = kioDebug().pid;
      const an = JSON.parse(localStorage.getItem('kio-dub-anahtar') || '{}')[kod];
      const r = await fetch(`upload/${id}/${pid}`, { method: 'POST', headers: { 'Content-Type': 'audio/wav', 'X-Anahtar': an, 'X-Offset': '2' }, body: Uint8Array.from(atob(b), (c) => c.charCodeAt(0)) });
      return [r.status, r.ok ? '' : await r.text()]; }, [sid, wav]);
    const kayit = yuk[0] === 200 && await A.oda.waitForFunction(() => kioDebug().takes.length === 1, null, { timeout: 10000 }).then(() => true, () => false);
    bak(kayit, `B'nin ses kaydı A'da göründü (yükleme ${yuk.join(' ').slice(0, 120)})`);

    // Hype ve İndirme: kim nerede söyledi; sıradaki şarkı; sıra boşken ne yapılacağı
    const asama = async (n) => { for (const u of [A, B]) await u.oda.click('#hazir-btn'); for (const u of [A, B]) await u.oda.waitForFunction((k) => kioDebug().asama === k, n, { timeout: 10000 }); await bekle(900); };
    const serit = (u) => u.oda.evaluate(() => { const el = document.querySelector('#finserit'), b = el.querySelector('.fs-bolum'); if (el.hidden || !b) return null;
      const y = b.parentNode.getBoundingClientRect(), r = b.getBoundingClientRect(), D = Math.max(kioDebug().p2p.oyn ? +document.querySelector('#seek').max : 0, 6);
      return { ad: el.querySelector('.fs-ad b').textContent, satir: el.querySelectorAll('.fs-satir').length, bas: (r.left - y.left) / y.width * D, son: (r.right - y.left) / y.width * D }; });
    bak(await serit(A) === null, 'Çekim\'de final şeridi yok');
    await asama(1);
    const h = [await serit(A), await serit(B)];
    bak(h.every((x) => x && x.satir === 1 && x.ad === 'Arkadaş' && Math.abs(x.bas - 2) < 0.3 && Math.abs(x.son - 6) < 0.3), `Hype'ta kişinin bölümü zaman çizgisinde (${h.map((x) => x && `${x.ad} ${x.bas.toFixed(1)}–${x.son.toFixed(1)}`)})`);
    if (goruntu) await A.oda.screenshot({ path: path.join(goruntu, 'ev-hype.png') });
    await A.oda.click('.fs-bolum');
    bak(await B.oda.waitForFunction(() => +document.querySelector('#seek').value >= 1.3 && +document.querySelector('#seek').value < 6.5, null, { timeout: 8000 }).then(() => true, () => false), 'bölüme dokununca iki tarafta da oraya sarar');
    await asama(2);
    bak(!!await serit(A) && await A.oda.textContent('#hazir-btn') === '⏭ Sıradaki şarkı', 'İndirme\'de şerit ve "⏭ Sıradaki şarkı" düğmesi');
    if (goruntu) await A.oda.screenshot({ path: path.join(goruntu, 'ev-indirme.png') });
    const once = A.durum.video.id;
    await asama(0);
    await A.oda.waitForFunction((x) => kioDebug().p2p.oyn && kioDebug().p2p.oyn.id !== x || document.querySelector('#hz-baslik').textContent.startsWith('Hype'), once, { timeout: 40000 });
    bak(A.durum.video.id !== once && !A.durum.sira.liste.length, 'herkes ⏭ deyince sıradaki şarkı açıldı, oda Çekim\'e döndü');
    await asama(1); await asama(2);
    const bos = await A.oda.evaluate(() => { const g = (s) => { const e = document.querySelector(s); return !e.hidden && e.offsetParent !== null; };
      return { kart: g('#hazirkart'), baslik: document.querySelector('#hz-baslik').textContent, not: document.querySelector('#hz-not').textContent, ekle: g('#hz-ekle'), dugme: g('#hazir-btn') }; });
    bak(bos.kart && bos.baslik === 'Sırada şarkı yok' && /Yeni şarkı ekleyin/.test(bos.not) && bos.ekle && !bos.dugme, `sıra boşken kutu: "${bos.baslik}", Dosya ekle düğmesi ${bos.ekle ? 'var' : 'yok'}`);
    if (goruntu) await A.oda.screenshot({ path: path.join(goruntu, 'ev-bos.png') });
    bak(![...A.hatalar, ...B.hatalar].length, `sayfa hatası yok ${[...A.hatalar, ...B.hatalar].join(' | ').slice(0, 300)}`);

    // kapatma: bağlantı ölür, veri silinir
    const veri = path.join(A.veri, 'oda-verisi');
    bak(fs.existsSync(veri), 'oda verisi ev sahibinin bilgisayarında');
    await A.ana.click('#odaKapat');
    for (let i = 0; i < 40 && fs.existsSync(veri); i++) await bekle(200);
    bak(!fs.existsSync(veri) && A.oda.isClosed() && !await A.ana.isVisible('#odaPanel'), '"Odayı kapat": oda penceresi kapandı, veri silindi');
    const olu = await iste(link);
    bak(olu.kod !== 200, `bağlantı artık açılmıyor (${olu.kod})`);
    await B.app.close(); B = null;

    // çökme: ana işlem öldürülünce sunucu ve tünel de kapanır
    await A.ana.click('#odaKur');
    await A.ana.waitForSelector('#odaAcik, #odaHata', { state: 'visible', timeout: 120000 });
    const link2 = await A.ana.evaluate(() => kioApp.evKopyala(true));
    const acikti = (await iste(link2)).kod === 200;
    process.kill(await A.app.evaluate(() => process.pid), 'SIGKILL');      // app.process() Windows'ta ana işlem değil, kabuk
    let son = 200;
    for (let i = 0; i < 30 && son === 200; i++) { await bekle(500); son = (await iste(link2)).kod; }
    bak(acikti && son !== 200, `uygulama çökünce oda da kapandı (önce ${acikti ? 200 : 'kapalı'}, sonra ${son})`);
    await A.app.close().catch(() => {});
    A = await uygulama('A', kutA);
    bak(!fs.existsSync(veri), 'çökmeden kalan oda verisi sonraki açılışta silindi');
  } catch (e) {
    bak(false, 'beklenmeyen: ' + e.message.split('\n').slice(0, 2).join(' '));
    if (goruntu) for (const u of [A, B]) if (u) for (const [i, w] of u.app.windows().entries()) await w.screenshot({ path: path.join(goruntu, `ev-hata-${u.ad}-${i}.png`), timeout: 5000 }).catch(() => {});
  } finally {
    for (const u of [A, B]) if (u) await u.app.close().catch(() => {});
    await bekle(500);
    await fs.promises.rm(gecici, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 }).catch((e) => console.log(`  (geçici klasör silinemedi: ${e.code})`));   // rmSync, klasör hâlâ kullanımdayken node'u sessizce çökertiyor
  }
  console.log(hata ? `KALDI: ${hata}` : 'GEÇTİ');
  process.exit(hata ? 1 : 0);
})();
