// Oda penceresi ve uygulama köprüsü (KIO Masaüstü Uygulama Planı §2.1; KIO Oda ve P2P Tasarımı §7, "Uygulama köprüsü").
// - Dublaj sitesini uygulamanın kendi penceresinde açar (ayrı oturum: persist:oda). kio:// o oturumda yok: site
//   kütüphanedeki dosyalara adresle ulaşamaz.
// - Köprü (preload-oda.js) yalnız izinli kökende açılır: https://karaoke.vmnotebook.cloud ve geliştirmede KIO_SITE.
//   Sayfa yalnız odayaSarki() ve surum() görür. odayaSarki(): şarkıyı kullanıcı ayrı, yerel bir pencerede seçer
//   (kio://app/arayuz/sec.html; gerekirse ayırma bitene dek bekler); sayfaya yalnız ad, süre, sözler, iki .m4a'nın ve
//   (varsa) görüntünün sessiz kopyasının (video.webm) içeriği gider. Dosya yolu, kütüphane klasörü ve kaynak dosyanın adı gitmez; sayfa şarkı ya da dosya adı veremez.
// - Ana süreç her köprü çağrısında göndereni yeniden denetler (oda penceresinin ana çerçevesi, izinli köken).
const { app, BrowserWindow, ipcMain, session, shell, dialog } = require('electron');
const path = require('path');
const fs = require('fs');

const SITE = 'https://karaoke.vmnotebook.cloud';
const OTURUM = 'persist:oda';
const EN_COK_SN = 600;               // sunucunun sınırı (kio/modes/dublaj/sarki.py): şarkı ≤ 10 dk
const EN_COK_PARCA = 20 << 20;       // parça ≤ 20 MB
const KIMLIK = /^[0-9a-f]{16}$/;
const DONGU = new Set(['127.0.0.1', 'localhost', '[::1]']);
const HER_YERDE = new Set(['fullscreen', 'mediaKeySystem']);              // YouTube gömmesi
const KOKENDE = new Set(['media', 'clipboard-sanitized-write']);          // mikrofon, "kodu kopyala"

const koken = (adres) => { try { return new URL(adres).origin; } catch { return ''; } };

// İzinli kökenler: site ve KIO_SITE (geliştirmede; paketli uygulamada yalnız bu bilgisayardaki adres)
function kokenler(paketli) {
  const k = [SITE];
  const yerel = process.env.KIO_SITE;
  if (!yerel) return k;
  try {
    const u = new URL(yerel);
    if (/^https?:$/.test(u.protocol) && (!paketli || DONGU.has(u.hostname))) k.push(u.origin);
  } catch { /* geçersiz adres: yalnız site */ }
  return k;
}

