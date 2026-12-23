# usage: pollcd.py <label> <fresh|shown> <nproc> <out prefix>
# Countdown poll on the combined page (parity-batch-2-5): Start 5 s is tapped, then `uitest dumpLayout` + `cat` in ONE hdc call is repeated as fast as it goes (nproc parallel loops).
# Every sample: host time at the start and at the end of the call, the readout text (cyl-all-p2-cd-readout) and every non-empty text inside the item box (cyl-all-p2-countdown).
# fresh: the page is opened (force-stop + aa start with the screen parameter) and the countdown is idle; shown: the page is already shown, Reset is tapped first (readout idle) and Start again.
import sys, os, json, time, threading, subprocess, datetime
src = open('<LOGS>/r37/shots.py', encoding='utf-8').read().replace('\nrun()\n', '\n')
label, mode, nproc, outp = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
sys.argv = [sys.argv[0], 'cf3713ebcc32d3e16928f55b30bbf92f9fed21bb', '<LOGS>/r37/scratch-poll', 'x', '<LOGS>/r37/scratch-poll']
exec(compile(src, 'shots.py', 'exec'))
iso = lambda t: datetime.datetime.fromtimestamp(t).astimezone().isoformat(timespec='milliseconds')
def walk(n, acc):
    a = n.get('attributes', {})
    acc.append((a.get('id', ''), a.get('text', ''), a.get('bounds', '')))
    for c in n.get('children', []): walk(c, acc)
def box(b):
    try: return [int(v) for v in b.replace('][', ',').strip('[]').split(',')]
    except ValueError: return [0, 0, 0, 0]
def fast(tag):
    t0 = time.time()
    r = subprocess.run([HDC, '-t', '127.0.0.1:5555', 'shell', f'uitest dumpLayout -p /data/local/tmp/p{tag}.json >/dev/null 2>&1; cat /data/local/tmp/p{tag}.json'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
    t1 = time.time()
    try:
        acc = []; walk(json.loads(r.stdout), acc)
    except Exception:
        return t0, t1, None, None
    ro = next((t for i, t, b in acc if i == 'cyl-all-p2-cd-readout'), None)
    it = next((b for i, t, b in acc if i == 'cyl-all-p2-countdown'), None)
    texts = []
    if it:
        x1, y1, x2, y2 = box(it)
        for i, t, b in acc:
            bx = box(b)
            if t and bx[0] >= x1 - 2 and bx[2] <= x2 + 2 and bx[1] >= y1 - 2 and bx[3] <= y2 + 2 and i != 'cyl-all-p2-cd-readout': texts.append(t)
    return t0, t1, ro, '|'.join(texts)
samples = []; stop = threading.Event(); lock = threading.Lock()
def loop(tag):
    while not stop.is_set():
        s = fast(tag)
        with lock: samples.append((tag,) + s)
if mode == 'fresh':
    open_screen('parity-batch-2-5', CYLDemoLanguage='en', cylColorMode='light')
    wait_for('cyl-all-p2-cd-start', 60); time.sleep(2)
nodes = dump()
st = find(nodes, 'cyl-all-p2-cd-start')
if mode == 'shown':
    rs = find(nodes, 'cyl-all-p2-cd-reset'); x, y = center(rs); sh(f'uitest uiInput click {x} {y}'); time.sleep(1.5); nodes = dump()
x, y = center(find(nodes, 'cyl-all-p2-cd-start'))
idle = (text_of(nodes, 'cyl-all-p2-cd-readout'))
ths = [threading.Thread(target=loop, args=(k,), daemon=True) for k in range(nproc)]
for i, th in enumerate(ths):
    th.start(); time.sleep(0.45 * (1.0 / nproc) if nproc > 1 else 0)   # stagger the loops
time.sleep(1.5)                       # a few samples of the idle state before Start
t_tap0 = time.time(); sh(f'uitest uiInput click {x} {y}'); t_tap1 = time.time()
end = t_tap1 + 12.0
fin = None
while time.time() < end:
    time.sleep(0.2)
    with lock: last = [s for s in samples if s[1] > t_tap1]
    if any(s[3] and 'state 2' in s[3] for s in last) and fin is None: fin = time.time(); end = fin + 2.5
stop.set()
for th in ths: th.join(timeout=30)
samples.sort(key=lambda s: s[1])
with open(outp + '-raw.txt', 'w', encoding='utf-8') as f:
    f.write(f'# countdown poll {label} ({mode}, {nproc} loop(s)); each line: loop, call start (host ISO), call end (host ISO), seconds since the Start tap call began, readout, item texts\n')
    f.write(f'# idle readout before the poll: {idle!r}; Start tap call began {iso(t_tap0)} and returned {iso(t_tap1)} (latency {t_tap1 - t_tap0:.2f} s)\n')
    for tag, a, b, ro, it in samples:
        f.write(f'{tag} {iso(a)} {iso(b)} +{a - t_tap0:6.2f} {ro!r} {it!r}\n')
# summary
good = [s for s in samples if s[3] is not None]
out = [f'countdown poll {label}: mode {mode}, {nproc} parallel loop(s), {len(samples)} samples ({len(good)} with a readable layout)']
ts = sorted(s[2] for s in good)   # end of the call = the moment the layout was read back
dur = ts[-1] - ts[0] if len(ts) > 1 else 0
gaps = [b - a for a, b in zip(ts, ts[1:])]
out.append(f'rate: {len(good) / dur:.2f} samples/s over {dur:.1f} s; longest gap between two sample ends {max(gaps):.2f} s; mean call time {sum(s[2] - s[1] for s in good) / len(good):.2f} s')
out.append(f'Start tap call began {iso(t_tap0)}, returned {iso(t_tap1)}')
for key, name in ((3, 'readout'), (4, 'item text')):
    seen = []
    for s in good:
        v = s[key]
        if not seen or seen[-1][0] != v: seen.append([v, s, s])
        else: seen[-1][2] = s
    out.append(f'{name} readings in time order (first seen call start .. last seen call end, seconds after the Start tap call began):')
    for v, a, b in seen: out.append(f'  {v!r}: first seen +{a[1] - t_tap0:.2f} s ({iso(a[1])}), last seen +{b[2] - t_tap0:.2f} s ({iso(b[2])})')
open(outp + '-summary.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n'); print('\n'.join(out))
