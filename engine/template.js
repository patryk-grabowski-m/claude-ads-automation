/* Creative template: a creative's spec.js (window.SPEC) + brand (window.BRAND) + product UI captures
   (window.BOXES) -> a 4:5 / 9:16 video.

   Style: calm, continuous camera moves with motion blur between scenes, nothing drifts while
   nothing happens, an ink "curtain" before the end card, then logo -> CTA -> URL.

   Scene modules (spec.scenes[].type):
     hook     headline + up to 4 product cards (notifications, widgets) landing evenly through the scene
     screen   one product screen in a card: crop (view), camera steps, accent marks, clicks, side cards
     cards    1-3 product cards stacked under the headline, one by one, optional accent marks
     summary  grid of cards from the whole product (two-column masonry or explicit rects)
     final    curtain -> logo -> CTA button -> URL
   Every scene except final can have kicker ("01 — Dashboard"), lines (headline, a word in <u> gets an
   accent underline) and size (font size, default 68).
   Times: seconds, "vo:c" (start of voice-over line c), "vo:c.end", "g:N" (Nth eighth note after
   music.drop, needs music.bpm; N may be fractional for syncopated hits, e.g. "g:5.5"; negative = before
   the drop), with an offset: "vo:c+0.4", "g:88-0.15".
   Beat sync: hook and cards take "hits" (one time per card), summary takes "hits" (one per card),
   screen takes "partHits" (one per part) besides steps/marks/clicks with their own "at".
   Frame: the composition is 1080×1350 (4:5). In 9:16 the same band sits 210 px from the top and the
   background fills the whole frame, so one spec renders both formats. */
