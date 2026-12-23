# usage: frames35.py <sha> <scratch dir> <final dir>   hand drive of the combined page: W3 (countdown finished + reset) and W4 (cancelled drag)
import sys, os as _os
_os_env = lambda k, d: _os.environ.get(k, d)
src = open('<LOGS>/r37/shots.py', encoding='utf-8').read().replace('\nrun()\n', '\n')
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], 'x', sys.argv[3]]
exec(compile(src, 'shots.py', 'exec'))
LOG = []
DX = int(_os_env('W4DX', '200')); DY = int(_os_env('W4DY', '60'))
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); LOG.append(s)

def desc(nodes, nid):
    n = find(nodes, nid); return None if not n else (n['text'], n['box'])

def inside(nodes, box):
    x1, y1, x2, y2 = box
    return [(n['id'], n['type'], n['text'], n['box']) for n in nodes if n['box'][0] >= x1 - 2 and n['box'][2] <= x2 + 2 and n['box'][1] >= y1 - 2 and n['box'][3] <= y2 + 2 and n['box'][2] > n['box'][0]]

def crop_rows(img, nodes, top_id, bottom_id, pad_top=140, pad_bottom=40):
    t, b = find(nodes, top_id), find(nodes, bottom_id)
    return img.crop((0, max(t['box'][1] - pad_top, 0), img.width, min(b['box'][3] + pad_bottom, img.height)))

def cd1():
    open_screen('parity-batch-2-5', CYLDemoLanguage='en', cylColorMode='light')
    wait_for('cyl-all-p2-cd-start', 60); time.sleep(2)
    nodes = dump()
    st, rd = find(nodes, 'cyl-all-p2-cd-start'), find(nodes, 'cyl-all-p2-cd-read')
    say('CD1 idle: item', repr(text_of(nodes, 'cyl-all-p2-countdown')), 'readout', repr(text_of(nodes, 'cyl-all-p2-cd-readout')), 'start box', st['box'], 'read box', rd['box'])
    idle_img = snap('cd1-idle'); idle_nodes = nodes
    sx, sy = center(st); rx, ry = center(rd)
    t0 = time.time(); sh(f'uitest uiInput click {sx} {sy}'); t_s = time.time() - t0
    time.sleep(0.3)
    sh(f'uitest uiInput click {rx} {ry}'); t_r = time.time() - t0
    run_img = snap('cd1-running'); t_p = time.time() - t0
    say(f'CD1 clicks: Start tap returned at +{t_s:.2f}s, Read tap returned at +{t_r:.2f}s, snapshot returned at +{t_p:.2f}s (host clock, t0 = before the Start tap)')
    nodes = dump(); t_d = time.time() - t0
    say(f'CD1 dump at +{t_d:.2f}s: item {text_of(nodes, "cyl-all-p2-countdown")!r} readout {text_of(nodes, "cyl-all-p2-cd-readout")!r}')
    run_nodes = nodes
    f = lambda im, nd: crop_rows(im, nd, 'cyl-all-p2-countdown', 'cyl-all-p2-cd-start')
    a, b = f(idle_img, idle_nodes), f(run_img, run_nodes)
    sc = 0.7
    compose('countdown-state1-running', [(a.resize((int(a.width * sc), int(a.height * sc))), 'before: idle (Get code)'), (b.resize((int(b.width * sc), int(b.height * sc))), f'running, picture at about +{t_p:.1f} s after the Start tap')],
            f'countdown item, Start 5 s tapped at t=0, Read tapped at +{t_r:.1f} s, picture at +{t_p:.1f} s; a layout dump at +{t_d:.1f} s read {text_of(run_nodes, "cyl-all-p2-cd-readout")!r} (the readout follows the ticks)', 'light mode, English, panels scaled to 70%')

def drag_item_rows(nodes):
    it = find(nodes, 'cyl-all-p4-drag-item')
    return it, [(n['text'], n['box']) for n in nodes if it and n['text'] == 'Drag me']

