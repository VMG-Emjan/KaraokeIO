/* KaraokeIO ses oynatıcı: P2P şarkının iki parçası (müzik + vokal) Web Audio'da. Masaüstü uygulaması Aşama 2.5
   (KIO Oda ve P2P Tasarımı D2–D4). Oda sayfası (index.html) YouTube oynatıcısının kullandığı arayüzünü bekler; bu
   sınıf onu taklit eder: getCurrentTime, seekTo, playVideo, pauseVideo, getPlayerState, getDuration (ötekiler boş).

   Kullanım:
     const o = new KIOSesOynatici(actx);           // düğümler: o.gm (müzik), o.gv (vokal) → o.out → hoparlör
     await o.yukle(id, { muzik, vokal });          // kodlu ArrayBuffer; kopyası çözülür (D4), aslı aktarılabilir kalır
     o.planla(konum, perfZaman)                    // "konum" performance.now() saatiyle perfZaman'da duyulsun (D3)
     o.esle(hedef)                                 // ortak oynatmada: hedef(perf) → o anda duyulması gereken konum (D2)
     o.bosalt()                                    // biten / değişen şarkı: çözülmüş ses bırakılır

   Saat: duyulan bağlam zamanı getOutputTimestamp() ile performance.now() saatine çevrilir; yoksa (eski tarayıcı,
   ses çıkışı yok) currentTime − outputLatency. İki parça hep aynı start(when, offset) ile başlar.
   Kayma (D2): playbackRate yok (AudioBufferSourceNode'da perdeyi de değiştirir). 0–30 ms dokunulmaz, 30–50 ms
   izlenir, 50 ms üstü 3 ardışık ölçümde ya da 150 ms üstü hemen iki parça birlikte, kısa geçişle yeniden başlar. */
