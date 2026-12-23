# usage: py -3 frames43h2.py <sha> <scratch dir> <final dir>     (lock held; entry HAP installed; last step of block C)
# second try of W4 only: in block C the injected move lasted 5 s and was over before HOME arrived at +5.1 s; here it lasts 14 s. The first try is kept in block C.
# W3: countdown in FOUR panels: idle, RUNNING (value line "state 1, left N" in the picture), finished, after Reset. W4: a drag cancelled by HOME; the move is short (25, 8 px)
# so that the value line stays short, and the line is checked to lie inside the picture up to its last word "true". Writes evidence43h.txt. Nothing is retried.
import sys
src = open('<LOGS>/r43/shots.py', encoding='utf-8').read().replace('\nrun()\n', '\n')
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], 'x', sys.argv[3]]
exec(compile(src, 'shots.py', 'exec'))
LOG = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)
def step(name, fn):
    try: fn()
    except Exception as e: say(f'STEP {name} FAILED: {type(e).__name__}: {e}')
def rows(img, nodes, ids, pad_top=140, pad_bottom=40):
    b = [find(nodes, i)['box'] for i in ids]
    return img.crop((0, max(min(x[1] for x in b) - pad_top, 0), img.width, min(max(x[3] for x in b) + pad_bottom, img.height)))
def inpic(label, img, nodes, nid, want):
    n = find(nodes, nid); t = n['text']; x1, y1, x2, y2 = n['box']
    ok = x1 >= 0 and x2 <= img.width and x2 > x1 and want(t)
    say(f'{label}: value line {t!r}, box {n["box"]}, picture width {img.width}: {"PASS" if ok else "FAIL"} (whole line inside the picture, expected text)')
    return ok
RD = 'cyl-all-p2-cd-readout'; IT = 'cyl-all-p2-countdown'; ALL = [IT, 'cyl-all-p2-cd-start', RD]
def click(n): x, y = center(n); sh(f'uitest uiInput click {x} {y}')
def w3():
    open_screen('parity-batch-2-5', CYLDemoLanguage='en', cylColorMode='light')
    wait_for('cyl-all-p2-cd-start', 60); time.sleep(2)
    nodes = dump(); st, rd, rs = (find(nodes, i) for i in ('cyl-all-p2-cd-start', 'cyl-all-p2-cd-read', 'cyl-all-p2-cd-reset'))
    click(rd); time.sleep(0.8); n0 = dump(); i0 = snap('w3-idle')
    t0 = time.time(); click(st); time.sleep(0.3); click(rd); time.sleep(0.2)
    i1 = snap('w3-running'); t1 = time.time() - t0; n1 = dump(); t2 = time.time() - t0
    say(f'W3 running: picture finished at +{t1:.1f} s after the Start tap, layout dump at +{t2:.1f} s reads {text_of(n1, RD)!r}, item {text_of(n1, IT)!r}')
    prev = None
    while time.time() - t0 < 10:
        time.sleep(0.4); n = dump(); cur = text_of(n, RD)
        if cur != prev: say(f'W3 t={time.time() - t0:5.1f}s readout {cur!r}'); prev = cur
    n2 = dump(); i2 = snap('w3-finished')
    click(rs); time.sleep(1.0); n3 = dump(); i3 = snap('w3-reset')
    inpic('W3 idle', i0, n0, RD, lambda t: t.startswith('state 0')); inpic('W3 running (dump after the picture)', i1, n1, RD, lambda t: t.startswith('state 1'))
    inpic('W3 finished', i2, n2, RD, lambda t: t.startswith('state 2')); inpic('W3 after Reset', i3, n3, RD, lambda t: t.startswith('state 0'))
    pan = []
    for im, nd, lab in ((i0, n0, 'idle'), (i1, n1, f'running, picture at +{t1:.1f} s'), (i2, n2, 'finished (Start 5 s ran out)'), (i3, n3, 'after Reset')):
        c = rows(im, nd, ALL); pan.append((c.resize((int(c.width * 0.6), int(c.height * 0.6))), lab))
    compose('w3-countdown-four-states', pan, f'(W3) combined page, countdown idle, running, finished, after Reset. Dumps read: {text_of(n0, RD)!r}, {text_of(n1, RD)!r} (at +{t2:.1f} s), {text_of(n2, RD)!r}, {text_of(n3, RD)!r}', 'light mode, English, panels scaled to 60%')
LG = 'cyl-all-p4-drag-log'; DI = 'cyl-all-p4-drag-item'
def w4():
    open_screen('parity-batch-2-5', CYLDemoLanguage='en', cylColorMode='light')
    wait_for('cyl-all-p2-cd-start', 60); time.sleep(1.5)
    sh('uitest uiInput swipe 40 2200 40 700 600'); time.sleep(1.5); wait_for(DI, 20)
    n0 = dump(); it = find(n0, DI); x, y = center(it); i0 = snap('w4-before'); say('W4 before: item box', it['box'], 'log', repr(text_of(n0, LG)))
    sh(f'(uinput -T -d {x} {y} -m {x} {y} {x + 25} {y + 8} 14000 >/dev/null 2>&1 &)'); t0 = time.time(); n1 = n0
    while time.time() - t0 < 20:
        n1 = dump()
        if text_of(n1, LG) != 'no drag yet': break
    i1 = snap('w4-during'); t1 = time.time() - t0; say(f'W4 during: log {text_of(n1, LG)!r}, picture at +{t1:.1f} s, item box {find(n1, DI)["box"]}')
    while time.time() - t0 < 3.6: time.sleep(0.1)
    sh('uitest uiInput keyEvent Home'); say(f'W4 HOME at +{time.time() - t0:.1f} s'); time.sleep(3)
    sh(f'aa start -b {BUNDLE} -a EntryAbility'); time.sleep(3)
    n2 = dump(); i2 = snap('w4-after'); time.sleep(3); n3 = dump()
    say(f'W4 after HOME and return: log {text_of(n2, LG)!r}, item box {find(n2, DI)["box"]}; 3 s later log {text_of(n3, LG)!r}')
    inpic('W4 after', i2, n2, LG, lambda t: t.endswith('true') and 'cancelled' in t)
    pan = []
    for im, nd, lab in ((i0, n0, 'before'), (i1, n1, f'finger down and moving (+{t1:.1f} s)'), (i2, n2, 'after HOME cancelled it')):
        c = rows(im, nd, [DI, LG], 160, 80); pan.append((c.resize((int(c.width * 0.75), int(c.height * 0.75))), lab))
    compose('w4-cancelled-drag', pan, f'(W4) combined page, dragMovesView true: before, finger down and moving, after HOME cancelled the touch. Value line at the end: {text_of(n2, LG)!r}', 'light mode, English, panels scaled to 75%')
step('w4', w4)
open(os.path.join(OUT, 'evidence43h2.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