def w4():
    open_screen('parity-batch-2-5', CYLDemoLanguage='en', cylColorMode='light')
    wait_for('cyl-all-p2-cd-start', 60); time.sleep(1.5)
    sh('uitest uiInput swipe 40 2200 40 700 600'); time.sleep(1.5)
    wait_for('cyl-all-p4-drag-item', 20)
    nodes = dump()
    it = find(nodes, 'cyl-all-p4-drag-item')
    lg = find(nodes, 'cyl-all-p4-drag-log')
    say('W4 item box', it['box'], 'log', repr(text_of(nodes, 'cyl-all-p4-drag-log')), 'log node box', lg['box'])
    say('W4 nodes inside the item (before):', inside(nodes, it['box']))
    x, y = center(it)
    base_img = snap('w4-before'); base = nodes
    # control: a complete drag with uitest (down, move, up)
    ctl_img = base_img; ctl = base  # no control drag in this shoot: the log must say 'no drag yet' before the cancelled drag
    # cancelled: finger down and moving, HOME pressed while it is down
    sh('(uinput -T -d %d %d -m %d %d %d %d %d >/dev/null 2>&1 &)' % (x, y, x, y, x + DX, y + DY, int(_os.environ.get('W4MS', '7000')))); t0 = time.time()
    while time.time() - t0 < 20:
        if text_of(dump(), 'cyl-all-p4-drag-log') != 'no drag yet': break
    say(f'W4 first move seen in the log at +{time.time() - t0:.1f}s')
    mid_img = snap('w4-during'); t1 = time.time() - t0
    nodes = dump(); mid = nodes; t2 = time.time() - t0
    say(f'W4 during (picture at +{t1:.1f}s, dump at +{t2:.1f}s): log', repr(text_of(nodes, 'cyl-all-p4-drag-log')), 'item box', desc(nodes, 'cyl-all-p4-drag-item'), 'nodes inside item', inside(nodes, (it['box'][0] - 5, it['box'][1] - 5, it['box'][2] + 400, it['box'][3] + 5)))
    mid2 = snap('w4-during2'); t3 = time.time() - t0; say(f'W4 second picture at +{t3:.1f}s saved')
    while time.time() - t0 < float(_os.environ.get('W4HOME', '3.6')): time.sleep(0.1)
    sh('uitest uiInput keyEvent Home'); say(f'W4 HOME at +{time.time() - t0:.1f}s'); time.sleep(3)
    sh(f'aa start -b {BUNDLE} -a EntryAbility'); time.sleep(3)
    nodes = dump()
    say('W4 after HOME and return: ids', [n['id'] for n in nodes if n['id'].startswith('cyl-all-p4')])
    aft_img = snap('w4-after'); aft = nodes
    lg2 = find(nodes, 'cyl-all-p4-drag-log'); say('W4 after: log node box', lg2['box'] if lg2 else None, 'text', repr(text_of(nodes, 'cyl-all-p4-drag-log')), 'item box', desc(nodes, 'cyl-all-p4-drag-item'), 'nodes inside item', inside(nodes, it['box']))
    time.sleep(3); nodes = dump(); say('W4 3 s later: log', repr(text_of(nodes, 'cyl-all-p4-drag-log')))
    f = lambda im, nd: crop_rows(im, nd, 'cyl-all-p4-drag-item', 'cyl-all-p4-drag-log', 160, 80)
    pan = []
    for im, nd, lab in ((base_img, base, 'before'), (mid_img, mid, f'finger down and moving (picture at +{t1:.1f} s)'), (aft_img, aft, 'after HOME cancelled it')):
        try: pan.append((f(im, nd).resize((int(im.width * 0.6), int(f(im, nd).height * 0.6))), lab))
        except Exception as e: say('crop failed', lab, e)
    compose('w4-cancelled-dragmovesview', pan, '(W4) combined page, dragMovesView true: the Drag me item before, while the finger is down and moving, and after the system cancelled the touch (HOME)', 'light mode, English, panels scaled to 60%')

import os as _o
if _o.environ.get('CD1'): cd1()
if _o.environ.get('W4'): w4()
open(os.path.join(OUT, 'frames35-drive-' + _o.environ.get('TAGN', 'x') + '.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
