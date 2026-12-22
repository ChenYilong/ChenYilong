// Official runtime regression for an outfit swap: node scripts/outfit_test.js <rive.js> <outdir> [case ...]
// Old and new .riv get the same fixed 60 fps steps and inputs in headless Chrome;
// any pixel that differs outside the repainted clothing is a failure.
const fs = require('fs'), os = require('os'), path = require('path'), { spawn } = require('child_process');
const [riveJs, outDir, ...only] = process.argv.slice(2);
const b64 = p => fs.readFileSync(p).toString('base64');
const CASES = {
  mascot: { old: 'mascot-openrive.riv', new: 'mascot-openrive.v6.riv', oldBody: 'layers/body.png', w: 588, h: 900 },
  mascot_blue: { old: 'mascot_blue-openrive.v6.riv', new: 'mascot_blue-openrive.v7.riv', oldBody: 'layers-mascot_blue-v5/body.png', w: 467, h: 775 },
  mascot_blue_navy: { old: 'mascot_blue-openrive.v7.riv', new: 'mascot_blue-openrive.v8.riv', oldBody: 'layers-denim/mascot_blue/body.png', newBody: 'layers-navy/mascot_blue/body.png', w: 467, h: 775 },
};

async function inPage(c, name) {
  const bytes = s => Uint8Array.from(atob(s), x => x.charCodeAt(0));
  const R = await new Promise(res => rive.RuntimeLoader.getInstance(res));
  const img = async s => createImageBitmap(new Blob([bytes(s)], { type: 'image/png' }), { premultiplyAlpha: 'none' });
  const { w, h } = c;
  // mask of repainted pixels, at canvas size, grown by 2 px for resampling
  const g = new OffscreenCanvas(w, h).getContext('2d', { willReadFrequently: true });
  const full = async s => { const b = await img(s), k = new OffscreenCanvas(b.width, b.height).getContext('2d');
    k.drawImage(b, 0, 0); return k.getImageData(0, 0, b.width, b.height); };
  const a0 = await full(c.oldBodyData), a1 = await full(c.newBodyData);
  const W = a0.width, H = a0.height, scale = Math.min(w / W, h / H), ox = (w - W * scale) / 2, oy = (h - H * scale) / 2;
  const mask = new Uint8Array(w * h);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = (y * W + x) * 4;
    if (a0.data[i] !== a1.data[i] || a0.data[i + 1] !== a1.data[i + 1] || a0.data[i + 2] !== a1.data[i + 2]) {
      const cx = Math.floor(ox + x * scale), cy = Math.floor(oy + y * scale);
      for (let j = -2; j <= 2; j++) for (let k = -2; k <= 2; k++) { const u = cx + k, v = cy + j; if (u >= 0 && v >= 0 && u < w && v < h) mask[v * w + u] = 1; } } }

  const open = async data => {
    const canvas = document.createElement('canvas'); canvas.width = w; canvas.height = h; document.body.appendChild(canvas);
    const file = await R.load(bytes(data));
    const artboards = []; for (let i = 0; i < file.artboardCount(); i++) artboards.push(file.artboardByIndex(i).name);
    const ab = file.artboardByName('mascot');
    const sm = new R.StateMachineInstance(ab.stateMachineByName('State Machine 1'), ab);
    const vm = file.defaultArtboardViewModel(ab).defaultInstance();
    ab.bindViewModelInstance(vm); sm.bindViewModelInstance(vm);
    const renderer = R.makeRenderer(canvas);
    const x2 = new OffscreenCanvas(w, h).getContext('2d', { willReadFrequently: true });
    const step = dt => new Promise(done => R.requestAnimationFrame(() => {
      sm.advance(dt); ab.advance(dt); renderer.clear(); renderer.save();
      renderer.align(R.Fit.contain, R.Alignment.center, { minX: 0, minY: 0, maxX: w, maxY: h }, ab.bounds);
      ab.draw(renderer); renderer.restore(); R.resolveAnimationFrame(); done(); }));
    const pixels = () => { x2.clearRect(0, 0, w, h); x2.drawImage(canvas, 0, 0); return x2.getImageData(0, 0, w, h).data; };
    return { canvas, sm, vm, ab, step, pixels, artboards, W: ab.bounds.maxX, H: ab.bounds.maxY };
  };
  const o = await open(c.oldData), n = await open(c.newData);
  await new Promise(r => setTimeout(r, 1500)); // embedded images decode asynchronously
  await o.step(0); await n.step(0);

  const out = { runtime: '@rive-app/canvas-single@2.61.0', artboards: { old: o.artboards, new: n.artboards },
    frames: 0, maxOutsideDiff: 0, worstFrame: null, insideDiffMin: 1e9, segments: {}, look: [], shots: {} };
  const rest = n.pixels().slice();
  out.corners = [3, (w * 3 + w - 4) * 4 + 3, ((h - 4) * w + 3) * 4 + 3].map(i => rest[i]);
  const faceDiff = d => { let k = 0; for (let y = 0; y < h * 0.62; y++) for (let x = 0; x < w; x++) { const i = (y * w + x) * 4;
    if (Math.abs(d[i] - rest[i]) + Math.abs(d[i + 1] - rest[i + 1]) > 60) k++; } return k; };
  let seg;
  const run = async (label, frames) => { seg = out.segments[label] = { frames, outsideDiff: 0, facePixelsMoved: 0, distinctFaces: new Set() };
    for (let f = 0; f < frames; f++) { await o.step(1 / 60); await n.step(1 / 60);
      const p = o.pixels(), q = n.pixels(); let outside = 0, inside = 0;
      for (let i = 0; i < w * h; i++) { const j = i * 4;
        if (p[j] !== q[j] || p[j + 1] !== q[j + 1] || p[j + 2] !== q[j + 2] || p[j + 3] !== q[j + 3]) { if (mask[i]) inside++; else outside++; } }
      out.frames++; out.insideDiffMin = Math.min(out.insideDiffMin, inside); seg.outsideDiff = Math.max(seg.outsideDiff, outside);
      if (outside > out.maxOutsideDiff) { out.maxOutsideDiff = outside; out.worstFrame = label + ' #' + f; }
      const m = faceDiff(q); seg.distinctFaces.add(Math.round(m / 150)); 
      if (m > seg.facePixelsMoved) { seg.facePixelsMoved = m; out.shots[label] = n.canvas.toDataURL().split(',')[1]; }
    }
    seg.distinctFaces = seg.distinctFaces.size; };
  const both = f => { f(o); f(n); };
  out.shots.before = o.canvas.toDataURL().split(',')[1]; out.shots.after = n.canvas.toDataURL().split(',')[1];
  await run('idle-17s', 1020);
  both(s => s.vm.trigger('talk').trigger()); await run('talk-trigger', 110);
  both(s => s.vm.boolean('talking').value = true); await run('talking-on', 200);
  both(s => s.vm.boolean('talking').value = false); await run('talking-off', 40);
  for (let i = 0; i < 10; i++) { await run('gap', 25 + i * 7); both(s => s.vm.trigger('blink').trigger()); await run('blink-' + i, 16); }
  for (const [fx, fy, ex, ey] of [[.5,.32,0,0],[.03,.02,-1,-1],[.5,.02,0,-1],[.96,.02,1,-1],[.03,.36,-1,0],[.96,.36,1,0],[.03,.985,-1,1],[.5,.985,0,1],[.96,.985,1,1]]) {
    for (let k = 0; k < 4; k++) { both(s => s.sm.pointerMove(fx * s.W + k % 2, fy * s.H, 0)); await run('look ' + ex + ',' + ey, 4); }
    await run('look ' + ex + ',' + ey, 12);
    const got = s => [s.vm.number('lookX').value, s.vm.number('lookY').value];
    out.look.push({ want: [ex, ey], old: got(o), new: got(n) }); }
  return out;
}

