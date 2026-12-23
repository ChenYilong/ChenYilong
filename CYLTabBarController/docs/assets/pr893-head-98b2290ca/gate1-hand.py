# usage: hand.py <sha> <scratch dir> <final dir>   hand drive of the combined page: W3 (countdown finished + reset) and W4 (cancelled drag)
import sys
src = open('<LOGS>/r33/shots.py', encoding='utf-8').read().replace('\nrun()\n', '\n')
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], 'x', sys.argv[3]]
exec(compile(src, 'shots.py', 'exec'))
LOG = []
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

def w3():
    open_screen('parity-batch-2-5', CYLDemoLanguage='en', cylColorMode='light')
    wait_for('cyl-all-p2-cd-start', 60); time.sleep(2)
    nodes = dump()
    say('W3 idle: readout', repr(text_of(nodes, 'cyl-all-p2-cd-readout')), 'countdown item text', repr(text_of(nodes, 'cyl-all-p2-countdown')))
    tap('cyl-all-p2-cd-read', nodes); time.sleep(0.8)
    nodes = dump(); say('W3 after Read (idle): readout', repr(text_of(nodes, 'cyl-all-p2-cd-readout')), 'item', repr(text_of(nodes, 'cyl-all-p2-countdown')))
    idle_img = snap('w3-idle'); idle_nodes = nodes
    t0 = time.time(); tap('cyl-all-p2-cd-start')
    prev = None
    while time.time() - t0 < 10:
        time.sleep(0.4)
        nodes = dump()
        cur = (text_of(nodes, 'cyl-all-p2-cd-readout'), text_of(nodes, 'cyl-all-p2-countdown'))
        if cur != prev:
            say(f'W3 t={time.time() - t0:5.1f}s readout {cur[0]!r} item {cur[1]!r}'); prev = cur
    tap('cyl-all-p2-cd-read', nodes); time.sleep(0.8)
    nodes = dump(); fin_img = snap('w3-finished')
    say('W3 finished after Read: readout', repr(text_of(nodes, 'cyl-all-p2-cd-readout')), 'item', repr(text_of(nodes, 'cyl-all-p2-countdown')))
    fin_nodes = nodes
    tap('cyl-all-p2-cd-reset', nodes); time.sleep(1.0)
    nodes = dump(); rst_img = snap('w3-reset')
    say('W3 after Reset: readout', repr(text_of(nodes, 'cyl-all-p2-cd-readout')), 'item', repr(text_of(nodes, 'cyl-all-p2-countdown')))
    tap('cyl-all-p2-cd-read', nodes); time.sleep(0.8)
    nodes = dump(); say('W3 after Reset then Read: readout', repr(text_of(nodes, 'cyl-all-p2-cd-readout')), 'item', repr(text_of(nodes, 'cyl-all-p2-countdown')))
    f = lambda im, nd: crop_rows(im, nd, 'cyl-all-p2-countdown', 'cyl-all-p2-cd-start')
    compose('w3-countdown-reset', [(f(idle_img, idle_nodes), 'idle'), (f(fin_img, fin_nodes), 'finished (Start 5 s ran out)'), (f(rst_img, nodes), 'after Reset')],
            f'(W3) hand drive of the combined page: countdown idle, finished, then after Reset. Readouts: finished {text_of(fin_nodes, "cyl-all-p2-cd-readout")!r}, after Reset {text_of(nodes, "cyl-all-p2-cd-readout")!r}', 'light mode, English')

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
    say('W4 item box', it['box'], 'log', repr(text_of(nodes, 'cyl-all-p4-drag-log')))
    say('W4 nodes inside the item (before):', inside(nodes, it['box']))
    x, y = center(it)
    base_img = snap('w4-before'); base = nodes
    # control: a complete drag with uitest (down, move, up)
    sh(f'uitest uiInput drag {x} {y} {x + 200} {y + 60} 400'); time.sleep(2.0)
    nodes = dump(); say('W4 control drag, after: log', repr(text_of(nodes, 'cyl-all-p4-drag-log')), 'inside:', inside(nodes, it['box']))
    ctl_img = snap('w4-control'); ctl = nodes
    # cancelled: finger down and moving, HOME pressed while it is down
    sh('(uinput -T -d %d %d -m %d %d %d %d 7000 >/dev/null 2>&1 &)' % (x, y, x, y, x + 200, y + 60)); t0 = time.time(); time.sleep(1.2)
    mid_img = snap('w4-during'); t1 = time.time() - t0
    nodes = dump(); mid = nodes; t2 = time.time() - t0
    say(f'W4 during (picture at +{t1:.1f}s, dump at +{t2:.1f}s): log', repr(text_of(nodes, 'cyl-all-p4-drag-log')), 'item box', desc(nodes, 'cyl-all-p4-drag-item'), 'nodes inside item', inside(nodes, (it['box'][0] - 5, it['box'][1] - 5, it['box'][2] + 400, it['box'][3] + 5)))
    mid2 = snap('w4-during2'); say(f'W4 second picture at +{time.time() - t0:.1f}s saved')
    while time.time() - t0 < 3.6: time.sleep(0.1)
    sh('uitest uiInput keyEvent Home'); say(f'W4 HOME at +{time.time() - t0:.1f}s'); time.sleep(3)
    sh(f'aa start -b {BUNDLE} -a EntryAbility'); time.sleep(3)
    nodes = dump()
    say('W4 after HOME and return: ids', [n['id'] for n in nodes if n['id'].startswith('cyl-all-p4')])
    aft_img = snap('w4-after'); aft = nodes
    say('W4 after: log', repr(text_of(nodes, 'cyl-all-p4-drag-log')), 'item box', desc(nodes, 'cyl-all-p4-drag-item'), 'nodes inside item', inside(nodes, it['box']))
    time.sleep(3); nodes = dump(); say('W4 3 s later: log', repr(text_of(nodes, 'cyl-all-p4-drag-log')))
    f = lambda im, nd: crop_rows(im, nd, 'cyl-all-p4-drag-item', 'cyl-all-p4-drag-log', 160, 80)
    pan = []
    for im, nd, lab in ((base_img, base, 'before'), (mid_img, mid, 'finger down and moving (1.2 s)'), (aft_img, aft, 'after HOME cancelled it')):
        try: pan.append((f(im, nd).resize((int(im.width * 0.6), int(f(im, nd).height * 0.6))), lab))
        except Exception as e: say('crop failed', lab, e)
    compose('w4-cancelled-dragmovesview', pan, '(W4) combined page, dragMovesView true: the Drag me item before, while the finger is down and moving, and after the system cancelled the touch (HOME)', 'light mode, English, panels scaled to 60%')

if 'w3' in sys.argv[0:0] or True:
    pass
import os as _o
if not _o.environ.get('SKIPW3'): w3()
w4()
open(os.path.join(OUT, 'hand-drive.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
