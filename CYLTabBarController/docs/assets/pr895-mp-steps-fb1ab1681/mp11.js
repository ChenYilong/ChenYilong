// MP11, Restore order under a host `bind:longpress`: real touches on the button, at most 60 holds.
// The hold time is the simulator's own: the timeStamp of touchend minus that of touchstart, as the page receives both.
// A hold of 340 to 499 ms passes when the host longpress fired, no tap followed and the order was restored.
const fs = require('node:fs');
const L = require('./lib.js');
const OUT = process.argv[2];
const CAP = 60;
const DEFAULT = 'tabA,tabB,tabC,tabD,tabE,|,tabF,tabG';
const WANT = 12; // stop early after this many holds inside the window

async function changedOrder() {
  let s = await L.state();
  if (!s.sheet) {
    const b = await L.rects('bar', ['.cyl-tab']);
    const m = L.center(b['.cyl-tab'][b['.cyl-tab'].length - 1]);
    await L.tap(m.x, m.y); await L.sleep(1300);
    s = await L.state();
    if (!s.sheet) return null;
  }
  if (s.list.join() === DEFAULT) {
    const g = (await L.rects('sheet', ['.cyl-sheet-grip']))['.cyl-sheet-grip'][0];
    const c = L.center(g);
    await L.down(c.x, c.y);
    for (let i = 1; i <= 5; i += 1) await L.move(c.x, c.y + i * 11);
    await L.up(c.x, c.y + 57); await L.sleep(900);
    s = await L.state();
  }
  return s.list.join() === DEFAULT ? null : s;
}

(async () => {
  await L.init();
  await L.ev("function(){wx.removeStorageSync('cyl-example.more-sheet.order');return 1}");
  await L.go('/pages/more-sheet/index');
  await L.config({ tabs: 7, hostLongPress: true });
  let gap = 250; let attempts = 0; let inWindow = 0; let setupFailures = 0;
  while (attempts < CAP && inWindow < WANT && setupFailures < 10) {
    const s0 = await changedOrder();
    // Restore order and Done share a class; Restore is there only when there are two such buttons.
    const buttons = s0 ? (await L.rects('sheet', ['.cyl-sheet-button']))['.cyl-sheet-button'] : [];
    const r = buttons.length > 1 ? buttons[0] : null;
    if (!r) { setupFailures += 1; continue; }
    const c = L.center(r);
    await L.clear();
    await L.hold(c.x, c.y, gap); await L.sleep(1200);
    const events = await L.log(); const s1 = await L.state();
    attempts += 1;
    const start = events.find((e) => e.h === 'touchstart'); const end = events.find((e) => e.h === 'touchend');
    const holdMs = start && end ? end.t - start.t : null;
    const rec = {
      attempt: attempts, requestGapMs: gap, holdMs, role: start && start.role,
      hostLongPress: events.some((e) => e.h === 'hostlongpress'), tap: events.some((e) => e.h === 'tap'),
      restored: s1.list.join() === DEFAULT && events.some((e) => e.h === 'reorder'), sheetStillOpen: s1.sheet,
      events: events.map((e) => `${e.h}@${e.t - (start ? start.t : 0)}`).join(' '), time: new Date().toISOString(),
    };
    rec.inWindow = holdMs !== null && holdMs >= 340 && holdMs <= 499;
    rec.result = !rec.restored ? 'fail' : !rec.inWindow ? 'restored, outside the window' : rec.hostLongPress && !rec.tap ? 'pass' : 'restored, no host longpress or a tap arrived';
    if (rec.inWindow) inWindow += 1;
    else if (holdMs !== null) gap = Math.max(0, Math.min(900, gap + Math.round((420 - holdMs) * 0.7)));
    fs.appendFileSync(OUT, `${JSON.stringify(rec)}\n`);
    console.log(attempts, gap, holdMs, rec.role, rec.hostLongPress, rec.tap, rec.result);
  }
  console.log('attempts', attempts, 'in window', inWindow, 'setup failures', setupFailures);
})().catch((e) => { console.error(e.stack); process.exit(1); });
