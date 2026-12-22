// Official runtime test for the jointed-arm build: node scripts/rig_test.js <rive.js> <outdir> <old.riv> <new.riv> <w> <h>
// Old and new .riv get the same fixed 60 fps steps and inputs in headless Chrome.
// Reports pixel differences without a gesture, the victory trigger, and frame-to-frame blending.
const fs = require('fs'), os = require('os'), path = require('path'), { spawn } = require('child_process');
const [riveJs, outDir, oldRiv, newRiv, W, H] = process.argv.slice(2);
const b64 = p => fs.readFileSync(p).toString('base64');
const poses = require('./rig.config.json')[/mascot_blue/.test(path.basename(oldRiv)) ? 'mascot_blue' : 'mascot'].poses;
const pool = Object.keys(poses).length - 1; // every gesture but Victory is in the random pool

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
  const victory = () => n.vm.trigger('victory').trigger(); // the old file has no such property
  // pixels whose largest channel difference exceeds tol
  const diff = (p, q, box, tol = 0) => { let k = 0; const [x0, y0, x1, y1] = box || [0, 0, w, h];
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const i = (y * w + x) * 4;
      if (Math.abs(p[i] - q[i]) > tol || Math.abs(p[i + 1] - q[i + 1]) > tol || Math.abs(p[i + 2] - q[i + 2]) > tol || Math.abs(p[i + 3] - q[i + 3]) > tol) k++; } return k; };
  const face = [w * .32, h * .20, w * .68, h * .50].map(Math.round);
  const pose = g => g !== 'Rest' && g !== 'Return';
  const log = [];
  const frame = async () => { await o.step(1 / 60); await n.step(1 / 60); const g = gestures(); log.push(...g); return g; };
  const png = () => n.canvas.toDataURL().split(',')[1];

  if (mode === 'shots') { // each gesture's hold frame at artboard size
    const shots = {}; let current = null, since = 0; set('talking', true);
    for (let f = 0; f < 120 * 90 && Object.keys(shots).length < c.pool; f++) { await n.step(1 / 60); const g = gestures().filter(pose);
      if (g.length) { current = g[g.length - 1]; since = f; }
      if (current && f - since === 60 && !shots[current]) shots[current] = png(); }
    set('talking', false); for (let f = 0; f < 200; f++) await n.step(1 / 60);
    victory(); for (let f = 0; f < 60; f++) await n.step(1 / 60); shots.Victory = png();
    window.r = shots; return Object.keys(shots);
  }
  if (mode === 'sequence') { // fresh load: only the order of gestures
    set('talking', true); for (let f = 0; f < 120 * 8; f++) { await n.step(1 / 60); log.push(...gestures()); }
    return { log: log.filter(pose) };
  }

  const out = { runtime: '@rive-app/canvas-single@2.61.0', artboards: n.artboards, checks: {}, shots: {}, video: [] };
  const rest = n.pixels().slice();
  out.corners = [3, (w * 3 + w - 4) * 4 + 3, ((h - 4) * w + 3) * 4 + 3].map(i => rest[i]);
  const exact = async (label, frames) => { console.log('P ' + label); let worst = 0, big = 0, mouth = 0; const at = log.length;
    for (let f = 0; f < frames; f++) { await frame(); const p = o.pixels(), q = n.pixels();
      worst = Math.max(worst, diff(p, q)); big = Math.max(big, diff(p, q, null, 24)); mouth = Math.max(mouth, diff(q, rest, face)); }
    out.checks[label] = { frames, maxDiffPixels: worst, maxDiffPixelsOver24: big, faceMoved: mouth, gestures: log.slice(at).filter(pose) }; };
  // run frames, record how many pixels change from one frame to the next, and which states start when
  const watch = async (frames, video) => { let prev = n.pixels().slice(); const series = [], states = [];
    for (let f = 0; f < frames; f++) { for (const g of await frame()) states.push([f, g]); const q = n.pixels().slice(); series.push(diff(prev, q, null, 24)); prev = q;
      if (video && f % 3 === 0) out.video.push(png()); } return { series, states }; };
  const blend = (series, at) => { const s = series.slice(at, at + 24), total = s.reduce((a, b) => a + b, 0);
    return { changingFrames: s.filter(x => x > 50).length, largestFrameShare: total ? +(Math.max(...s) / total).toFixed(2) : 0, largestFramePixels: Math.max(...s) }; };

  await exact('idle-20s', 1200);
  for (let i = 0; i < 10; i++) { await exact('gap' + i, 25 + i * 7); trigger('blink'); await exact('blink-' + i, 16); }
  out.look = [];
  for (const [fx, fy, ex, ey] of [[.5,.32,0,0],[.03,.02,-1,-1],[.5,.02,0,-1],[.96,.02,1,-1],[.03,.36,-1,0],[.96,.36,1,0],[.03,.985,-1,1],[.5,.985,0,1],[.96,.985,1,1]]) {
    for (let k = 0; k < 4; k++) { for (const s of [o, n]) s.sm.pointerMove(fx * s.W + k % 2, fy * s.H, 0); await exact('look-move', 4); }
    await exact('look ' + ex + ',' + ey, 12);
    out.look.push({ want: [ex, ey], got: [n.vm.number('lookX').value, n.vm.number('lookY').value] }); }
  for (const s of [o, n]) s.sm.pointerMove(.5 * s.W, .32 * s.H, 0);
  await exact('settle', 30);

  // victory on its own, silent: V sign, no extra mouth movement, back to rest
  out.victoryIdle = [];
  for (let t = 0; t < 3; t++) { console.log('P victory idle ' + t); log.length = 0;
    const base = n.pixels().slice(), oldBase = o.pixels().slice(); victory(); let mouth = 0, oldMouth = 0, prev = base; const series = [];
    for (let f = 0; f < 200; f++) { await frame(); const q = n.pixels().slice(); series.push(diff(prev, q, null, 24)); prev = q;
      mouth = Math.max(mouth, diff(q, base, face)); oldMouth = Math.max(oldMouth, diff(o.pixels(), oldBase, face)); if (t === 0 && f % 3 === 0) out.video.push(png()); }
    out.victoryIdle.push({ states: [...log], faceChange: mouth, faceChangeOldFile: oldMouth, backAtRestDiff: diff(prev, base), into: blend(series, 0), back: blend(series, 144) }); }

  // talk trigger while not talking: one phrase, one gesture (never V), back to rest
  out.talkTrigger = [];
  for (let t = 0; t < 12; t++) { console.log('P talk ' + t); log.length = 0; trigger('talk'); for (let f = 0; f < 200; f++) await frame();
    out.talkTrigger.push(log.filter(pose).join('+')); await exact('after-talk' + t, 10); }

  // talking on: random gestures, V must never show up on its own
  log.length = 0; set('talking', true); let mouth = 0;
  for (let f = 0; f < 60 * 150; f++) { if (f % 1200 === 0) console.log('P talking ' + f); await frame(); if (f % 30 === 0) mouth = Math.max(mouth, diff(n.pixels(), rest, face)); }
  const seq = log.filter(pose);
  out.checks.talking = { seconds: 150, count: seq.length, distinct: [...new Set(seq)], victoryCount: seq.filter(g => g === 'Victory').length,
    adjacentRepeats: seq.filter((g, i) => i && g === seq[i - 1]).length, faceMoved: mouth };
  set('talking', false); for (let f = 0; f < 150; f++) await frame();

  // victory while talking, fired at different moments, including inside a running blend
  out.victoryTalking = [];
  set('talking', true); for (let f = 0; f < 60; f++) await frame();
  for (const after of [3, 10, 20, 45, 100, 143, 144, 150]) { console.log('P victory talking ' + after);
    let g = []; for (let f = 0; f < 600 && !g.some(pose); f++) g = await frame(); // a gesture just started
    for (let f = 0; f < after; f++) await frame();
    victory(); const r = await watch(200, after === 45);
    const start = r.states.find(s => s[1] === 'Victory'), next = start && r.states.find(s => s[0] > start[0] && pose(s[1]));
    out.victoryTalking.push({ after, startedAtFrame: start ? start[0] : null, heldFrames: next ? next[0] - start[0] : null, then: next ? next[1] : null,
      into: start && blend(r.series, start[0]), back: next && blend(r.series, next[0]) }); }

  // talking switched off during the V: finishes, then rest
  { log.length = 0; victory(); for (let f = 0; f < 40; f++) await frame(); set('talking', false); const r = await watch(220);
    out.offDuringVictory = { states: log.filter(g => g !== 'Rest'), returnAtFrame: (r.states.find(s => s[1] === 'Return') || [null])[0] }; }
  await exact('after-off-v', 60);

  // switch off in the middle of a gesture, at several offsets
  out.checks.offMidGesture = [];
  for (const offset of [5, 40, 77, 119, 150]) { console.log('P off ' + offset);
    set('talking', true); for (let f = 0; f < offset; f++) await frame();
    set('talking', false); const r = await watch(40); await exact('off-' + offset, 120);
    out.checks.offMidGesture.push({ offset, ...blend(r.series, 0), maxDiffAfter: out.checks['off-' + offset].maxDiffPixels }); }

  // demo: talking with random gestures, V in the middle, talking off
  console.log('P demo');
  set('talking', true); await watch(330, true); victory(); await watch(300, true); set('talking', false); await watch(90, true);
  return out;
}

