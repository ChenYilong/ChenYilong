async () => {
  const W = 467, H = 775;  // half of 934x1549
  const sleep = t => new Promise(r => setTimeout(r, t));
  const frame = () => new Promise(requestAnimationFrame);
  const info = await window.load(undefined, W, H);
  const c = document.getElementById('c');
  const g = document.createElement('canvas'); g.width = W; g.height = H;
  const x2 = g.getContext('2d', { willReadFrequently: true });
  const snap = () => { x2.clearRect(0, 0, W, H); x2.drawImage(c, 0, 0); };
  const px = (x, y) => { snap(); return [...x2.getImageData(x, y, 1, 1).data]; };
  const png = () => c.toDataURL('image/png').split(',')[1];
  const out = { runtime: '@rive-app/canvas-single@2.61.0', contents: info.contents, props: info.props, corner: {}, shots: {} };
  let at = 0;
  for (const t of [50, 400, 2000]) { await sleep(t - at); at = t; await frame(); out.corner[t] = px(3, 3);
    if (t === 400) out.shots['load-400ms'] = png(); }
  const vm = r.viewModelInstance;
  out.shots.still = png();
  const eyeRed = () => px(127, 262)[0];
  const browTop = () => { snap(); const d = x2.getImageData(130, 150, 1, 70).data;
    for (let i = 0; i < 70; i++) if (d[i * 4] < 80) return 150 + i; return null; };
  const darkInEyes = () => { snap(); let n = 0; for (const cx of [127, 340]) { const d = x2.getImageData(cx - 34, 215, 68, 68).data;
    for (let i = 0; i < d.length; i += 4) if (d[i] < 40 && d[i + 1] < 40) n++; } return n; };
  const mouthBottom = () => { snap(); const d = x2.getImageData(195, 320, 87, 45).data;
    for (let y = 44; y >= 0; y--) for (let x = 0; x < 87; x++) { const i = (y * 87 + x) * 4; if (d[i] < 50 && d[i + 1] < 50) return 320 + y; } return 0; };
  const watch = async (ms) => { const s = { brow: new Set(), mouth: new Set(), pairs: {}, mouthChanges: 0, blinks: 0 }; let shut = false, last = null;
    const end = performance.now() + ms;
    while (performance.now() < end) { await frame();
      const e = eyeRed() > 120; if (e && !shut) s.blinks++; shut = e;
      const m = String(mouthBottom()); if (last !== null && m !== last) s.mouthChanges++; last = m;
      const bt = browTop(); s.brow.add(bt); s.mouth.add(m); (s.pairs[m] ||= []).push(bt); }
    return { blinks: s.blinks, mouthChanges: s.mouthChanges, brow: [...s.brow].sort(), mouthBottoms: [...s.mouth].sort(), browAtMouth: Object.fromEntries(Object.entries(s.pairs).map(([k, v]) => [k, [Math.min(...v), Math.max(...v)]])) }; };
  out.idle16s = await watch(16500);
  vm.trigger('talk').trigger(); out.talk = await watch(1800);
  vm.boolean('talking').value = true; out.talkingOn = await watch(3300);
  let top = 999; for (let i = 0; i < 200; i++) { await frame(); const b = browTop(), m = mouthBottom();
    if (m >= 349 && b < top) { top = b; out.shots.open = png(); }
    if (m >= 338 && m <= 343 && !out.shots.half) out.shots.half = png(); }
  vm.boolean('talking').value = false; await sleep(200); out.talkingOff = await watch(600);
  out.blinkTrigger10 = []; let minDark = 1e9;
  for (let i = 0; i < 10; i++) { await sleep(500 + i * 130); vm.trigger('blink').trigger(); let shut = false; const end = performance.now() + 400;
    while (performance.now() < end) { await frame(); if (eyeRed() > 120) shut = true;
      const d = darkInEyes(); if (d < minDark) { minDark = d; out.shots.closed = png(); } }
    out.blinkTrigger10.push(shut); }
  out.closedFrameDarkPixels = minDark;
  const glint = () => { snap(); const d = x2.getImageData(98, 219, 60, 60).data; let sx = 0, sy = 0, n = 0;
    for (let y = 0; y < 60; y++) for (let x = 0; x < 60; x++) { const i = (y * 60 + x) * 4;
      if (d[i] > 110 && d[i + 2] > 110 && d[i] - d[i + 2] < 15) { sx += x; sy += y; n++; } }
    return n ? [Math.round(sx / n), Math.round(sy / n)] : null; };
  out.look = [];
  for (const [x, y] of [[233, 249], [15, 15], [233, 15], [450, 15], [15, 280], [450, 280], [15, 765], [233, 765], [450, 765]]) {
    for (let i = 0; i < 4; i++) { c.dispatchEvent(new MouseEvent('mousemove', { clientX: x + i % 2, clientY: y, bubbles: true })); await sleep(80); }
    await sleep(350); await frame();
    out.look.push(x + ',' + y + ' -> ' + vm.number('lookX').value + '/' + vm.number('lookY').value + ' glint ' + glint());
    if (x === 15 && y === 15) out.shots['look-up-left'] = png();
    if (x === 450 && y === 765) out.shots['look-down-right'] = png(); }
  return out;
}
