// Official runtime test for the gesture build: node scripts/gesture_test.js <rive.js> <outdir> <old.riv> <new.riv> <w> <h>
// Old and new .riv get the same fixed 60 fps steps and inputs in headless Chrome.
// Without a gesture every pixel must match; during gestures the face box must match.
const fs = require('fs'), os = require('os'), path = require('path'), { spawn } = require('child_process');
const [riveJs, outDir, oldRiv, newRiv, W, H] = process.argv.slice(2);
const b64 = p => fs.readFileSync(p).toString('base64');

async function inPage(c, mode) {
  const bytes = s => Uint8Array.from(atob(s), x => x.charCodeAt(0));
  const R = await new Promise(res => rive.RuntimeLoader.getInstance(res));
  const { w, h } = c;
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
    const changed = [];
    const step = dt => new Promise(done => R.requestAnimationFrame(() => {
      sm.advance(dt); for (let i = 0; i < sm.stateChangedCount(); i++) changed.push(sm.stateChangedNameByIndex(i));
      ab.advance(dt); renderer.clear(); renderer.save();
      renderer.align(R.Fit.contain, R.Alignment.center, { minX: 0, minY: 0, maxX: w, maxY: h }, ab.bounds);
      ab.draw(renderer); renderer.restore(); R.resolveAnimationFrame(); done(); }));
    const pixels = () => { x2.clearRect(0, 0, w, h); x2.drawImage(canvas, 0, 0); return x2.getImageData(0, 0, w, h).data; };
    return { canvas, sm, vm, step, pixels, artboards, changed, W: ab.bounds.maxX, H: ab.bounds.maxY };
  };
  console.log('P load'); const o = await open(c.oldData); console.log('P old ok'); const n = await open(c.newData); console.log('P new ok');
  await new Promise(r => setTimeout(r, 2000)); // embedded images decode asynchronously
  await o.step(0); console.log('P step old'); await n.step(0); console.log('P step new');
  const gestures = () => n.changed.splice(0).filter(s => /^Gesture/.test(s)).map(s => s.slice(7));
  const set = (k, v) => { o.vm.boolean(k).value = v; n.vm.boolean(k).value = v; };
  const trigger = k => { o.vm.trigger(k).trigger(); n.vm.trigger(k).trigger(); };
  const differs = (p, q, i) => p[i] !== q[i] || p[i + 1] !== q[i + 1] || p[i + 2] !== q[i + 2] || p[i + 3] !== q[i + 3];
  const diff = (p, q, box) => { let k = 0; const [x0, y0, x1, y1] = box || [0, 0, w, h];
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) if (differs(p, q, (y * w + x) * 4)) k++; return k; };
  const face = [w * .32, h * .20, w * .68, h * .50].map(Math.round);
  const moved = (d, base) => diff(d, base, face);
  const log = [];
  const frame = async () => { await o.step(1 / 60); await n.step(1 / 60); for (const g of gestures()) log.push(g); return [o.pixels(), n.pixels()]; };

  if (mode === 'shots') { // each gesture's hold frame at artboard size
    const shots = {}; let current = null, since = 0; set('talking', true);
    for (let f = 0; f < 120 * 60 && Object.keys(shots).length < 6; f++) { await n.step(1 / 60); const g = gestures();
      if (g.length) { current = g[g.length - 1]; since = f; }
      if (current && current !== 'Rest' && f - since === 45 && !shots[current]) shots[current] = n.canvas.toDataURL().split(',')[1]; }
    window.r = shots; return Object.keys(shots);
  }
  if (mode === 'sequence') { // fresh load: only the order of gestures
    set('talking', true); for (let f = 0; f < 120 * 8; f++) { await n.step(1 / 60); log.push(...gestures()); }
    return { log: log.filter(g => g !== 'Rest') };
  }

  const out = { runtime: '@rive-app/canvas-single@2.61.0', artboards: n.artboards, checks: {}, shots: {}, video: [] };
  const rest = n.pixels().slice();
  out.corners = [3, (w * 3 + w - 4) * 4 + 3, ((h - 4) * w + 3) * 4 + 3].map(i => rest[i]);
  const exact = async (label, frames) => { console.log('P ' + label + ' ' + Math.round(performance.now() / 1000)); let worst = 0; const at = log.length; let mouth = 0;
    for (let f = 0; f < frames; f++) { const [p, q] = await frame(); worst = Math.max(worst, diff(p, q)); mouth = Math.max(mouth, moved(q, rest)); }
    out.checks[label] = { frames, maxDiffPixels: worst, faceMoved: mouth, gestures: log.slice(at).filter(g => g !== 'Rest') }; };

  await exact('idle-20s', 1200);
  for (let i = 0; i < 10; i++) { await exact('gap' + i, 25 + i * 7); trigger('blink'); await exact('blink-' + i, 16); }
  out.look = [];
  for (const [fx, fy, ex, ey] of [[.5,.32,0,0],[.03,.02,-1,-1],[.5,.02,0,-1],[.96,.02,1,-1],[.03,.36,-1,0],[.96,.36,1,0],[.03,.985,-1,1],[.5,.985,0,1],[.96,.985,1,1]]) {
    for (let k = 0; k < 4; k++) { for (const s of [o, n]) s.sm.pointerMove(fx * s.W + k % 2, fy * s.H, 0); await exact('look-move', 4); }
    await exact('look ' + ex + ',' + ey, 12);
    out.look.push({ want: [ex, ey], got: [n.vm.number('lookX').value, n.vm.number('lookY').value] }); }
  for (const s of [o, n]) s.sm.pointerMove(.5 * s.W, .32 * s.H, 0);
  await exact('settle', 30);

  // talk trigger while not talking: one phrase, one gesture, back to rest
  for (let t = 0; t < 4; t++) {
    log.length = 0; trigger('talk'); let faceDiff = 0, armFrames = 0, mouth = 0;
    for (let f = 0; f < 150; f++) { const [p, q] = await frame(); faceDiff = Math.max(faceDiff, diff(p, q, face)); mouth = Math.max(mouth, moved(q, rest)); if (diff(p, q)) armFrames++; }
    const after = log.filter(g => g !== 'Rest'); await exact('after-talk' + t, 30);
    out.checks['talk-' + t] = { gestures: after, gestureFrames: armFrames, faceDiffVsBase: faceDiff, faceMoved: mouth };
  }

  // talking on for 30 gesture lengths
  log.length = 0; set('talking', true);
  let faceDiff = 0, mouth = 0, frames = 120 * 20, current = null; const seen = {};
  for (let f = 0; f < frames; f++) { if (f % 240 === 0) console.log('P talking ' + f + ' ' + Math.round(performance.now() / 1000)); const before = log.length; const [p, q] = await frame();
    if (log.length > before) { current = log[log.length - 1]; seen[current] = seen[current] || f; }
    faceDiff = Math.max(faceDiff, diff(p, q, face)); mouth = Math.max(mouth, moved(q, rest));
    if (current && current !== 'Rest' && f - seen[current] === 45 && !out.shots[current]) out.shots[current] = n.canvas.toDataURL().split(',')[1];
    if (f < 120 * 8 && f % 3 === 0) out.video.push(n.canvas.toDataURL().split(',')[1]); }
  const seq = log.filter(g => g !== 'Rest');
  out.checks.talking = { seconds: frames / 60, sequence: seq, distinct: [...new Set(seq)], adjacentRepeats: seq.filter((g, i) => i && g === seq[i - 1]).length,
    faceDiffVsBase: faceDiff, faceMoved: mouth };

  // switch off in the middle of a gesture, at several offsets
  out.checks.offMidGesture = [];
  for (const offset of [5, 40, 77, 119, 150]) {
    set('talking', false); await n.step(1 / 60); await o.step(1 / 60); set('talking', true);
    for (let f = 0; f < offset; f++) await frame();
    const before = diff(o.pixels(), n.pixels()); set('talking', false); let after;
    for (let f = 0; f < 2; f++) { const [p, q] = await frame(); after = diff(p, q); }
    await exact('off-' + offset, 120);
    out.checks.offMidGesture.push({ offset, diffBefore: before, diffTwoFramesAfter: after, maxDiffNext2s: out.checks['off-' + offset].maxDiffPixels });
  }
  return out;
}

