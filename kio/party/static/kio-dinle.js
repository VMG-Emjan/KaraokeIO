// KIO.dinle: final dinleme + Hype (ortak; Dublaj, sonra Hep birlikte). Sunucu tek doğru kaynak:
// sayfa yalnız "bastım" der, hangi bölüm / kime / kaç puan sunucu karar verir (kio/dinleme.py).
// Kullanım: const dn = KIO.dinle(kok, {send, me, kisi, avHtml, taban, finaller}); gelen her WS iletisi → dn.mesaj(m).
//   kisi(pid) → {name, c}; avHtml(pid, boy) → avatar html; taban: final url'inin öneki (Dublaj '../');
//   finaller() → [{n, kim, saniye}] (açık dinleme yokken listelenir).
// Plan: 06 Kararlar/KIO Final Dinleme ve Hype Planı.md §2, §4, §5.
(function () {
  const ACTX = window.AudioContext || window.webkitAudioContext;
  const azalt = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fmt = (t) => { t = Math.max(0, t || 0); return `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`; };
  const NEDEN = { bos: "🎵 Şu an kimse söylemiyor", kendi: "🎤 Senin bölümün", sinir: "✓ Bu bölüme 3/3 verdin",
                  calmiyor: "⏸ Dinleme duraklatıldı" };

  KIO.dinle = function (kok, { send, me, kisi, avHtml, taban = "", finaller = () => [] }) {
    const esc = KIO.esc;
    let actx = null, s = null, buf = null, bufUrl = null, src = null, bas0 = null, katildi = false;
    let ofs = 0, enIyi = Infinity, bekleyen = [], oncekiSira = {}, gonderilen = 0, sonSenk = 0, bittiGos = false;

    kok.innerHTML = `<div class="dn">
      <section class="card dn-sahne">
        <div class="dn-ust"><span class="ptitle" data-k="baslik">Birlikte dinle</span><span class="small" data-k="kim"></span></div>
        <div class="dn-uyari small" data-k="uyari" hidden>⚠ Bu finalin bölüm haritası yok: bölümler finalden sonra değişmiş olabilir.</div>
        <div class="dn-yok" data-k="yok" hidden></div>
        <div data-k="oturum" hidden>
          <div class="dn-simdi" data-k="simdi"></div>
          <div class="dn-serit" data-k="serit" title="Dokun: oraya sar"><div class="dn-kutular" data-k="kutular"></div><div class="dn-izler" data-k="izler"></div><i class="dn-cizgi" data-k="cizgi"></i></div>
          <div class="dn-zaman"><button class="btn sm" data-k="oynat">▶</button><span class="mono" data-k="saat">0:00 / 0:00</span><span class="small" data-k="calma"></span></div>
          <div class="dn-hype">
            <button class="dn-bas" data-k="bas" disabled><span data-k="basyazi">🔥 HYPE</span><span class="dn-nokta" data-k="nokta"></span></button>
            <div class="dn-emoji" data-k="emoji"></div>
            <div class="dn-neden small" data-k="neden" aria-live="polite"></div>
          </div>
          <div class="dn-bitti" data-k="bitti" hidden></div>
          <div class="dn-katil" data-k="katilk"><button class="btn sun big" data-k="katil">🎧 Katıl</button><div class="small">Ses bu dokunuşla açılır. Kulaklıkla da olur.</div></div>
        </div>
      </section>
      <aside class="card dn-tablo" data-k="tablo" title="Dokun: tam tablo">
        <div class="ptitle">Kişiler</div><ol class="dn-kisiler" data-k="kisiler"></ol>
        <div class="ptitle dn-bt">Bölümler</div><ol class="dn-bolumler" data-k="bolumler"></ol>
        <div class="small dn-toplam" data-k="toplam"></div>
        <span class="small dn-kapat">▾ kapat</span>
      </aside>
      <div class="dn-fx" data-k="fx" aria-hidden="true"></div>
      <div class="dn-bant" data-k="bant" aria-live="polite"></div>
    </div>`;
    const $ = (k) => kok.querySelector(`[data-k="${k}"]`);
    const kokDn = kok.querySelector(".dn");

    // --- saat ------------------------------------------------------------------------------------------
    const sunucu = () => performance.now() + ofs;
    const an = () => { const c = s.calma; return Math.min(c.sure, c.ft + (c.playing ? (sunucu() - c.at) / 1000 : 0)); };
    const caliyor = () => s && s.calma.playing && an() < s.calma.sure;
    const gecikme = () => actx ? (actx.outputLatency || actx.baseLatency || 0) : 0;
    const duyulan = () => an() - gecikme();
    function saat() {                                     // Dublaj'daki ping / pong eşlemesi: en kısa gidiş-dönüş
      let n = 0; enIyi = Infinity;
      const tik = () => { send({ t: "ping", c: performance.now() }); if (++n < 8) setTimeout(tik, 120); };
      tik();
    }
    saat(); setInterval(saat, 30000);
    const tx = (m) => { gonderilen++; send(m); };

    // --- ses ---------------------------------------------------------------------------------------------
    async function yukle(url) {
      if (bufUrl === url) return;
      bufUrl = url; buf = null; durdur();
      try {
        const b = await (await fetch(taban + url)).arrayBuffer();
        const ctx = actx || new ACTX();
        actx = actx || ctx;
        const d = await new Promise((ok, no) => ctx.decodeAudioData(b, ok, no));
        if (bufUrl === url) { buf = d; cal(); }
      } catch { if (bufUrl === url) { $("calma").textContent = "final indirilemedi (silinmiş olabilir)"; } }
    }
    function durdur() { if (src) { try { src.stop(); } catch {} src = null; } bas0 = null; }
    function cal() {                                      // ortak saate hizalı; tek kaynak, kayma denetimi tick'te
      durdur();
      if (!buf || !katildi || !caliyor()) return;
      const t = actx.currentTime + 0.06, from = an() + 0.06;
      if (from >= buf.duration) return;
      src = actx.createBufferSource(); src.buffer = buf; src.connect(actx.destination);
      src.start(t, from); bas0 = { ctx: t, ft: from };
    }
    function katil() {
      actx = actx || new ACTX();
      actx.resume();
      katildi = true;
      $("katilk").hidden = true;
      cal(); ciz();
    }

    // --- kurallar (sunucudaki bolum_bul ve Defter.hype ile aynı) --------------------------------------
    function bolum(ft) {
      const ic = s.bolumler.filter(b => b.s <= ft && ft <= b.e);
      if (ic.length) return ic.reduce((a, b) => (b.e - b.s < a.e - a.s ? b : a));
      const gec = s.bolumler.filter(b => ft - b.e > 0 && ft - b.e <= s.kural.gec);
      return gec.length ? gec.reduce((a, b) => (b.e > a.e ? b : a)) : null;
    }
    const adlar = (kim) => kim.map(p => kisi(p).name).join(" & ");
    function dugme() {                                    // → {kapali, yazi, b, kalan}
      if (!katildi) return { kapali: true, yazi: "Önce 🎧 Katıl" };
      if (!caliyor()) return { kapali: true, yazi: an() >= s.calma.sure - 0.05 ? "Dinleme bitti" : NEDEN.calmiyor };
      const b = bolum(duyulan());
      if (!b) return { kapali: true, yazi: NEDEN.bos };
      if (b.kim.includes(me.pid)) return { kapali: true, yazi: NEDEN.kendi, b };
      const kalan = s.kural.sinir - (s.benim[b.id] || 0) - bekleyen.filter(x => x === b.id).length;
      if (kalan <= 0) return { kapali: true, yazi: `✓ ${adlar(b.kim)} için ${s.kural.sinir}/${s.kural.sinir}`, b, kalan: 0 };
      return { kapali: false, yazi: `🔥 HYPE · ${adlar(b.kim)}`, b, kalan };
    }
    function hype(e) {
      if (!s) return;
      if (!katildi) return katil();
      const d = dugme();
      if (d.kapali) { sars(); return; }
      e = s.kural.emoji.includes(e) ? e : s.kural.emoji[0];
      bekleyen.push(d.b.id);
      dalgaYazi(me.pid, d.b.kim, true);                   // yerelde, 0 ms
      if (e !== s.kural.emoji[0]) emojiYagmuru(e, 7); else emojiYagmuru(e, 3);
      for (const p of d.b.kim) cip(p, `+${s.kural.puan}`, true);
      tx({ t: "hype", ft: +duyulan().toFixed(3), e });
      ciz();
    }

    // --- iletiler ---------------------------------------------------------------------------------------
    function mesaj(m) {
      if (m.t === "pong") {
        const rtt = performance.now() - m.c;
        if (rtt < enIyi) { enIyi = rtt; ofs = m.s - (m.c + rtt / 2); if (s) cal(); }
      } else if (m.t === "dinle") {
        if (m.yok) { s = null; durdur(); yokCiz(); return; }
        const yeni = !s || s.url !== m.url;
        s = m; bekleyen = []; bittiGos = false;
        if (yeni) { oncekiSira = {}; seritCiz(); }
        $("izler").innerHTML = ""; sonSimdi = null; sonDugme = "";
        for (const ft of m.izler || []) iz(ft, false);
        yukle(m.url); tabloCiz(m.tablo, false); oturumCiz(); cal();
      } else if (!s) {
        return;
      } else if (m.t === "dinle_calma") {
        s.calma = m.calma; bittiGos = false; cal();
        $("calma").textContent = m.by ? `${m.calma.playing ? "▶" : "⏸"} ${m.by}` : "";
      } else if (m.t === "hype") {
        if (m.from === me.pid) {
          const i = bekleyen.indexOf(m.b); if (i >= 0) bekleyen.splice(i, 1);
          s.benim[m.b] = (s.benim[m.b] || 0) + 1;
          for (const p of m.to) cip(p, `+${m.p}`, false);
        } else {
          dalgaYazi(m.from, m.to, false);
          emojiYagmuru(m.e, m.e === s.kural.emoji[0] ? 3 : 7);
          for (const p of m.to) cip(p, `+${m.p}`, false);
        }
        if (m.to.includes(me.pid)) yukselen();
        iz(m.ft, true);
        if (m.d) bant(`🔥 HYPE DALGASI · ${adlar(m.to)} +${m.p}`);
        s.genel = Object.assign(s.genel || {}, m.genel);
        tabloCiz(m.tablo, true);                          // hemen: toplu güncelleme yok
      } else if (m.t === "hype_red") {
        bekleyen.shift();
        kokDn.querySelectorAll(".dn-cip.soluk").forEach(c => c.remove());
        $("neden").textContent = NEDEN[m.neden] || "";
        sars(); ciz();
      }
    }

    // --- çizim: oturum, şerit, düğme --------------------------------------------------------------------
    function yokCiz() {
      $("oturum").hidden = true; $("uyari").hidden = true; $("yok").hidden = false;
      $("baslik").textContent = "Birlikte dinle"; $("kim").textContent = "";
      const f = finaller();
      $("yok").innerHTML = f.length
        ? `<p>Açık dinleme yok. Bir final seç, oda birlikte dinlesin:</p><div class="dn-fl">${f.slice().reverse().map(x =>
            `<div class="inset dn-fi"><b>Final #${x.n}</b><span class="small">${esc(x.kim || "")} · ${fmt(x.saniye)}</span>
             <button class="btn sun sm" data-ac="${x.n}">🎧 Birlikte dinle</button></div>`).join("")}</div>`
        : `<p>Henüz final yok. Odada 🎚️ Miks panelinden "Finali oluştur", sonra burada birlikte dinleyin.</p>`;
      tabloCiz({ kisi: [], bolum: [], toplam: 0 }, false);
    }
    function oturumCiz() {
      $("yok").hidden = true; $("oturum").hidden = false; $("uyari").hidden = !s.yedek;
      $("baslik").textContent = `Final #${s.n}`;
      $("emoji").innerHTML = s.kural.emoji.slice(1).map(e => `<button class="dn-em" data-e="${e}" aria-label="${e} Hype">${e}</button>`).join("");
      $("katilk").hidden = katildi;
      ciz();
    }
    const yuzde = (t) => `${(100 * t / s.calma.sure).toFixed(3)}%`;
    function seritCiz() {
      $("kutular").innerHTML = s.bolumler.map(b => `<span class="dn-kutu" data-b="${esc(b.id)}" style="left:${yuzde(b.s)};width:${yuzde(b.e - b.s)};--c:${kisi(b.kim[0]).c || "var(--sun)"}"
        title="${esc(adlar(b.kim))} · ${fmt(b.s)}"></span>`).join("");
    }
    function iz(ft, canli) {
      const el = document.createElement("i");
      el.className = "dn-iz" + (canli && !azalt() ? " canli" : ""); el.style.left = yuzde(ft); el.textContent = "🔥";
      $("izler").appendChild(el);
    }
    let sonDugme = "", sonSimdi = null;
    function ciz() {
      if (!s) return;
      const t = an(), d = dugme();
      $("cizgi").style.left = yuzde(t);
      $("saat").textContent = `${fmt(t)} / ${fmt(s.calma.sure)}`;
      $("oynat").textContent = caliyor() ? "⏸" : "▶";
      $("oynat").setAttribute("aria-label", caliyor() ? "Duraklat" : "Oynat");
      const b = s.calma.playing || t > 0 ? bolum(t) : null;
      const simdi = b ? b.id : "";
      if (simdi !== sonSimdi) {
        sonSimdi = simdi;
        $("simdi").innerHTML = b
          ? `${avHtml(b.kim[0], "xl")}<div><div class="small">ŞİMDİ</div><div class="dn-ad" style="--c:${kisi(b.kim[0]).c}">${esc(adlar(b.kim))}</div>
             <div class="small">${esc(b.ad || `Bölüm`)} · ${fmt(b.s)}–${fmt(b.e)}</div></div>`
          : `<div class="dn-bos">🎵</div><div><div class="small">ŞİMDİ</div><div class="dn-ad">Kimse söylemiyor</div></div>`;
        kokDn.querySelectorAll(".dn-kutu.on").forEach(k => k.classList.remove("on"));
        if (b) kokDn.querySelector(`.dn-kutu[data-b="${CSS.escape(b.id)}"]`)?.classList.add("on");
      }
      const anahtar = `${d.yazi}|${d.kapali}|${d.kalan}`;
      if (anahtar !== sonDugme) {
        sonDugme = anahtar;
        const bt = $("bas");
        bt.disabled = d.kapali && katildi;
        bt.classList.toggle("kapali", d.kapali);
        bt.style.setProperty("--c", d.b && !d.kapali ? kisi(d.b.kim[0]).c || "var(--sun)" : "var(--paper-2)");
        $("basyazi").textContent = d.yazi;
        $("nokta").innerHTML = d.b && d.kalan !== undefined
          ? Array.from({ length: s.kural.sinir }, (_, i) => `<i class="${i < d.kalan ? "dolu" : ""}"></i>`).join("") : "";
        $("nokta").setAttribute("aria-label", d.kalan !== undefined ? `${d.kalan} hak kaldı` : "");
        kokDn.querySelectorAll(".dn-em").forEach(x => { x.disabled = d.kapali; });
        if (!d.kapali) $("neden").textContent = "";
      }
      const bitti = !s.calma.playing ? false : t >= s.calma.sure - 0.05;
      if (bitti && !bittiGos) { bittiGos = true; bitisCiz(); }
      $("bitti").hidden = !bittiGos;
    }
    function bitisCiz() {
      const ilk = s.tablo.kisi.filter(k => k.puan > 0).slice(0, 3);
      $("bitti").innerHTML = `<div class="ptitle">Dinleme bitti</div>
        <div class="dn-podyum">${ilk.map((k, i) => `<div>${["🥇", "🥈", "🥉"][i]} ${avHtml(k.pid, "sm")} <b>${esc(kisi(k.pid).name)}</b> <span class="mono">${k.puan}</span></div>`).join("") || '<div class="small">Bu dinlemede Hype yok.</div>'}</div>
        <button class="btn sun" data-tekrar>↻ Tekrar dinle</button> <span class="small">Haklar aynı finalde sürer.</span>`;
    }
    function tick() {
      if (s && !$("oturum").hidden) {
        ciz();
        if (src && bas0 && performance.now() - sonSenk > 1000) {   // kayma denetimi: 0,15 sn'yi aşarsa yeniden hizala
          sonSenk = performance.now();
          const gercek = bas0.ft + (actx.currentTime - bas0.ctx);
          if (actx.currentTime > bas0.ctx && Math.abs(gercek - an()) > 0.15) cal();
        }
        if (!src && katildi && caliyor() && buf) cal();
      }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);

    // --- tablo: FLIP kayma, akan sayı, +100 çipi, yön oku, taç ------------------------------------------
    function satir(liste, id, html) {
      let el = liste.querySelector(`:scope > [data-id="${CSS.escape(id)}"]`);
      if (!el) { el = document.createElement("li"); el.dataset.id = id; el.innerHTML = html; }
      return el;
    }
    function tabloCiz(t, anim) {
      s && (s.tablo = t);
      const kl = $("kisiler");
      const satirlar = t.kisi.map((k, i) => {
        const el = satir(kl, k.pid, `${avHtml(k.pid, "md")}<span class="dn-kad"></span><span class="dn-ok"></span>
          <span class="dn-puan"><b class="mono" data-v="0">0</b><small class="mono" data-g="0"></small></span>`);
        const p = kisi(k.pid);
        el.className = "dn-k" + (k.pid === me.pid ? " me" : "") + (i === 0 && k.puan > 0 ? " lider" : "");
        el.style.setProperty("--c", p.c || "var(--sun)");
        el.querySelector(".dn-kad").innerHTML = `${i === 0 && k.puan > 0 ? '<span class="dn-tac">👑</span>' : ""}${esc(p.name)}`;
        const sayi = el.querySelector(".dn-puan b"), g = el.querySelector(".dn-puan small");
        const genel = (s && s.genel && s.genel[k.pid]) ?? null;
        if (anim) { KIO.dinle.say(sayi, k.puan); if (genel !== null) KIO.dinle.say(g, genel, "toplam "); }
        else { sayi.dataset.v = k.puan; sayi.textContent = k.puan; if (genel !== null) { g.dataset.v = genel; g.textContent = `toplam ${genel}`; } }
        const once = oncekiSira[k.pid], ok = el.querySelector(".dn-ok");
        if (anim && once !== undefined && once > i) {
          ok.textContent = `↑${once - i}`; ok.classList.remove("on"); void ok.offsetWidth; ok.classList.add("on");
          if (i === 0) el.querySelector(".dn-tac")?.classList.add("sicra");
        }
        return el;
      });
      KIO.dinle.sirala(kl, satirlar, anim);
      [...kl.children].forEach(el => { if (!satirlar.includes(el)) el.remove(); });
      oncekiSira = Object.fromEntries(t.kisi.map((k, i) => [k.pid, i]));
      const bl = $("bolumler");
      const bs = s ? t.bolum.map(b => {
        const bb = s.bolumler.find(x => x.id === b.id) || { s: 0, kim: [] };
        const el = satir(bl, b.id, "");
        el.className = "dn-b"; el.style.setProperty("--c", kisi(bb.kim[0]).c || "var(--sun)");
        el.innerHTML = `<span class="mono">${fmt(bb.s)}</span><span class="dn-kad">${esc(adlar(bb.kim))}</span><span class="dn-bn">🔥${b.n}</span><b class="mono">${b.puan}</b>`;
        el.dataset.s = bb.s;
        return el;
      }) : [];
      KIO.dinle.sirala(bl, bs, anim);
      [...bl.children].forEach(el => { if (!bs.includes(el)) el.remove(); });
      $("toplam").textContent = t.toplam ? `Toplam ${t.toplam} Hype` : "Henüz Hype yok: beğendiğin anda 🔥 HYPE'a bas.";
    }
    function cip(pid, yazi, soluk) {
      const row = $("kisiler").querySelector(`[data-id="${CSS.escape(pid)}"]`); if (!row) return;
      if (!soluk) row.querySelectorAll(".dn-cip.soluk").forEach(c => c.remove());
      const c = document.createElement("span");
      c.className = "dn-cip" + (soluk ? " soluk" : ""); c.textContent = yazi;
      row.appendChild(c);
      if (!soluk) { row.classList.remove("parla"); void row.offsetWidth; row.classList.add("parla"); setTimeout(() => c.remove(), 1300); }
      else setTimeout(() => c.remove(), 3000);
    }

    // --- efektler: sol alttan HYPE yazısı dalgası, alttan emoji yağmuru, dalga bandı ---------------------
    function dalgaYazi(from, to, ben) {
      if (azalt()) return;
      const fx = $("fx"), el = document.createElement("div");
      el.className = "dn-yazi"; el.style.setProperty("--c", kisi(to[0]).c || "var(--sun)");
      el.style.setProperty("--x", `${Math.round(Math.random() * 60)}px`);
      el.style.setProperty("--y", `${Math.round(Math.random() * 70)}px`);
      el.innerHTML = `<b>HYPE</b> <span>${esc(ben ? "Sen" : kisi(from).name)} → ${esc(adlar(to))}</span>`;
      fx.appendChild(el); setTimeout(() => el.remove(), 2600);
      while (fx.querySelectorAll(".dn-yazi").length > 8) fx.querySelector(".dn-yazi").remove();
    }
    function emojiYagmuru(e, n) {
      if (azalt()) return;
      const fx = $("fx");
      for (let i = 0; i < n; i++) {
        const el = document.createElement("span");
        el.className = "dn-yag"; el.textContent = e;
        el.style.left = `${8 + Math.random() * 84}%`;
        el.style.setProperty("--d", `${1.6 + Math.random() * 1.2}s`);
        el.style.setProperty("--s", `${0.8 + Math.random() * 0.9}`);
        el.style.animationDelay = `${Math.random() * 0.35}s`;
        fx.appendChild(el); setTimeout(() => el.remove(), 3400);
      }
      while (fx.querySelectorAll(".dn-yag").length > 60) fx.querySelector(".dn-yag").remove();
    }
    function bant(yazi) {
      const el = $("bant"); el.textContent = yazi;
      el.classList.remove("on"); void el.offsetWidth; el.classList.add("on");
    }
    function sars() {
      const b = $("bas"); b.classList.remove("sars"); void b.offsetWidth; b.classList.add("sars");
    }
    function yukselen() {                                 // seslendirenin ekranında kendi kartından 🔥
      const sm = $("simdi"); if (azalt() || !sm) return;
      const el = document.createElement("span"); el.className = "dn-yuk"; el.textContent = "🔥";
      el.style.left = `${20 + Math.random() * 60}%`; sm.appendChild(el); setTimeout(() => el.remove(), 1500);
    }

    // --- olaylar -------------------------------------------------------------------------------------------
    kok.addEventListener("click", (ev) => {
      const t = ev.target;
      if (t.closest('[data-k="katil"]')) return katil();
      const ac = t.closest("[data-ac]"); if (ac) return tx({ t: "dinle_ac", n: +ac.dataset.ac });
      if (!s) return;
      if (t.closest('[data-k="bas"]')) return hype(s.kural.emoji[0]);
      const em = t.closest("[data-e]"); if (em) return hype(em.dataset.e);
      if (t.closest('[data-k="oynat"]')) {
        if (!katildi) katil();
        const x = an();
        return tx(caliyor() ? { t: "dinle_durdur", ft: x } : { t: "dinle_oynat", ft: x >= s.calma.sure - 0.05 ? 0 : x });
      }
      if (t.closest("[data-tekrar]")) { if (!katildi) katil(); return tx({ t: "dinle_oynat", ft: 0 }); }
      const sr = t.closest('[data-k="serit"]');
      if (sr) {
        const r = sr.getBoundingClientRect(), ft = Math.max(0, Math.min(1, (ev.clientX - r.left) / r.width)) * s.calma.sure;
        return tx({ t: caliyor() ? "dinle_oynat" : "dinle_durdur", ft: +ft.toFixed(2) });
      }
      const bl = t.closest(".dn-b");
      if (bl && !caliyor()) return tx({ t: "dinle_durdur", ft: +bl.dataset.s });
      if (t.closest('[data-k="tablo"]') && matchMedia("(max-width: 899px)").matches) kokDn.classList.toggle("acik");
    });
    document.addEventListener("keydown", (ev) => {      // boşluk: Hype (yazı alanında ve düğmede değilken)
      if (ev.code !== "Space" || ev.repeat || ev.target.closest("input, textarea, button, select")) return;
      ev.preventDefault(); hype(s && s.kural.emoji[0]);
    });

    function yenile() {                                   // oda durumu değişti (adlar, renkler, finaller)
      if (!s) { yokCiz(); return; }
      seritCiz(); tabloCiz(s.tablo, false); sonSimdi = null; sonDugme = "";
    }
    return { mesaj, katil, hype, yenile, durum: () => ({ s, an: s ? an() : 0, katildi, calan: !!src, gonderilen, ofs, bekleyen: bekleyen.length }),
             yonet: (playing, ft) => tx({ t: playing ? "dinle_oynat" : "dinle_durdur", ft }) };
  };

  // FLIP: yer değiştiren satır eski yerinden kayarak gelir; yeni ileti animasyon ortasında gelirse o anki konumdan ölçülür
  KIO.dinle.sirala = function (liste, satirlar, anim = true) {
    const once = new Map([...liste.children].map(el => [el.dataset.id, el.getBoundingClientRect().top]));
    satirlar.forEach(el => liste.appendChild(el));
    if (!anim) return;
    for (const el of liste.children) {
      const t0 = once.get(el.dataset.id); if (t0 == null) continue;
      const dy = t0 - el.getBoundingClientRect().top; if (Math.abs(dy) < 1) continue;
      el.getAnimations().forEach(a => a.cancel());
      if (azalt()) continue;
      el.animate([{ transform: `translateY(${dy}px)` }, { transform: "none" }], { duration: 450, easing: "cubic-bezier(.2,.8,.2,1)" });
    }
  };
  // Sayı akarak artar (400 ms, yavaşlayarak); animasyon sürerken yeni hedef gelirse o anki değerden devam eder
  KIO.dinle.say = function (el, hedef, onek = "") {
    const bas = +(el.dataset.su ?? el.dataset.v) || 0, t0 = performance.now(), sure = azalt() ? 0 : 400;
    el.dataset.v = hedef;
    const adim = (now) => {
      const k = sure ? Math.min(1, (now - t0) / sure) : 1;
      const v = Math.round(bas + (hedef - bas) * (1 - (1 - k) ** 3));
      el.dataset.su = v; el.textContent = onek + v;
      if (k < 1 && +el.dataset.v === hedef) requestAnimationFrame(adim); else if (k >= 1) delete el.dataset.su;
    };
    requestAnimationFrame(adim);
  };
})();
