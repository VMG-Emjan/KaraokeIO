// KaraokeIO uygulaması: Electron ana süreci (KIO Masaüstü Uygulama Planı, Aşama 1: ayırıcı).
// - Yerel Python işlemini (app/py/kio_app) başlatır: yalnız 127.0.0.1, rastgele port, her açılışta yeni belirteç.
//   Sayfa bu işleme doğrudan erişmez; istekler köprüden (preload.js) buraya, buradan Python'a gider.
// - kio://app/ protokolü yalnız dört klasörden dosya verir: arayüz, ortak görünüm (kio.css), yazı tipleri, kütüphane.
//   Hepsi tek köken (kio://app): ayrı ana bilgisayar adları ayrı köken sayılır, fetch ve yazı tipi CORS'a takılır.
// - İçinde YouTube ya da başka bir yerden indirme yoktur; dosyayı kullanıcı seçer ya da sürükler.
// - "Oda kur": Dublaj odası bu bilgisayarda açılır (ev.js), arkadaşlar bağlantıyla girer. "Odaya katıl": arkadaşın
//   bağlantısı. Oda ayrı bir uygulama penceresinde, dar köprüyle (Aşama 2; oda.js).
const { app, BrowserWindow, ipcMain, dialog, protocol, net, session, shell } = require('electron');
const { spawn } = require('child_process');
const crypto = require('crypto');
const path = require('path');
const fs = require('fs');
const url = require('url');
const oda = require('./oda');
const ev = require('./ev');

const PAKETLI = app.isPackaged;
const KAYNAK = PAKETLI ? process.resourcesPath : path.resolve(__dirname, '..');   // geliştirmede depo kökü
const TEST = process.env.KIO_TEST === '1';
const belirtec = crypto.randomBytes(24).toString('hex');
let kapaniyor = false, yan = null, yanPort = null, kutuphaneKok = null, pencere = null, odaKopru = null, evOda = null;
if (TEST && process.env.KIO_TEST_VERI) app.setPath('userData', process.env.KIO_TEST_VERI);   // sınama gerçek profili kirletmez

protocol.registerSchemesAsPrivileged([{ scheme: 'kio', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } }]);

function pythonYolu() {
  if (process.env.KIO_APP_PY) return process.env.KIO_APP_PY;
  if (PAKETLI) return path.join(KAYNAK, 'python', 'python.exe');
  return path.join(__dirname, '.venv-app', 'Scripts', 'python.exe');
}

