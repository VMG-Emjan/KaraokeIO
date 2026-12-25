/* KaraokeIO P2P: şarkı parçalarının oyuncular arasında WebRTC veri kanalıyla aktarımı.
   Masaüstü uygulaması Aşama 2.3 (KIO Oda ve P2P Tasarımı). Sunucu sesi görmez: yalnız sinyali iletir
   (WS {t:"rtc"}, sinyal.py); parçalar yalnız bellekte durur, diske yazılmaz.

   Kullanım (2.4'te oda sayfası):
     const ag = KIOP2P.ag({ ben: pid, yolla: m => ws.send(JSON.stringify(m)), iceServers, yalnizRelay });
     ws iletisi {t:"rtc"} gelince        ag.gelen(m)
     şarkıyı ekleyen / kaynak             const man = await KIOP2P.manifest(id, sure, {muzik, vokal}); ag.sun(man, {muzik, vokal})
     alıcı                                const {muzik, vokal} = await ag.al(kaynakPid, man)
     olaylar                              ag.on('ilerleme' | 'gonderim' | 'baglanti' | 'hata', fn)
     kaynak değişti (2.6)                 ag.kaynakDegis(id, yeniPid)   // aktarım kaldığı bloktan yeni kaynaktan sürer
     oyuncu gitti / atıldı (2.7)           ag.kapat(pid, true)           // bağlantı kapanır, ag.serbest(pid)'e dek yenisi kurulmaz

   Bağlantı: "perfect negotiation" (iki taraf aynı anda teklif edebilir; nazik olan geri çekilir), ICE kopunca
   restartIce, düzelmezse bağlantı baştan kurulur. Her bağlantının kimliği (bag) sinyalde gider; karşının
   bildiği kimlik (hedef) bizimkini tutmayan ileti eski bağlantınındır, düşer.
   Aktarım: sıralı güvenilir kanal, 16 KB ileti (8 bayt başlık: aktarım no + blok no), geri basınç
   (bufferedAmount 1 MB'ı aşınca 256 KB'a inene dek bekler), gönderen aynı anda en çok 3 alıcıya yollar
   (ötekiler kuyrukta), alıcı kopunca son doğrulanan bloktan sürer, manifestteki boyutu aşanı keser,
   SHA-256 tutmayanı reddeder. */
