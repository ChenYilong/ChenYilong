// node shot.js <rive.js> <duo.riv> <out.png> [artboard]  -- one settled frame from the official runtime
const fs = require('fs'), { chrome } = require('./chrome');
const [riveJs, rivPath, out, board = 'duo'] = process.argv.slice(2);
chrome(riveJs, async evaluate => {
  const png = await evaluate(`(async (data, board) => { const d = await openDuo(data, board, 1); for (let i = 0; i < 90; i++) await d.step(1 / 60); return d.canvas.toDataURL().split(',')[1]; })(${JSON.stringify(fs.readFileSync(rivPath).toString('base64'))}, '${board}')`);
  fs.writeFileSync(out, Buffer.from(png, 'base64'));
});