function yanOrtam() {
  const o = { ...process.env, KIO_BELIRTEC: belirtec, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' };
  o.KIO_ORTAK = PAKETLI ? path.join(KAYNAK, 'ortak') : KAYNAK;
  if (PAKETLI) {
    o.KIO_FFMPEG = path.join(KAYNAK, 'ffmpeg', 'ffmpeg.exe');
    o.TORCH_HOME = path.join(KAYNAK, 'modeller');
  }
  return o;
}

function yanBaslat() {
  const pyKod = path.join(PAKETLI ? path.join(KAYNAK, 'py') : path.join(__dirname, 'py'));
  const baslat = `import sys, runpy; sys.path.insert(0, ${JSON.stringify(pyKod)}); runpy.run_module('kio_app', run_name='__main__')`;
  return new Promise((res, rej) => {
    yan = spawn(pythonYolu(), ['-I', '-c', baslat], { env: yanOrtam(), windowsHide: true });
    let tampon = '';
    yan.stdout.on('data', (d) => {
      tampon += d;
      const m = tampon.match(/PORT (\d+)/);
      if (m && !yanPort) { yanPort = +m[1]; res(); }
    });
    yan.stderr.on('data', (d) => process.stderr.write(d));
    yan.on('error', rej);
    yan.on('exit', (kod) => { if (!yanPort) rej(new Error(`Python işlemi başlamadı (çıkış ${kod})`)); });
  });
}

async function sor(yol, govde) {
  const r = await fetch(`http://127.0.0.1:${yanPort}${yol}`, {
    method: govde === undefined ? 'GET' : 'POST',
    headers: { 'X-KIO-Belirtec': belirtec, 'Content-Type': 'application/json' },
    body: govde === undefined ? undefined : JSON.stringify(govde),
  });
  const v = await r.json();
  if (!r.ok) throw new Error(v.hata || `HTTP ${r.status}`);
  return v;
}

// kio://app/arayuz/<dosya>, kio://app/ortak/<dosya>, kio://app/font/<dosya>, kio://app/kutuphane/<kimlik>/<parça>
const KOK = {
  arayuz: () => path.join(__dirname, 'arayuz'),
  ortak: () => (PAKETLI ? path.join(KAYNAK, 'ortak', 'static') : path.join(KAYNAK, 'kio', 'party', 'static')),
  font: () => (PAKETLI ? path.join(KAYNAK, 'ortak', 'font') : path.join(KAYNAK, 'kio', 'modes', 'dublaj', 'static', 'font')),
  kutuphane: () => kutuphaneKok,
};
const KUTUPHANE_DOSYA = /^[0-9a-f]{16}\/(vokal\.m4a|muzik\.m4a|kapak\.jpg|soz\.json)$/;

function protokol() {
  protocol.handle('kio', (istek) => {
    const u = new URL(istek.url);
    const [bolum, ...parca] = decodeURIComponent(u.pathname).replace(/^\/+/, '').split('/');
    const kok = u.host === 'app' && Object.hasOwn(KOK, bolum) && KOK[bolum]();
    const ic = parca.join('/');
    if (!kok || ic.includes('..') || (bolum === 'kutuphane' && !KUTUPHANE_DOSYA.test(ic))) return new Response('yok', { status: 404 });
    const dosya = path.join(kok, ic);
    if (!dosya.startsWith(kok + path.sep) || !fs.existsSync(dosya)) return new Response('yok', { status: 404 });
    return net.fetch(url.pathToFileURL(dosya).toString());
  });
}

function ipc() {
  // Yalnız ayırıcı penceresinden (oda penceresi ve seçim penceresi kendi kanallarını kullanır: oda.js)
  const h = (ad, fn) => ipcMain.handle(ad, (e, ...a) => {
    if (!pencere || e.sender !== pencere.webContents) throw new Error('İzin yok.');
    return fn(...a);
  });
  h('durum', () => sor('/durum'));
  h('sarkilar', () => sor('/sarkilar'));
  h('sarki', (id) => sor(`/sarki/${id}`));
  h('ekle', (yol) => sor('/ekle', { yol }));
  h('iptal', (id) => sor('/iptal', { id }));
  h('sil', (id) => sor('/sil', { id }));
  h('sozDosya', (id, yol) => sor('/soz', { id, yol }));
  h('sozSil', (id) => sor('/soz-sil', { id }));
  h('sozSesten', (id) => sor('/soz-sesten', { id }));
  h('dosyaSec', async () => {
    const r = await dialog.showOpenDialog(pencere, { title: 'Şarkı dosyası seç', properties: ['openFile', 'multiSelections'],
      filters: [{ name: 'Ses ve video', extensions: ['mp3', 'wav', 'flac', 'm4a', 'aac', 'ogg', 'opus', 'wma', 'mp4', 'mkv', 'mov', 'webm', 'avi'] }] });
    const out = [];
    for (const yol of r.canceled ? [] : r.filePaths) {
      try { out.push(await sor('/ekle', { yol })); } catch (err) { out.push({ hata: err.message, dosya: path.basename(yol) }); }
    }
    return out;
  });
  h('sozSec', async (id) => {
    const r = await dialog.showOpenDialog(pencere, { title: 'Söz dosyası seç (LRC, SRT, VTT)', properties: ['openFile'],
      filters: [{ name: 'Sözler', extensions: ['lrc', 'srt', 'vtt'] }] });
    return r.canceled ? null : sor('/soz', { id, yol: r.filePaths[0] });
  });
  h('disaAktar', async (id, bicim) => {
    let klasor = TEST ? process.env.KIO_TEST_DISA : null;
    if (!klasor) {
      const r = await dialog.showOpenDialog(pencere, { title: 'Parçaları nereye kaydedeyim?', properties: ['openDirectory', 'createDirectory'] });
      if (r.canceled) return null;
      klasor = r.filePaths[0];
    }
    const v = await sor('/disa', { id, klasor, bicim });
    if (!TEST && v.dosyalar.length) shell.showItemInFolder(v.dosyalar[0]);
    return v;
  });
  h('evAc', () => evOda.ac());
  h('evKapat', () => evOda.kapat());
  h('evDurum', () => evOda.durum());
  h('evKopyala', (baglanti) => evOda.kopyala(baglanti));
  h('evGir', () => evOda.gir());
  h('katil', (metin) => odaKopru.katil(metin));
  if (TEST) {   // yalnız sınamada: sürükle-bırakın yerine; oda penceresini istenen adreste aç (izinsiz köken sınaması)
    h('testEkle', (yol) => sor('/ekle', { yol }));
    h('testSoz', (id, yol) => sor('/soz', { id, yol }));
    h('testOdaAc', (adres) => odaKopru.odaAc(String(adres)));
  }
}

// Uygulama zaten açıksa istek hemen reddedilir (açık olan pencere öne gelir). Az önce kapatılan kopya kilidi hâlâ
// tutuyorsa Chromium saniyelerce bekleyip reddeder: o zaman vazgeçilmez, yeniden denenir.
async function tekKopya() {
  for (let i = 0; i < 5; i++) {
    const t = Date.now();
    if (app.requestSingleInstanceLock()) return true;
    if (Date.now() - t < 2000) return false;
    await new Promise((r) => setTimeout(r, 500));
  }
  return false;
}
app.on('second-instance', () => {
  const p = pencere && !pencere.isDestroyed() ? pencere : BrowserWindow.getAllWindows()[0];
  if (!p || kapaniyor || (TEST && process.env.KIO_TEST_GOSTER !== '1')) return;
  if (p.isMinimized()) p.restore();
  p.show(); p.focus();
});

app.whenReady().then(async () => {
  if (!await tekKopya()) return app.quit();
  try {
    await yanBaslat();
    kutuphaneKok = (await sor('/durum')).kutuphane;
  } catch (err) {
    dialog.showErrorBox('KaraokeIO açılamadı', String(err.message || err));
    return app.quit();
  }
  protokol();
  odaKopru = oda.kur({ sor, kutuphane: () => kutuphaneKok, paketli: PAKETLI, test: TEST, goster: process.env.KIO_TEST_GOSTER === '1',
    gezindi: (adres) => evOda.gezindi(adres) });
  evOda = ev.kur({ test: TEST, python: pythonYolu(), pyKod: PAKETLI ? path.join(KAYNAK, 'py') : path.join(__dirname, 'py'), ortam: yanOrtam(), odaKopru,
    cloudflared: PAKETLI ? path.join(KAYNAK, 'cloudflared', 'cloudflared.exe') : (process.env.KIO_CLOUDFLARED || 'cloudflared'),
    bildir: (d) => { if (pencere && !pencere.isDestroyed()) pencere.webContents.send('ev', d); } });
  ipc();
  pencere = new BrowserWindow({
    width: 1120, height: 780, minWidth: 760, minHeight: 560, backgroundColor: '#2A63D4', title: 'KaraokeIO',
    show: !TEST || process.env.KIO_TEST_GOSTER === '1',
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, nodeIntegration: false, sandbox: true,
      additionalArguments: TEST ? ['--kio-test'] : [] },
  });
  pencere.setMenuBarVisibility(false);
  pencere.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  pencere.webContents.on('will-navigate', (e, hedef) => { if (!hedef.startsWith('kio://app/')) e.preventDefault(); });
  pencere.loadURL('kio://app/arayuz/ayirici.html');
});

