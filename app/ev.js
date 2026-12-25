// Ev odası (KIO Oda ve P2P Tasarımı "Ev odası"): "Oda kur" odayı sitede değil bu bilgisayarda açar.
// - Oda sunucusu ayrı bir Python işlemi (py/kio_app/oda_sunucu.py); durumunu stdout'a JSON satırları olarak yazar, stdin
//   kapanınca tüneliyle birlikte biter ve odanın verisini siler. Uygulama çökerse Windows ikisini de kapatır; o durumda
//   kalan veri uygulamanın sonraki açılışında silinir.
// - Ev sahibinin oda penceresi 127.0.0.1'den, arkadaşlar Cloudflare'in geçici tünel adresinden girer.
// - Durum (kapali | aciliyor | acik | hata) ana ekrana 'ev' iletisiyle gider; ekran yalnız adresi ve durumu görür.
const { app, clipboard } = require('electron');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const { kodOn } = require('./oda');

const ODA_YOL = /^\/dublaj\/o\/([A-Z0-9]{6})\/$/;

function kur({ python, pyKod, ortam, cloudflared, odaKopru, bildir, test }) {
  const VERI = path.join(app.getPath('userData'), 'oda-verisi');
  let islem = null, d = { durum: 'kapali' };
  fs.rm(VERI, { recursive: true, force: true }, () => {});

  const gor = () => ({ durum: d.durum, kod: d.link ? `${kodOn(d.adres)}-${d.kod}` : null, disari: d.disari !== false, hata: d.hata || null });
  function yaz(yeni) { d = yeni; bildir(gor()); }

  async function hazir(p, m) {
    try {
      const r = await fetch(`${m.yerel}/dublaj/oda`, { method: 'POST' });
      if (!r.ok) throw new Error(await r.text());
      const { kod } = await r.json();
      if (islem !== p) return;
      odaKopru.izinVer(m.yerel);
      yaz({ durum: 'acik', yerel: m.yerel, adres: m.adres, disari: m.disari, kod, link: `${m.adres}/dublaj/o/${kod}/` });
    } catch (e) { if (islem === p) { birak(); yaz({ durum: 'hata', hata: `Oda kurulamadı: ${e.message}` }); } }
  }

  function ac() {
    if (islem) return gor();
    yaz({ durum: 'aciliyor' });
    const baslat = `import sys, runpy; sys.path.insert(0, ${JSON.stringify(pyKod)}); runpy.run_module('kio_app.oda_sunucu', run_name='__main__')`;
    const p = islem = spawn(python, ['-I', '-c', baslat], { windowsHide: true, stdio: ['pipe', 'pipe', 'pipe'],
      env: { ...ortam, KIO_CLOUDFLARED: cloudflared, KIO_ODA_VERI: VERI } });
    let tampon = '';
    p.stdout.setEncoding('utf8');
    p.stdout.on('data', (x) => {
      tampon += x;
      const satirlar = tampon.split('\n');
      tampon = satirlar.pop();
      for (const s of satirlar) {
        let m;
        try { m = JSON.parse(s); } catch { continue; }
        if (islem !== p) return;
        if (m.durum === 'hazir') hazir(p, m);
        else if (m.durum === 'hata') { birak(); yaz({ durum: 'hata', hata: m.neden }); }
        else if (m.durum === 'koptu') { birak(); yaz({ durum: 'hata', hata: 'İnternet bağlantısı koptu, oda kapandı. Yeniden oda kur; bağlantı değişecek.' }); }
      }
    });
    p.stderr.on('data', (x) => process.stderr.write(x));
    p.stdin.on('error', () => {});
    const bitti = (neden) => { if (islem === p) { islem = null; odaKopru.izinAl(d.yerel); yaz({ durum: 'hata', hata: `Oda kapandı (${neden}).` }); } };
    p.on('error', (e) => bitti(e.message));
    p.on('exit', (kod) => bitti(`çıkış ${kod}`));
    return gor();
  }

  function birak() {                     // işlemi bitir: stdin kapanır, 5 sn'de bitmezse öldürülür (tüneli iş nesnesi kapatır)
    const p = islem;
    islem = null;
    if (d.yerel) odaKopru.izinAl(d.yerel);
    if (!p) return Promise.resolve();
    p.stdin.end();
    const z = setTimeout(() => { try { p.kill(); } catch { /* bitmiş */ } }, 5000);
    return new Promise((r) => p.on('exit', () => { clearTimeout(z); r(); }));
  }

  return {
    ac, durum: gor,
    kapat() { birak(); yaz({ durum: 'kapali' }); return gor(); },
    birak,
    kopyala(baglanti) {                  // kod (uygulaması olan) ya da bağlantı (tarayıcıdan girecek)
      if (!d.link) throw new Error('Açık oda yok.');
      const metin = baglanti === true ? d.link : gor().kod;
      if (!test) clipboard.writeText(metin);
      return test ? metin : true;
    },
    gir() { if (d.durum !== 'acik') throw new Error('Açık oda yok.'); odaKopru.izinVer(d.yerel); odaKopru.odaAc(`${d.yerel}/dublaj/o/${d.kod}/`, true); },
    gezindi(adres) {                     // ev sahibi "Başka oda" ile yeni oda kurarsa ekrandaki bağlantı ona geçer
      const u = new URL(adres), m = u.origin === d.yerel && u.pathname.match(ODA_YOL);
      if (m && m[1] !== d.kod) yaz({ ...d, kod: m[1], link: `${d.adres}/dublaj/o/${m[1]}/` });
    },
  };
}

module.exports = { kur };