// each call is a fresh Chrome process, i.e. a fresh load of the file
async function inChrome(mode) {
  const chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'gesture-'));
  const page = path.join(profile, 'index.html');
  fs.copyFileSync(riveJs, path.join(profile, 'rive.js'));
  fs.writeFileSync(page, '<!doctype html><meta charset=utf-8><body><script src="rive.js"></script>');
  const proc = spawn(chrome, ['--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + profile, '--no-first-run', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', 'file://' + page]);
  try {
    const port = await new Promise((res, rej) => { proc.stderr.on('data', d => { const m = String(d).match(/ws:\/\/127\.0\.0\.1:(\d+)/); if (m) res(m[1]); }); proc.on('exit', () => rej(new Error('chrome exited'))); });
    let target; while (!target) target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page' && t.url.startsWith('file:'));
    const ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
    let id = 0; const wait = {};
    ws.onmessage = e => { const m = JSON.parse(e.data); if (wait[m.id]) wait[m.id](m);
      if (m.method === 'Runtime.consoleAPICalled') { const t = m.params.args[0].value; if (String(t).startsWith('P ')) process.stderr.write(t + '\n'); } };
    const send = (method, params) => new Promise(r => { wait[++id] = r; ws.send(JSON.stringify({ id, method, params })); });
    const evaluate = async expression => { const m = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
      if (m.result.exceptionDetails) throw new Error(JSON.stringify(m.result.exceptionDetails).slice(0, 1500)); return m.result.result.value; };
    const ready = async () => { while (await evaluate('typeof rive') !== 'object') await new Promise(r => setTimeout(r, 100)); };
    const data = JSON.stringify({ w: mode === 'shots' ? 2 * W : +W, h: mode === 'shots' ? 2 * H : +H, oldData: b64(oldRiv), newData: b64(newRiv) });
    await send('Runtime.enable', {});
    await ready();
    if (mode === 'sequence') return await evaluate(`(${inPage})(${data}, '${mode}')`);
    if (mode === 'shots') { const names = await evaluate(`(${inPage})(${data}, '${mode}')`); const all = {};
      for (const k of names) all[k] = await evaluate(`r[${JSON.stringify(k)}]`); return all; }
    // images are too large for one reply: keep them in the page and fetch one by one
    const out = await evaluate(`(${inPage})(${data}, '${mode}').then(r => { window.r = r; return { ...r, shots: Object.keys(r.shots), video: r.video.length }; })`);
    process.stderr.write('P main done\n');
    const shots = {}; for (const k of out.shots) shots[k] = await evaluate(`r.shots[${JSON.stringify(k)}]`);
    const video = []; for (let i = 0; i < out.video; i++) video.push(await evaluate(`r.video[${i}]`));
    return Object.assign(out, { shots, video });
  } finally { proc.kill(); }
}

