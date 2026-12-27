// The Mini Program status rows: layout, "More" and card, for one styleType (argument 1). Writes one JSON line per check to argument 2.
const fs = require('node:fs');
const L = require('./lib.js');
const [style, OUT, SHOTS] = process.argv.slice(2);
const check = (column, name, pass, seen) => { fs.appendFileSync(OUT, `${JSON.stringify({ style, column, name, pass: Boolean(pass), seen, time: new Date().toISOString() })}\n`); console.log(pass ? 'pass' : 'FAIL', column, name, JSON.stringify(seen).slice(0, 220)); };
const keys = (s) => s.slots.map((x) => x.key).join(' ');
const slot = (s, k) => s.slots.find((x) => x.key === k);
const bar = async () => (await L.rects('bar', ['.cyl-tab']))['.cyl-tab'];
const extra = () => L.ev(`function(){${L.PAGE}${L.BAR}var d=bar.data;var m=(d.cylSlots||[]).filter(function(x){return x.isMore})[0];return {looks:!!(m&&m.looksSelected),dot:!!(m&&m.showsDot),dark:!!d.cylIsDark,rows:((bar.selectComponent('#cyl-more-card')||{data:{}}).data.rows||d.cylCardRows||[]).map(function(r){return {key:r.key,title:r.title,accessory:r.accessory,enabled:r.enabled,icon:!!r.hasIcon,create:!!r.isCreate}})}}`);
const slotCenter = async (key) => { const s = await L.state(); const r = await bar(); return L.center(r[s.slots.findIndex((x) => x.key === key)]); };
// rectangles from the bar are in the order of the slots only left to right; right to left mirrors them
async function setup(o) { await L.go('/pages/more-sheet/index'); await L.config({ styleType: style, tabs: 7, ...o }); }
async function press(key, ms = 900) { const c = await slotCenter(key); await L.clear(); await L.down(c.x, c.y); await L.sleep(ms); await L.up(c.x, c.y); await L.sleep(1000); return c; }
async function tapKey(key) { const c = await slotCenter(key); await L.clear(); await L.tap(c.x, c.y); await L.sleep(1300); }
const events = async () => (await L.log()).map((e) => e.h).filter((h) => !/^(touch|tap$)/.test(h));
const L_ = 'ABCDEFGH';
function expected(n, rtl) {
  const tabs = [...L_.slice(0, n)].map((c) => `tab${c}`);
  let out;
  if (n >= 3 && n % 2 === 1) { const v = n - 1; out = tabs.slice(0, v - 1); out.splice(v / 2, 0, 'plus'); out.push('cyl-more'); } else { out = tabs.slice(); out.splice(Math.floor(n / 2), 0, 'plus'); }
  return out.join(' ');
}

async function layout() {
  for (const [n, rtl] of [[1, false], [2, false], [3, false], [4, false], [5, false], [6, false], [7, false], [8, false], [4, true], [7, true]]) {
    await setup({ tabs: n, rtl });
    const s = await L.state(); const r = await bar();
    const widths = r.map((x) => x.w); const plusAt = s.slots.findIndex((x) => x.plus); const plus = L.center(r[plusAt] || r[0]);
    const exact = r[plusAt] ? r[plusAt].l + r[plusAt].w / 2 : null;
    const xs = r.map((x) => x.l);
    const mirrored = rtl ? xs.every((v, i) => i === 0 || v < xs[i - 1]) : xs.every((v, i) => i === 0 || v > xs[i - 1]);
    check('layout', `${n} tabs${rtl ? ', right to left' : ''}`, keys(s) === expected(n, rtl) && Math.max(...widths) - Math.min(...widths) <= 0.6 && (n < 2 || Math.abs(exact - 195) <= 0.6) && mirrored,
      { slots: keys(s), widths: `${Math.min(...widths)}-${Math.max(...widths)}`, plusCentre: exact, leftEdges: xs.join(','), styleType: s.styleType, itemStyle: s.itemStyle, plusX: plus.x });
  }
}

