# usage: py -3 shots.py <sha> <out dir> [only,letters]    e.g. shots.py 923842a68 <LOGS>/shots-tip a,b,c
# Takes the screenshots (a) to (i) of handoff 19 on the emulator with the installed entry HAP and writes them with a header naming the sha.
import json, subprocess, sys, time, os
from PIL import Image, ImageDraw, ImageFont

HDC = '<SDK>/default/openharmony/toolchains/hdc.exe'
BUNDLE = 'com.cyl.tabbar.harmony'
SHA = sys.argv[1]
OUT = os.path.abspath(sys.argv[2])  # scratch (jpeg, layout dumps)
FINAL = os.path.abspath(sys.argv[4]) if len(sys.argv) > 4 else OUT  # finished pictures
os.makedirs(FINAL, exist_ok=True)
ONLY = sys.argv[3].split(',') if len(sys.argv) > 3 else list('abcdefghi')
os.makedirs(OUT, exist_ok=True)
# [r43] The device line comes from device-info.sh (devinfo.py: config.ini of the emulator + `param get` on the device), never from a fixed string: no file = stop.
DEVICE = open('<LOGS>/r43/device-line-eea451752.txt', encoding='utf-8').read().strip()
assert DEVICE, 'device-line-eea451752.txt is empty: run device-info.sh first'
EVIDENCE = []


def hd(*args, check=False):
    r = subprocess.run([HDC, '-t', '127.0.0.1:5555', *args], cwd=OUT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return (r.stdout or '').replace('\r', '')


def sh(cmd):
    return hd('shell', cmd)


def dump():
    sh('uitest dumpLayout -p /data/local/tmp/l.json')
    hd('file', 'recv', '/data/local/tmp/l.json', 'l.json')
    with open(os.path.join(OUT, 'l.json'), encoding='utf-8') as f:
        root = json.load(f)
    nodes = []

    def walk(n):
        a = n.get('attributes', {})
        b = a.get('bounds', '')
        try:
            x1, y1, x2, y2 = [int(v) for v in b.replace('][', ',').strip('[]').split(',')]
        except ValueError:
            x1 = y1 = x2 = y2 = 0
        nodes.append({'id': a.get('id', ''), 'text': a.get('text', ''), 'box': (x1, y1, x2, y2), 'type': a.get('type', '')})
        for c in n.get('children', []):
            walk(c)
    walk(root)
    return nodes


def find(nodes, nid):
    for n in nodes:
        if n['id'] == nid:
            return n
    return None


def wait_for(nid, timeout=45):
    end = time.time() + timeout
    while time.time() < end:
        n = find(dump(), nid)
        if n:
            return n
        time.sleep(1.5)
    raise RuntimeError('timeout waiting for ' + nid)


def center(n):
    x1, y1, x2, y2 = n['box']
    return (x1 + x2) // 2, (y1 + y2) // 2


def tap(nid, nodes=None):
    nodes = nodes or dump()
    n = find(nodes, nid)
    if not n:
        raise RuntimeError('no node ' + nid)
    x, y = center(n)
    sh(f'uitest uiInput click {x} {y}')
    return n


def open_screen(screen, **extra):
    sh(f'aa force-stop {BUNDLE}')
    time.sleep(2)
    ps = f'--ps cylScreen {screen}' if screen else ''
    for k, v in extra.items():
        ps += f' --ps {k} {v}'
    print(sh(f'aa start -b {BUNDLE} -a EntryAbility {ps}').strip().splitlines()[-1])
    time.sleep(25)   # [r43] 25 s after every cold start (was none here; the install scripts waited 8 s)


def snap(name):
    sh(f'snapshot_display -f /data/local/tmp/{name}.jpeg')
    hd('file', 'recv', f'/data/local/tmp/{name}.jpeg', f'{name}.jpeg')
    return Image.open(os.path.join(OUT, f'{name}.jpeg')).convert('RGB')


def font(size, cjk=False):
    for p in (['<DRIVE>/Windows/Fonts/msyh.ttc'] if cjk else []) + ['<DRIVE>/Windows/Fonts/consola.ttf', '<DRIVE>/Windows/Fonts/arial.ttf']:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default()


def compose(name, panels, caption, extra=''):
    """panels: list of (image, label); saved as <name>.png with a header (sha, caption, device) and a label line over each panel."""
    w = sum(p.width for p, _ in panels)
    ph = max(p.height for p, _ in panels)
    raw = [f'sha {SHA}', caption, DEVICE + (' | ' + extra if extra else '')]
    pad = 12
    fnt = font(28, True)
    lines = []
    for t in raw:
        cur = ''
        for word in t.split(' '):
            trial = (cur + ' ' + word).strip()
            if fnt.getlength(trial) > w - 2 * pad and cur:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)
    head = pad * 2 + 38 * len(lines)
    lab = 44 if any(l for _, l in panels) else 0
    out = Image.new('RGB', (w, head + lab + ph), (255, 255, 255))
    d = ImageDraw.Draw(out)
    for i, t in enumerate(lines):
        d.text((pad, pad + 38 * i), t, fill=(0, 0, 0), font=font(28 if i else 30, True))
    d.line([(0, head - 2), (w, head - 2)], fill=(200, 0, 0), width=3)
    x = 0
    for p, l in panels:
        out.paste(p, (x, head + lab))
        if l:
            d.text((x + pad, head + 6), l, fill=(0, 0, 160), font=font(28, True))
        x += p.width
    path = os.path.join(FINAL, f'harmonyos-893-{name}-{SHA[:9]}.png')
    img = out
    for attempt in range(6):
        img.save(path, optimize=True)
        if os.path.getsize(path) < 380_000:
            break
        if attempt == 0:
            img = out.convert('P', palette=Image.ADAPTIVE, colors=64)
        else:
            img = out.resize((int(out.width * 0.9 ** attempt), int(out.height * 0.9 ** attempt)), Image.LANCZOS).convert('P', palette=Image.ADAPTIVE, colors=64)
    print('saved', path, img.size, os.path.getsize(path), 'bytes')
    return path


