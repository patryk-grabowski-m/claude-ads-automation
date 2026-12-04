/* Preview (scrub / play with audio) or render mode (?render=1, driven by tools/render.py). */
(async function () {
  try {
    const fmt = Q.get('fmt') || '4x5';
    const render = Q.get('render') === '1';
    const spot = (window.SPOTS || {}).main;
    if (!spot) throw new Error(window.__err || 'The template did not register a spot (check spec.js)');
    const fam = (window.BRAND && BRAND.font) || 'Inter';
    await Promise.all([500, 600].map(w => document.fonts.load(`${w} 60px '${fam}'`, 'AaĄąÉéŁłÜü').catch(() => {})));
    await document.fonts.ready;
    const srcs = Object.values(window.BOXES || {}).map(b => uiSrc(b.file)).concat(window.BRAND && BRAND.logo ? [BRAND.logo] : []);
    await Promise.all(srcs.map(s => new Promise(r => { const i = new Image(); i.onload = i.onerror = r; i.src = s; })));
    Studio.load(spot, fmt);
    await Promise.all([...document.querySelectorAll('#stage img')].map(i => i.decode().catch(() => {})));
    window.__meta = Studio.meta();
    window.__ready = true;
    if (render) return;

    // ---------------------------------------------------------------- preview
    document.body.classList.add('preview');
    const stage = document.getElementById('stage'), vp = document.getElementById('viewport');
    const scrub = document.getElementById('scrub'), timeEl = document.getElementById('time');
    const playBtn = document.getElementById('play'), audio = document.getElementById('audio'), fmtSel = document.getElementById('fmtSel');
    fmtSel.value = fmt;
    fmtSel.onchange = () => { Q.set('fmt', fmtSel.value); location.search = Q.toString(); };
    if (Q.get('audio')) audio.src = Q.get('audio');
    function fit() {
      const k = Math.min(vp.clientWidth / Studio.F.W, vp.clientHeight / Studio.F.H);
      stage.style.transform = `scale(${k})`;
      stage.style.left = (vp.clientWidth - Studio.F.W * k) / 2 + 'px';
      stage.style.top = (vp.clientHeight - Studio.F.H * k) / 2 + 'px';
    }
    addEventListener('resize', fit); fit();
    let playing = false, t0 = 0, wall0 = 0, t = +(Q.get('t') || 0);
    const show = () => { Studio.seek(t); scrub.value = Math.round((t / Studio.duration) * 1000); timeEl.textContent = t.toFixed(2) + ' s'; };
    function loop() {
      if (!playing) return;
      t = audio.src && audio.readyState >= 2 && !audio.paused ? audio.currentTime : t0 + (performance.now() - wall0) / 1000;
      if (t >= Studio.duration) { t = Studio.duration; playing = false; playBtn.textContent = '▶ Play'; audio.pause(); }
      show(); requestAnimationFrame(loop);
    }
    playBtn.onclick = () => {
      playing = !playing; playBtn.textContent = playing ? '❚❚ Pause' : '▶ Play';
      if (playing) { if (t >= Studio.duration - 0.05) t = 0; t0 = t; wall0 = performance.now(); if (audio.src) { audio.currentTime = t; audio.play().catch(() => {}); } loop(); }
      else audio.pause();
    };
    scrub.oninput = () => { t = (scrub.value / 1000) * Studio.duration; t0 = t; wall0 = performance.now(); if (audio.src) audio.currentTime = t; show(); };
    addEventListener('keydown', e => { if (e.code === 'Space') { e.preventDefault(); playBtn.click(); } });
    show();
  } catch (e) { window.__err = String(e && e.message || e); console.error(e); }
})();
