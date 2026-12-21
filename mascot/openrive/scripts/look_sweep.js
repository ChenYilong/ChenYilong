async () => {
  const s = t => new Promise(r => setTimeout(r, t));
  let trusted = 0; const spy = e => { if (e.isTrusted) trusted++; };
  window.addEventListener('mousemove', spy, true);
  await window.load(undefined, 467, 775); await s(800);
  const c = document.getElementById('c'), vm = r.viewModelInstance;
  const W = c.width, H = c.height;
  const pts = [[.5,.32,0,0],[.03,.02,-1,-1],[.5,.02,0,-1],[.96,.02,1,-1],[.03,.36,-1,0],[.96,.36,1,0],[.03,.985,-1,1],[.5,.985,0,1],[.96,.985,1,1]];
  const bad = []; let n = 0;
  for (let k = 0; k < 6; k++) for (const [fx, fy, ex, ey] of (k % 2 ? [...pts].reverse() : pts)) {
    const box = c.getBoundingClientRect(), x = box.left + fx * box.width, y = box.top + fy * box.height;
    for (let i = 0; i < 4; i++) { c.dispatchEvent(new MouseEvent('mousemove', { clientX: x + i % 2, clientY: y, bubbles: true })); await s(80); }
    await s(350); n++;
    const got = [vm.number('lookX').value, vm.number('lookY').value];
    if (got[0] !== ex || got[1] !== ey) bad.push(k + ': ' + [fx, fy] + ' want ' + [ex, ey] + ' got ' + got);
  }
  window.removeEventListener('mousemove', spy, true);
  return { canvas: [W, H], samples: n, trustedMouseEvents: trusted, misses: bad.length, bad };
}