(async () => {
  const chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'outfit-'));
  const page = path.join(profile, 'index.html');
  fs.copyFileSync(riveJs, path.join(profile, 'rive.js'));
  fs.writeFileSync(page, '<!doctype html><meta charset=utf-8><body><script src="rive.js"></script>');
  const proc = spawn(chrome, ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + profile, '--no-first-run', 'file://' + page]);
  try {
    const port = await new Promise((res, rej) => { proc.stderr.on('data', d => { const m = String(d).match(/ws:\/\/127\.0\.0\.1:(\d+)/); if (m) res(m[1]); }); proc.on('exit', () => rej(new Error('chrome exited'))); });
    let target; while (!target) { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page' && t.url.startsWith('file:')); }
    const ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
    let id = 0; const wait = {};
    ws.onmessage = e => { const m = JSON.parse(e.data); if (wait[m.id]) wait[m.id](m); };
    const evaluate = async expression => { const m = await new Promise(r => { wait[++id] = r; ws.send(JSON.stringify({ id, method: 'Runtime.evaluate', params: { expression, awaitPromise: true, returnByValue: true } })); });
      if (m.result.exceptionDetails) throw new Error(JSON.stringify(m.result.exceptionDetails).slice(0, 1500)); return m.result.result.value; };
    while (await evaluate('typeof rive') !== 'object') await new Promise(r => setTimeout(r, 100));
    let failed = false;
    for (const [name, c] of Object.entries(CASES).filter(([k]) => !only.length || only.includes(k))) {
      const data = { ...c, oldData: b64(c.old), newData: b64(c.new), oldBodyData: b64(c.oldBody), newBodyData: b64(c.newBody || `layers-denim/${name}/body.png`) };
      const out = await evaluate(`(${inPage})(${JSON.stringify(data)}, '${name}')`);
      const dir = path.join(outDir, name); fs.mkdirSync(dir, { recursive: true });
      for (const [k, v] of Object.entries(out.shots)) if (!/^(gap|blink-[1-9])/.test(k)) fs.writeFileSync(path.join(dir, k.replace(/ /g, '_') + '.png'), Buffer.from(v, 'base64'));
      delete out.shots; fs.writeFileSync(path.join(dir, 'result.json'), JSON.stringify(out, null, 1));
      const lookOk = out.look.filter(l => String(l.want) === String(l.new) && String(l.old) === String(l.new)).length;
      const blinks = [...Array(10).keys()].filter(i => out.segments['blink-' + i].facePixelsMoved > 500).length;
      const ok = out.maxOutsideDiff === 0 && lookOk === 9 && blinks === 10 && String(out.artboards.new) === 'mascot';
      failed ||= !ok;
      console.log(name, ok ? 'PASS' : 'FAIL', JSON.stringify({ artboards: out.artboards.new, frames: out.frames, maxOutsideDiff: out.maxOutsideDiff, worst: out.worstFrame, insideDiffMin: out.insideDiffMin, blinks, lookOk, corners: out.corners,
        segments: Object.fromEntries(Object.entries(out.segments).filter(([k]) => /idle|talk/.test(k)).map(([k, s]) => [k, [s.facePixelsMoved, s.distinctFaces]])) }));
    }
    process.exitCode = failed ? 1 : 0;
  } finally { proc.kill(); }
})();
