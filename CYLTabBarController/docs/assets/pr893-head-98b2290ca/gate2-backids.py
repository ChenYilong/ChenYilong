import sys
src = open('<LOGS>/r34/shots.py', encoding='utf-8').read().replace('\nrun()\n', '\n')
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], 'x', sys.argv[3]]
exec(compile(src, 'shots.py', 'exec'))
LOG = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s); LOG.append(s)
for screen, bid in (('parity-batch-2-5', 'cyl-all-back'), ('parity-batch-3', 'cyl-p3-back'), ('parity-batch-4', 'cyl-p4-back'), ('parity-batch-5', 'cyl-p5-back')):
    open_screen(screen, CYLDemoLanguage='en', cylColorMode='light')
    n = wait_for(bid, 60); time.sleep(1.5)
    nodes = dump()
    n = find(nodes, bid)
    say(f'{screen}: id {bid} present in the layout dump, text {n["text"]!r}, type {n["type"]}, bounds {n["box"]}; ids of the page: {sorted(x["id"] for x in nodes if x["id"].startswith("cyl-"))[:6]}')
    before = snap(f'back-{bid}-before')
    x, y = center(n)
    say(f'  uitest uiInput click {x} {y}')
    sh(f'uitest uiInput click {x} {y}'); time.sleep(2.5)
    nodes2 = dump()
    still = find(nodes2, bid)
    rows = sorted(x['id'] for x in nodes2 if x['id'].startswith('cyl-row-'))
    tabs = sorted(x['id'] for x in nodes2 if x['id'].startswith('cyl-tab-'))
    say(f'  after the tap: {bid} still present: {still is not None}; entry list rows visible: {len(rows)} e.g. {rows[:4]}; tabs: {tabs}')
    after = snap(f'back-{bid}-after')
    h = 1000
    pan = [(before.resize((before.width // 2, before.height // 2)), f'{screen}: before the tap on {bid}'), (after.resize((after.width // 2, after.height // 2)), 'after the tap: back on the entry list' if still is None else 'after the tap (page still open)')]
    compose(f'back-{bid}', pan, f'tap on {bid} (bounds {n["box"]}) returns from cylScreen {screen} to the entry list' if still is None else f'tap on {bid}: page still open', 'light mode, English, panels scaled to 50%')
open(os.path.join(OUT, 'backids.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