app.on('window-all-closed', () => app.quit());

// Kapanış sırayla yapılır ve beklenir. 'will-quit' beklenmezse süreç 1 ms sonra çıkışa geçiyor: Python'a giden istek yarım
// kalıyor, süreç de bazen çıkışta takılıp arkada açık kalıyordu; tek kopya kilidi yüzünden uygulama yeniden açılmıyordu.
app.on('will-quit', (e) => {
  e.preventDefault();
  if (kapaniyor) return;
  kapaniyor = true;
  kapan().catch(() => {}).finally(() => process.kill(process.pid, 'SIGKILL'));   // app.exit() çıkışta takılabilen yolu yeniden açar
});

async function kapan() {
  const enCok = (ms, is) => Promise.race([is, new Promise((r) => setTimeout(r, ms))]);
  const oturumlar = app.isReady() ? [session.defaultSession, session.fromPartition(oda.OTURUM)] : [];
  for (const s of oturumlar) s.flushStorageData();                               // sayfaların ayarları diske yazılsın
  const isler = oturumlar.map((s) => s.cookies.flushStore());
  if (evOda) isler.push(evOda.birak());
  if (yan && yan.exitCode === null && yan.signalCode === null) {
    const bitti = new Promise((r) => yan.once('exit', r));
    isler.push((async () => {
      if (yanPort) await enCok(1000, sor('/kapat', {}).catch(() => {}));
      await enCok(yanPort ? 1500 : 0, bitti);
      yan.kill();
      await enCok(1000, bitti);
    })());
  }
  await enCok(6000, Promise.allSettled([...isler, new Promise((r) => setTimeout(r, 300))]));
}
