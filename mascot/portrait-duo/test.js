// Official-runtime test of the duo file.  node test.js <rive.js 2.61.0> <duo.riv> <outdir under private/>
// Every scenario runs on a fresh load with the same fixed 60 fps steps, so it compares pixel by pixel with a silent run.
const fs = require('fs'), path = require('path'), { chrome } = require('./chrome');
const [riveJs, rivPath, outDir] = process.argv.slice(2);
const layout = require('./layout.json');

async function inPage(c) {
  const W = 1000, H = 1500;
  // canvas-space bounding box of a leaning mascot, from height `top` of its own artboard down to the crop
  const bbox = (m, top) => { const t = m.tilt * Math.PI / 180, k = m.scale, H0 = m.crop_height;
    const at = (x, y) => [(m.anchor[0] + ((x - 467) * Math.cos(t) - (y - H0) * Math.sin(t)) * k) / 2,
      (m.anchor[1] + ((x - 467) * Math.sin(t) + (y - H0) * Math.cos(t)) * k) / 2];
    const p = [at(0, top), at(934, top), at(0, H0 + 180), at(934, H0 + 180)] // the arms hang a little below the crop
    , xs = p.map(v => v[0]), ys = p.map(v => v[1]);
    return [Math.floor(Math.min(...xs)), Math.floor(Math.min(...ys)), Math.ceil(Math.max(...xs)), Math.ceil(Math.max(...ys))]; };
  const boxes = Object.fromEntries(Object.entries(c.layout.mascots).map(([n, m]) => [n, bbox(m, 0)]));
  // pixels of one mascot's pose: below the head in its own (leaning) coordinates, where only the arms and hands could move
  const poseDiff = (p, q, m) => { const t = m.tilt * Math.PI / 180, H0 = m.crop_height; let k = 0;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const dx = 2 * x - m.anchor[0], dy = 2 * y - m.anchor[1];
      const cx = (dx * Math.cos(t) + dy * Math.sin(t)) / m.scale + 467, cy = (-dx * Math.sin(t) + dy * Math.cos(t)) / m.scale + H0;
      if (cy < 900 || cy > H0 + 80 || cx < 0 || cx > 934) continue; const i = (y * W + x) * 4;
      if (Math.abs(p[i] - q[i]) > 8 || Math.abs(p[i + 1] - q[i + 1]) > 8 || Math.abs(p[i + 2] - q[i + 2]) > 8) k++; }
    return k; };
  const diff = (p, q, [x0, y0, x1, y1]) => { let k = 0; for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const i = (y * W + x) * 4;
    if (Math.abs(p[i] - q[i]) > 8 || Math.abs(p[i + 1] - q[i + 1]) > 8 || Math.abs(p[i + 2] - q[i + 2]) > 8) k++; } return k; };
  const inside = (x, y) => Object.values(boxes).some(([a, b, c2, d]) => x >= a && x < c2 && y >= b && y < d);
  const outside = (p, q) => { let k = 0; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = (y * W + x) * 4;
    if ((p[i] !== q[i] || p[i + 1] !== q[i + 1] || p[i + 2] !== q[i + 2]) && !inside(x, y)) k++; } return k; };
  const prop = (d, who, name, kind) => d.vm.viewModel(who)[kind](name);
  const F = 600, every = 6;

  // silent reference
  const ref = [], A = await openDuo(c.data);
  for (let f = 0; f < F; f++) { await A.step(1 / 60); if (f % every === 0) ref.push(A.pixels().slice()); }
  const out = { artboards: A.artboards, boxes, checks: {} };

  // embedded portrait vs the runtime picture outside the mascots
  const img = new Image(); img.src = 'data:image/jpeg;base64,' + c.photo; await img.decode();
  const cv = new OffscreenCanvas(W, H), cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, 0, W, H);
  const src = cx.getImageData(0, 0, W, H).data; let sum = 0, n = 0;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (!inside(x, y)) { const i = (y * W + x) * 4;
    sum += Math.abs(src[i] - ref[0][i]) + Math.abs(src[i + 1] - ref[0][i + 1]) + Math.abs(src[i + 2] - ref[0][i + 2]); n += 3; }
  out.checks.portraitMeanAbsDiffVsSource = +(sum / n).toFixed(3);

  const names = Object.keys(boxes);
  for (const who of names) for (const input of ['talking', 'talk', 'victory']) {
    const d = await openDuo(c.data), other = names.find(x => x !== who);
    const r = { speakerChanged: 0, poseMoved: 0, otherChanged: 0, portraitChanged: 0 };
    for (let f = 0; f < F; f++) {
      if (f === 30) { if (input === 'talking') prop(d, who, 'talking', 'boolean').value = true; else prop(d, who, input, 'trigger').trigger(); }
      if (f === 360 && input === 'talking') prop(d, who, 'talking', 'boolean').value = false;
      await d.step(1 / 60);
      if (f % every === 0) { const p = d.pixels(), q = ref[f / every];
        r.speakerChanged = Math.max(r.speakerChanged, diff(p, q, boxes[who])); for (const n of names) r.poseMoved = Math.max(r.poseMoved, poseDiff(p, q, c.layout.mascots[n]));
        r.otherChanged = Math.max(r.otherChanged, diff(p, q, boxes[other])); r.portraitChanged = Math.max(r.portraitChanged, outside(p, q)); }
    }
    out.checks[who + ' ' + input] = r;
  }

  // demo: red talks, blue talks, both talk, silent
  const D = await openDuo(c.data), video = [], set = (who, v) => prop(D, who, 'talking', 'boolean').value = v;
  const script = { 60: [1, 0], 330: [0, 1], 600: [1, 1], 870: [0, 0] };
  for (let f = 0; f < 1020; f++) { if (script[f]) names.forEach((who, i) => set(who, !!script[f][i])); await D.step(1 / 60);
    if (f % 5 === 0) video.push(D.canvas.toDataURL('image/jpeg', 0.92).split(',')[1]);
    if (f === 30) out.still = D.canvas.toDataURL().split(',')[1]; }
  window.r = { video, still: out.still }; delete out.still; out.frames = video.length;
  return out;
}

