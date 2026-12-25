// Dar köprü: sayfa yalnız bu işlevleri görür. Dosya yolu yalnız kullanıcının sürüklediği ya da seçtiği
// dosyadan gelir (webUtils.getPathForFile); sayfa elle yol yazıp Python'a dosya okutamaz.
const { contextBridge, ipcRenderer, webUtils } = require('electron');
const TEST = process.argv.includes('--kio-test');
const cagir = (ad) => (...a) => ipcRenderer.invoke(ad, ...a);

const api = {
  durum: cagir('durum'),
  sarkilar: cagir('sarkilar'),
  sarki: cagir('sarki'),
  dosyaSec: cagir('dosyaSec'),
  iptal: cagir('iptal'),
  sil: cagir('sil'),
  sozSec: cagir('sozSec'),
  sozSil: cagir('sozSil'),
  sozSesten: cagir('sozSesten'),        // sözleri şarkının sesinden yaz (bu bilgisayarda)
  disaAktar: cagir('disaAktar'),
  evAc: cagir('evAc'),             // odayı bu bilgisayarda aç (ev.js) → { durum, kod, disari, hata }
  evKapat: cagir('evKapat'),
  evDurum: cagir('evDurum'),
  evKopyala: cagir('evKopyala'),
  evGir: cagir('evGir'),
  evDinle: (fn) => { ipcRenderer.on('ev', (_e, d) => fn(d)); },
  katil: cagir('katil'),           // arkadaşın kodu ya da bağlantısı (oda.js davetCoz)
  // Sürüklenen dosyalar: File → yol; yolu olmayan (sayfanın kendisinin ürettiği) File reddedilir.
  ekleDosyalar: async (dosyalar) => {
    const out = [];
    for (const f of dosyalar) {
      const yol = webUtils.getPathForFile(f);
      if (!yol) { out.push({ hata: 'Dosyanın yolu yok.', dosya: f.name }); continue; }
      try { out.push(await ipcRenderer.invoke('ekle', yol)); } catch (e) { out.push({ hata: String(e.message).replace(/^Error invoking remote method '[^']+': (Error: )?/, ''), dosya: f.name }); }
    }
    return out;
  },
  sozDosyasi: async (id, f) => {
    const yol = webUtils.getPathForFile(f);
    if (!yol) throw new Error('Dosyanın yolu yok.');
    return ipcRenderer.invoke('sozDosya', id, yol);
  },
};
if (TEST) { api.testEkle = cagir('testEkle'); api.testSoz = cagir('testSoz'); api.testOdaAc = cagir('testOdaAc'); }
contextBridge.exposeInMainWorld('kioApp', api);