(function () {
  'use strict';
  const GECIS = 0.015;          // sn: yeniden başlatmada eski ve yeni çalış arasında birlikte geçiş (D2: 10–20 ms)
  const ONDE = 0.06;            // sn: "hemen" başlatma bu kadar ileriye planlanır (render kuantumu + ana iş parçacığı)
  const YENIDEN_ONDE = 120;     // ms: kayma düzeltmesinde yeni başlangıç bu kadar sonrası için planlanır
  const DOKUNMA = 0.030, IZLE = 0.050, HEMEN = 0.150, KAC = 3;   // D2 eşikleri (sn) ve ardışık ölçüm sayısı
  const PLAN_ESIK = 0.005;      // sn: henüz duyulmayan başlangıç bundan çok saparsa sessizce yeniden planlanır

  class KIOSesOynatici {
    constructor(actx) {
      this.actx = actx;
      this.out = actx.createGain(); this.gm = actx.createGain(); this.gv = actx.createGain();
      this.gm.connect(this.out); this.gv.connect(this.out); this.out.connect(actx.destination);
      this.buf = null; this.id = null; this.sure = 0;
      this.calis = null;        // { srcs, kapilar, when (bağlam zamanı), off (sn) }
      this.konumDur = 0;        // duraklıyken konum
      this.kotu = 0;            // 50 ms'yi aşan ardışık ölçüm
      this.yenidenSay = 0;      // kayma yüzünden yeniden başlatma (sınama, hata ayıklama)
      this.sonFark = null;      // son ölçülen kayma (sn; + ileride)
      this.sessiz = false;
    }

    /* Kodlu parçaların KOPYASI çözülür (decodeAudioData girdiyi ayırır; aslı başkasına aktarılabilsin, D4). */
    async yukle(id, parcalar) {
      this.bosalt();
      this.id = id;
      const coz = (b) => new Promise((ok, no) => this.actx.decodeAudioData(b.slice(0), ok, no));
      const [muzik, vokal] = await Promise.all([coz(parcalar.muzik), coz(parcalar.vokal)]);
      if (this.id !== id) throw Object.assign(new Error('vazgecildi'), { neden: 'vazgecildi' });
      this.buf = { muzik, vokal };
      this.sure = muzik.duration;
      return this.buf;
    }

    bosalt() { this._dur(); this.buf = null; this.id = null; this.sure = 0; this.konumDur = 0; this.kotu = 0; }

    /* perf anında duyulan bağlam zamanı. */
    _ctx(perf) {
      const a = this.actx, ts = typeof a.getOutputTimestamp === 'function' ? a.getOutputTimestamp() : null;
      if (ts && ts.performanceTime > 0 && ts.contextTime > 0) return ts.contextTime + (perf - ts.performanceTime) / 1000;
      return a.currentTime - (a.outputLatency || 0) + (perf - performance.now()) / 1000;
    }

    /* Şu an duyulan konum (sn; başlangıçtan önce eksi olabilir, sona gelince sureyi aşabilir). */
    konum() {
      const c = this.calis;
      return c ? c.off + (this._ctx(performance.now()) - c.when) : this.konumDur;
    }

    /* Şu an işlenen (henüz duyulmayan) konum: aynı bağlamda başka ses (kayıt) planlarken bununla hizalanır. */
    renderKonum() {
      const c = this.calis;
      return c ? c.off + (this.actx.currentTime - c.when) : this.konumDur;
    }

    caliyor() { return !!this.calis; }

    /* off konumu perf anında (performance.now ms) duyulsun; perf null ise hemen (ONDE sonra, konum atlamadan). */
    planla(off, perf) {
      if (!this.buf) return false;
      const a = this.actx, enErken = a.currentTime + ONDE;
      let when = perf == null ? enErken : this._ctx(perf);
      if (when < enErken) { off += enErken - when; when = enErken; }   // geç kalındı: o anın konumundan
      if (off < 0) { when -= off; off = 0; }
      if (off >= this.sure) { this._dur(); this.konumDur = this.sure; return false; }
      const eski = this.calis, srcs = [], kapilar = [];
      for (const [p, hedef] of [['muzik', this.gm], ['vokal', this.gv]]) {
        const src = a.createBufferSource(), k = a.createGain();
        src.buffer = this.buf[p]; src.connect(k); k.connect(hedef);
        k.gain.setValueAtTime(0, when); k.gain.linearRampToValueAtTime(1, when + GECIS);   // tıklama olmasın
        src.start(when, off);
        srcs.push(src); kapilar.push(k);
      }
      this.calis = { srcs, kapilar, when, off };
      // eskisi çalıyorsa yenisi başlarken birlikte geçiş; henüz başlamadıysa hiç çalmadan durur
      if (eski) this._sondur(eski, eski.when > a.currentTime ? a.currentTime : when);
      this.kotu = 0;
      return true;
    }

    _sondur(c, t) {
      const a = this.actx;
      t = Math.max(t, a.currentTime);
      c.kapilar.forEach((k) => { try { k.gain.cancelScheduledValues(t); k.gain.setValueAtTime(k.gain.value, t); k.gain.linearRampToValueAtTime(0, t + GECIS); } catch (e) { /* düğüm kapandı */ } });
      c.srcs.forEach((s) => { try { s.stop(t + GECIS + 0.01); } catch (e) { /* başlamadı */ } });
      setTimeout(() => c.kapilar.forEach((k) => { try { k.disconnect(); } catch (e) { /* zaten */ } }), (t - a.currentTime + GECIS) * 1000 + 200);
    }

    _dur() { const c = this.calis; if (!c) return; this.calis = null; this._sondur(c, this.actx.currentTime); }

    /* Ortak oynatmada (Hype / İndirme) her ölçümde. hedef(perf) → o anda duyulması gereken konum; baslaPerf: odanın
       başlangıç anı (performance.now ms; sunucu BASLA_ILERI kadar ileriye koyar). → ne yapıldı */
    esle(hedef, baslaPerf = 0) {
      if (!this.buf) return 'yok';
      const simdi = performance.now(), P = Math.max(simdi + YENIDEN_ONDE, baslaPerf);
      if (!this.calis) { this.planla(hedef(P), P); return 'basladi'; }   // çalmıyor: odanın başlangıcına ya da hemen
      const k = this.konum(), fark = k - hedef(simdi), a = Math.abs(fark);
      this.sonFark = fark;
      if (k < this.calis.off) {                            // henüz duyulmuyor: yeniden planlamak sessiz
        if (a > PLAN_ESIK) { this.planla(hedef(P), P); return 'planlandi'; }
        return 'bekliyor';
      }
      if (baslaPerf > simdi + YENIDEN_ONDE) { this._dur(); this.planla(hedef(P), P); return 'planlandi'; }   // oda sardı / yeniden oynattı
      if (a <= IZLE) { this.kotu = 0; return a <= DOKUNMA ? 'tamam' : 'izle'; }
      this.kotu = a > HEMEN ? KAC : this.kotu + 1;
      if (this.kotu < KAC) return 'izle';
      this.planla(hedef(P), P);
      this.yenidenSay += 1;
      return 'yeniden';
    }

    /* ---- YouTube oynatıcısının index.html'in kullandığı arayüzü (YT.PlayerState: -1 boş, 0 bitti, 1 çalıyor,
            2 durdu, 3 başlamak üzere) ---- */
    getCurrentTime() { return Math.max(0, Math.min(this.sure, this.konum())); }
    getDuration() { return this.sure; }
    getPlayerState() {
      if (!this.buf) return -1;
      if (!this.calis) return this.sure && this.konumDur >= this.sure - 0.01 ? 0 : 2;
      const k = this.konum();
      if (k >= this.sure) { this._dur(); this.konumDur = this.sure; return 0; }
      return k < this.calis.off ? 3 : 1;
    }
    playVideo() { if (!this.calis && this.buf) this.planla(this.konumDur >= this.sure ? 0 : this.konumDur, null); }
    pauseVideo() { if (!this.calis) return; this.konumDur = Math.max(0, Math.min(this.sure, this.konum())); this._dur(); }
    seekTo(t) {
      t = Math.max(0, Math.min(this.sure, +t || 0));
      if (this.calis) this.planla(t, null); else this.konumDur = t;
    }
    mute() { this.sessiz = true; }
    unMute() { this.sessiz = false; }
    isMuted() { return this.sessiz; }
    setVolume() { /* düzeyler sayfanın gm / gv / out düğümlerinde */ }
    cueVideoById() { /* YouTube'a özgü */ }
    unloadModule() { /* YouTube'a özgü */ }
  }

  window.KIOSesOynatici = KIOSesOynatici;
})();
