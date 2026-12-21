async () => {
  const sleep = t => new Promise(r => setTimeout(r, t));
  await window.load(undefined, 588, 900);
  const c = document.getElementById('c'); const out = {};
  const px = (x, y) => { const t = document.createElement('canvas'); t.width = 588; t.height = 900;
    const g = t.getContext('2d'); g.drawImage(c, 0, 0); return g.getImageData(x, y, 1, 1).data; };
  const frame = () => new Promise(requestAnimationFrame);
  const grab = () => c.toDataURL('image/png').split(',')[1];
  const until = async (f) => { for (let i = 0; i < 600; i++) { await frame(); if (f()) return grab(); } return null; };
  await sleep(300); await frame(); out.still = grab();
  r.viewModelInstance.boolean('talking').value = true;
  out.open = await until(() => px(295, 463)[1] < 90);
  r.viewModelInstance.boolean('talking').value = false; await sleep(300);
  r.viewModelInstance.trigger('blink').trigger();
  out.blink = await until(() => px(160, 322)[0] > 120);
  await sleep(400);
  const box = c.getBoundingClientRect();
  for (const [n, x, y] of [['mouse_up_left', 20, 20], ['mouse_down_right', 570, 880]]) {
    for (let i = 0; i < 4; i++) { c.dispatchEvent(new MouseEvent('mousemove', { clientX: box.left + x + i, clientY: box.top + y, bubbles: true })); await sleep(120); }
    await sleep(300); await frame(); out[n] = grab();
  }
  return out;
}
