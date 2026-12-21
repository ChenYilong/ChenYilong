async () => {
  const sleep = t => new Promise(r => setTimeout(r, t));
  const info = await window.load(undefined, 588, 900);
  const c = document.getElementById('c');
  const px = (x, y) => { const t = document.createElement('canvas'); t.width = 588; t.height = 900;
    const g = t.getContext('2d'); g.drawImage(c, 0, 0); return [...g.getImageData(x, y, 1, 1).data]; };
  const out = { contents: info.contents, props: info.props, stateMachines: r.stateMachineNames, artboard: r.activeArtboard, corner: {} };
  let at = 0;
  for (const t of [50, 400, 2000]) { await sleep(t - at); at = t; out.corner[t] = px(3, 3); }
  const vm = r.viewModelInstance;
  const browTop = () => { for (let y = 191; y < 240; y++) if (px(160, y)[0] < 90) return y; return null; };
  const watch = async (ms) => { const s = { brow: new Set(), mouth: new Set(), mouthChanges: 0, blinks: 0 }; let shut = false, last = null; const end = performance.now() + ms;
    while (performance.now() < end) { await new Promise(requestAnimationFrame);
      const e = px(160, 322)[0] > 120; if (e && !shut) s.blinks++; shut = e;
      const m = px(295, 463).join(); if (last !== null && m !== last) s.mouthChanges++; last = m;
      s.brow.add(browTop()); s.mouth.add(m); }
    return { blinks: s.blinks, mouthChanges: s.mouthChanges, brow: [...s.brow].sort(), mouthColours: s.mouth.size }; };
  out.idle16s = await watch(16500);
  vm.trigger('talk').trigger(); out.talk = await watch(1800);
  vm.boolean('talking').value = true; out.talkingOn = await watch(3300);
  vm.boolean('talking').value = false; await sleep(200); out.talkingOff = await watch(600);
  await sleep(100); vm.trigger('blink').trigger(); out.blinkTrigger = await watch(500);
  return out;
}