async function more() {
  await setup({});
  let s = await L.state(); let x = await extra();
  check('more', 'closed: "More" last and not selected', s.slots.at(-1).key === 'cyl-more' && !x.looks, { slots: keys(s), looks: x.looks });
  await L.shot(`${SHOTS}/${style}-bar.png`);
  await tapKey('cyl-more'); s = await L.state(); x = await extra(); let ev = await events();
  check('more', 'tap: sheet opens, nothing selected, "More" looks selected', s.sheet && s.pageSel === 'tabA' && !ev.some((e) => e.startsWith('select')) && x.looks, { sheet: s.sheet, page: s.pageSel, events: ev, looks: x.looks, list: s.list.join(' ') });
  await L.shot(`${SHOTS}/${style}-sheet.png`);
  const done = (await L.rects('sheet', ['.cyl-sheet-button']))['.cyl-sheet-button'].at(-1); const d = L.center(done);
  await L.tap(d.x, d.y); await L.sleep(1200); s = await L.state(); x = await extra();
  check('more', 'Done: sheet closes, "More" not selected', !s.sheet && !x.looks && s.pageSel === 'tabA', { sheet: s.sheet, looks: x.looks, page: s.pageSel });
  await L.ev(`function(){${L.PAGE}${L.BAR}bar.cylShowBadge('tabF');return 1}`); await L.sleep(900);
  x = await extra(); let n = (await L.rects('bar', ['.cyl-more-badge-dot']))['.cyl-more-badge-dot'].length;
  check('more', 'badge on a folded tab: dot on "More"', x.dot && n === 1, { dot: x.dot, drawn: n });
  await L.shot(`${SHOTS}/${style}-dot.png`);
  await L.ev(`function(){${L.PAGE}${L.BAR}bar.cylClearBadge('tabF');return 1}`); await L.sleep(900);
  x = await extra(); n = (await L.rects('bar', ['.cyl-more-badge-dot']))['.cyl-more-badge-dot'].length;
  check('more', 'badge cleared: no dot', !x.dot && n === 0, { dot: x.dot, drawn: n });
  await tapKey('cyl-more');
  const rows = (await L.rects('sheet', ['.cyl-sheet-row']))['.cyl-sheet-row']; s = await L.state();
  const at = s.list.filter((k) => k !== '|').indexOf('tabF'); const row = rows[at];
  await L.clear(); await L.tap(120, Math.round(row.t + row.h / 2)); await L.sleep(1500);
  if ((await L.state()).sheet) { // a folded row can be below the medium height: raise the sheet and tap again
    const g = L.center((await L.rects('sheet', ['.cyl-sheet-grabber']))['.cyl-sheet-grabber'][0]); await L.tap(g.x, g.y); await L.sleep(900);
    const r2 = (await L.rects('sheet', ['.cyl-sheet-row']))['.cyl-sheet-row'][at]; await L.clear(); await L.tap(120, Math.round(r2.t + r2.h / 2)); await L.sleep(1500);
  }
  s = await L.state(); x = await extra(); ev = await events();
  check('more', 'folded tab chosen in the sheet: selected, "More" looks selected', !s.sheet && s.pageSel === 'tabF' && x.looks, { sheet: s.sheet, page: s.pageSel, looks: x.looks, events: ev });
  await L.shot(`${SHOTS}/${style}-folded-selected.png`);
  for (const [name, o] of [['symmetric false', { symmetric: false }], ['no PlusButton', { plus: false }]]) {
    await setup(o); s = await L.state(); await tapKey(s.slots.at(-1).key); const t = await L.state();
    check('more', `${name}: no "More", every tab drawn, last tab selects, no sheet`, !slot(s, 'cyl-more') && s.slots.filter((y) => !y.plus).length === 7 && !t.sheet && t.pageSel === 'tabG', { slots: keys(s), sheet: t.sheet, page: t.pageSel });
  }
}

const cardRects = () => L.rects('more', ['.cyl-card-surface', '.cyl-card-row', '.cyl-card-dot', '.cyl-card-check', '.cyl-card-row-disabled', '.cyl-card-veil']);
const open = async () => { const s = await L.state(); return s.more || s.press; };
const tapRow = async (i) => { const r = (await cardRects())['.cyl-card-row'][i]; await L.clear(); await L.tap(Math.round(r.l + r.w / 2), Math.round(r.t + r.h / 2)); await L.sleep(1200); };
const outside = async () => { await L.clear(); await L.tap(195, 90); await L.sleep(1200); };

