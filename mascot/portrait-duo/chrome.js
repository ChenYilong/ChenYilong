// Headless Chrome with the official Rive runtime; defines openDuo(base64, artboard) in the page.
const fs = require('fs'), os = require('os'), path = require('path'), { spawn } = require('child_process');

async function openDuo(data, board = 'duo', shrink = board === 'duo' ? 2 : 1) {
  const R = await new Promise(res => rive.RuntimeLoader.getInstance(res));
  const file = await R.load(Uint8Array.from(atob(data), c => c.charCodeAt(0)));
  const ab = file.artboardByName(board);
  const sm = new R.StateMachineInstance(ab.stateMachineByName('State Machine 1'), ab);
  const vm = file.defaultArtboardViewModel(ab).defaultInstance();
  ab.bindViewModelInstance(vm); sm.bindViewModelInstance(vm);
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(ab.bounds.maxX / shrink); canvas.height = Math.round(ab.bounds.maxY / shrink);
  document.body.appendChild(canvas);
  const renderer = R.makeRenderer(canvas);
  const x2 = new OffscreenCanvas(canvas.width, canvas.height).getContext('2d', { willReadFrequently: true });
  const step = dt => new Promise(done => R.requestAnimationFrame(() => {
    sm.advanceAndApply(dt); renderer.clear(); renderer.save();
    renderer.align(R.Fit.contain, R.Alignment.center, { minX: 0, minY: 0, maxX: canvas.width, maxY: canvas.height }, ab.bounds);
    ab.draw(renderer); renderer.restore(); R.resolveAnimationFrame(); done(); }));
  const pixels = () => { x2.clearRect(0, 0, canvas.width, canvas.height); x2.drawImage(canvas, 0, 0); return x2.getImageData(0, 0, canvas.width, canvas.height).data; };
  await step(0); await new Promise(r => setTimeout(r, 2000)); // embedded images decode asynchronously
  const artboards = []; for (let i = 0; i < file.artboardCount(); i++) artboards.push(file.artboardByIndex(i).name);
  return { canvas, step, pixels, vm, sm, artboards };
}

async function chrome(riveJs, run) {
  const bin = process.env.CHROME || (process.platform === 'win32' ? 'C:/Program Files/Google/Chrome/Application/chrome.exe' : '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome');
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'duo-'));
  const page = path.join(profile, 'index.html');
  fs.copyFileSync(riveJs, path.join(profile, 'rive.js'));
  fs.writeFileSync(page, '<!doctype html><meta charset=utf-8><body><script src="rive.js"></script>');
  const proc = spawn(bin, ['--headless=new', '--disable-gpu', '--remote-debugging-port=0', '--user-data-dir=' + profile, '--no-first-run', '--disable-background-timer-throttling', '--disable-renderer-backgrounding', require('url').pathToFileURL(page).href]);
  const guard = setTimeout(() => proc.kill('SIGKILL'), 10 * 60 * 1000);
  try {
    const port = await new Promise((res, rej) => { proc.stderr.on('data', d => { const m = String(d).match(/ws:\/\/127\.0\.0\.1:(\d+)/); if (m) res(m[1]); }); proc.on('exit', () => rej(new Error('chrome exited'))); });
    let target; while (!target) target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page' && t.url.startsWith('file:'));
    const ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
    let id = 0; const wait = {};
    ws.onmessage = e => { const m = JSON.parse(e.data); if (wait[m.id]) wait[m.id](m); };
    ws.onclose = () => { for (const k in wait) wait[k]({ result: { exceptionDetails: 'connection closed' } }); };
    const send = (method, params) => new Promise(r => { wait[++id] = r; ws.send(JSON.stringify({ id, method, params })); });
    const evaluate = async expression => { const m = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
      if (m.result.exceptionDetails) throw new Error(JSON.stringify(m.result.exceptionDetails).slice(0, 1500)); return m.result.result.value; };
    while (await evaluate('typeof rive') !== 'object') await new Promise(r => setTimeout(r, 100));
    await evaluate(openDuo.toString() + '; window.openDuo = openDuo; 1');
    return await run(evaluate);
  } finally { clearTimeout(guard); proc.kill(); fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5 }); }
}
module.exports = { chrome };
