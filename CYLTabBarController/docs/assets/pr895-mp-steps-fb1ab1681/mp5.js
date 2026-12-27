// MP5: native components on the page under the More sheet, at both heights; the 2d canvas with and without z-index -1.
// Writes one JSON line per case to argument 1 and the screenshots to argument 2.
const fs = require('node:fs');
const L = require('./lib.js');
const [OUT, SHOTS] = process.argv.slice(2);
const parts = [['input', 105, 350], ['textarea', 285, 360], ['canvas2d', 105, 445], ['canvaslegacy', 285, 445], ['map', 105, 560], ['video', 285, 560], ['live', 105, 655], ['camera', 285, 655]];
const nc = () => L.ev('function(){return (getApp().globalData&&getApp().globalData.__nc)||[]}');
const clearNc = () => L.ev('function(){getApp().globalData=getApp().globalData||{};getApp().globalData.__nc=[];return 1}');
const rec = (o) => { fs.appendFileSync(OUT, `${JSON.stringify({ ...o, time: new Date().toISOString() })}\n`); console.log(JSON.stringify(o)); };

async function openSheet(detent) {
  let s = await L.state();
  if (!s.sheet) {
    const r = (await L.rects('bar', ['.cyl-tab']))['.cyl-tab']; const m = L.center(r[r.length - 1]);
    await L.tap(m.x, m.y); await L.sleep(1300); s = await L.state();
  }
  if (s.sheet && s.detent !== detent) {
    const g = L.center((await L.rects('sheet', ['.cyl-sheet-grabber']))['.cyl-sheet-grabber'][0]);
    await L.tap(g.x, g.y); await L.sleep(900); s = await L.state();
  }
  return s;
}
async function closeSheet() {
  if (!(await L.state()).sheet) return;
  const d = L.center((await L.rects('sheet', ['.cyl-sheet-button']))['.cyl-sheet-button'].at(-1));
  await L.tap(d.x, d.y); await L.sleep(1200);
}

(async () => {
  await L.init();
  await L.ev("function(){wx.removeStorageSync('cyl-example.more-sheet.order');return 1}");
  await L.go('/pages/nc/index');
  await L.config({ tabs: 7 });
  await L.shot(`${SHOTS}/mp5-closed.png`);
  for (const z of ['auto', '-1']) {
    await L.ev(`function(){${L.PAGE}pg.setData({ncz:${JSON.stringify(z)}});return 1}`); await L.sleep(900);
    for (const detent of ['medium', 'large']) {
      const s = await openSheet(detent);
      const top = (await L.rects('sheet', ['.cyl-sheet']))['.cyl-sheet'][0].t;
      await L.shot(`${SHOTS}/mp5-z${z}-${detent}.png`);
      const taps = [];
      for (const [name, x, y] of parts) {
        const now = await openSheet(detent);
        if (!now.sheet || y < top) { taps.push({ name, skipped: true }); continue; }
        await clearNc(); await L.tap(x, y); await L.sleep(600);
        taps.push({ name, componentEvents: await nc(), sheetOpenAfter: (await L.state()).sheet });
      }
      rec({ canvasZIndex: z, detent: s.detent, sheetOpen: s.sheet, sheetTop: top, taps });
      await closeSheet();
    }
  }
})().catch((e) => { console.error(e.stack); process.exit(1); });