(async () => {
  const out = await inChrome('full');
  out.shots = await inChrome('shots');
  out.sequencesAcrossReloads = [];
  for (let i = 0; i < 3; i++) out.sequencesAcrossReloads.push((await inChrome('sequence')).log);
  fs.mkdirSync(path.join(outDir, 'video'), { recursive: true });
  for (const [k, v] of Object.entries(out.shots)) fs.writeFileSync(path.join(outDir, k + '.png'), Buffer.from(v, 'base64'));
  out.video.forEach((v, i) => fs.writeFileSync(path.join(outDir, 'video', String(i).padStart(4, '0') + '.png'), Buffer.from(v, 'base64')));
  delete out.shots; delete out.video;
  fs.writeFileSync(path.join(outDir, 'result.json'), JSON.stringify(out, null, 1));
  const c = out.checks;
  const still = Object.entries(c).filter(([k]) => /^(idle|gap|blink|look|settle|after|off-)/.test(k));
  const talks = [0, 1, 2, 3].map(i => c['talk-' + i]);
  const summary = {
    noGestureMaxDiff: Math.max(...still.map(([k, v]) => v.maxDiffPixels)),
    idleGestures: still.filter(([k]) => !/^off-/.test(k)).flatMap(([, v]) => v.gestures),
    blinks: [...Array(10).keys()].filter(i => c['blink-' + i].faceMoved > 100).length,
    look: out.look.filter(l => String(l.want) === String(l.got)).length,
    talkTrigger: talks.map(t => [t.gestures.join('+'), t.gestureFrames, t.faceDiffVsBase]),
    talking: c.talking, offMidGesture: c.offMidGesture, artboards: out.artboards, corners: out.corners,
    sequences: out.sequencesAcrossReloads.map(s => s.join(' ')),
  };
  console.log(JSON.stringify(summary));
})();
