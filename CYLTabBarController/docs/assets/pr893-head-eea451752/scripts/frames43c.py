# usage: py -3 frames43c.py eea4517520efafdce77709638e6d1b4013fbd603 <scratch dir> <final dir>     (lock held; entry HAP installed; hdc commands inside)
# Block C pictures in ONE session: batch 2 (cyl-p2-ready, cyl-p2-failed, tap cyl-p2-restart), batch 3 (tap cyl-p3-measure, scroll to cyl-p3-vcenter / cyl-p3-vleading
# with their title labels), batch 5 (cyl-p5-stop 0.50, cyl-p5-last 1.00, cyl-p5-plain-stop 0). Writes evidence43c.txt (every read, every failure; nothing is retried silently).
import sys
src = open('<LOGS>/r43/shots.py', encoding='utf-8').read().replace('\nrun()\n', '\n')
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], 'x', sys.argv[3]]
exec(compile(src, 'shots.py', 'exec'))
LOG = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)
SWIPE_UP = 'uitest uiInput swipe 40 2200 40 1000 600'
def visible(n, lo=150, hi=2650):
    return n is not None and n['box'][3] > n['box'][1] and n['box'][1] >= lo and n['box'][3] <= hi
def bring(nid, tries=10):
    """dump; swipe up until the node is fully on screen (dump costs ~0.7 s). Returns (nodes, node or None)."""
    nodes = dump()
    for i in range(tries):
        n = find(nodes, nid)
        if visible(n):
            return nodes, n
        sh(SWIPE_UP); time.sleep(1.2); nodes = dump()
    return nodes, find(nodes, nid)
def reads(nodes, ids):
    return {i: text_of(nodes, i) for i in ids}
def step(name, fn):
    try:
        fn()
    except Exception as e:      # recorded, the next step goes on; the failed step is NOT run again
        say(f'STEP {name} FAILED: {type(e).__name__}: {e}')

