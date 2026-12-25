// Ayırıcı ekranı: kütüphane, iş ilerlemesi, Web Audio ile iki parçalı çalar, sözler, dışa aktarma.
// Python'a yalnız window.kioApp (preload.js) üzerinden gidilir; parçalar ../kutuphane/<kimlik>/... adresinden okunur.
(() => {
  const $ = (id) => document.getElementById(id);
  const fmt = (t) => { t = Math.max(0, t || 0); return `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`; };
  const ACIK = new Set(['sirada', 'ayriliyor', 'kodlaniyor', 'sozler']);
  let sarkilar = [], seciliId = null, yokla = null;

  // ---- uyarı ----
  let toastZaman = null;
  function toast(metin, hata) {
    const t = $('toast'); t.textContent = metin; t.hidden = false; t.classList.toggle('err', !!hata);
    clearTimeout(toastZaman); toastZaman = setTimeout(() => (t.hidden = true), hata ? 6000 : 3000);
  }
  const hataMetni = (e) => String((e && e.message) || e).replace(/^Error invoking remote method '[^']+': (Error: )?/, '');

  // ---- kütüphane ----
  function durumYazi(s) {
    if (s.durum === 'sirada') return 'Sırada bekliyor';
    if (s.durum === 'ayriliyor') return `Vokal ayrılıyor… %${s.yuzde || 0}` + (s.kalan_sn != null ? ` · yaklaşık ${Math.max(1, Math.round(s.kalan_sn / 60))} dk kaldı` : '');
    if (s.durum === 'kodlaniyor') return 'Kaydediliyor…';
    if (s.durum === 'sozler') return `Sözler yazılıyor… %${s.yuzde || 0}`;
    if (s.durum === 'hata') return 'Ayrılamadı: ' + (s.hata || '');
    if (s.durum === 'iptal') return 'İptal edildi';
    return [s.sanatci, fmt(s.sure)].filter(Boolean).join(' · ');
  }

  function liste() {
    const ul = $('liste'); ul.textContent = '';
    $('bos').hidden = sarkilar.length > 0;
    for (const s of sarkilar) {
      const li = document.createElement('li');
      li.className = 'oge' + (s.durum === 'hazir' ? ' hazir' : '') + (s.id === seciliId ? ' secili' : '');
      li.dataset.id = s.id;
      const k = document.createElement('div'); k.className = 'kucuk';
      if (s.kapak) k.style.backgroundImage = `url("../kutuphane/${s.id}/kapak.jpg")`; else k.textContent = '♪';
      const ad = document.createElement('div'); ad.className = 'ad'; ad.textContent = s.ad; ad.title = s.dosya || s.ad;
      const d = document.createElement('div'); d.className = 'durum' + (s.durum === 'hata' ? ' hata' : ''); d.textContent = durumYazi(s);
      const islem = document.createElement('div'); islem.className = 'islem';
      const btn = (metin, baslik, fn) => { const b = document.createElement('button'); b.className = 'btn sm'; b.textContent = metin; b.title = baslik; b.setAttribute('aria-label', baslik);
        b.onclick = (e) => { e.stopPropagation(); fn(); }; islem.append(b); };
      if (ACIK.has(s.durum)) btn('✕', 'İptal et', () => kioApp.iptal(s.id).then(yenile));
      else btn('🗑', 'Kütüphaneden sil', () => sil(s));
      li.append(k, ad, islem, d);
      if (ACIK.has(s.durum)) { const bar = document.createElement('div'); bar.className = 'bar'; const i = document.createElement('i'); i.style.width = `${s.yuzde || 0}%`; bar.append(i); li.append(bar); }
      if (s.durum === 'hazir') li.onclick = () => ac(s.id);
      ul.append(li);
    }
  }

  async function yenile() {
    try { sarkilar = await kioApp.sarkilar(); } catch (e) { return toast(hataMetni(e), true); }
    liste();
    const acik = sarkilar.some((s) => ACIK.has(s.durum));
    if (acik && !yokla) yokla = setInterval(yenile, 1000);
    if (!acik && yokla) { clearInterval(yokla); yokla = null; }
    const s = sarkilar.find((x) => x.id === seciliId);
    if (seciliId && !s) kapat();
    else if (s && acikSoz !== `${s.id}|${s.soz || ''}|${ACIK.has(s.durum)}`) sozGuncel(s);   // sözler yazılmaya başladı ya da bitti
  }

  async function sil(s) {
    if (s.id === seciliId) kapat();
    await kioApp.sil(s.id);
    toast(`"${s.ad}" silindi.`);
    yenile();
  }

  function eklendi(sonuclar) {
    for (const r of sonuclar) {
      if (r.hata) toast(`${r.dosya}: ${r.hata}`, true);
      else if (r.durum === 'hazir') { toast(`"${r.ad}" zaten kütüphanende.`); ac(r.id); }
      else toast(`"${r.ad}" sıraya eklendi.`);
    }
    yenile();
  }

  // ---- dosya bırakma ----
  const birak = $('birak');
  ['dragenter', 'dragover'].forEach((t) => document.addEventListener(t, (e) => { e.preventDefault(); birak.classList.add('ustunde'); }));
  ['dragleave', 'drop'].forEach((t) => document.addEventListener(t, (e) => { e.preventDefault(); if (t === 'drop' || !e.relatedTarget) birak.classList.remove('ustunde'); }));
  document.addEventListener('drop', async (e) => {
    const dosyalar = [...(e.dataTransfer.files || [])];
    if (!dosyalar.length) return;
    const soz = dosyalar.filter((f) => /\.(lrc|srt|vtt)$/i.test(f.name));
    const ses = dosyalar.filter((f) => !/\.(lrc|srt|vtt)$/i.test(f.name));
    if (soz.length && seciliId) { try { sozGuncel(await kioApp.sozDosyasi(seciliId, soz[0])); toast('Sözler eklendi.'); } catch (err) { toast(hataMetni(err), true); } }
    if (ses.length) eklendi(await kioApp.ekleDosyalar(ses));
  });
  $('sec').onclick = async () => eklendi(await kioApp.dosyaSec());

  // ---- çalar ----
  let ctx = null, tampon = { vokal: null, muzik: null }, kaynaklar = [], kazanc = {}, bas = 0, ofs = 0, caliyor = false, soz = null, kare = null, yukleme = 0, saatci = null;

  function kazancAyarla() {
    for (const p of ['vokal', 'muzik']) {
      const v = +$(p).value; $(p + 'Yuzde').textContent = v + '%';
      if (kazanc[p]) kazanc[p].gain.setTargetAtTime(v / 100, ctx.currentTime, 0.015);
    }
    const v = +$('vokal').value, m = +$('muzik').value;
    $('kipKaraoke').classList.toggle('sel', v === 0 && m === 100);
    $('kipOzgun').classList.toggle('sel', v === 100 && m === 100);
    $('kipVokal').classList.toggle('sel', v === 100 && m === 0);
  }
  const kip = (v, m) => () => { $('vokal').value = v; $('muzik').value = m; kazancAyarla(); };
  $('kipKaraoke').onclick = kip(0, 100); $('kipOzgun').onclick = kip(100, 100); $('kipVokal').onclick = kip(100, 0);
  $('vokal').oninput = kazancAyarla; $('muzik').oninput = kazancAyarla;

  const sure = () => (tampon.muzik ? tampon.muzik.duration : 0);
  const simdi = () => (caliyor ? ctx.currentTime - bas : ofs);

  function durdur(kalan) {
    for (const k of kaynaklar) { k.onended = null; try { k.stop(); } catch (e) {} }
    kaynaklar = [];
    if (caliyor) ofs = kalan != null ? kalan : simdi();
    caliyor = false; clearInterval(saatci); $('oynat').textContent = '▶'; $('oynat').setAttribute('aria-label', 'Çal');
  }

  function cal(nereden) {
    if (!tampon.muzik) return;
    durdur();
    ofs = Math.min(Math.max(0, nereden != null ? nereden : ofs), sure());
    if (ofs >= sure() - 0.05) ofs = 0;
    const t0 = ctx.currentTime + 0.05;
    for (const p of ['vokal', 'muzik']) {
      const k = ctx.createBufferSource(); k.buffer = tampon[p]; k.connect(kazanc[p]); k.start(t0, ofs); kaynaklar.push(k);
    }
    kaynaklar[1].onended = () => { if (caliyor && simdi() >= sure() - 0.1) { durdur(0); ciz(); } };
    bas = t0 - ofs; caliyor = true;
    clearInterval(saatci); saatci = setInterval(ciz, 250);   // pencere arkadayken requestAnimationFrame durur; saat yine ilerlesin
    $('oynat').textContent = '⏸'; $('oynat').setAttribute('aria-label', 'Duraklat');
  }
  $('oynat').onclick = () => { if (!caliyor) return cal(); durdur(); ciz(); };   // ciz: saat duraklanan anı hemen göstersin
  document.addEventListener('keydown', (e) => { if (e.code === 'Space' && seciliId && e.target.tagName !== 'INPUT' && e.target.tagName !== 'BUTTON') { e.preventDefault(); $('oynat').click(); } });
  $('konum').oninput = () => { const t = (+$('konum').value / 1000) * sure(); caliyor ? cal(t) : (ofs = t); ciz(); };

  function ciz() {
    const t = simdi(), s = sure();
    $('saat').textContent = `${fmt(t)} / ${fmt(s)}`;
    if (document.activeElement !== $('konum')) $('konum').value = s ? Math.round((t / s) * 1000) : 0;
    const L = (soz && soz.satirlar) || [];
    let i = -1;
    for (let j = 0; j < L.length && L[j].s <= t; j++) i = j;
    const aktif = i >= 0 && t <= L[i].e + 1.5 ? i : -1;
    $('sozOnce').textContent = i > 0 ? L[i - 1].t : '';
    $('sozSimdi').textContent = aktif >= 0 ? L[aktif].t : (i >= 0 ? '' : (L[0] ? '♪' : ''));
    $('sozSonra').textContent = L[i + 1] ? L[i + 1].t : '';
  }
  function dongu() { ciz(); kare = requestAnimationFrame(dongu); }

  const KAYNAK_AD = { lrclib: 'Sözler LRCLIB\'den (zamanlı).', dosya: 'Sözler eklediğin dosyadan.', whisper: 'Sözler şarkının sesinden yazıldı; yanlış kelime olabilir.' };
  let sesten = false, acikSoz = '';   // sesten yazma bu kurulumda var mı; açık şarkının ekrandaki söz durumu
  function sozGuncel(b) {
    acikSoz = `${b.id}|${b.soz || ''}|${ACIK.has(b.durum)}`;
    $('sozKaynak').textContent = b.soz ? (KAYNAK_AD[b.soz] || 'Sözler var.') : ACIK.has(b.durum) ? 'Sözler yazılıyor…' : b.sozsuz ? 'Bu şarkıda anlaşılır söz bulunamadı.' : 'Söz yok.';
    $('sozYaz').hidden = !sesten || !!b.soz || ACIK.has(b.durum);
    $('sozKaldir').hidden = !b.soz;
    if (!b.soz) { soz = null; $('sozYok').hidden = false; ciz(); return; }
    fetch(`../kutuphane/${b.id}/soz.json?t=${Date.now()}`).then((r) => r.json()).then((d) => { soz = d; $('sozYok').hidden = true; ciz(); }).catch(() => { soz = null; });
  }

  async function ac(id) {
    const b = await kioApp.sarki(id).catch(() => sarkilar.find((s) => s.id === id));
    if (!b || b.durum !== 'hazir') return;
    durdur(); ofs = 0; seciliId = id; liste();
    $('bosEkran').hidden = true; $('calar').hidden = false;
    $('ad').textContent = b.ad; $('sanatci').textContent = [b.sanatci, b.album].filter(Boolean).join(' · ') || b.dosya || '';
    const kp = $('kapak'); kp.classList.toggle('resimli', !!b.kapak); kp.style.backgroundImage = b.kapak ? `url("../kutuphane/${id}/kapak.jpg")` : '';
    sozGuncel(b);
    ctx = ctx || new AudioContext();
    if (!kazanc.vokal) for (const p of ['vokal', 'muzik']) { kazanc[p] = ctx.createGain(); kazanc[p].connect(ctx.destination); }
    kazancAyarla();
    $('oynat').disabled = true; tampon = { vokal: null, muzik: null };
    const benim = ++yukleme;
    try {
      const [v, m] = await Promise.all(['vokal', 'muzik'].map((p) => fetch(`../kutuphane/${id}/${p}.m4a`).then((r) => r.arrayBuffer()).then((a) => ctx.decodeAudioData(a))));
      if (benim !== yukleme) return;
      tampon = { vokal: v, muzik: m };
      $('oynat').disabled = false;
      document.body.dataset.hazir = id;          // sınama için
    } catch (e) { toast('Parçalar açılamadı: ' + hataMetni(e), true); }
    if (!kare) dongu();
  }

  function kapat() { durdur(); seciliId = null; tampon = { vokal: null, muzik: null }; $('calar').hidden = true; $('bosEkran').hidden = false; liste(); }

  $('sozEkle').onclick = async () => { try { const b = await kioApp.sozSec(seciliId); if (b) { sozGuncel(b); toast('Sözler eklendi.'); } } catch (e) { toast(hataMetni(e), true); } };
  $('sozYaz').onclick = async () => { try { sozGuncel(await kioApp.sozSesten(seciliId)); yenile(); } catch (e) { toast(hataMetni(e), true); } };
  $('sozKaldir').onclick = async () => sozGuncel(await kioApp.sozSil(seciliId));
  let bicim = 'wav';
  for (const b of $('bicim').querySelectorAll('button')) b.onclick = () => { bicim = b.dataset.b; for (const x of $('bicim').children) x.classList.toggle('sel', x === b); };
  $('disa').onclick = async () => {
    try { const v = await kioApp.disaAktar(seciliId, bicim); if (v) toast(`${v.dosyalar.length} dosya kaydedildi.`); } catch (e) { toast(hataMetni(e), true); }
  };

  // ---- oda (bu bilgisayarda açılır ya da arkadaşın koduyla girilir; şarkı odada "🎵 Dosya ekle" ile sıraya girer) ----
  let ev = { durum: 'kapali' }, katiliyor = false;
  function odaCiz() {
    $('odaPanel').hidden = !katiliyor && ev.durum === 'kapali';
    $('odaKatilForm').hidden = !katiliyor;
    $('odaAciliyor').hidden = katiliyor || ev.durum !== 'aciliyor';
    $('odaAcik').hidden = katiliyor || ev.durum !== 'acik';
    $('odaHata').hidden = katiliyor || ev.durum !== 'hata';
    $('odaLink').value = ev.kod || '';
    $('odaDisari').hidden = ev.disari !== false;
    $('odaHataYazi').textContent = ev.hata || '';
    $('odaKur').textContent = ev.durum === 'acik' ? '🎤 Odan açık' : '🎤 Oda kur';
  }
  const evYaz = (d) => { ev = d; odaCiz(); };
  const dene = (fn) => async () => { try { await fn(); } catch (e) { toast(hataMetni(e), true); } };
  const evAc = dene(async () => { katiliyor = false; odaCiz(); if (ev.durum === 'kapali' || ev.durum === 'hata') evYaz(await kioApp.evAc()); });
  const evKapat = dene(async () => evYaz(await kioApp.evKapat()));
  kioApp.evDinle(evYaz);
  $('odaKur').onclick = evAc; $('odaYine').onclick = evAc;
  $('odaVazgec').onclick = evKapat; $('odaKapat').onclick = evKapat; $('odaHataKapat').onclick = evKapat;
  $('odaKopyala').onclick = dene(async () => { await kioApp.evKopyala(); toast('Oda kodu kopyalandı. Arkadaşına gönder.'); });
  $('odaTarayici').onclick = dene(async () => { await kioApp.evKopyala(true); toast('Tarayıcı bağlantısı kopyalandı. Arkadaşına gönder.'); });
  $('odaLink').onfocus = () => $('odaLink').select();
  $('odaGir').onclick = dene(() => kioApp.evGir());
  $('odaKatil').onclick = () => { katiliyor = true; odaCiz(); $('katilLink').focus(); };
  $('katilVazgec').onclick = () => { katiliyor = false; odaCiz(); };
  $('odaKatilForm').onsubmit = (e) => { e.preventDefault(); dene(async () => { await kioApp.katil($('katilLink').value); katiliyor = false; $('katilLink').value = ''; odaCiz(); })(); };

  // ---- açılış ----
  kioApp.durum().then((d) => {
    sesten = !!d.sesten;
    const c = $('cihaz');
    c.textContent = d.cihaz === 'cuda' ? `GPU: ${d.ad}` : 'CPU';
    c.title = d.cihaz === 'cuda' ? 'Ayırma ekran kartında yapılır (4 dakikalık şarkı ~10 sn).' : 'Ayırma işlemcide yapılır; 4 dakikalık şarkı birkaç dakika sürebilir.';
    c.classList.toggle('ok', d.cihaz === 'cuda');
  }).catch((e) => toast(hataMetni(e), true));
  yenile();
})();
