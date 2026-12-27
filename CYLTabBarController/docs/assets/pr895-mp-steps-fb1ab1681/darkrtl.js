// The card in dark mode (argument 1 = dark) or right to left (rtl): long press the third tab and "More".
const fs = require('node:fs');
const L = require('./lib.js');
const [mode, OUT, SHOTS] = process.argv.slice(2);
(async () => {
  await L.init();
  await L.go('/pages/more-sheet/index'); await L.config({ tabs: 7, rtl: mode === 'rtl' });
  for (const key of ['tabC', 'cyl-more']) {
    const s = await L.state(); const bar = (await L.rects('bar', ['.cyl-tab']))['.cyl-tab'];
    const c = L.center(bar[s.slots.findIndex((x) => x.key === key)]);
    await L.down(c.x, c.y); await L.sleep(900); await L.up(c.x, c.y); await L.sleep(1200);
    const after = await L.state();
    const data = await L.ev(`function(){${L.PAGE}${L.BAR}var card=bar.selectComponent('#cyl-more-card');return {barDark:!!bar.data.cylIsDark,cardDark:!!bar.data.cylCardIsDark,cardRtl:!!bar.data.cylCardRtl,theme:wx.getAppBaseInfo().theme}}`);
    const g = await L.rects('more', ['.cyl-card-surface', '.cyl-card-title', '.cyl-card-icon', '.cyl-card-dot']);
    await L.shot(`${SHOTS}/${mode}-card-${key}.png`);
    const rec = { mode, key, open: after.press || after.more, ...data, card: g['.cyl-card-surface'][0], title: g['.cyl-card-title'][0], icon: g['.cyl-card-icon'][0], dot: g['.cyl-card-dot'][0], time: new Date().toISOString() };
    fs.appendFileSync(OUT, `${JSON.stringify(rec)}\n`); console.log(JSON.stringify(rec));
    await L.tap(195, 90); await L.sleep(1200);
  }
})().catch((e) => { console.error(e.stack); process.exit(1); });
