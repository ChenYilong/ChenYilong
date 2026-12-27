// Adds probe hooks to a COPY of the example. The library files are not changed.
const fs = require('node:fs');
const R = process.argv[2] + '/miniprogram/';
const rd = (f) => fs.readFileSync(R + f, 'utf8');
let js = rd('pages/more-sheet/index.js');
const hooks = `
  probe(h, e) {
    const app = getApp(); app.globalData = app.globalData || {};
    (app.globalData.__probe = app.globalData.__probe || []).push({ h, t: e && e.timeStamp, role: e && e.target && e.target.dataset && e.target.dataset.role });
  },
  probeTouchStart(e) { this.probe('touchstart', e); },
  probeTouchEnd(e) { this.probe('touchend', e); },
  probeTap(e) { this.probe('tap', e); },
  probeLongPress(e) { this.probe('hostlongpress', e); },
  probeConfig(o) {
    const cfg = cylMoreSheetConfiguration({ tabs: o.tabs });
    if (o.styleType) cfg.CYLTabBarControllerStyleType = o.styleType;
    if (o.symmetric === false) cfg.CYLTabBarControllerPlusButton.CYLPlusButtonKeepsItemsSymmetric = false;
    if (o.plus === false) delete cfg.CYLTabBarControllerPlusButton;
    this.setData({ tabs: o.tabs, configuration: cfg, selected: 'tabA', hostLongPress: Boolean(o.hostLongPress) });
  },
`;
js = js.replace('\n  onLoad() {', hooks + '\n  onLoad() {').replace("chosen: '',\n  },", "chosen: '',\n    hostLongPress: false,\n  },");
js = js.replace('cylOnReorder(event) {', "cylOnReorder(event) {\n    this.probe('reorder', event);");
js = js.replace('cylOnSelect(event) {', "cylOnSelect(event) {\n    this.probe('select:' + event.detail.identifier, event);");
js = js.replace('cylOnLongPressItem(event) {', "cylOnLongPressItem(event) {\n    this.probe('longpressitem', event);");
fs.writeFileSync(R + 'pages/more-sheet/index.js', js);
let x = rd('pages/more-sheet/index.wxml');
const bar = x.match(/<cyl-tab-bar [\s\S]*?\/>/)[0];
x = x.replace(bar, `<view bindtouchstart="probeTouchStart" bindtouchend="probeTouchEnd" bindtap="probeTap">\n  ${bar.replace('<cyl-tab-bar ', '<cyl-tab-bar wx:if="{{hostLongPress}}" bind:longpress="probeLongPress" ')}\n  ${bar.replace('<cyl-tab-bar ', '<cyl-tab-bar wx:else ')}\n  </view>`);
fs.writeFileSync(R + 'pages/more-sheet/index.wxml', x);
// native components page: the current demo script plus the canvas painting of the earlier probe
let n = js.replace('\n  onLoad() {', `
  onReady() {
    wx.createSelectorQuery().select('#nc-canvas2d').fields({ node: true, size: true }).exec((res) => {
      const node = res && res[0] && res[0].node;
      if (node) { const c = node.getContext('2d'); c.fillStyle = '#e44'; c.fillRect(0, 0, 400, 400); }
    });
    const l = wx.createCanvasContext('legacy'); l.setFillStyle('#44e'); l.fillRect(0, 0, 400, 400); l.draw();
  },
  ncLog(e) { const a = getApp(); a.globalData = a.globalData || {}; (a.globalData.__nc = a.globalData.__nc || []).push(e.currentTarget.dataset.n + ':' + e.type); },

  onLoad() {`);
fs.writeFileSync(R + 'pages/nc/index.js', n);
const app = JSON.parse(rd('app.json')); app.pages.push('pages/nc/index');
fs.writeFileSync(R + 'app.json', JSON.stringify(app, null, 2));