def c2():
    open_screen('parity-batch-2', CYLDemoLanguage='en', cylColorMode='light')
    wait_for('cyl-p2-ready', 60); time.sleep(3)          # the page polls every 300 ms; the Lottie file loads in the first seconds
    nodes, _ = bring('cyl-p2-failed')
    ids = ['cyl-p2-ready', 'cyl-p2-failed', 'cyl-p2-loaded-failed', 'cyl-p2-missing-ready', 'cyl-p2-restarts']
    before = reads(nodes, ids); say('C2 before the tap:', before)
    im0 = snap('c2-before')
    nodes, b = bring('cyl-p2-restart', 3)
    before = reads(nodes, ids)
    x, y = center(b); sh(f'uitest uiInput click {x} {y}'); time.sleep(1.0)
    nodes = dump(); after = reads(nodes, ids); say('C2 after the tap on cyl-p2-restart:', after)
    im1 = snap('c2-after')
    say('C2 expected: ready true, failed true, loaded-failed false, missing-ready false, restarts', before['cyl-p2-restarts'], '->', (int(before['cyl-p2-restarts']) + 1) if (before['cyl-p2-restarts'] or '').isdigit() else '?')
    compose('c2-batch2', [(im0.resize((im0.width // 2, im0.height // 2)), f'before: ready {before["cyl-p2-ready"]}, failed {before["cyl-p2-failed"]}, restarts {before["cyl-p2-restarts"]}'), (im1.resize((im1.width // 2, im1.height // 2)), f'after Restart tap: restarts {after["cyl-p2-restarts"]}')],
            f'batch 2 page: animationReady {after["cyl-p2-ready"]}, animationFailed (missing file) {after["cyl-p2-failed"]}, animationRestartCount {before["cyl-p2-restarts"]} -> {after["cyl-p2-restarts"]} after one tap on cyl-p2-restart', 'light mode, English, panels scaled to 50%')

def c3():
    open_screen('parity-batch-3', CYLDemoLanguage='en', cylColorMode='light')
    wait_for('cyl-p3-measure', 60); time.sleep(1.5)
    nodes = dump(); t = tap('cyl-p3-measure', nodes); say('C3 tapped cyl-p3-measure at', t['box']); time.sleep(2.0)
    # scroll: swipe up in steps until BOTH item labels are on screen together (the two items and their title rows are about 300 px apart)
    nodes = dump()
    for i in range(14):
        need = [find(nodes, k) for k in ('cyl-p3-vcenter', 'cyl-p3-vleading', 'cyl-p3-vcenter-title', 'cyl-p3-vleading-title')]
        if all(visible(n) for n in need):
            break
        sh(SWIPE_UP); time.sleep(1.2); nodes = dump()
        say(f'C3 scroll step {i + 1}:', {k: (find(nodes, k) or {}).get('box') for k in ('cyl-p3-vcenter', 'cyl-p3-vleading-title')})
    vc, vl = find(nodes, 'cyl-p3-vcenter'), find(nodes, 'cyl-p3-vleading')
    ic_c, ic_l = find(nodes, 'cyl-p3-vcenter-icon'), find(nodes, 'cyl-p3-vleading-icon')
    tt_c = [n for n in nodes if n['text'] == 'VCenter']; tt_l = [n for n in nodes if n['text'] == 'VLeading']
    say('C3 items:', {'vcenter': vc and vc['box'], 'vleading': vl and vl['box'], 'vcenter-icon': ic_c and ic_c['box'], 'vleading-icon': ic_l and ic_l['box'], 'title VCenter nodes': [n['box'] for n in tt_c], 'title VLeading nodes': [n['box'] for n in tt_l]})
    say('C3 title labels:', reads(nodes, ['cyl-p3-vcenter-title', 'cyl-p3-vleading-title']))
    if vc and ic_c:
        say('C3 gaps from the DUMP (px) vcenter icon left/right:', ic_c['box'][0] - vc['box'][0], vc['box'][2] - ic_c['box'][2], '(equal within 2 vp = centered)')
    if vl and ic_l:
        say('C3 gaps from the DUMP (px) vleading icon left/right:', ic_l['box'][0] - vl['box'][0], vl['box'][2] - ic_l['box'][2], '(left small = leading)')
    im = snap('c3-vertical')
    top = min(n['box'][1] for n in (vc, find(nodes, 'cyl-p3-vcenter-title')) if n); bot = max(n['box'][3] for n in (vl, find(nodes, 'cyl-p3-vleading-title')) if n)
    crop = im.crop((0, max(top - 160, 0), im.width, min(bot + 60, im.height)))
    compose('c3-batch3-vertical', [(crop, '')], f'batch 3 page after Measure: VCenter title label {text_of(nodes, "cyl-p3-vcenter-title")!r}, VLeading title label {text_of(nodes, "cyl-p3-vleading-title")!r} (px: left / width / item width)', 'light mode, English')

def c5():
    open_screen('parity-batch-5', CYLDemoLanguage='en', cylColorMode='light')
    wait_for('cyl-p5-progress', 60); time.sleep(3)
    nodes = dump(); say('C5 start (items loop):', reads(nodes, ['cyl-p5-progress', 'cyl-p5-playing', 'cyl-p5-plain-progress', 'cyl-p5-plain-playing']))
    for name, btn, prog, play, expect in (('stop', 'cyl-p5-stop', 'cyl-p5-progress', 'cyl-p5-playing', '0.50'), ('last', 'cyl-p5-last', 'cyl-p5-progress', 'cyl-p5-playing', '1.00'), ('plain-stop', 'cyl-p5-plain-stop', 'cyl-p5-plain-progress', 'cyl-p5-plain-playing', '0.00')):
        nodes = dump(); b = find(nodes, btn)
        if not visible(b):
            nodes, b = bring(btn, 4)
        x, y = center(b); sh(f'uitest uiInput click {x} {y}'); t0 = time.time(); time.sleep(0.9)
        nodes = dump(); r1 = reads(nodes, [prog, play]); im = snap(f'c5-{name}'); time.sleep(1.2); nodes = dump(); r2 = reads(nodes, [prog, play])
        say(f'C5 {name}: tapped {btn}; read at +0.9 s {r1}, at about +3 s {r2}; expected progress {expect} and playing false, stable')
        compose(f'c5-batch5-{name}', [(im, '')], f'batch 5 page, tap on {btn}: {prog} reads {r1[prog]!r} ({r2[prog]!r} later), {play} {r1[play]!r}; expected {expect}', 'light mode, English')

step('c2', c2); step('c3', c3); step('c5', c5)
open(os.path.join(OUT, 'evidence43c.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
