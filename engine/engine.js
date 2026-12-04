/* Animation engine. Every frame is a pure function of time t, so renders are deterministic.
   A composition registers scenes with Studio.scene(id, {build, update}); a spot lists the scenes,
   the music and the voice-over lines. Rendering seeks frame by frame (tools/render.py). */
(function (G) {
  const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v);
  const lerp = (a, b, t) => a + (b - a) * t;
  const E = {
    lin: t => t,
    out: t => 1 - Math.pow(1 - t, 3),
    out5: t => 1 - Math.pow(1 - t, 5),
    in: t => t * t * t,
    inOut: t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
    inOut5: t => (t < 0.5 ? 16 * Math.pow(t, 5) : 1 - Math.pow(-2 * t + 2, 5) / 2),
    sine: t => -(Math.cos(Math.PI * t) - 1) / 2,
  };
  /** progress 0..1 of an animation that starts at a and lasts d seconds */
  const P = (t, a, d, e) => (e || E.out)(clamp((t - a) / d));

  const TK = ['x', 'y', 's', 'r'];
  /** set transform / opacity / blur of an element */
  function S(el, p) {
    if (!el) return;
    const st = el.style;
    if (TK.some(k => p[k] !== undefined)) {
      let tr = `translate3d(${(p.x || 0).toFixed(2)}px,${(p.y || 0).toFixed(2)}px,0)`;
      if (p.r) tr += ` rotate(${p.r.toFixed(3)}deg)`;
      const s = p.s === undefined ? 1 : p.s;
      if (s !== 1) tr += ` scale(${s.toFixed(4)})`;
      st.transform = tr;
    }
    if (p.o !== undefined) st.opacity = clamp(p.o).toFixed(3);
    if (p.blur !== undefined) st.filter = p.blur > 0.05 ? `blur(${p.blur.toFixed(2)}px)` : '';
  }

  /** product UI captures (workspace ui/boxes.js -> window.BOXES, images in window.UI_BASE) */
  const B = n => { const b = (G.BOXES || {})[n]; if (!b) throw new Error('Unknown UI capture: ' + n + ' (see ui/boxes.js)'); return b; };
  const uiSrc = file => (G.UI_BASE || 'ui/') + file;

  const FORMATS = {
    '9x16': { W: 1080, H: 1920 },
    '4x5': { W: 1080, H: 1350 },
    '1x1': { W: 1080, H: 1080 },
  };

  const Studio = {
    scenes: {}, items: [], duration: 0, FORMATS,
    scene(id, def) { this.scenes[id] = def; },
    load(spot, fmt) {
      const F = (this.F = Object.assign({ fmt }, FORMATS[fmt] || FORMATS['4x5']));
      const stage = document.getElementById('stage');
      Object.assign(stage.style, { width: F.W + 'px', height: F.H + 'px' });
      stage.innerHTML = '';
      this.spot = spot; this.items = [];
      this.vo = (spot.vo || []).map(v => ({ id: v.id, t: v.at, file: v.file, start: v.start, dur: v.dur, text: v.text || '' }));
      spot.scenes.forEach((sc, idx) => {
        const def = this.scenes[sc.id];
        if (!def) throw new Error('Unknown scene: ' + sc.id);
        const next = idx + 1 < spot.scenes.length ? spot.scenes[idx + 1].at : spot.end;
        const root = document.createElement('div');
        root.className = 'scene';
        root.style.zIndex = idx + 1;
        stage.appendChild(root);
        const ctx = { root, F, dur: next - sc.at, idx, last: idx === spot.scenes.length - 1 };
        def.build(ctx);
        this.items.push({ def, ctx, start: sc.at, dur: next - sc.at });
      });
      this.duration = spot.end;
      const grain = document.createElement('div'); grain.className = 'grain'; stage.appendChild(grain); this.grain = grain;
      this.seek(0);
    },
    async seekAsync(t) { this.seek(t); },
    seek(t) {
      for (const it of this.items) {
        const lt = t - it.start;
        const vis = lt >= 0 && (lt < it.dur || it.ctx.last);
        if (it._vis !== vis) { it.ctx.root.style.display = vis ? 'block' : 'none'; it._vis = vis; }
        if (vis) it.def.update(t, it.ctx);
      }
      const f = Math.floor(t * 30);
      this.grain.style.backgroundPosition = `${(f * 137) % 512}px ${(f * 251) % 512}px`;
    },
    meta() {
      return {
        spot: this.spot.id, duration: +this.duration.toFixed(3), W: this.F.W, H: this.F.H, music: this.spot.music || null,
        vo: this.vo.filter(v => v.file).map(v => ({ id: v.id, t: v.t, file: v.file, start: v.start, dur: v.dur, text: v.text })),
      };
    },
  };

  Object.assign(G, { Studio, E, P, S, clamp, lerp, B, uiSrc });
})(window);
