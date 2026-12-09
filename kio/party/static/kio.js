// KaraokeIO ortak: avatarlar ve oyuncu kimliği (takma ad + avatar tüm modlarda aynı).
// Avatarlar kio/modes/dublaj ile aynı çizim; Dublaj kendi anahtarlarını (kio-dub-*) okur,
// burada ikisine de yazılır ki bir modda seçilen her modda gelsin.
const KIO = (() => {
  const ls = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch {} },
  };
  const INK = "#1B1E3C";
  const SKIN = ["#FFD9B8", "#F2C29B", "#D9A27A", "#FFE3C9", "#B7835C", "#F6CBA5"];
  const HAIR = ["#2B1B12", "#6B3B1F", "#E2A93B", "#1B1E3C", "#B3462E", "#7A5CC2"];
  const S = `stroke="${INK}" stroke-width="3" stroke-linejoin="round"`;
  function avatar(i) {
    i = (((+i || 0) % 6) + 6) % 6;
    const hair = HAIR[i];
    const top = [
      `<path d="M12 37a20 20 0 0 1 40 0" fill="none" stroke="${INK}" stroke-width="4"/><rect x="7" y="32" width="9" height="14" rx="4.5" fill="#FFFFFF" ${S}/><rect x="48" y="32" width="9" height="14" rx="4.5" fill="#FFFFFF" ${S}/>`,
      `<path d="M13 31a19 17 0 0 1 38 0z" fill="#FFFFFF" ${S}/><path d="M44 30h13a3 3 0 0 1-3 5H44z" fill="#FFFFFF" ${S}/>`,
      `<path d="M12 34a20 20 0 0 1 40 0q-8-9-20-8q-12-1-20 8z" fill="${hair}" ${S}/><path d="M48 16l-8-6v12zM48 16l8-6v12z" fill="#FFFFFF" ${S}/>`,
      `<path d="M13 31q4-15 19-15t19 15q-10-6-19-6t-19 6z" fill="${hair}" ${S}/>`,
      `<g fill="${hair}" ${S}><circle cx="18" cy="24" r="6"/><circle cx="26" cy="18" r="6"/><circle cx="35" cy="17" r="6"/><circle cx="44" cy="21" r="6"/><circle cx="49" cy="29" r="5"/></g>`,
      `<path d="M14 30l3-12 6 6 4-11 5 9 5-10 4 10 6-5 2 13z" fill="${hair}" ${S}/>`,
    ][i];
    const extra = i === 3 ? `<circle cx="25" cy="35" r="6" fill="none" ${S}/><circle cx="39" cy="35" r="6" fill="none" ${S}/><path d="M31 35h2" ${S}/>`
      : i === 5 ? `<rect x="17" y="31" width="13" height="8" rx="3" fill="${INK}"/><rect x="34" y="31" width="13" height="8" rx="3" fill="${INK}"/><path d="M30 34h4" ${S}/>` : "";
    return `<svg viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="36" r="20" fill="${SKIN[i]}" ${S}/><circle cx="21" cy="42" r="2.6" fill="#FF8FB1" opacity=".7"/><circle cx="43" cy="42" r="2.6" fill="#FF8FB1" opacity=".7"/><circle cx="25" cy="35" r="2.6" fill="${INK}"/><circle cx="39" cy="35" r="2.6" fill="${INK}"/><ellipse cx="32" cy="46" rx="4" ry="${3 + (i % 3)}" fill="${INK}"/>${top}${extra}</svg>`;
  }
  const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const avHtml = (av, size = "sm", c = "") => `<span class="av ${size}"${c ? ` style="--c:${c}"` : ""}>${avatar(av)}</span>`;

  const me = { name: ls.get("kio-name") || ls.get("kio-dub-name") || "",
               av: +(ls.get("kio-av") || ls.get("kio-dub-av") || 0) };
  function saveMe(name, av) {
    if (name !== undefined) me.name = name;
    if (av !== undefined) me.av = av;
    for (const p of ["kio-", "kio-dub-"]) { ls.set(p + "name", me.name); ls.set(p + "av", String(me.av)); }
  }
  // <div class="avpick" data-kio-avpick></div> → ‹ avatar › ; seçim me.av'a yazılır
  function picker(el) {
    el.innerHTML = `<button type="button" class="arrow" aria-label="Önceki avatar">‹</button>
      <span class="av xl"></span><button type="button" class="arrow" aria-label="Sonraki avatar">›</button>`;
    const [prev, next] = el.querySelectorAll("button"), face = el.querySelector(".av");
    const draw = () => { face.innerHTML = avatar(me.av); };
    prev.onclick = () => { saveMe(undefined, (me.av + 5) % 6); draw(); };
    next.onclick = () => { saveMe(undefined, (me.av + 1) % 6); draw(); };
    draw();
  }
  // oda kodları: 6 karakter (I, L, O, 0, 1 yok), gösterim K7Q-F3M; son girilen odalar mod başına bu cihazda
  const ODA_ABECE = "ABCDEFGHJKMNPQRSTUVWXYZ23456789";
  const oda = {
    norm: (s) => String(s || "").toUpperCase().replace(/[^A-Z0-9]/g, ""),
    gecerli: (k) => k.length === 6 && [...k].every(c => ODA_ABECE.includes(c)),
    goster: (k) => k.length > 3 ? `${k.slice(0, 3)}-${k.slice(3)}` : k,
    son(mod) { try { return (JSON.parse(ls.get("kio-odalar") || "{}")[mod] || []).slice(0, 3); } catch { return []; } },
    _yaz(mod, list) {
      let d = {};
      try { d = JSON.parse(ls.get("kio-odalar") || "{}") || {}; } catch {}
      d[mod] = list.slice(0, 3); ls.set("kio-odalar", JSON.stringify(d));
    },
    ekle(mod, k) { oda._yaz(mod, [k, ...oda.son(mod).filter(x => x !== k)]); },
    sil(mod, k) { oda._yaz(mod, oda.son(mod).filter(x => x !== k)); },
  };
  // Miks masası (tur sonu): sürgüler + Web Audio önizleme. v (sunucudan): {tarif, durum, sure, muzik, vokal,
  // kayitlar: [{key, ad, url, bas, olcek}]}. Kazançlar kio/mixdown.py topla() ile aynı: müzik × muzik,
  // vokal × vokal, kayıt × kayit × kisi[key] × olcek. Tepe kısması yalnız finalde. gonder({t: "miks" | "final"}).
  // Aynı kişinin birden çok kaydı olabilir (birden çok bölüm): sürgü kişi başına bir tane.
  function miks(el, gonder) {
    let v = null, tutuyor = false, ctx = null, cal = null, yukleniyor = false;
    const bufs = {};
    const kazanc = (id) => {          // "muzik" | "vokal" | "k<sıra>"
      const t = v.tarif;
      if (id === "muzik" || id === "vokal") return t[id];
      const k = v.kayitlar[+id.slice(1)];
      return k ? t.kayit * (t.kisi[k.key] ?? 1) * k.olcek : 0;
    };
    const sur = (k, deger, ad, p) => `<label class="mk${p ? " alt" : ""}"><span>${ad}</span><input type="range" min="0" max="150" step="5"
      value="${Math.round(deger * 100)}" data-mk="${k}"${p ? ` data-p="${esc(p)}"` : ""} aria-label="${esc(ad.replace(/<[^>]+>/g, ""))}"><b>%${Math.round(deger * 100)}</b></label>`;
    function ciz() {
      const t = v.tarif;
      el.innerHTML = `<div class="ptitle">Miks masası</div>` +
        sur("muzik", t.muzik, "🎵 Müzik") + sur("vokal", t.vokal, "🎤 Orijinal vokal") + sur("kayit", t.kayit, "🎙️ Kayıtlar") +
        [...new Map(v.kayitlar.map(k => [k.key, k.ad]))].map(([key, ad]) => sur("kisi", t.kisi[key] ?? 1, esc(ad), key)).join("") +
        `<div class="mk-row"><button class="btn" data-m="oynat">${yukleniyor ? "Yükleniyor…" : cal ? "■ Durdur" : "▶ Önizle"}</button>
         <button class="btn sun" data-m="final" ${v.durum ? "disabled" : ""}>${v.durum ? "Hazırlanıyor…" : "Finali oluştur"}</button></div>
         <div class="small">Sürgüler odada herkeste aynı; önizleme bu cihazda çalar. Final, seçili dengeyle yeni mp3.</div>`;
      el.dataset.calan = cal ? "1" : "";
    }
    function guncelle() {
      if (!cal) return;
      for (const id in cal.g) cal.g[id].gain.setTargetAtTime(kazanc(id), ctx.currentTime, 0.02);
    }
    function dur() {
      if (!cal) return;
      const t = ctx.currentTime;
      for (const id in cal.g) { try { cal.g[id].gain.setTargetAtTime(0, t, 0.01); } catch {} }
      cal.srcs.forEach(s => { try { s.stop(t + 0.06); } catch {} });
      cal = null;
      if (v) ciz();
    }
    async function oynat() {
      if (cal) return dur();
      ctx = ctx || new (window.AudioContext || window.webkitAudioContext)();
      if (ctx.state === "suspended") ctx.resume();
      const parcalar = [["muzik", v.muzik, 0], ["vokal", v.vokal, 0], ...v.kayitlar.map((k, j) => ["k" + j, k.url, k.bas])];
      yukleniyor = true; ciz();
      try {
        await Promise.all(parcalar.map(async ([, url]) => {
          if (bufs[url]) return;
          const b = await (await fetch(url)).arrayBuffer();
          bufs[url] = await new Promise((ok, no) => ctx.decodeAudioData(b, ok, no));
        }));
      } catch { yukleniyor = false; ciz(); el.dataset.hata = "1"; return; }
      yukleniyor = false;
      const at = ctx.currentTime + 0.1, g = {}, srcs = [];
      for (const [id, url, bas] of parcalar) {
        const gain = ctx.createGain(), src = ctx.createBufferSource();
        gain.gain.value = kazanc(id); gain.connect(ctx.destination);
        src.buffer = bufs[url]; src.connect(gain);
        src.start(at + Math.max(0, bas), Math.max(0, -bas));
        g[id] = gain; srcs.push(src);
      }
      srcs[0].onended = () => { if (cal && cal.srcs === srcs) dur(); };   // müzik bitince
      cal = { g, srcs };
      ciz();
    }
    el.addEventListener("input", (e) => {
      const r = e.target.closest("[data-mk]"); if (!r) return;
      tutuyor = true;
      const x = +r.value / 100;
      v.tarif = { ...v.tarif, kisi: { ...v.tarif.kisi } };
      if (r.dataset.mk === "kisi") v.tarif.kisi[r.dataset.p] = x; else v.tarif[r.dataset.mk] = x;
      r.nextElementSibling.textContent = `%${r.value}`;
      guncelle();
    });
    el.addEventListener("change", (e) => {
      const r = e.target.closest("[data-mk]"); if (!r) return;
      tutuyor = false;
      gonder({ t: "miks", k: r.dataset.mk, v: +r.value / 100, p: r.dataset.p });
    });
    el.addEventListener("click", (e) => {
      const b = e.target.closest("[data-m]"); if (!b || !v) return;
      if (b.dataset.m === "oynat") oynat();
      else if (b.dataset.m === "final") gonder({ t: "final" });
    });
    return {
      goster(yeni) {
        const eski = v;
        v = yeni;
        if (!v) { el.hidden = true; dur(); return; }
        if (eski && eski.muzik !== v.muzik) dur();          // yeni tur: eski önizleme durur
        el.hidden = false;
        if (!tutuyor) ciz();
        guncelle();
      },
    };
  }
  return { avatar, avHtml, esc, me, saveMe, picker, oda, miks };
})();