// each call is a fresh Chrome process, i.e. a fresh load of the file
// a headless Chrome occasionally stops delivering animation frames; kill it and try once more
async function inChrome(mode, attempt = 1) {
  const chrome = process.env.CHROME || (process.platform === 'win32' ? 'C:/Program Files/Google/Chrome/Application/chrome.exe' : '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome');
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'gesture-'));
  const page = path.join(profile, 'index.html');
  fs.copyFileSync(riveJs, path.join(profile, 'rive.js'));
  fs.writeFileSync(page, '<!doctype html><meta charset=utf-8><body><script src="rive.js"></script>');
  const proc = spawn(chrome, ['--headless=new', '--disable-gpu', '--remote-debugging-port=0', '--user-data-dir=' + profile, '--no-first-run', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', require('url').pathToFileURL(page).href]);
  let timedOut = false;
  const guard = setTimeout(() => { timedOut = true; proc.kill('SIGKILL'); }, 30 * 60 * 1000);
  try {
    const port = await new Promise((res, rej) => { proc.stderr.on('data', d => { const m = String(d).match(/ws:\/\/127\.0\.0\.1:(\d+)/); if (m) res(m[1]); }); proc.on('exit', () => rej(new Error('chrome exited'))); });
    let target; while (!target) target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page' && t.url.startsWith('file:'));
    const ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
    let id = 0; const wait = {};
    ws.onmessage = e => { const m = JSON.parse(e.data); if (wait[m.id]) wait[m.id](m);
      if (m.method === 'Runtime.consoleAPICalled') { const t = m.params.args[0].value; if (String(t).startsWith('P ')) process.stderr.write(t + '\n'); } };
    const send = (method, params) => new Promise(r => { wait[++id] = r; ws.send(JSON.stringify({ id, method, params })); });
    proc.on('exit', () => { for (const k in wait) wait[k]({ result: { exceptionDetails: 'chrome exited' } }); });
    ws.onclose = () => { for (const k in wait) wait[k]({ result: { exceptionDetails: 'connection closed' } }); };
    const evaluate = async expression => { const m = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
      if (m.result.exceptionDetails) throw new Error(JSON.stringify(m.result.exceptionDetails).slice(0, 1500)); return m.result.result.value; };
    const ready = async () => { while (await evaluate('typeof rive') !== 'object') await new Promise(r => setTimeout(r, 100)); };
    const data = JSON.stringify({ pool, w: mode === 'shots' ? 2 * W : +W, h: mode === 'shots' ? 2 * H : +H, oldData: b64(oldRiv), newData: b64(newRiv) });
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
  } catch (e) { if (timedOut && attempt < 2) { process.stderr.write('P retry ' + mode + '\n'); return inChrome(mode, attempt + 1); } throw e; }
  finally { clearTimeout(guard); proc.kill(); }
}

(async () => {
  if (process.env.QUICK) { // screenshots of every gesture and one talking sequence only (no pixel comparisons)
    const shots = await inChrome('shots'); fs.mkdirSync(outDir, { recursive: true });
    for (const [k, v] of Object.entries(shots)) fs.writeFileSync(path.join(outDir, k + '.png'), Buffer.from(v, 'base64'));
    const seq = (await inChrome('sequence')).log; fs.writeFileSync(path.join(outDir, 'quick.json'), JSON.stringify({ shots: Object.keys(shots), sequence: seq }));
    console.log(JSON.stringify({ shots: Object.keys(shots), sequence: seq })); return;
  }
  const out = await inChrome('full');
  out.shots = await inChrome('shots');
  out.sequencesAcrossReloads = [];
  for (let i = 0; i < 3; i++) out.sequencesAcrossReloads.push((await inChrome('sequence')).log.join(' '));
  fs.mkdirSync(path.join(outDir, 'video'), { recursive: true });
  for (const [k, v] of Object.entries(out.shots)) fs.writeFileSync(path.join(outDir, k + '.png'), Buffer.from(v, 'base64'));
  out.video.forEach((v, i) => fs.writeFileSync(path.join(outDir, 'video', String(i).padStart(4, '0') + '.png'), Buffer.from(v, 'base64')));
  const shots = Object.keys(out.shots); delete out.shots; delete out.video;
  const c = out.checks;
  const still = Object.entries(c).filter(([k]) => /^(idle|gap|blink|look|settle|after|off-)/.test(k));
  const summary = {
    noGestureMaxDiff: Math.max(...still.map(([k, v]) => v.maxDiffPixels)), noGestureMaxDiffOver24: Math.max(...still.map(([k, v]) => v.maxDiffPixelsOver24)),
    idleGestures: still.filter(([k]) => !/^off-/.test(k)).flatMap(([, v]) => v.gestures),
    blinks: [...Array(10).keys()].filter(i => c['blink-' + i].faceMoved > 100).length,
    look: out.look.filter(l => String(l.want) === String(l.got)).length,
    talkTrigger: out.talkTrigger, talking: c.talking, victoryIdle: out.victoryIdle, victoryTalking: out.victoryTalking,
    offDuringVictory: out.offDuringVictory, offMidGesture: c.offMidGesture, shots, artboards: out.artboards, corners: out.corners,
    sequences: out.sequencesAcrossReloads,
  };
  out.summary = summary;
  fs.writeFileSync(path.join(outDir, 'result.json'), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(summary));
})();
