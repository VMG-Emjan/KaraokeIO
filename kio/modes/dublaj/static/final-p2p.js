/* KaraokeIO P2P şarkı için dublaj finali: oda sahibinin tarayıcısında üretilen tek mp3.
   P2P şarkının sesi sunucuda yok, bu yüzden sunucudaki final.py'nin yaptığını sayfa yapar; kurallar BİREBİR aynıdır:
   - müzik × tarif.muzik
   - orijinal vokal × tarif.vokal; tarif.bolum_vokal açıksa kaydı olan bölümlerde vokal kapanır (kenarlarda FADE)
   - kayıt: dosyanın 0. örneği video zamanında bas (= vt0 + kaydırma); yalnız bölümün içinde [s, e] çalar, kenarlarda FADE;
     × tarif.kayit × tarif.kisi[kayıt sahibi]
   - toplam tepe PEAK'i aşarsa hepsi aynı oranda kısılır (kisma_db raporda)
   Çıktı: 44,1 kHz stereo mp3 (lamejs, 192 kb/sn). Dosya sunucuya gitmez; P2P ile odaya dağıtılır (index.html).

   Kullanım:
     const r = await KIOFinal.uret({ muzik: AudioBuffer, vokal: AudioBuffer, kayitlar: [{ bayt: ArrayBuffer, s, e, bas, pid }],
                                     tarif, ilerleme: (0..1) => {} });
     r → { mp3: ArrayBuffer, saniye, kayit, kisma_db } */