def text_of(nodes, nid):
    n = find(nodes, nid)
    return n['text'] if n else None


def scroll_to_once(nodes):
    # the play-once item is the last on the page: scroll until its buttons are on the screen
    for _ in range(3):
        b = find(nodes, 'cyl-p5-once-stop')
        if b and b['box'][3] < 2000:
            return nodes
        sh('uitest uiInput swipe 40 2200 40 700 600')
        time.sleep(1.5)
        nodes = dump()
    return nodes


def once_pass(button):
    """Restart the play-once item, wait until its pass ended (still image shown), then press button; returns (before image, after image, evidence)."""
    nodes = scroll_to_once(dump())
    ends0 = int(text_of(nodes, 'cyl-p5-once-ends') or '0')
    tap('cyl-p5-once-restart', nodes)
    end = time.time() + 25
    ends = ends0
    while time.time() < end:
        time.sleep(1.0)
        ends = int(text_of(dump(), 'cyl-p5-once-ends') or '0')
        if ends > ends0:
            break
    if ends <= ends0:
        raise RuntimeError('the play-once pass did not end')
    time.sleep(0.8)
    before = snap('once-before-' + button)
    nodes = dump()
    tap('cyl-p5-once-' + button, nodes)
    time.sleep(1.5)
    after = snap('once-after-' + button)
    nodes_after = dump()
    EVIDENCE.append(f'play-once item, button {button}: onAnimationEnd calls {ends0} -> {ends} before the press')
    return before, after, nodes, nodes_after


def crop_item(img, nodes):
    item = find(nodes, 'cyl-p5-once-item')
    ends = find(nodes, 'cyl-p5-once-ends')
    y1 = max(item['box'][1] - 90, 0)
    y2 = min(ends['box'][3] + 60, img.height)
    return img.crop((0, y1, img.width, y2))