function kur({ sor, kutuphane, paketli, test, goster }) {
  const IZINLI = kokenler(paketli);
  const BASLANGIC = `${IZINLI[IZINLI.length - 1]}/dublaj/`;
  const izinliMi = (adres) => IZINLI.includes(koken(adres));
  let oda = null, secim = null;

  // ---- oda penceresi ----
  function disariAc(adres) {             // site dışı bağlantı sistem tarayıcısında (sınamada açılmaz)
    if (!test && /^https:\/\//.test(adres)) shell.openExternal(adres);
  }

  function korumalar(wc) {
    wc.setWindowOpenHandler(({ url }) => { disariAc(url); return { action: 'deny' }; });
    wc.on('will-navigate', (e, adres) => {
      if (izinliMi(e.url || adres)) return;
      e.preventDefault();
      disariAc(e.url || adres);
    });
    wc.on('will-redirect', (e, adres, _yerinde, anaCerceve) => {
      if ((e.isMainFrame ?? anaCerceve) && !izinliMi(e.url || adres)) e.preventDefault();
    });
    wc.on('will-attach-webview', (e) => e.preventDefault());
  }

  function izinler() {
    const s = session.fromPartition(OTURUM);
    const ver = (izin, adres) => HER_YERDE.has(izin) || (KOKENDE.has(izin) && izinliMi(adres));
    s.setPermissionRequestHandler((wc, izin, cb, ayrinti) => cb(ver(izin, (ayrinti && ayrinti.requestingUrl) || wc.getURL())));
    s.setPermissionCheckHandler((_wc, izin, kok) => ver(izin, kok));
  }

  function odaAc(adres) {
    if (!oda || oda.isDestroyed()) {
      oda = new BrowserWindow({
        width: 1280, height: 860, minWidth: 760, minHeight: 560, backgroundColor: '#2A63D4', title: 'KaraokeIO · Oda',
        show: !test || goster,
        webPreferences: { preload: path.join(__dirname, 'preload-oda.js'), contextIsolation: true, nodeIntegration: false, sandbox: true,
          partition: OTURUM, additionalArguments: [`--kio-izinli=${IZINLI.join(',')}`, `--kio-surum=${app.getVersion()}`] },
      });
      oda.setMenuBarVisibility(false);
      korumalar(oda.webContents);
      oda.on('closed', () => { oda = null; if (secim) secim.pencere.close(); });
    } else if (!adres) {
      oda.show(); oda.focus();
      return;
    }
    oda.loadURL(adres || BASLANGIC);
  }

  // Gönderen: oda penceresinin ana çerçevesi ve izinli köken (YouTube çerçevesi ya da başka sayfa değil)
  function odadanMi(e) {
    const f = e.senderFrame;
    return !!(oda && !oda.isDestroyed() && e.sender === oda.webContents && f && !f.parent && izinliMi(f.url));
  }

  // ---- şarkı seçimi (yerel pencere) ----
  function sec(ust) {
    if (secim) { secim.pencere.focus(); return secim.sonuc; }    // ikinci çağrı açık seçimi bekler
    let bitir;
    const sonuc = new Promise((ok) => { bitir = ok; });
    const pencere = new BrowserWindow({
      parent: ust, modal: true, width: 560, height: 640, minWidth: 420, minHeight: 420, backgroundColor: '#2A63D4',
      title: 'Odaya şarkı ekle', show: !test || goster,
      webPreferences: { preload: path.join(__dirname, 'preload-sec.js'), contextIsolation: true, nodeIntegration: false, sandbox: true,
        additionalArguments: test ? ['--kio-test'] : [] },
    });
    pencere.setMenuBarVisibility(false);
    pencere.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
    pencere.webContents.on('will-navigate', (e) => e.preventDefault());
    secim = { pencere, sonuc, bitir };
    pencere.on('closed', () => { if (secim && secim.pencere === pencere) secim = null; bitir(null); });
    pencere.loadURL('kio://app/arayuz/sec.html');
    return sonuc;
  }

  async function uygun(id) {             // seçilen şarkı odaya gidebilir mi (sunucunun sınırları)
    if (!KIMLIK.test(String(id))) throw new Error('Şarkı bulunamadı.');
    const b = await sor(`/sarki/${id}`);
    if (b.durum !== 'hazir') throw new Error('Şarkı henüz hazır değil.');
    if (!(b.sure > 0 && b.sure <= EN_COK_SN)) throw new Error('Şarkı 10 dakikadan uzun; odaya eklenemez.');
    return b;
  }

  function sozTemiz(d) {                 // yalnız zamanlı satırlar ve kaynak türü
    if (!d || !Array.isArray(d.satirlar)) return null;
    const satirlar = d.satirlar.filter((x) => x && typeof x.t === 'string' && Number.isFinite(x.s) && Number.isFinite(x.e))
      .map((x) => ({ s: x.s, e: x.e, t: x.t, ...(typeof x.o === 'string' ? { o: x.o } : {}) }));
    return satirlar.length ? { kaynak: typeof d.kaynak === 'string' ? d.kaynak : null, satirlar } : null;
  }

  async function paket(id) {
    const b = await uygun(id);
    const k = path.join(kutuphane(), id);
    const [muzik, vokal] = await Promise.all(['muzik.m4a', 'vokal.m4a'].map((f) => fs.promises.readFile(path.join(k, f))));
    if (muzik.length > EN_COK_PARCA || vokal.length > EN_COK_PARCA) throw new Error('Şarkı odaya eklemek için çok büyük.');
    let soz = null;
    try { soz = sozTemiz(JSON.parse(await fs.promises.readFile(path.join(k, 'soz.json'), 'utf8'))); } catch { soz = null; }
    let video = null;                    // görüntü yoksa, okunamazsa ya da büyükse şarkı görüntüsüz gider
    try {
      const v = await fs.promises.readFile(path.join(k, 'video.webm'));
      if (v.length && v.length <= EN_COK_PARCA) video = v;
    } catch { /* görüntüsüz şarkı */ }
    const ad = [b.sanatci, b.ad].filter(Boolean).join(' - ') || 'Şarkı';
    return { ad, sure: b.sure, soz, muzik, vokal, ...(video ? { video } : {}) };
  }

  // ---- IPC ----
  ipcMain.handle('oda:sarki', async (e) => {
    if (!odadanMi(e)) throw new Error('Bu sayfa uygulamadan şarkı isteyemez.');
    const id = await sec(BrowserWindow.fromWebContents(e.sender));
    return id ? paket(id) : null;
  });

  const secten = (ad, fn) => ipcMain.handle(ad, (e, ...a) => {
    if (!secim || e.sender !== secim.pencere.webContents) throw new Error('İzin yok.');
    return fn(...a);
  });
  secten('sec:sarkilar', () => sor('/sarkilar'));
  secten('sec:dosya', async () => {
    const r = await dialog.showOpenDialog(secim.pencere, { title: 'Şarkı dosyası seç', properties: ['openFile'],
      filters: [{ name: 'Ses ve video', extensions: ['mp3', 'wav', 'flac', 'm4a', 'aac', 'ogg', 'opus', 'wma', 'mp4', 'mkv', 'mov', 'webm', 'avi'] }] });
    return r.canceled ? null : sor('/ekle', { yol: r.filePaths[0] });
  });
  secten('sec:tamam', async (id) => {
    await uygun(id);
    const s = secim;
    secim = null;
    s.bitir(id);
    s.pencere.close();
  });
  secten('sec:vazgec', () => { secim.pencere.close(); });
  if (test) secten('sec:testEkle', (yol) => sor('/ekle', { yol }));     // yalnız sınamada: dosya penceresinin yerine

  izinler();
  return { odaAc, IZINLI };
}

module.exports = { kur, kokenler, SITE };