// Türkçe / İngilizce (2026-10-29, Güven): sağ üstte bayraklı geçiş; seçim bu cihazda (kio-dil). Sayfalar Türkçe yazılır;
// İngilizce seçilince /kio-dil.js'teki sözlük (Türkçe metin → İngilizce) ve kalıplar yüklenir, sayfadaki metinler ve
// sonradan gelenler (MutationObserver) yerinde çevrilir. Türkçeye dönünce asılları geri konur; sayfa yenilenmez (oda kopmaz).
// Sayfa kendi yerini verebilir: <span data-kio-dil></span>; yoksa sağ üstte sabit durur.
KIO.dil = (() => {
  const ls = { get(k) { try { return localStorage.getItem(k); } catch { return null; } },
               set(k, v) { try { localStorage.setItem(k, v); } catch {} } };
  let su = ls.get("kio-dil") === "en" ? "en" : "tr";       // varsayılan Türkçe; İngilizce yalnız bayrakla seçilir
  let sozluk = null, kaliplar = [], yukleme = null, gozcu = null;
  const asil = new Map();                                   // metin düğümü → Türkçe aslı (geri dönmek için)
  const ATTR = ["placeholder", "title", "aria-label"];
  const onbellek = new Map();                               // sık değişen metinler (süre, puan) her seferinde kalıplara girmesin
  function cevir(s) {                                       // Türkçe → İngilizce; bilinmiyorsa null
    const t = s.trim();
    if (!t || !sozluk || !/[A-Za-zÇĞİÖŞÜçğıöşü]/.test(t)) return null;
    let e = onbellek.get(t);
    if (e === undefined) {
      e = sozluk[t];
      if (e == null) for (const [re, f] of kaliplar) {      // işlev null dönerse sıradaki kalıba geçilir
        const m = t.match(re);
        if (m) { const r = typeof f === "function" ? f(...m.slice(1)) : t.replace(re, f); if (r != null) { e = r; break; } }
      }
      if (e === t) e = null;
      if (onbellek.size > 3000) onbellek.clear();
      onbellek.set(t, e ?? null);
    }
    return e == null ? null : s.replace(t, e);
  }
  const STIL = `.kio-dil{display:inline-flex;align-items:center;position:relative;padding:3px;border:3px solid #1B1E3C;border-radius:999px;background:#fff;box-shadow:0 3px 0 #1B1E3C;cursor:pointer;line-height:0;flex:none;vertical-align:middle}
.kio-dil.sabit{position:fixed;top:max(10px,env(safe-area-inset-top));right:10px;z-index:60}
@media (max-width:700px){.kio-dil.sabit{position:relative;top:auto;right:auto;display:flex;width:max-content;margin:0 0 8px auto;z-index:60}}
.kio-dil:active{transform:translateY(2px);box-shadow:0 1px 0 #1B1E3C}
.kio-dil .kd-b{position:relative;z-index:1;width:28px;height:19px;margin:2px 5px;border-radius:5px;overflow:hidden;border:2px solid #1B1E3C;opacity:.45;filter:grayscale(.7);transition:opacity .2s,filter .2s}
.kio-dil .kd-b svg{width:100%;height:100%;display:block}
.kio-dil .kd-top{position:absolute;top:3px;bottom:3px;left:3px;width:calc(50% - 3px);border-radius:999px;background:#FFC83D;transition:transform .25s cubic-bezier(.45,0,.2,1)}
.kio-dil[data-dil=en] .kd-top{transform:translateX(100%)}
.kio-dil[data-dil=tr] .kd-tr,.kio-dil[data-dil=en] .kd-en{opacity:1;filter:none}
@media (prefers-reduced-motion:reduce){.kio-dil .kd-top{transition:none}}
html.kio-dil-bekle body{visibility:hidden}`;
  { const st = document.createElement("style"); st.textContent = STIL; document.head.append(st); }
  const atla = (n) => n && /^(SCRIPT|STYLE|TEXTAREA|CODE)$/.test(n.nodeName) || (n && n.closest && n.closest("[data-cevirme]"));
  function dugum(n) {
    if (n.nodeType === 3) {
      if (atla(n.parentNode)) return;
      const y = cevir(n.data);
      if (y != null) { asil.set(n, n.data); n.data = y; }
    } else if (n.nodeType === 1 && !atla(n)) {
      for (const a of ATTR) {
        const v = n.getAttribute(a), y = v && cevir(v);
        if (y != null) { n.setAttribute(`data-tr-${a}`, v); n.setAttribute(a, y); }
      }
      for (const c of [...n.childNodes]) dugum(c);
    }
  }
  function hepsi() { dugum(document.body); const y = cevir(document.title); if (y != null) { asil.set("title", document.title); document.title = y; } }
  function geriAl() {
    for (const [n, t] of asil) { if (n === "title") document.title = t; else if (n.isConnected) n.data = t; }
    asil.clear();
    for (const a of ATTR) document.querySelectorAll(`[data-tr-${a}]`).forEach(el => { el.setAttribute(a, el.getAttribute(`data-tr-${a}`)); el.removeAttribute(`data-tr-${a}`); });
  }
  function izle(ac) {
    if (gozcu) { gozcu.disconnect(); gozcu = null; }
    if (!ac) return;
    gozcu = new MutationObserver((kayitlar) => {
      for (const k of kayitlar) {
        if (k.type === "childList") k.addedNodes.forEach(dugum);
        else if (k.type === "characterData") dugum(k.target);
        else if (k.type === "attributes" && ATTR.includes(k.attributeName)) {
          const v = k.target.getAttribute(k.attributeName), y = v ? cevir(v) : null;
          if (y != null) { k.target.setAttribute(`data-tr-${k.attributeName}`, v); k.target.setAttribute(k.attributeName, y); }
        }
      }
      for (const n of asil.keys()) if (n !== "title" && !n.isConnected) asil.delete(n);   // silinen düğümler birikmesin
    });
    gozcu.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTR });
  }
  function yukle() {
    if (sozluk) return Promise.resolve();
    return yukleme || (yukleme = new Promise((ok) => {
      const s = document.createElement("script");
      s.src = "/kio-dil.js"; s.onload = s.onerror = () => ok(); document.head.append(s);
      setTimeout(ok, 3000);                                   // yüklenemezse sayfa gizli kalmasın
    }));
  }
  async function uygula() {
    document.documentElement.lang = su;
    dugmeCiz();
    if (su === "en") {
      await yukle();
      if (window.KIO_EN) { sozluk = KIO_EN.sozluk; kaliplar = KIO_EN.kaliplar; }
      hepsi(); izle(true);
    } else { izle(false); geriAl(); }
    document.documentElement.classList.remove("kio-dil-bekle");
    dispatchEvent(new CustomEvent("kio-dil", { detail: su }));
  }
  // bayraklar (çizim burada; emoji bayrak Windows'ta harf olarak görünür)
  const yildiz = (cx, cy, r) => Array.from({ length: 10 }, (_, i) => {
    const a = Math.PI / 5 * i + Math.PI, k = i % 2 ? r * 0.382 : r;   // bir ucu gönderden yana
    return `${(cx + k * Math.cos(a)).toFixed(2)},${(cy + k * Math.sin(a)).toFixed(2)}`;
  }).join(" ");
  const TR_BAYRAK = `<svg viewBox="0 0 30 20" aria-hidden="true"><rect width="30" height="20" fill="#E30A17"/><circle cx="10" cy="10" r="5" fill="#fff"/><circle cx="11.25" cy="10" r="4" fill="#E30A17"/><polygon points="${yildiz(16.6, 10, 2.5)}" fill="#fff"/></svg>`;
  const EN_BAYRAK = `<svg viewBox="0 0 60 40" aria-hidden="true"><clipPath id="kio-gb"><rect width="60" height="40"/></clipPath><g clip-path="url(#kio-gb)"><rect width="60" height="40" fill="#012169"/><path d="M0 0l60 40M60 0L0 40" stroke="#fff" stroke-width="8"/><path d="M0 0l60 40M60 0L0 40" stroke="#C8102E" stroke-width="3"/><path d="M30 0v40M0 20h60" stroke="#fff" stroke-width="12"/><path d="M30 0v40M0 20h60" stroke="#C8102E" stroke-width="7"/></g></svg>`;
  let dugme = null;
  function dugmeCiz() {
    if (!document.body) return;
    if (!dugme) {
      dugme = document.createElement("button");
      dugme.type = "button"; dugme.className = "kio-dil"; dugme.setAttribute("role", "switch"); dugme.setAttribute("data-cevirme", "");
      dugme.innerHTML = `<span class="kd-b kd-tr">${TR_BAYRAK}</span><span class="kd-b kd-en">${EN_BAYRAK}</span><span class="kd-top" aria-hidden="true"></span>`;
      dugme.onclick = () => sec(su === "tr" ? "en" : "tr");
      const yer = document.querySelector("[data-kio-dil]");
      if (yer) yer.append(dugme); else { dugme.classList.add("sabit"); document.body.prepend(dugme); }   // telefonda sayfanın en üstünde, sağda
    }
    dugme.dataset.dil = su;
    dugme.setAttribute("aria-checked", String(su === "en"));
    dugme.setAttribute("aria-label", su === "en" ? "Language: English (switch to Turkish)" : "Dil: Türkçe (İngilizceye geç)");
    dugme.title = su === "en" ? "English · Türkçe'ye geç" : "Türkçe · Switch to English";
  }
  function sec(d) { su = d === "en" ? "en" : "tr"; ls.set("kio-dil", su); return uygula(); }
  if (su === "en") document.documentElement.classList.add("kio-dil-bekle");   // çeviri gelene kadar Türkçe görünmesin (en çok kısa an)
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", uygula); else uygula();
  // sayfa kendi kodunda çevirmek isterse: KIO.dil.t("Türkçe metin")
  return { get su() { return su; }, sec, t: (s) => (su === "en" && cevir(s)) || s, yukle };
})();
