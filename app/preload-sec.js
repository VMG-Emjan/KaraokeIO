// Şarkı seçim penceresinin köprüsü (yerel sayfa kio://app/arayuz/sec.html; oda.js). Dosya yolu yalnız kullanıcının
// dosya penceresinde seçtiği dosyadan gelir; sayfa elle yol veremez (testEkle yalnız sınamada).
const { contextBridge, ipcRenderer } = require('electron');
const TEST = process.argv.includes('--kio-test');
const cagir = (ad) => (...a) => ipcRenderer.invoke(ad, ...a);

const api = {
  sarkilar: cagir('sec:sarkilar'),
  dosyaSec: cagir('sec:dosya'),
  tamam: cagir('sec:tamam'),
  vazgec: cagir('sec:vazgec'),
};
if (TEST) api.testEkle = cagir('sec:testEkle');
contextBridge.exposeInMainWorld('kioSec', api);
