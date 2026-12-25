// Şarkı seçim penceresi: oda sayfası kioApp.odayaSarki() deyince açılır (oda.js). Hazır şarkıya dokununca seçilir;
// ayrılmakta olan şarkı seçilirse ayırma bitince kendiliğinden gönderilir. Python'a yalnız window.kioSec üzerinden gidilir.
(() => {
  const $ = (id) => document.getElementById(id);
  const fmt = (t) => { t = Math.max(0, t || 0); return `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`; };
  const ACIK = new Set(['sirada', 'ayriliyor', 'kodlaniyor', 'sozler']);
  const EN_COK_SN = 600;     // sunucunun sınırı (oda.js ile aynı)
  let sarkilar = [], bekleyen = null, yokla = null, gidiyor = false;

  let toastZaman = null;
  function toast(metin, hata) {
    const t = $('toast'); t.textContent = metin; t.hidden = false; t.classList.toggle('err', !!hata);
    clearTimeout(toastZaman); toastZaman = setTimeout(() => (t.hidden = true), hata ? 6000 : 3000);
  }
  const hataMetni = (e) => String((e && e.message) || e).replace(/^Error invoking remote method '[^']+': (Error: )?/, '');

  const uzun = (s) => !(s.sure > 0 && s.sure <= EN_COK_SN);
  function durumYazi(s) {
    if (s.durum === 'sirada') return 'Sırada bekliyor';
    if (s.durum === 'ayriliyor') return `Vokal ayrılıyor… %${s.yuzde || 0}`;
    if (s.durum === 'kodlaniyor') return 'Kaydediliyor…';
    if (s.durum === 'sozler') return `Sözler yazılıyor… %${s.yuzde || 0}`;
    if (s.durum === 'hata') return 'Ayrılamadı: ' + (s.hata || '');
    if (s.durum === 'iptal') return 'İptal edildi';
    if (uzun(s)) return '10 dakikadan uzun; odaya eklenemez';
    return [s.sanatci, fmt(s.sure), s.soz ? 'sözlü' : '', s.video ? 'görüntülü' : ''].filter(Boolean).join(' · ');
  }

  function oge(s) {
    const secilir = (s.durum === 'hazir' || ACIK.has(s.durum)) && !uzun(s);
    const li = document.createElement('li');
    li.className = 'oge' + (secilir ? ' hazir' : ' kapali') + (s.id === bekleyen ? ' secili' : '');
    li.dataset.id = s.id;
    const k = document.createElement('div'); k.className = 'kucuk';
    if (s.kapak) k.style.backgroundImage = `url("../kutuphane/${s.id}/kapak.jpg")`; else k.textContent = '♪';
    const ad = document.createElement('div'); ad.className = 'ad'; ad.textContent = s.ad; ad.title = s.ad;
    const d = document.createElement('div');
    d.className = 'durum' + (s.durum === 'hata' ? ' hata' : '') + (s.id === bekleyen ? ' bekle' : '');
    d.textContent = s.id === bekleyen ? `Ayrılınca odaya eklenecek · ${durumYazi(s)}` : durumYazi(s);
    li.append(k, ad, d);
    if (ACIK.has(s.durum)) { const bar = document.createElement('div'); bar.className = 'bar'; const i = document.createElement('i'); i.style.width = `${s.yuzde || 0}%`; bar.append(i); li.append(bar); }
    if (secilir) li.onclick = () => sec(s);
    return li;
  }

  function liste() {
    const ul = $('liste'); ul.textContent = '';
    const gorunen = sarkilar.filter((s) => s.durum !== 'iptal');
    $('bos').hidden = gorunen.length > 0;
    for (const s of gorunen) ul.append(oge(s));
  }

  async function tamam(id) {
    if (gidiyor) return;
    gidiyor = true;
    try { await kioSec.tamam(id); } catch (e) { gidiyor = false; bekleyen = null; toast(hataMetni(e), true); liste(); }
  }

  function sec(s) {
    if (s.durum === 'hazir') return tamam(s.id);
    bekleyen = s.id;          // ayırma sürüyor: bitince gönderilir
    liste();
  }

  async function yenile() {
    try { sarkilar = await kioSec.sarkilar(); } catch (e) { return toast(hataMetni(e), true); }
    const b = bekleyen && sarkilar.find((x) => x.id === bekleyen);
    if (bekleyen && b && b.durum === 'hazir') return tamam(bekleyen);
    if (bekleyen && !(b && ACIK.has(b.durum))) { toast(b && b.hata ? `Ayrılamadı: ${b.hata}` : 'Şarkı ayrılamadı.', true); bekleyen = null; }
    liste();
    const acik = sarkilar.some((s) => ACIK.has(s.durum));
    if (acik && !yokla) yokla = setInterval(yenile, 1000);
    if (!acik && yokla) { clearInterval(yokla); yokla = null; }
  }

  async function eklendi(r) {
    if (!r) return;
    await yenile();
    if (uzun(r)) return toast('Şarkı 10 dakikadan uzun; odaya eklenemez.', true);
    sec(r);
  }

  $('dosya').onclick = async () => { try { await eklendi(await kioSec.dosyaSec()); } catch (e) { toast(hataMetni(e), true); } };
  $('vazgec').onclick = () => kioSec.vazgec();
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') kioSec.vazgec(); });
  if (kioSec.testEkle) window.kioSinama = { ekle: async (yol) => eklendi(await kioSec.testEkle(yol)) };   // yalnız sınamada
  yenile();
})();
