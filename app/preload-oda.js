// Oda penceresindeki site sayfasının köprüsü (oda.js). Yalnız izinli kökende (ana süreç --kio-izinli ile verir) açılır;
// başka kökende window.kioApp hiç yoktur. Sayfa yalnız iki şey görür:
//   kioApp.odayaSarki() → Promise<{ ad, sure, soz, muzik: ArrayBuffer, vokal: ArrayBuffer, video?: ArrayBuffer } | null>
//     (kullanıcı uygulamanın penceresinde şarkı seçer; vazgeçerse null). Dosya yolu, kütüphane klasörü gitmez.
//   kioApp.surum() → { uygulama, kopru }
// Ana süreç her çağrıda göndereni yeniden denetler; buradaki köken denetimi ikinci kat.
const { contextBridge, ipcRenderer } = require('electron');

const arg = (ad) => (process.argv.find((a) => a.startsWith(`--${ad}=`)) || '').slice(ad.length + 3);
const IZINLI = arg('kio-izinli').split(',').filter(Boolean);
const SURUM = Object.freeze({ uygulama: arg('kio-surum'), kopru: 1 });
const tampon = (u) => u.buffer.slice(u.byteOffset, u.byteOffset + u.byteLength);
const temiz = (e) => String((e && e.message) || e).replace(/^Error invoking remote method '[^']+': (Error: )?/, '');

if (IZINLI.includes(window.location.origin)) {
  contextBridge.exposeInMainWorld('kioApp', {
    odayaSarki: async () => {
      let v;
      try { v = await ipcRenderer.invoke('oda:sarki'); } catch (e) { throw new Error(temiz(e)); }
      if (!v) return null;
      return { ad: v.ad, sure: v.sure, soz: v.soz, muzik: tampon(v.muzik), vokal: tampon(v.vokal), ...(v.video ? { video: tampon(v.video) } : {}) };
    },
    surum: () => ({ ...SURUM }),
  });
}
