/* Small visual helpers: line icons and a mouse cursor. */
(function (G) {
  const I = {
    arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    calendar: '<path d="M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM16 2v4M8 2v4M3 10h18"/>',
    bell: '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0"/>',
    mail: '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m3.5 6.5 8.5 6.5 8.5-6.5"/>',
    star: '<path d="M12 2.8l2.8 5.9 6.4.8-4.7 4.4 1.2 6.4L12 17.2l-5.7 3.1 1.2-6.4L2.8 9.5l6.4-.8z"/>',
  };
  const icon = (n, size = 48, color = 'currentColor', sw = 1.6) =>
    `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round" style="display:block;flex:none">${I[n] || ''}</svg>`;
  const cursor = () => `<div class="cursor"><svg width="40" height="48" viewBox="0 0 22 26"><path d="M2 1.5v19.2l5-4.6 3.6 8 3.4-1.5-3.6-7.9h6.9z" fill="#111925" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg></div>`;
  G.KIT = { I, icon, cursor };
})(window);
