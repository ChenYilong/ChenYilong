async () => {
  const s = t => new Promise(r => setTimeout(r, t)), f = () => new Promise(requestAnimationFrame);
  await window.load(undefined, 467, 775); await s(600);
  const c = document.getElementById('c'), g = document.createElement('canvas'); g.width = 467; g.height = 775;
  const x = g.getContext('2d', { willReadFrequently: true }); const out = [];
  for (let i = 0; i < 30; i++) {
    await s(500 + (i % 10) * 130); r.viewModelInstance.trigger('blink').trigger();
    let shut = false, frames = 0; const end = performance.now() + 400;
    while (performance.now() < end) { await f(); frames++; x.clearRect(0, 0, 467, 775); x.drawImage(c, 0, 0); if (x.getImageData(127, 262, 1, 1).data[0] > 120) shut = true; }
    out.push([shut, frames]);
  }
  return { hits: out.filter(o => o[0]).length, of: out.length, misses: out.map((o, i) => o[0] ? null : [i, o[1] + ' frames']).filter(Boolean) };
}