chrome(riveJs, async evaluate => {
  const data = { layout, data: fs.readFileSync(rivPath).toString('base64'), photo: fs.readFileSync(path.join(__dirname, 'private/avatarwithoutmascot.jpeg')).toString('base64') };
  const out = await evaluate(`(${inPage})(${JSON.stringify(data)})`);
  fs.mkdirSync(path.join(outDir, 'frames'), { recursive: true });
  fs.writeFileSync(path.join(outDir, 'preview.png'), Buffer.from(await evaluate('r.still'), 'base64'));
  for (let i = 0; i < out.frames; i++) fs.writeFileSync(path.join(outDir, 'frames', String(i).padStart(4, '0') + '.jpg'), Buffer.from(await evaluate(`r.video[${i}]`), 'base64'));
  const fails = [];
  if (out.checks.portraitMeanAbsDiffVsSource > 3) fails.push('portrait differs from source');
  for (const [k, r] of Object.entries(out.checks)) if (typeof r === 'object') {
    if (k.endsWith('victory') ? false : !(r.speakerChanged > 20)) fails.push(k + ': speaker did not move');
    if (r.otherChanged || r.portraitChanged) fails.push(k + ': leaked outside the speaker');
    if (r.poseMoved > 20) fails.push(k + ': the held pose moved');
  }
  out.failures = fails;
  fs.writeFileSync(path.join(outDir, 'test-result.json'), JSON.stringify(out, null, 2));
  console.log(JSON.stringify(out, null, 1));
  if (fails.length) process.exitCode = 1;
}).catch(e => { console.error(e); process.exit(1); });