(function () {
  'use strict';
  const BLOK = 16384;                 // veri kanalı iletisi (bayt); tarayıcılar arası güvenli üst sınır
  const BASLIK = 8;                   // Uint32 aktarım no + Uint32 blok no
  const VERI = BLOK - BASLIK;
  const UST = 1 << 20;                // gönderen: tampon bunu aşınca bekler
  const ALT = 256 * 1024;             // ... buna inince sürer (bufferedAmountLowThreshold)
  const ES_ZAMAN = 3;                 // gönderen: aynı anda en çok bu kadar alıcı
  const EN_COK = 10 * 1024 * 1024;    // alıcı: şarkı başına en çok (tasarım D4)
  const PARCALAR = ['muzik', 'vokal'];
  const EN_COK_FINAL = 20 * 1024 * 1024;   // odanın dublaj mp3'ü (oda sahibi üretir, id "final:<video>:<n>"): tek parça, en çok bu kadar
  const TURLER = [PARCALAR, ['final'], ['video']];   // bir manifestin parça kümesi: şarkı (müzik + vokal), final ya da şarkının
                                      // görüntüsü (sessiz 480p kopya, id "video:<şarkı>"; en çok EN_COK_FINAL kadar)
  const VIDEO_ES = 2;                 // gönderen: aynı anda en çok bu kadar görüntü; ses giderken görüntü bekler
  const adlari = (p) => { const k = Object.keys(p || {}); return TURLER.find(t => t.length === k.length && t.every(a => k.includes(a))) || null; };
  const ICE_BEKLE = 3000;             // ms: "disconnected" bu kadar sürerse restartIce
  const YENILE = 10000;               // ms: restartIce'tan sonra bağlanmadıysa bağlantı baştan
  const SURDUR = 1000;                // ms: kanal kapanınca bekleyen iş varsa yeniden bağlanma
  const HEX = /^[0-9a-f]{64}$/;
  const SURER = new Set(['bekliyor', 'kopuk']);   // kanal açılınca isteği (yeniden) yollanacak gelen işler

  const rasgele = () => [...crypto.getRandomValues(new Uint8Array(9))].map(b => b.toString(36).padStart(2, '0')).join('').slice(0, 16);
  const hata = (neden) => Object.assign(new Error(neden), { neden });

  async function ozet(buf) {
    const h = await crypto.subtle.digest('SHA-256', buf);
    return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join('');
  }

  /* Değişmez manifest (D8): {id, sure, parcalar: {muzik: {boyut, sha256}, vokal: {...}}}. */
  async function manifest(id, sure, parcalar) {
    const p = {}, adlar = adlari(parcalar);
    if (!adlar) throw hata('parcalar');
    for (const ad of adlar) p[ad] = { boyut: parcalar[ad].byteLength, sha256: await ozet(parcalar[ad]) };
    return { id: String(id), sure: +sure || 0, parcalar: p };
  }

  function manifestGecerli(m, enCok) {
    if (!m || typeof m.id !== 'string' || !m.id || !m.parcalar) return false;
    const adlar = adlari(m.parcalar);
    if (!adlar) return false;
    if (adlar[0] === 'final' || adlar[0] === 'video') enCok = EN_COK_FINAL;
    let top = 0;
    for (const ad of adlar) {
      const x = m.parcalar[ad];
      if (!x || !Number.isInteger(x.boyut) || x.boyut <= 0 || !HEX.test(x.sha256 || '')) return false;
      top += x.boyut;
    }
    return top <= enCok;
  }

  /* TURN / STUN listesi (sunucunun /o/<KOD>/turn ucu). Olmazsa boş liste: yerel ağda yine bağlanır. */
  async function turnAl(adres, pid, anahtar) {
    try {
      const r = await fetch(adres, { headers: { 'X-Pid': pid, 'X-Anahtar': anahtar }, cache: 'no-store' });
      if (r.ok) return await r.json();
    } catch (e) { /* ağ yok: boş listeyle sür */ }
    return { iceServers: [], ttl: 0, turn: false };
  }

  /* Bir eşle tek RTCPeerConnection + tek veri kanalı (iki tarafta aynı id'li "negotiated" kanal). */
  class Es {
    constructor(ag, pid) {
      this.ag = ag; this.pid = pid; this.polite = ag.ben > pid;
      this.bag = rasgele(); this.hedef = null; this.makingOffer = false; this.ignoreOffer = false;
      this.zincir = Promise.resolve(); this.kapali = false;
      const pc = this.pc = new RTCPeerConnection(ag.config);
      const dc = this.dc = pc.createDataChannel('kio', { negotiated: true, id: 0, ordered: true });
      dc.binaryType = 'arraybuffer';
      dc.bufferedAmountLowThreshold = ALT;
      dc.onopen = () => ag._acildi(this);
      dc.onclose = () => ag._kapandi(this);
      dc.onmessage = (e) => ag._ileti(this, e.data);
      pc.onnegotiationneeded = async () => {
        try {
          this.makingOffer = true;
          await pc.setLocalDescription();
          this.yolla({ type: pc.localDescription.type, sdp: pc.localDescription.sdp });
        } catch (e) { ag._olay('hata', { pid, neden: 'teklif', e }); } finally { this.makingOffer = false; }
      };
      pc.onicecandidate = ({ candidate }) => { if (candidate) this.yolla({ type: 'candidate', candidate: candidate.toJSON() }); };
      pc.oniceconnectionstatechange = () => this._ice();
    }

    yolla(d) { if (!this.kapali) this.ag.yolla({ t: 'rtc', to: this.pid, d: Object.assign(d, { bag: this.bag, hedef: this.hedef }) }); }

    _ice() {
      const s = this.pc.iceConnectionState;
      this.ag._olay('baglanti', { pid: this.pid, durum: s });
      clearTimeout(this.tIce);
      if (s === 'connected' || s === 'completed') { clearTimeout(this.tYenile); this.tYenile = null; return; }
      if (s !== 'disconnected' && s !== 'failed') return;
      this.tIce = setTimeout(() => {
        if (this.kapali || !['disconnected', 'failed'].includes(this.pc.iceConnectionState)) return;
        this.pc.restartIce();
        if (!this.tYenile) this.tYenile = setTimeout(() => { this.tYenile = null; if (!this.kapali) this.ag._yenile(this); }, YENILE);
      }, s === 'failed' ? 0 : ICE_BEKLE);
    }

    gelen(d) { this.zincir = this.zincir.then(() => this._gelen(d)); return this.zincir; }

    async _gelen(d) {
      if (this.kapali) return;
      const pc = this.pc;
      try {
        if (d.type === 'offer' || d.type === 'answer') {
          const carpisma = d.type === 'offer' && (this.makingOffer || pc.signalingState !== 'stable');
          this.ignoreOffer = !this.polite && carpisma;
          if (this.ignoreOffer) return;
          await pc.setRemoteDescription({ type: d.type, sdp: d.sdp });
          if (d.type === 'offer') {
            await pc.setLocalDescription();
            this.yolla({ type: 'answer', sdp: pc.localDescription.sdp });
          }
        } else if (d.candidate) {
          try { await pc.addIceCandidate(d.candidate); } catch (e) { if (!this.ignoreOffer) throw e; }
        }
      } catch (e) { this.ag._olay('hata', { pid: this.pid, neden: 'sinyal', e }); }
    }

    kapat() {
      if (this.kapali) return;
      this.kapali = true;
      clearTimeout(this.tIce); clearTimeout(this.tYenile);
      try { this.dc.close(); } catch (e) { /* zaten kapalı */ }
      this.pc.close();
    }
  }

  class Ag {
    constructor({ ben, yolla, iceServers = [], yalnizRelay = false, esZaman = ES_ZAMAN, enCok = EN_COK }) {
      if (!ben || typeof yolla !== 'function') throw new Error('ben ve yolla gerekli');
      this.ben = ben; this.yolla = yolla; this.esZaman = esZaman; this.enCok = enCok;
      this.config = { iceServers, iceTransportPolicy: yalnizRelay ? 'relay' : 'all' };
      this.esler = new Map();      // pid → Es
      this.sunulan = new Map();    // şarkı id → {manifest, parcalar}
      this.aktif = new Set();      // giden aktarımlar
      this.kuyruk = [];            // sırasını bekleyen giden aktarımlar
      this.isler = new Map();      // şarkı id → gelen iş
      this.no = 0;
      this.dinleyici = {};
      this.engel = new Set();      // gitmiş / atılmış oyuncular: bağlantı kurulmaz, sinyali yok sayılır (2.7)
      this.gecikme = 0;            // sınama: gönderende blok başına bekleme (ms; tools/test_p2p_kaynak.py)
    }

    on(ad, fn) { (this.dinleyici[ad] = this.dinleyici[ad] || []).push(fn); return this; }
    _olay(ad, x) { for (const fn of this.dinleyici[ad] || []) { try { fn(x); } catch (e) { /* dinleyici hatası aktarımı bozmasın */ } } }

    /* ICE listesi yenilenince (TURN süresi) ya da "IP'mi gizle" değişince. */
    iceGuncelle(iceServers, yalnizRelay = this.config.iceTransportPolicy === 'relay') {
      this.config = { iceServers, iceTransportPolicy: yalnizRelay ? 'relay' : 'all' };
      for (const es of this.esler.values()) { try { es.pc.setConfiguration(this.config); } catch (e) { this._olay('hata', { pid: es.pid, neden: 'ayar', e }); } }
    }

    baglan(pid) {
      if (this.engel.has(pid)) return null;
      let es = this.esler.get(pid);
      if (!es || es.kapali) { es = new Es(this, pid); this.esler.set(pid, es); }
      return es;
    }

    /* WS'ten gelen {t:"rtc", from, d}. */
    gelen(m) {
      const d = m && m.d, from = m && m.from;
      if (!d || !from || from === this.ben || this.engel.has(from)) return;
      let es = this.esler.get(from);
      if (es && es.kapali) es = null;
      if (d.hedef && (!es || d.hedef !== es.bag)) return;            // eski bağlantımıza gidiyordu
      if (es && es.hedef && d.bag !== es.hedef) {
        if (d.type !== 'offer' || d.hedef) return;                   // karşının eski bağlantısından
        this._kopar(es); es = null;                                   // karşı taraf baştan kurdu
      }
      if (!es) { if (d.type !== 'offer') return; es = this.baglan(from); }
      es.hedef = d.bag;
      return es.gelen(d);
    }

    /* Eşle bağlantıyı kapatır (pid yoksa hepsini, işlerle birlikte). engelle: oyuncu gitti / atıldı, serbest'e dek
       onunla yeni bağlantı kurulmaz (ondan alınan iş kaynakDegis ya da iptal bekler). */
    kapat(pid, engelle = false) {
      if (engelle && pid !== undefined) this.engel.add(pid);
      if (pid === undefined) {
        for (const is of [...this.isler.values()]) this._bitir(is, hata('kapandi'));
        for (const es of [...this.esler.values()]) this._kopar(es);
        this.sunulan.clear();
        return;
      }
      const es = this.esler.get(pid);
      if (es) this._kopar(es);
    }

    serbest(pid) { this.engel.delete(pid); }

    _kopar(es) {
      es.kapat();
      if (this.esler.get(es.pid) === es) this.esler.delete(es.pid);
      this._kapandi(es);
    }

    _yenile(es) {
      const is = [...this.isler.values()].some(x => x.kaynak === es.pid);
      this._kopar(es);
      if (is) this._surdurSonra(es.pid);
    }

    _acildi(es) {
      this._olay('baglanti', { pid: es.pid, durum: 'kanal-acik' });
      for (const is of this.isler.values()) if (is.kaynak === es.pid && SURER.has(is.durum)) this._iste(is);
    }

    _kapandi(es) {
      if (es.kapandiBildirildi) return;
      es.kapandiBildirildi = true;
      for (const g of [...this.aktif, ...this.kuyruk]) if (g.es === es) this._durdur(g);
      let bekleyen = false;
      for (const is of this.isler.values()) {
        if (is.kaynak !== es.pid) continue;
        if (is.durum === 'iniyor') is.durum = 'kopuk';           // özet denetlenirken kopduysa denetim sürer
        bekleyen = true;
      }
      this._olay('baglanti', { pid: es.pid, durum: 'kanal-kapali' });
      if (bekleyen && !es.kapali) { es.kapat(); if (this.esler.get(es.pid) === es) this.esler.delete(es.pid); }
      if (bekleyen) this._surdurSonra(es.pid);
    }

    _surdurSonra(pid) {
      setTimeout(() => {
        const is = [...this.isler.values()].find(x => x.kaynak === pid && SURER.has(x.durum));
        if (!is) return;
        const es = this.baglan(pid);
        if (es && es.dc.readyState === 'open') this._iste(is);
      }, SURDUR);
    }

    /* ---- gönderen ---- */
    sun(man, parcalar) { this.sunulan.set(man.id, { manifest: man, parcalar }); }

    birak(id) {
      this.sunulan.delete(id);
      for (const g of [...this.aktif, ...this.kuyruk]) if (g.id === id) this._durdur(g);
    }

    _durdur(g) {
      g.dur = true;
      this.kuyruk = this.kuyruk.filter(x => x !== g);
      if (g.bekle) g.bekle();
    }

    _talep(es, m) {
      const s = this.sunulan.get(m.id), buf = s && s.parcalar[m.parca];
      if (!buf || !TURLER.flat().includes(m.parca) || !Number.isInteger(m.no) || !Number.isInteger(m.bas) || m.bas < 0) {
        return this._kanal(es, { k: 'yok', no: m.no });
      }
      for (const g of [...this.aktif, ...this.kuyruk]) if (g.es === es && g.id === m.id) this._durdur(g);   // aynı şarkının eski isteği
      this.kuyruk.push({ es, no: m.no, id: m.id, parca: m.parca, bas: m.bas, buf: new Uint8Array(buf) });
      this._dagit();
    }

    _dagit() {
      const video = g => g.parca === 'video';
      for (const v of [false, true]) {                             // görüntü sesin yerini tutmaz: ayrı sayılır
        while ([...this.aktif].filter(g => video(g) === v).length < (v ? VIDEO_ES : this.esZaman)) {
          const g = this.kuyruk.find(x => video(x) === v);
          if (!g) break;
          this.kuyruk = this.kuyruk.filter(x => x !== g);
          this.aktif.add(g);
          this._gonder(g).finally(() => { this.aktif.delete(g); this._dagit(); });
        }
        this.kuyruk.filter(g => video(g) === v).forEach((g, i) => this._kanal(g.es, { k: 'sirada', no: g.no, sira: i + 1 }));
      }
    }

    _sesGidiyor() { return [...this.aktif, ...this.kuyruk].some(g => g.parca !== 'video' && !g.dur); }

    async _gonder(g) {
      const { es, no, buf } = g, dc = es.dc, n = Math.ceil(buf.byteLength / VERI);
      const olay = (durum, blok) => this._olay('gonderim', { pid: es.pid, id: g.id, parca: g.parca, bas: g.bas, blok, durum });
      olay('basladi', g.bas);
      let blok = g.bas;
      try {
        for (; blok < n; blok++) {
          while (g.parca === 'video' && !g.dur && dc.readyState === 'open' && this._sesGidiyor()) await new Promise(ok => setTimeout(ok, 100));
          if (g.dur) return olay('durdu', blok);
          if (dc.readyState !== 'open') throw new Error('kanal kapalı');
          if (dc.bufferedAmount > UST) await this._bekle(g, dc);
          if (g.dur) return olay('durdu', blok);
          if (this.gecikme) { await new Promise(ok => setTimeout(ok, this.gecikme)); if (g.dur) return olay('durdu', blok); }
          const parca = buf.subarray(blok * VERI, Math.min(buf.byteLength, (blok + 1) * VERI));
          const ileti = new Uint8Array(BASLIK + parca.byteLength);
          const dv = new DataView(ileti.buffer);
          dv.setUint32(0, no); dv.setUint32(4, blok);
          ileti.set(parca, BASLIK);
          dc.send(ileti);                       // hata atarsa (kanal doldu / kapandı) aktarım durur, alıcı kaldığı yerden ister
        }
        dc.send(JSON.stringify({ k: 'bitti', no }));
        olay('bitti', blok);
      } catch (e) { olay('kesildi', blok); }
    }

    _bekle(g, dc) {
      return new Promise((tamam) => {
        const bitti = () => { dc.removeEventListener('bufferedamountlow', bitti); dc.removeEventListener('close', bitti); g.bekle = null; tamam(); };
        g.bekle = bitti;
        dc.addEventListener('bufferedamountlow', bitti);
        dc.addEventListener('close', bitti);
      });
    }

    _kanal(es, m) {
      try { if (es.dc.readyState === 'open') es.dc.send(JSON.stringify(m)); } catch (e) { /* kanal kapanıyor */ }
    }

    /* ---- alıcı ---- */
    al(kaynak, man, { sure = 0 } = {}) {
      if (!manifestGecerli(man, this.enCok)) return Promise.reject(hata('manifest'));
      const eski = this.isler.get(man.id);
      if (eski) return eski.soz;
      const adlar = adlari(man.parcalar);
      const is = { id: man.id, kaynak, manifest: man, adlar, i: 0, alinan: Object.fromEntries(adlar.map(a => [a, 0])), tampon: {}, durum: 'bekliyor', no: 0 };
      for (const ad of adlar) is.tampon[ad] = new Uint8Array(man.parcalar[ad].boyut);
      is.soz = new Promise((tamam, ret) => { is.tamam = tamam; is.ret = ret; });
      this.isler.set(man.id, is);
      if (sure > 0) is.tSure = setTimeout(() => this._bitir(is, hata('zaman-asimi')), sure);
      const es = this.baglan(kaynak);
      if (es && es.dc.readyState === 'open') this._iste(is);
      return is.soz;
    }

    /* Kaynak değişti (eski gitti, sunucu yenisini seçti; 2.6): yarım parça kaldığı bloktan yeni kaynaktan sürer. Bloklar
       aynı içeriğin (manifestteki SHA-256) parçası; parça bitince özet yine denetlenir. Özet denetlenirken sonraki
       parça yeni kaynaktan istenir. */
    kaynakDegis(id, kaynak) {
      const is = this.isler.get(id);
      if (!is || !kaynak || is.kaynak === kaynak) return;
      const eski = this.esler.get(is.kaynak);
      if (eski && is.durum === 'iniyor') this._kanal(eski, { k: 'iptal', no: is.no });
      is.kaynak = kaynak;
      is.no = 0;                                                 // eski kaynaktan gelen artık bloklar düşer
      if (is.durum === 'iniyor' || is.durum === 'kopuk') is.durum = 'bekliyor';
      const es = this.baglan(kaynak);
      if (es && es.dc.readyState === 'open' && is.durum === 'bekliyor') this._iste(is);
      this._olay('ilerleme', this._ilerleme(is));
    }

    /* Alıcı vazgeçti (şarkı sıradan çıktı ya da başka kaynak seçildi). */
    iptal(id) { const is = this.isler.get(id); if (is) this._bitir(is, hata('iptal')); }

    _iste(is) {
      const parca = is.adlar[is.i];
      // parçanın bütün baytları gelmiş ama "bitti" kaybolmuş (kanal koptu): yeniden istemek son bloğu tekrar getirir
      // (boyut blok katı değilse bozuk-blok); doğrudan özet denetimine geçilir
      if (is.alinan[parca] === is.manifest.parcalar[parca].boyut) { is.durum = 'iniyor'; return this._parcaBitti(is); }
      const es = this.esler.get(is.kaynak);
      if (!es || es.dc.readyState !== 'open') return;
      is.no = (this.no = (this.no + 1) >>> 0) || (this.no = 1);
      is.durum = 'iniyor';
      this._kanal(es, { k: 'iste', no: is.no, id: is.id, parca, bas: Math.floor(is.alinan[parca] / VERI) });
    }

    _bitir(is, err) {
      if (this.isler.get(is.id) !== is) return;
      this.isler.delete(is.id);
      clearTimeout(is.tSure);
      const es = this.esler.get(is.kaynak);
      if (err && es && is.durum === 'iniyor') this._kanal(es, { k: 'iptal', no: is.no });
      if (err) { is.tampon = null; is.ret(err); }
      else is.tamam(Object.fromEntries(is.adlar.map(a => [a, is.tampon[a].buffer])));
    }

    _ileti(es, veri) {
      if (typeof veri === 'string') {
        let m;
        try { m = JSON.parse(veri); } catch (e) { return; }
        if (m.k === 'iste') return this._talep(es, m);
        if (m.k === 'iptal') { for (const g of [...this.aktif, ...this.kuyruk]) if (g.es === es && g.no === m.no) this._durdur(g); return; }
        const is = [...this.isler.values()].find(x => x.kaynak === es.pid && x.no === m.no && x.durum === 'iniyor');
        if (!is) return;
        if (m.k === 'yok') return this._bitir(is, hata('yok'));
        if (m.k === 'sirada') return this._olay('ilerleme', this._ilerleme(is, m.sira));
        if (m.k === 'bitti') return this._parcaBitti(is);
        return;
      }
      if (!(veri instanceof ArrayBuffer) || veri.byteLength < BASLIK) return;
      const dv = new DataView(veri), no = dv.getUint32(0), blok = dv.getUint32(4);
      const is = [...this.isler.values()].find(x => x.kaynak === es.pid && x.no === no && x.durum === 'iniyor');
      if (!is) return;                                           // iptal edilmiş ya da eski aktarımın artığı
      const ad = is.adlar[is.i], boyut = is.manifest.parcalar[ad].boyut, L = veri.byteLength - BASLIK;
      if (blok * VERI !== is.alinan[ad]) return this._bitir(is, hata('bozuk-blok'));
      if (is.alinan[ad] + L > boyut) return this._bitir(is, hata('boyut'));         // manifestteki boyutu aşan kesilir
      if (L !== VERI && is.alinan[ad] + L !== boyut) return this._bitir(is, hata('bozuk-blok'));
      is.tampon[ad].set(new Uint8Array(veri, BASLIK), is.alinan[ad]);
      is.alinan[ad] += L;
      if (blok % 32 === 0 || is.alinan[ad] === boyut) this._olay('ilerleme', this._ilerleme(is));
    }

    async _parcaBitti(is) {
      const ad = is.adlar[is.i], beklenen = is.manifest.parcalar[ad];
      if (is.alinan[ad] !== beklenen.boyut) return this._bitir(is, hata('eksik'));
      is.durum = 'denetleniyor';
      const tutuyor = (await ozet(is.tampon[ad])) === beklenen.sha256;
      if (this.isler.get(is.id) !== is) return;                  // bu arada iptal edildi
      if (!tutuyor) return this._bitir(is, hata('ozet'));
      is.i += 1;
      if (is.i < is.adlar.length) { is.durum = 'bekliyor'; return this._iste(is); }
      this._olay('ilerleme', this._ilerleme(is));
      this._bitir(is, null);
    }

    _ilerleme(is, sira) {
      const toplam = is.adlar.reduce((t, ad) => t + is.manifest.parcalar[ad].boyut, 0);
      const alinan = is.adlar.reduce((t, ad) => t + is.alinan[ad], 0);
      return { id: is.id, kaynak: is.kaynak, alinan, toplam, ...(sira ? { sira } : {}) };
    }

    /* Hata ayıklama ve sınama için anlık görüntü. */
    durum() {
      return {
        esler: [...this.esler.values()].map(es => ({ pid: es.pid, ice: es.pc.iceConnectionState, kanal: es.dc.readyState })),
        gelen: [...this.isler.values()].map(is => ({ id: is.id, kaynak: is.kaynak, durum: is.durum, ...this._ilerleme(is) })),
        giden: this.aktif.size, kuyruk: this.kuyruk.length, engel: [...this.engel],
      };
    }
  }

  window.KIOP2P = { ag: (o) => new Ag(o), manifest, ozet, turnAl, BLOK, VERI };
})();