def run():
    if 'a' in ONLY or 'b' in ONLY:
        open_screen('parity-batch-5', CYLDemoLanguage='en', cylColorMode='light')
        wait_for('cyl-p5-once-stop', 60)
        for letter, button, what in (('a', 'stop', 'stopAnimation()'), ('b', 'last', 'showAnimationLastFrame()')):
            if letter in ONLY:
                before, after, nodes, nodes_after = once_pass(button)
                compose(f'{letter}-{button}', [(crop_item(before, nodes), 'after the pass ended: the still image'), (crop_item(after, nodes_after), f'after {what}: the animation shows again')],
                        f'({letter}) play-once item (parity batch 5, third item) before and after {what}', 'light mode, English')
    if 'c' in ONLY or 'e' in ONLY:
        open_screen('parity-batch-2-5', CYLDemoLanguage='en', cylColorMode='light')
        wait_for('cyl-all-p2-cd-start', 60)
        if 'c' in ONLY:
            tap('cyl-all-p2-cd-start')
            time.sleep(7.5)
            nodes = dump()
            txt = text_of(nodes, 'cyl-all-p2-cd-readout')
            EVIDENCE.append(f'countdown readout after 5 s: {txt!r}')
            tap('cyl-all-p2-cd-read', nodes)
            time.sleep(1)
            im = snap('c-countdown')
            compose('c-countdown', [(im, '')], f'(c) countdown finished (combined page, batch 2); readout {txt!r}', 'light mode, English')
        if 'e' in ONLY:
            open_screen('parity-batch-2-5', CYLDemoLanguage='en', cylColorMode='light')
            wait_for('cyl-all-p2-cd-start', 60)
            time.sleep(2)
            panels = []
            for i in range(2):
                panels.append((snap(f'e-combined-{i + 1}').resize((658, 1416)), ['top of the page', 'end of the page after one swipe'][i]))
                sh('uitest uiInput swipe 40 2200 40 700 600')
                time.sleep(1.5)
            compose('e-combined', panels, '(e) the combined page parity-batch-2-5 (ids cyl-all-p*), the top and the end of the page (a second swipe does not move it), scaled to 50%', 'light mode, English')
    if 'd' in ONLY:
        for lang, label in (('en', 'English'), ('zh-Hans', '简体中文 (zh-Hans)')):
            open_screen('gallery', CYLDemoLanguage=lang, cylColorMode='light')
            n = wait_for('cyl-row-gallery-more-8', 60)
            x, y = center(n)
            sh(f'uitest uiInput click {x} {y}')
            wait_for('cyl-tab-reading', 30)
            tap('cyl-tab-reading')
            time.sleep(2)
            nodes = dump()
            tab = find(nodes, 'cyl-tab-reading')
            EVIDENCE.append(f'eighth tab text ({lang}): {tab["text"]!r}')
            im = snap(f'd-reading-{lang}')
            compose(f'd-reading-{lang}', [(im, '')], f'(d) the eighth gallery tab selected, title {tab["text"]!r}', f'light mode, {label}')
    if 'f' in ONLY or 'g' in ONLY:
        open_screen('parity-batch-4', CYLDemoLanguage='en', cylColorMode='light')
        n = wait_for('cyl-p4-allow-item', 60)
        time.sleep(1)
        if 'g' in ONLY:
            im = snap('g-titles')
            compose('g-titles', [(im, '')], '(g) parity batch 4: the three renamed titles Drag: shouldBeginDrag true / false / throws', 'light mode, English')
        if 'f' in ONLY:
            x, y = center(n)
            sh(f'(uinput -T -d {x} {y} -m {x} {y} {x + 200} {y + 60} 4000 >/dev/null 2>&1 &) ; sleep 1.5; uitest uiInput keyEvent Home')
            time.sleep(3)
            sh(f'aa start -b {BUNDLE} -a EntryAbility')
            wait_for('cyl-p4-allow', 30)
            time.sleep(1.5)
            nodes = dump()
            txt = text_of(nodes, 'cyl-p4-allow')
            EVIDENCE.append(f'cancelled drag readout: {txt!r}')
            im = snap('f-cancelled')
            compose('f-cancelled', [(im, '')], f'(f) a drag cancelled by the system (HOME pressed while the finger is down): {txt}', 'light mode, English')
    for letter, kw, cap in (('h', dict(cylColorMode='dark', CYLDemoLanguage='en'), 'dark mode, English'), ('i', dict(cylColorMode='light', CYLDemoLanguage='ar'), 'light mode, Arabic (ar), right to left')):
        if letter in ONLY:
            open_screen('gallery', **kw)
            n = wait_for('cyl-row-gallery-more-8', 60)
            x, y = center(n)
            sh(f'uitest uiInput click {x} {y}')
            wait_for('cyl-tab-reading', 30)
            list_img = None
            tap('cyl-tab-reading')
            time.sleep(2)
            nodes = dump()
            tab = find(nodes, 'cyl-tab-reading')
            EVIDENCE.append(f'({letter}) eighth tab text: {tab["text"]!r}, box {tab["box"]}')
            im = snap(f'{letter}-gallery')
            compose(f'{letter}-gallery', [(im, '')], f'({letter}) gallery scene with 8 tabs, eighth tab selected ({tab["text"]!r})', cap)
    with open(os.path.join(OUT, 'evidence.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(EVIDENCE) + '\n')
    print('\n'.join(EVIDENCE))


run()
