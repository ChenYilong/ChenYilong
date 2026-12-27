// The disabled-row check alone, three times for one styleType (argument 1); one JSON line per try to argument 2.
const fs = require('node:fs');
const L = require('./lib.js');
const [style, OUT] = process.argv.slice(2);
(async () => {
  await L.init();
  for (let i = 1; i <= 3; i += 1) {
    await L.go('/pages/more-sheet/index'); await L.config({ styleType: style, tabs: 7, disabledRow: true });
    const s = await L.state(); const bar = (await L.rects('bar', ['.cyl-tab']))['.cyl-tab'];
    const c = L.center(bar[s.slots.findIndex((x) => x.key === 'tabB')]);
    await L.down(c.x, c.y); await L.sleep(900); await L.up(c.x, c.y); await L.sleep(1000);
    const g = await L.rects('more', ['.cyl-card-row', '.cyl-card-row-disabled']);
    const r = g['.cyl-card-row'][1]; await L.clear();
    await L.tap(Math.round(r.l + r.w / 2), Math.round(r.t + r.h / 2)); await L.sleep(1200);
    const events = (await L.log()).map((e) => e.h); const after = await L.state();
    const rec = { style, try: i, styleTypeSeen: s.styleType, disabledRows: g['.cyl-card-row-disabled'].length, stillOpen: after.press, events, pass: g['.cyl-card-row-disabled'].length === 1 && after.press && !events.includes('longpressitem'), time: new Date().toISOString() };
    fs.appendFileSync(OUT, `${JSON.stringify(rec)}\n`); console.log(JSON.stringify(rec));
  }
})().catch((e) => { console.error(e.stack); process.exit(1); });
