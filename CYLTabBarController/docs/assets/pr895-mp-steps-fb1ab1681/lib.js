// Sends real coordinate touches and reads page state in the simulator, over a local HTTP port.
const PORT = Number(process.env.PROBE_PORT || 58210);
const PROJECT = process.env.PROBE_PROJECT;
const CLIENT = process.env.PROBE_CLIENT || 'probe';
let session = null, id = 1;
const sse = (t) => { let d = null; for (const l of t.split('\n')) if (l.startsWith('data: ')) d = l.slice(6); return d ? JSON.parse(d) : null; };
async function rpc(body, tool) {
  const headers = { 'content-type': 'application/json', accept: 'application/json, text/event-stream', 'x-wechatide-mcp-entry': 'skill-call' };
  if (tool) headers['x-wechatide-requested-tool'] = tool;
  if (session) headers['mcp-session-id'] = session;
  const r = await fetch(`http://127.0.0.1:${PORT}/mcp`, { method: 'POST', headers, body: JSON.stringify(body), signal: AbortSignal.timeout(90000) });
  if (r.headers.get('mcp-session-id')) session = r.headers.get('mcp-session-id');
  const txt = await r.text();
  if (!r.ok) throw new Error('HTTP ' + r.status + ' ' + txt.slice(0, 300));
  return (r.headers.get('content-type') || '').includes('event-stream') ? sse(txt) : (txt.trim() ? JSON.parse(txt) : null);
}
async function init() {
  await rpc({ jsonrpc: '2.0', id: 'init', method: 'initialize', params: { protocolVersion: '2025-03-26', capabilities: {}, clientInfo: { name: CLIENT, version: '1.0.0' } } });
  try { await rpc({ jsonrpc: '2.0', method: 'notifications/initialized' }); } catch (e) { /* no reply expected */ }
}
const call = (name, args = {}) => rpc({ jsonrpc: '2.0', id: id++, method: 'tools/call', params: { name, arguments: { project: PROJECT, ...args } } }, name);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function ev(fnSource) {
  const r = await call('automation_evaluate', { action: 'evaluate', fnSource });
  try { return r.result.structuredContent.result.result; } catch (e) { return { err: JSON.stringify(r).slice(0, 400) }; }
}
const act = (action, args) => call('automation_element_action', { action, ...args });
const tap = (x, y) => act('tap', { x, y });
const down = (x, y) => act('touchstart', { x, y });
const move = (x, y) => act('touchmove', { x, y });
const up = (x, y) => act('touchend', { x, y });
async function hold(x, y, gap) { const a = down(x, y); await sleep(gap); const b = up(x, y); await Promise.all([a, b]); }
const PAGE = 'var ps=getCurrentPages();var pg=ps[ps.length-1];';
// an asynchronous selector query: `body` puts the result on globalData.__q
async function query(body) {
  await ev(`function(){${PAGE}getApp().globalData=getApp().globalData||{};getApp().globalData.__q=null;${body};return 1}`);
  for (let i = 0; i < 30; i += 1) { await sleep(150); const r = await ev('function(){return getApp().globalData.__q}'); if (r !== null && r !== undefined && !(r && r.err)) return r; }
  return null;
}
const BAR = "var bar=pg.selectComponent('#cyl-more-sheet-tab-bar');";
// rectangles of `selectors` inside the bar ('bar'), its sheet ('sheet') or its cards ('more' / 'press')
function rects(where, selectors) {
  const scope = { bar: 'bar', sheet: "bar.selectComponent('#cyl-more-sheet')", more: "bar.selectComponent('#cyl-more-card')", press: "bar.selectComponent('#cyl-press-card')" }[where];
  return query(`${BAR}var sc=${scope};if(!sc){getApp().globalData.__q={}}else{var q=wx.createSelectorQuery().in(sc);var s=${JSON.stringify(selectors)};s.forEach(function(x){q.selectAll(x).boundingClientRect()});q.exec(function(r){var o={};s.forEach(function(x,i){o[x]=(r[i]||[]).map(function(e){return {l:Math.round(e.left*10)/10,t:Math.round(e.top*10)/10,w:Math.round(e.width*10)/10,h:Math.round(e.height*10)/10}})});getApp().globalData.__q=o})}`);
}
const center = (r) => ({ x: Math.round(r.l + r.w / 2), y: Math.round(r.t + r.h / 2) });
const state = () => ev(`function(){${PAGE}${BAR}var s=bar.selectComponent('#cyl-more-sheet');var d=bar.data;return {tabs:pg.data.tabs,pageSel:pg.data.selected,sheet:!!d.cylSheetOpen,more:!!d.cylMoreOpen,press:!!d.cylPressOpen,detent:s&&s.data.detent,list:(s&&s.data.list||[]).map(function(r){return r.kind==='split'?'|':r.key}),slots:(d.cylSlots||[]).map(function(x){return {key:x.key,selected:!!x.selected,plus:!!x.isPlusButton}}),styleType:d.cylStyleType,itemStyle:d.cylItemStyle}}`);
const log = () => ev('function(){return (getApp().globalData&&getApp().globalData.__probe)||[]}');
const clear = () => ev('function(){getApp().globalData=getApp().globalData||{};getApp().globalData.__probe=[];return 1}');
async function go(url) { await ev(`function(){wx.reLaunch({url:${JSON.stringify(url)}});return 1}`); await sleep(3500); }
async function config(o) { await ev(`function(){${PAGE}pg.probeConfig(${JSON.stringify(o)});return 1}`); await sleep(1200); }
async function shot(file) {
  const r = await call('simulator_screenshot', {});
  const p = r.result.structuredContent.path || r.result.structuredContent.result.path;
  require('node:fs').copyFileSync(p, file.replace(/\.png$/, require('node:path').extname(p)));
  return p;
}
module.exports = { init, call, rpc, sleep, ev, act, tap, down, move, up, hold, query, rects, center, state, log, clear, go, config, shot, PAGE, BAR };