(function () {
  const SPEC = window.SPEC, BR = window.BRAND || {};
  if (!SPEC) { window.__err = 'No SPEC (spec.js did not load)'; console.error(window.__err); return; }
  const C = Object.assign({ bg: '#F6F1E7', bgEdge: '#ECE5D7', ink: '#0B1B3B', accent: '#C9A46E', screen: '#F3F5F9', onInk: '#FFFFFF' }, BR.colors || {});
  const FONT = `'${BR.font || 'Inter'}', Inter, system-ui, sans-serif`;
  const W = 1080, H = 1350;
  const FMT = new URLSearchParams(location.search).get('fmt') || '4x5';
  const FH = { '9x16': 1920, '4x5': 1350, '1x1': 1080 }[FMT] || 1350;
  const OFFY = FMT === '9x16' ? 210 : FMT === '1x1' ? -135 : 0;
  const M = SPEC.music || null;
  const VO = ((SPEC.vo && SPEC.vo.lines) || []).map(l => Object.assign({}, l, { at: l.at ?? +(l.start + (SPEC.vo.offset || 0)).toFixed(3) }));

  function T(x) {
    if (typeof x === 'number') return x;
    const m = String(x).replace(/\s+/g, '').match(/^(g|vo):(-?\d+\.\d+|[\w-]+?)(\.end)?([+-][\d.]+)?$/);
    if (!m) throw new Error('Bad time expression: ' + x);
    let v;
    if (m[1] === 'g') { if (!M || !M.bpm) throw new Error('"g:" times need music.bpm and music.drop'); v = (M.drop || 0) + +m[2] * 30 / M.bpm; }
    else { const l = VO.find(q => q.id === m[2]); if (!l) throw new Error('No voice-over line: ' + m[2]); v = l.at + (m[3] ? l.dur : 0); }
    return +(v + (m[4] ? +m[4] : 0)).toFixed(3);
  }

  // ------------------------------------------------------------------ helpers
  const f1 = v => (+v).toFixed(1);
  const place = (el, x, y, w, h) => { const s = el.style; s.left = f1(x) + 'px'; s.top = f1(y) + 'px'; if (w !== undefined) s.width = f1(w) + 'px'; if (h !== undefined) s.height = f1(h) + 'px'; };
  const vis = (el, on) => { const d = on ? '' : 'none'; if (el.style.display !== d) el.style.display = d; };
  const fx = (el, o, b) => { el.style.opacity = o.toFixed(3); el.style.filter = b > 0.05 ? `blur(${b.toFixed(2)}px)` : ''; };
  const lr = (a, b, p) => a.map((v, i) => lerp(v, b[i], p));
  const img = file => `<img src="${uiSrc(file)}" style="position:absolute;left:0;top:0;width:100%;height:100%">`;
  const ripple = () => `<div style="position:absolute;left:-46px;top:-46px;width:92px;height:92px;border-radius:50%;border:3px solid ${C.accent}"></div>`;
  const boxOf = c => typeof c === 'string' ? { box: c } : c;

  // ------------------------------------------------------------------ headlines
  const hlHtml = h => `<div class="hl2" style="position:absolute;left:80px;top:${h.kicker ? 86 : 128}px;width:920px;z-index:60;display:none">
      ${h.kicker ? `<div class="ml"><div class="kk">${h.kicker}</div></div>` : ''}
      ${h.lines.map(l => `<div class="ml" style="font-size:${h.size || 68}px"><div class="li">${l.replace(/<u>(.*?)<\/u>/g, '<span class="u">$1<b class="ub"></b></span>')}</div></div>`).join('')}</div>`;
  function hlA(el, h, t) {
    const on = t >= h.tin - 0.05 && (h.tout === undefined || t < h.tout + 0.8);
    vis(el, on); if (!on) return;
    const parts = el._p || (el._p = [...el.querySelectorAll('.ml > div')]);
    parts.forEach((p, i) => {
      const a = P(t, h.tin + i * 0.1, 0.85, E.out5), q = h.tout === undefined ? 0 : P(t, h.tout + i * 0.05, 0.5, E.inOut);
      p.style.transform = `translateY(${((1 - a) * 108 - q * 108).toFixed(2)}%)`;
      const u = p.querySelector('.ub'); if (u) { u.style.transform = `scaleX(${P(t, h.tin + i * 0.1 + 0.5, 0.7, E.inOut).toFixed(4)})`; u.style.opacity = h.tout === undefined ? 1 : (1 - P(t, h.tout + i * 0.05, 0.18)).toFixed(3); }
    });
  }

  // ------------------------------------------------------------------ timeline
  const SC = SPEC.scenes.map(s => Object.assign({}, s, { at: T(s.at) }));
  const END = T(SPEC.end);
  SC.forEach((s, i) => { s.i = i; s.next = i + 1 < SC.length ? SC[i + 1].at : END; s.nextType = i + 1 < SC.length ? SC[i + 1].type : null; });
  const FIN_SC = SC.find(s => s.type === 'final');
  const CUR = FIN_SC ? FIN_SC.at : END;                       // curtain starts rising
  const FIN = FIN_SC ? T(FIN_SC.fin ?? (FIN_SC.at + 1.4)) : END;   // curtain fully closed, then opens on the end card
  const OUT0 = CUR - 0.4;                                     // the scene before the final recedes and fades

  // ------------------------------------------------------------------ modules
  const HOOK_POS = [[126, 470, 2.0], [40, 640, -1.8], [150, 790, 1.4], [60, 950, -2.4]];
  const FR = [60, 400, 960, 860];   // area for a screen under the headline (band coordinates)

  const MOD = {
    hook: {
      html(s) {
        s.cards = (s.cards || []).map((c, k) => {
          const o = boxOf(c), b = B(o.box); let w = o.w || 828, h = w * b.h / b.w;
          if (h > 330) { h = 330; w = h * b.w / b.h; }
          const [x, y, r] = HOOK_POS[k % 4];
          return { b, w, h, x: o.x ?? x + (828 - w) / 2, y: o.y ?? y, r: o.r ?? r };
        });
        const n = s.cards.length, a = s.at + 0.47, z = s.next - 1.6;
        s.hits = (s.hits || s.cards.map((_, k) => n > 1 ? a + (z - a) * k / (n - 1) : a)).map(T);
        return s.cards.map((c, k) => `<div class="cardv hc" style="left:${f1(c.x)}px;top:${f1(c.y)}px;width:${f1(c.w)}px;height:${f1(c.h)}px;z-index:${12 + k}">${img(c.b.file)}</div>`).join('');
      },
      init(s, el) { s.el = [...el.querySelectorAll('.hc')]; },
      update(s, t) {
        s.cards.forEach((c, k) => { const e = s.el[k], h = s.hits[k], on = t >= h - 0.02; vis(e, on); if (!on) return;
          const a = P(t, h - 0.02, 1.2, E.out);
          e.style.opacity = a.toFixed(3);
          e.style.transform = `translateY(${((1 - a) * 60).toFixed(1)}px) rotate(${c.r}deg) scale(${lerp(0.97, 1, a).toFixed(4)})`; });
      },
    },

    screen: {
      html(s) {
        const b = B(s.box), v0 = s.view || [0, 0, b.w, b.h], fr = s.frame || FR;
        const s0 = Math.min(fr[2] / v0[2], fr[3] / v0[3]), cw = v0[2] * s0, ch = v0[3] * s0;
        s.card = [s.x ?? (W / 2 - cw / 2), fr[1], cw, ch];
        s.steps = [{ at: s.at, view: v0 }].concat((s.steps || []).map(q => ({ at: T(q.at), view: q.view })));
        s.steps.forEach(q => { q.view = [q.view[0], q.view[1], q.view[2], q.view[2] * ch / cw]; });   // keep the card's aspect
        s.parts = (s.parts || []).map((n, k) => ({ p: B(n), t0: s.partHits ? T(s.partHits[k]) : s.at + 0.1 + (s.partDelay ?? 0.06) * k }));
        const inner = s.parts.length ? s.parts.map(({ p }) => `<img class="pp" src="${uiSrc(p.file)}" style="position:absolute;left:${p.x}px;top:${p.y}px;width:${p.w}px;height:${p.h}px;opacity:0">`).join('')
          : `<img src="${uiSrc(b.file)}" style="position:absolute;left:0;top:0;width:${b.w}px;height:${b.h}px">`;
        s.marks = (s.marks || []).map(m => Object.assign({}, m, { at: T(m.at), rect: typeof m.rect === 'string' ? (({ x, y, w, h }) => [x, y, w, h])(B(m.rect)) : m.rect }));
        const marks = s.marks.map(m => `<div class="mk" style="position:absolute;left:${m.rect[0]}px;top:${m.rect[1]}px;width:${m.rect[2]}px;height:${m.rect[3]}px;border:${f1(3 / s0)}px solid ${C.accent};border-radius:${f1(12 / s0)}px;background:${C.accent}12;opacity:0"></div>`).join('');
        s.clicks = (s.clicks || []).map(c => Object.assign({}, c, { at: T(c.at) }));
        s.side = (s.cards || []).map(c => { const bb = B(c.box); return Object.assign({ bb, h: c.w * bb.h / bb.w }, c, { at: T(c.at) }); });
        return `<div class="cardv scc" style="left:${f1(s.card[0])}px;top:${f1(s.card[1])}px;width:${f1(cw)}px;height:${f1(ch)}px;background:${C.screen};opacity:0">
            <div class="scr" style="position:absolute;left:0;top:0;width:${b.w}px;height:${b.h}px;transform-origin:0 0">${inner}${marks}</div></div>
          ${s.side.map(c => `<div class="cardv sd" style="left:${c.x}px;top:${c.y}px;width:${c.w}px;height:${f1(c.h)}px;z-index:3;opacity:0">${img(c.bb.file)}</div>`).join('')}
          ${s.clicks.map(() => `<div class="rp" style="position:absolute;left:0;top:0;width:0;height:0;opacity:0;z-index:6">${ripple()}</div>`).join('')}
          ${s.clicks.length ? `<div class="cu" style="position:absolute;left:0;top:0;width:0;height:0;z-index:7;opacity:0">${KIT.cursor()}</div>` : ''}`;
      },
      init(s, el) { Object.assign(s, { cc: el.querySelector('.scc'), scr: el.querySelector('.scr'), pp: [...el.querySelectorAll('.pp')], mk: [...el.querySelectorAll('.mk')], sd: [...el.querySelectorAll('.sd')], rp: [...el.querySelectorAll('.rp')], cu: el.querySelector('.cu') }); },
      viewAt(s, t) {   // camera steps: a quick move on the beat, then the picture holds still
        let v = s.steps[0].view;
        for (let k = 1; k < s.steps.length; k++) { const p = P(t, s.steps[k].at - 0.35, 0.7, E.inOut5); if (p > 0) v = lr(v, s.steps[k].view, p); }
        return v;
      },
      update(s, t) {
        const a = P(t, s.at - 0.1, 0.7, E.out5);
        s.cc.style.opacity = P(t, s.at - 0.3, 0.45, E.sine).toFixed(3);
        s.cc.style.transform = `translateY(${((1 - a) * 30).toFixed(1)}px)`;
        const v = this.viewAt(s, t), k = s.card[2] / v[2];
        s.scr.style.transform = `translate(${f1(-v[0] * k)}px,${f1(-v[1] * k)}px) scale(${k.toFixed(5)})`;
        s.parts.forEach(({ t0 }, i) => { const p = P(t, t0, 0.8, E.out5), e = s.pp[i]; e.style.opacity = p.toFixed(3); e.style.transform = `translateY(${((1 - p) * 30).toFixed(1)}px)`; });
        s.marks.forEach((m, i) => { s.mk[i].style.opacity = (0.95 * P(t, m.at, 0.45, E.sine)).toFixed(3); });
        s.side.forEach((c, i) => { const p = P(t, c.at, 0.9, E.out5); s.sd[i].style.opacity = p.toFixed(3); s.sd[i].style.transform = `translateY(${((1 - p) * 34).toFixed(1)}px)`; });
        const toBand = (x, y) => [s.card[0] + (x - v[0]) * k, s.card[1] + (y - v[1]) * k];
        let cur = null;
        s.clicks.forEach((c, i) => {
          const [px, py] = toBand(c.x, c.y), rp = P(t, c.at, 0.8, E.out);
          S(s.rp[i], { x: px, y: py, s: 0.35 + rp * 0.9, o: t >= c.at && rp < 1 ? (1 - rp) * 0.9 : 0 });
          if (t >= c.at - 0.96 && (!cur || c.at > cur.c.at)) cur = { c, px, py };
        });
        if (s.cu) {
          if (cur) { const { c, px, py } = cur, mv = P(t, c.at - 0.86, 0.75, E.inOut), press = Math.exp(-Math.pow((t - c.at) / 0.07, 2));
            const prev = s.clicks[s.clicks.indexOf(c) - 1], from = prev ? toBand(prev.x, prev.y) : [960, 1250];
            S(s.cu, { x: lerp(from[0], px + 8, mv), y: lerp(from[1], py + 10, mv) - Math.sin(mv * Math.PI) * 40, s: 1.45 - 0.2 * press,
              o: P(t, s.clicks[0].at - 0.96, 0.3) * (1 - P(t, s.clicks[s.clicks.length - 1].at + 0.54, 0.35)) }); }
          else S(s.cu, { o: 0 });
        }
      },
    },

    cards: {
      html(s) {   // 1-3 cards stacked in the screen area, each one lands on its own beat
        const items = (s.cards || []).map(boxOf).map(o => Object.assign({ b: B(o.box) }, o));
        const gap = 26, w0 = s.width || 860;
        let hs = items.map(it => (it.w || w0) * it.b.h / it.b.w);
        const k = Math.min(1, (FR[3] - gap * (items.length - 1)) / hs.reduce((a, b) => a + b, 0));
        let y = FR[1];
        s.lay = items.map((it, i) => { const w = (it.w || w0) * k, h = hs[i] * k, r = [W / 2 - w / 2, y, w, h]; y += h + gap; return r; });
        const n = items.length, a = s.at + 0.2, z = Math.min(s.next - 1.2, s.at + 0.6 * n + 0.2);
        s.hits = (s.hits || items.map((_, i) => n > 1 ? a + (z - a) * i / (n - 1) : a)).map(T);
        s.marks = (s.marks || []).map(m => ({ card: m.card, at: T(m.at) }));
        return items.map((it, i) => `<div class="cardv cd" style="left:${f1(s.lay[i][0])}px;top:${f1(s.lay[i][1])}px;width:${f1(s.lay[i][2])}px;height:${f1(s.lay[i][3])}px;opacity:0">${img(it.b.file)}</div>`).join('')
          + s.marks.map(m => { const r = s.lay[m.card]; return `<div class="cm" style="position:absolute;left:${f1(r[0] - 8)}px;top:${f1(r[1] - 8)}px;width:${f1(r[2] + 16)}px;height:${f1(r[3] + 16)}px;border:3px solid ${C.accent};border-radius:24px;opacity:0;z-index:4"></div>`; }).join('');
      },
      init(s, el) { s.cd = [...el.querySelectorAll('.cd')]; s.cm = [...el.querySelectorAll('.cm')]; },
      update(s, t) {
        s.cd.forEach((e, i) => { const p = P(t, s.hits[i], 0.9, E.out5); e.style.opacity = P(t, s.hits[i] - 0.1, 0.5, E.sine).toFixed(3); e.style.transform = `translateY(${((1 - p) * 40).toFixed(1)}px)`; });
        s.marks.forEach((m, i) => { s.cm[i].style.opacity = (0.95 * P(t, m.at, 0.45, E.sine)).toFixed(3); });
      },
    },

    summary: {
      html(s) {   // two-column masonry: each card goes to the shorter column, everything fits under the headline
        const items = (s.cards || []).map(n => ({ n, w: B(n).w, h: B(n).h }));
        const top = s.top ?? 380, gap = 18, cw = (960 - gap) / 2, colY = [top, top];
        const lay = items.map(it => { const c = colY[0] <= colY[1] ? 0 : 1, h = cw * it.h / it.w, r = [60 + c * (cw + gap), colY[c], cw, h]; colY[c] += h + gap; return r; });
        const maxY = Math.max(...colY) - gap, k = Math.min(1, (1250 - top) / (maxY - top));
        s.lay = s.rects ? s.rects.map((r, i) => r.length > 3 ? r : [r[0], r[1], r[2], r[2] * items[i].h / items[i].w])   // own layout: [x, y, w(, h)]
          : lay.map(([x, y, w, h]) => [540 + (x - 540) * k, top + (y - top) * k, w * k, h * k]);
        s.t0 = s.hits ? s.hits.map(T) : items.map((_, i) => s.at - 0.24 + 0.12 * (i % 3));
        s.d = s.lay.map(([x]) => x < 540 ? -90 : 90);
        return items.map(it => `<div class="cardv bc" style="opacity:0">${img(B(it.n).file)}</div>`).join('');
      },
      init(s, el) { s.bc = [...el.querySelectorAll('.bc')]; },
      update(s, t) {
        s.lay.forEach((z, i) => { const el = s.bc[i], a = P(t, s.t0[i], 0.95, E.out5);
          place(el, z[0] + s.d[i] * (1 - a), z[1], z[2], z[3]); el.style.opacity = P(t, s.t0[i], 0.7, E.sine).toFixed(3); });
      },
    },
  };

  // ------------------------------------------------------------------ final: curtain -> logo -> CTA -> URL
  const LOGO_T = FIN_SC ? Math.max(FIN + 0.1, FIN_SC.logo !== undefined ? T(FIN_SC.logo) : FIN + 0.15) : END;
  const CTA = FIN_SC ? (FIN_SC.cta || '') : '', URL_TXT = FIN_SC ? (FIN_SC.url || BR.url || '') : '';
  const LOGO_W = BR.logoWidth || 620, LOGO_Y = FIN_SC && FIN_SC.logoY || 560;
  const NB = 5, BW = W / NB, CUR_DEL = [0.16, 0.08, 0, 0.08, 0.16];
  const logoHtml = BR.logo
    ? `<img class="lgi" src="${BR.logo}" style="position:absolute;left:${W / 2 - LOGO_W / 2}px;top:0;width:${LOGO_W}px;transform-origin:50% 50%">`
    : `<div class="lgi" style="position:absolute;left:0;width:${W}px;top:-60px;text-align:center;font:600 104px ${FONT};letter-spacing:-.03em;color:${C.ink}">${BR.name || ''}</div>`;

  // ------------------------------------------------------------------ scene headlines
  const HL = [];
  SC.forEach(s => { if (!s.lines) return;
    HL.push({ kicker: s.kicker, lines: s.lines, size: s.size, tin: s.i === 0 ? 0.06 : s.at + (s.type === 'summary' ? 0.12 : 0.24), tout: s.nextType === 'final' ? CUR - 0.45 : s.next - 0.36 }); });

  // ================================================================== scene
  Studio.scene('main', {
    build(ctx) {
      const bg = `background:radial-gradient(115% 75% at 50% 42%, ${C.bg} 0%, ${C.bg} 45%, ${C.bgEdge} 100%)`;
      const panels = SC.filter(s => MOD[s.type]).map(s => `<div class="pn" data-i="${s.i}" style="position:absolute;inset:0;z-index:${20 + s.i};display:none">${MOD[s.type].html(s)}</div>`).join('');
      ctx.root.innerHTML = `<div style="position:absolute;inset:0;${bg}"></div><div class="endbg" style="position:absolute;inset:0;${bg};z-index:70;display:none"></div>
        <div class="fr" style="position:absolute;left:0;top:${OFFY}px;width:${W}px;height:${H}px">
          ${panels}
          ${HL.map(hlHtml).join('')}
          <div class="endg" style="position:absolute;inset:0;z-index:90;display:none">
            <div class="lg" style="position:absolute;left:0;top:${LOGO_Y}px;width:${W}px;height:0">${logoHtml}</div>
            ${BR.tagline ? `<div class="tg" style="position:absolute;left:0;top:${LOGO_Y + 110}px;width:${W}px;text-align:center;font:500 34px ${FONT};color:${C.ink};opacity:0">${BR.tagline}</div>` : ''}
            ${CTA ? `<div class="cta" style="position:absolute;left:540px;top:${LOGO_Y + 230}px;width:0;height:0;opacity:0"><div style="position:absolute;transform:translate(-50%,-50%);display:flex;align-items:center;gap:14px;height:96px;padding:0 46px;border-radius:48px;background:${C.ink};color:${C.onInk};font:600 38px ${FONT};letter-spacing:-.01em;white-space:nowrap;box-shadow:0 22px 50px rgba(0,0,0,.18)">${CTA}${KIT.icon('arrow', 36, C.onInk, 2.4)}</div></div>` : ''}
            ${URL_TXT ? `<div class="url" style="position:absolute;left:540px;top:${LOGO_Y + 336}px;width:0;height:0;opacity:0"><div style="position:absolute;transform:translate(-50%,-50%);font:500 30px ${FONT};letter-spacing:-.01em;color:${C.ink};opacity:.75;white-space:nowrap">${URL_TXT}</div></div>` : ''}
          </div>
        </div>
        ${FIN_SC ? Array.from({ length: NB }, (_, i) => `<div class="cb" style="position:absolute;left:${f1(i * BW - 1)}px;top:0;width:${f1(BW + 2)}px;height:${FH}px;background:${C.ink};z-index:95;display:none"></div>`).join('') : ''}`;
      const q = s => ctx.root.querySelector(s), qa = s => [...ctx.root.querySelectorAll(s)];
      ctx.pn = qa('.pn').map(el => { const s = SC[+el.dataset.i]; MOD[s.type].init(s, el); return { el, s }; });
      Object.assign(ctx, { hl: qa('.hl2'), endbg: q('.endbg'), endg: q('.endg'), lgi: q('.lgi'), tg: q('.tg'), cta: q('.cta'), url: q('.url'), cb: qa('.cb') });
    },

    update(t, ctx) {
      // scene panels: horizontal camera push in and out (fastest at the cut), with motion blur
      ctx.pn.forEach(({ el, s }) => {
        const first = s.i === 0, toFinal = s.nextType === 'final';
        const on = t >= (first ? 0 : s.at - 0.55) && t < (toFinal ? FIN + 0.05 : s.next + 0.55);
        vis(el, on); if (!on) return;
        const pin = first ? 1 : P(t, s.at - 0.5, 1.0, E.inOut5), pout = toFinal ? 0 : P(t, s.next - 0.5, 1.0, E.inOut5);
        const blur = 16 * (Math.pow(Math.sin(Math.PI * (first ? 0 : pin)), 2) + Math.pow(Math.sin(Math.PI * pout), 2));
        const bo = toFinal ? P(t, OUT0, 0.8, E.inOut) : 0;   // before the final the scene recedes and fades
        el.style.transformOrigin = '540px 790px';
        el.style.transform = `translateX(${f1(W * (1 - pin) - W * pout)}px)` + (bo > 0 ? ` scale(${(1 - 0.06 * bo).toFixed(4)})` : '');
        fx(el, 1 - bo, Math.max(blur, 10 * bo));
        MOD[s.type].update(s, t);
      });
      HL.forEach((h, i) => hlA(ctx.hl[i], h, t));
      if (!FIN_SC) return;
      // curtain: ink columns rise from the bottom, then lift away and reveal the end card
      ctx.cb.forEach((el, i) => {
        const up = P(t, CUR + CUR_DEL[i], FIN - CUR - CUR_DEL[i], E.inOut), off = P(t, FIN + CUR_DEL[i] * 0.6, 0.75, E.inOut5);
        const on = t >= CUR + CUR_DEL[i] && off < 1; vis(el, on); if (!on) return;
        el.style.transform = `translateY(${f1(FH * (1 - up) - FH * off)}px)`;
      });
      vis(ctx.endbg, t >= FIN - 0.1); vis(ctx.endg, t >= FIN - 0.1);
      if (t < FIN - 0.1) return;
      const l = P(t, LOGO_T - 0.2, 0.9, E.out5);
      ctx.lgi.style.opacity = P(t, LOGO_T - 0.2, 0.5, E.sine).toFixed(3);
      ctx.lgi.style.transform = `translateY(calc(-50% + ${((1 - l) * 24).toFixed(1)}px)) scale(${lerp(0.94, 1, l).toFixed(4)})`;
      if (ctx.tg) { ctx.tg.style.opacity = P(t, LOGO_T + 0.1, 0.5, E.sine).toFixed(3); ctx.tg.style.transform = `translateY(${((1 - P(t, LOGO_T + 0.1, 0.8, E.out5)) * 14).toFixed(1)}px)`; }
      if (ctx.cta) S(ctx.cta, { y: (1 - P(t, LOGO_T + 0.3, 0.8, E.out5)) * 18, o: P(t, LOGO_T + 0.3, 0.45, E.sine) });
      if (ctx.url) S(ctx.url, { y: (1 - P(t, LOGO_T + 0.55, 0.8, E.out5)) * 14, o: P(t, LOGO_T + 0.55, 0.5, E.sine) });
    },
  });

  // ================================================================== spot
  const MIX = { offset: 0, fadeIn: 0.4, duck: 0.65, voGain: 0.7, masterFadeIn: 0.6, deess: true, voNorm: 'lufs', voNormAmt: 0.5 };
  window.SPOTS = window.SPOTS || {};
  window.SPOTS.main = {
    id: SPEC.id || 'creative', title: SPEC.title || SPEC.id,
    music: M ? Object.assign({}, MIX, { file: M.file, bpm: M.bpm, edit: M.edit, offset: M.offset || 0 }, M.mix || {}) : Object.assign({}, MIX, (SPEC.mix || {})),
    end: END,
    scenes: [{ id: 'main', at: 0 }],
    vo: VO.map(l => ({ id: l.id, at: l.at, file: SPEC.vo.file, start: l.start, dur: l.dur, text: l.text })),
  };
})();
