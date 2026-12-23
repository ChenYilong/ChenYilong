# usage: py -3 backids43.py <sha> <scratch dir> <final dir>   like r37/backids.py, plus an ASSERTION after each back tap (backassert.py): the expected ids of the page that opened were
# written down before the tap (backassert.SCREENS); the log gets "BACKID <screen> PASS|FAIL ..."; a missing expected id is FAIL, and the back id must be gone.
import sys
sys.path.insert(0, '<LOGS>/r43')
import backassert
src = open('<LOGS>/r43/shots.py', encoding='utf-8').read().replace('\nrun()\n', '\n')
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], 'x', sys.argv[3]]
exec(compile(src, 'shots.py', 'exec'))
LOG = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)
for screen, bid, expected in backassert.SCREENS:
    try:
        say(f'{screen}: BEFORE the tap, expected ids on the page that opens: {expected}; back id {bid}')
        open_screen(screen, CYLDemoLanguage='en', cylColorMode='light')      # force-stop, aa start, 25 s
        wait_for(bid, 60); time.sleep(1.5)
        nodes = dump(); n = find(nodes, bid)
        say(f'  back id {bid} present, text {n["text"]!r}, type {n["type"]}, bounds {n["box"]}')
        before = snap(f'back-{bid}-before'); x, y = center(n)
        sh(f'uitest uiInput click {x} {y}'); t_tap = time.time()
        nodes2 = dump(); ids = {i['id'] for i in nodes2 if i['id']}
        while time.time() - t_tap < 12 and (not all(e in ids for e in expected) or bid in ids):
            time.sleep(1.0); nodes2 = dump(); ids = {i['id'] for i in nodes2 if i['id']}
        # the loop above waits (max 12 s) while an expected id is missing or the back id is still there; the judgement is on the last dump
        ok, verdict = backassert.judge(screen, bid, expected, ids)
        say(f'  {verdict} (judged {time.time() - t_tap:.1f} s after the tap)')
        pages = sorted(i for i in ids if i.startswith('cyl-page-')); tabs = sorted(i for i in ids if i.startswith('cyl-tab-')); rows = sorted(i for i in ids if i.startswith('cyl-row-'))
        say(f'  ids of the page that opened: cyl-page-*: {pages}; cyl-tab-*: {tabs}; cyl-row-*: {len(rows)} e.g. {rows[:4]}; first 25 ids: {[i["id"] for i in nodes2 if i["id"]][:25]}')
        after = snap(f'back-{bid}-after')
        compose(f'back-{bid}', [(before.resize((before.width // 2, before.height // 2)), f'{screen}: before the tap on {bid}'), (after.resize((after.width // 2, after.height // 2)), f'after: {"PASS" if ok else "FAIL"}, page ids {pages}')],
                f'tap on {bid} (bounds {n["box"]}): {"PASS" if ok else "FAIL"}, expected {expected}, page ids that opened {pages}', 'light mode, English, panels scaled to 50%')
    except Exception as e:
        say(f'BACKID {screen} FAIL (exception {type(e).__name__}: {e})')
open(os.path.join(OUT, 'backids43.txt'), 'w', encoding='utf-8').write('\n'.join(LOG) + '\n')