(function () {
  'use strict';
  const SR = 44100;
  const FADE = 0.02;                 // sn; final.py ile aynı
  const PEAK = 0.97;
  const KB = 192;                    // mp3 hızı (kb/sn): 10 dk ≈ 14 MB, p2p.js'in final sınırının (20 MB) altında
  const ADIM = 1152 * 20;            // örnek: her kodlama turu
  const soluk = () => new Promise(ok => setTimeout(ok, 0));   // sayfa donmasın

  /* AudioBuffer → SR'de, 2 kanal Float32Array. Tek kanallı dosya iki kanala ffmpeg -ac 2 gibi açılır: her kanal 1/√2
     (final.py _coz ile aynı seviye; yoksa mono vokal sunucudaki finalden 3 dB yüksek çıkar). */
  async function stereo(buf) {
    if (buf.sampleRate === SR && buf.numberOfChannels === 2) return [buf.getChannelData(0).slice(), buf.getChannelData(1).slice()];
    const uzun = Math.max(1, Math.round(buf.length * SR / buf.sampleRate));
    const off = new OfflineAudioContext(2, uzun, SR), src = off.createBufferSource();
    src.buffer = buf; src.connect(off.destination); src.start();
    const o = await off.startRendering();
    const l = o.getChannelData(0), r = o.getChannelData(1);
    if (buf.numberOfChannels === 1) for (let i = 0; i < l.length; i++) { l[i] *= Math.SQRT1_2; r[i] *= Math.SQRT1_2; }
    return [l, r];
  }

  /* Kayıt dosyası (kodlu bayt) → SR'de mono Float32Array (iki kanallıysa ffmpeg -ac 1 gibi (L+R)/√2; tek kanalda aynen). */
  async function mono(bayt) {
    const ctx = new OfflineAudioContext(1, 1, SR);
    const b = await new Promise((ok, no) => ctx.decodeAudioData(bayt.slice(0), ok, no));
    const k = b.numberOfChannels, y = b.getChannelData(0).slice();
    if (b.sampleRate !== SR) throw new Error('kayıt örnekleme hızı beklenmedik: ' + b.sampleRate);
    for (let c = 1; c < k; c++) { const d = b.getChannelData(c); for (let i = 0; i < y.length; i++) y[i] += d[i]; }
    const g = k === 2 ? Math.SQRT1_2 : 1 / k;
    if (k > 1) for (let i = 0; i < y.length; i++) y[i] *= g;
    return y;
  }

  const kenar = (n) => { const a = new Float32Array(Math.max(1, n)); const d = Math.max(1, a.length - 1); for (let i = 0; i < a.length; i++) a[i] = a.length === 1 ? 0 : i / d; return a; };   // linspace(0, 1, n)

  const seviye = (x, v = 1) => { x = +x; return Number.isFinite(x) ? Math.round(Math.min(1.5, Math.max(0, x)) * 100) / 100 : v; };

  async function uret({ muzik, vokal, kayitlar, tarif, ilerleme = () => {} }) {
    const t = { muzik: seviye(tarif && tarif.muzik), vokal: seviye(tarif && tarif.vokal), kayit: seviye(tarif && tarif.kayit),
                kisi: tarif && tarif.kisi || {}, bolum_vokal: !(tarif && tarif.bolum_vokal === false) };
    const [L, R] = await stereo(muzik);
    const n = L.length, r = Math.round(FADE * SR);
    for (let i = 0; i < n; i++) { L[i] *= t.muzik; R[i] *= t.muzik; }
    ilerleme(0.1);
    if (t.vokal > 0) {
      const [vl, vr] = await stereo(vokal);
      const m = Math.min(n, vl.length);
      const env = new Float32Array(m).fill(t.vokal);
      if (t.bolum_vokal) {
        const maske = new Float32Array(m);            // 1 = vokal kapalı
        for (const k of kayitlar) {
          let a = Math.round(k.s * SR), b = Math.round(k.e * SR);
          a = Math.max(0, a); b = Math.min(m, b);
          if (b <= a) continue;
          for (let i = a; i < b; i++) maske[i] = 1;
          const ia = Math.max(0, a - r), ka = kenar(a - ia);
          for (let i = ia; i < a; i++) maske[i] = Math.max(maske[i], ka[i - ia]);
          const ib = Math.min(m, b + r), kb = kenar(ib - b);
          for (let i = b; i < ib; i++) maske[i] = Math.max(maske[i], kb[kb.length - 1 - (i - b)]);
        }
        for (let i = 0; i < m; i++) env[i] *= 1 - maske[i];
      }
      for (let i = 0; i < m; i++) { L[i] += vl[i] * env[i]; R[i] += vr[i] * env[i]; }
    }
    ilerleme(0.25);
    let sayi = 0;
    for (let q = 0; q < kayitlar.length; q++) {
      const k = kayitlar[q], g = t.kayit * (t.kisi[k.pid] === undefined ? 1 : seviye(t.kisi[k.pid]));
      if (g <= 0) continue;
      const y = await mono(k.bayt);
      const a = Math.max(k.s, k.bas), b = Math.min(k.e, k.bas + y.length / SR);
      const ia = Math.round(a * SR);
      let ib = Math.min(n, Math.round(b * SR));
      if (ib > ia) {
        const src = Math.round((a - k.bas) * SR), uz = Math.min(ib - ia, y.length - src);
        if (uz > 0) {
          ib = ia + uz;
          const f = Math.min(r, Math.floor(uz / 2)), kf = f ? kenar(f) : null;
          for (let i = 0; i < uz; i++) {
            let v = y[src + i] * g;
            if (f) { if (i < f) v *= kf[i]; if (i >= uz - f) v *= kf[uz - 1 - i]; }
            L[ia + i] += v; R[ia + i] += v;
          }
          sayi += 1;
        }
      }
      ilerleme(0.25 + 0.15 * (q + 1) / kayitlar.length);
      await soluk();
    }
    let tepe = 0;
    for (let i = 0; i < n; i++) { const a = Math.abs(L[i]), b = Math.abs(R[i]); if (a > tepe) tepe = a; if (b > tepe) tepe = b; }
    const kisma = tepe > PEAK ? PEAK / tepe : 1;
    ilerleme(0.4);

    if (!window.lamejs || !window.lamejs.Mp3Encoder) throw new Error('mp3 kodlayıcı yüklenemedi');
    const enc = new window.lamejs.Mp3Encoder(2, SR, KB), parca = [];
    const i16 = (x) => { const v = Math.round(x * kisma * 32767); return v > 32767 ? 32767 : v < -32768 ? -32768 : v; };
    const bl = new Int16Array(ADIM), br = new Int16Array(ADIM);
    for (let o = 0, tur = 0; o < n; o += ADIM, tur++) {
      const u = Math.min(ADIM, n - o);
      for (let i = 0; i < u; i++) { bl[i] = i16(L[o + i]); br[i] = i16(R[o + i]); }
      const d = enc.encodeBuffer(u === ADIM ? bl : bl.subarray(0, u), u === ADIM ? br : br.subarray(0, u));
      if (d.length) parca.push(d.slice());
      if (tur % 20 === 0) { ilerleme(0.4 + 0.6 * o / n); await soluk(); }
    }
    const son = enc.flush();
    if (son.length) parca.push(son.slice());
    const top = parca.reduce((s, p) => s + p.length, 0), mp3 = new Uint8Array(top);
    for (let o = 0, p = 0; p < parca.length; o += parca[p].length, p++) mp3.set(new Uint8Array(parca[p].buffer, parca[p].byteOffset, parca[p].length), o);
    ilerleme(1);
    return { mp3: mp3.buffer, saniye: Math.round(n / SR * 10) / 10, kayit: sayi,
             kisma_db: kisma < 1 ? Math.round(20 * Math.log10(kisma) * 10) / 10 : 0 };
  }

  window.KIOFinal = { uret, SR, KB };
})();