async function card() {
  await setup({});
  const want = { tabA: ['Row 1'], tabB: ['Row 1', 'Row 2'], tabC: ['Row 1', 'Row 2', 'Row 3', 'Row 4', 'New item'], plus: ['Row 1', 'New item'] };
  for (const [key, titles] of Object.entries(want)) {
    await press(key);
    const s = await L.state(); const x = await extra(); const g = await cardRects(); const ev = await events();
    const c = g['.cyl-card-surface'][0] || {}; const control = (await bar())[s.slots.findIndex((y) => y.key === key)];
    check('card', `long press ${key}: card of its rows, nothing selected`, s.press && !s.sheet && s.pageSel === 'tabA' && !ev.some((e) => e.startsWith('select') || e === 'plustap') && g['.cyl-card-row'].length === titles.length,
      { open: s.press, rows: x.rows.map((r) => `${r.title}${r.accessory === 'dot' ? ' (dot)' : ''}${r.icon ? '' : ' (no icon)'}${r.create ? ' (create)' : ''}`), dots: g['.cyl-card-dot'].length, card: c, gapToControl: Math.round((control.t - (c.t + c.h)) * 10) / 10, sideMargin: Math.min(c.l, 390 - c.l - c.w), rowPitch: g['.cyl-card-row'].length > 1 ? g['.cyl-card-row'][1].t - g['.cyl-card-row'][0].t : g['.cyl-card-row'][0]?.h, events: ev });
    await L.shot(`${SHOTS}/${style}-card-${key}.png`);
    await outside();
    check('card', `${key}: a tap outside closes it`, !(await open()), { events: await events() });
  }
  await press('tabC'); await tapRow(1); let s = await L.state(); let ev = await events();
  check('card', 'a chosen row: longpressitem, card closed, no select', !s.press && ev.includes('longpressitem') && !ev.some((e) => e.startsWith('select')) && s.pageSel === 'tabA', { events: ev, page: s.pageSel });
  await press('tabD'); s = await L.state();
  check('card', 'a tab without rows: no card', !s.press && !s.more && !s.sheet, { press: s.press, more: s.more, page: s.pageSel });
  for (const [name, key] of [['a tap on a tab of the bar', 'tabB'], ['a tap on the PlusButton', 'plus']]) {
    await setup({}); await press('tabC'); const c = await slotCenter(key); await L.clear(); await L.tap(c.x, c.y); await L.sleep(1200);
    s = await L.state(); ev = await events();
    check('card', `close by ${name}: nothing selected`, !s.press && s.pageSel === 'tabA' && !ev.some((e) => e.startsWith('select') || e === 'plustap'), { press: s.press, page: s.pageSel, events: ev });
  }
  await setup({}); await press('tabC'); await L.config({ styleType: style, tabs: 5 });
  check('card', 'close by a reload of the tabs', !(await open()), { open: await open() });
  await setup({ disabledRow: true }); await press('tabB'); let x = await extra(); let g = await cardRects(); await tapRow(1); s = await L.state(); ev = await events();
  check('card', 'a disabled row does nothing', g['.cyl-card-row-disabled'].length === 1 && s.press && !ev.includes('longpressitem'), { disabledRows: g['.cyl-card-row-disabled'].length, rows: x.rows.map((r) => r.enabled), stillOpen: s.press, events: ev });
  await outside();

  await setup({}); await press('cyl-more');
  s = await L.state(); x = await extra(); ev = await events();
  check('card', 'long press "More": card of the folded tabs, no sheet, nothing selected', s.more && !s.sheet && s.pageSel === 'tabA' && !ev.some((e) => e.startsWith('select')) && x.rows.length === 2 && x.looks, { more: s.more, sheet: s.sheet, rows: x.rows.map((r) => r.title), looks: x.looks, events: ev });
  await L.shot(`${SHOTS}/${style}-card-more.png`);
  await tapRow(0); s = await L.state(); x = await extra(); ev = await events();
  check('card', 'a row of the "More" card: tab selected, "More" looks selected', !s.more && s.pageSel === 'tabF' && x.looks && ev.some((e) => e === 'select:tabF'), { page: s.pageSel, looks: x.looks, events: ev });
  await L.ev(`function(){${L.PAGE}${L.BAR}bar.cylShowBadge('tabG');return 1}`); await L.sleep(900);
  await press('cyl-more'); x = await extra(); g = await cardRects();
  check('card', '"More" card: check mark on the current tab, dot on a badged tab', x.rows.map((r) => r.accessory).join() === 'check,dot' && g['.cyl-card-check'].length === 1 && g['.cyl-card-dot'].length === 1, { accessories: x.rows.map((r) => r.accessory) });
  await L.shot(`${SHOTS}/${style}-card-more-marks.png`);
  await outside();
  check('card', '"More" card: a tap outside closes it', !(await open()), {});
}

(async () => {
  await L.init();
  await L.ev("function(){wx.removeStorageSync('cyl-example.more-sheet.order');return 1}");
  for (const part of (process.env.PARTS || 'layout,more,card').split(',')) {
    try { await { layout, more, card }[part](); } catch (e) { check(part, 'script stopped', false, { error: String(e.message).slice(0, 300) }); }
  }
})().catch((e) => { console.error(e.stack); process.exit(1); });
