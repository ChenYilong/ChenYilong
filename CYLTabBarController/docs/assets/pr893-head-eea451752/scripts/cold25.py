# usage: cold25.py <sha> <scratch dir> <n per tab>      (packages installed, lock held by the caller)
# The cold start recipe of 22 Dec (force-stop, start, wait for the tab bar, tap the tab, wait for its page), but the app is then left alone until 25 s after the tap (was 8 s).
# Then: is the process still the same, is the page still there, and does the app answer (a tap on the first tab must bring its page). Nothing is repeated.
import sys
src = open('<LOGS>/r43/shots.py', encoding='utf-8').read().replace('\nrun()\n', '\n')
sha, scratch, nrun = sys.argv[1], sys.argv[2], int(sys.argv[3]); TRY = sys.argv[4:]   # a 4th word = only the City tab (one trial start before the series)
sys.argv = [sys.argv[0], sha, scratch, 'x', scratch]
exec(compile(src, 'shots.py', 'exec'))
import subprocess as _sp, re, datetime
WATCH = 25; SAMPLER = '<LOGS>/r43/cpu-sampler-E-eea451752.txt'
def hd(*args, check=False):
    try:
        r = _sp.run([HDC, '-t', '127.0.0.1:5555', *args], cwd=OUT, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=45)
        return (r.stdout or '').replace('\r', '')
    except _sp.TimeoutExpired: return ''
TABS = {'city': 'cyl-tab-city', 'message': 'cyl-tab-message', 'me': 'cyl-tab-CYLMineViewController'}
PROBE = {'city': 'cyl-nav-skin-city', 'message': 'cyl-nav-skin-message', 'me': 'cyl-nav-skin-CYLMineViewController'}
HOME, HOMEP = 'cyl-tab-home', 'cyl-nav-title-home'
FL = '/data/log/faultlog/faultlogger'
def flogs(): return set(x.strip() for x in sh(f'ls {FL}').split('\n') if x.strip().endswith('.log'))
def pid(): return sh(f'pidof {BUNDLE}').strip()
def safe_dump():
    try:
        sh('rm -f /data/local/tmp/l.json'); lp = os.path.join(OUT, 'l.json')
        if os.path.exists(lp): os.remove(lp)
        return dump()
    except Exception: return None
def visible(nodes, nid):
    n = find(nodes, nid) if nodes else None
    return bool(n and n['box'][2] > n['box'][0] and n['box'][0] < 1316 and n['box'][2] > 0 and n['box'][1] < 2832 and n['box'][3] > 0), n
def wait_visible(nid, cap):
    t0 = time.time()
    while time.time() - t0 < cap:
        nodes = safe_dump(); ok, n = visible(nodes, nid)
        if ok: return round(time.time() - t0, 1), nodes
    return None, None
def freeze_lines(): return sh("hilog -x | grep -cE 'THREAD_BLOCK|APP_FREEZE'").strip()
def cpu(a, b):
    v = []
    for l in open(SAMPLER, encoding='utf-8', errors='replace'):
        m = re.match(r'(\S+) cpu=([\d.]+)', l)
        if m and a <= datetime.datetime.fromisoformat(m[1]).timestamp() <= b: v.append(float(m[2]))
    return (round(sum(v) / len(v), 1), max(v), len(v)) if v else (None, None, 0)
rows = []; bad = 0
print('tab run start pid first_page_s switch_s | at 25 s after the tap: pid page | answer_s | cpu mean/max (samples) | new fault files | verdict', flush=True)
for tab in (('city',) if len(TRY) else ('city', 'message', 'me')):
    for k in range(1, nrun + 1):
        if not open('<LOGS>/heavy.lock/owner').read().startswith('r43-E '): sys.exit('LOCK LOST')
        sh(f'aa force-stop {BUNDLE}'); time.sleep(2); before = flogs(); fz0 = freeze_lines(); start = time.time()
        sh(f'aa start -b {BUNDLE} -a EntryAbility'); first, nodes = wait_visible(HOME, 60); p1 = pid(); sw = ans = None; page = None; p2 = ''; pre = None; left = None
        ok0, tn = visible(nodes, TABS[tab])
        if ok0:
            pre = visible(nodes, PROBE[tab])[0]; x, y = center(tn); ttap = time.time(); sh(f'uitest uiInput click {x} {y}'); sw, _ = wait_visible(PROBE[tab], 40)
            left = max(0, WATCH - (time.time() - ttap)); time.sleep(left)
            p2 = pid(); nodes = safe_dump(); page = visible(nodes, PROBE[tab])[0]; okh, hn = visible(nodes, HOME)
            if okh: x, y = center(hn); sh(f'uitest uiInput click {x} {y}'); ans, nd = wait_visible(HOMEP, 40)
        p3 = pid(); time.sleep(1); new = sorted(flogs() - before); fz1 = freeze_lines(); end = time.time(); c = cpu(start, end)
        good = first is not None and pre is False and sw is not None and page is True and ans is not None and p1 != '' and p1 == p2 == p3 and not new
        bad += not good
        r = dict(tab=tab, run=k, start=datetime.datetime.fromtimestamp(start).strftime('%H:%M:%S'), pid=p1, first_page_s=first, page_visible_before_tap=pre, switch_s=sw, untouched_s=None if left is None else round(left, 1), pid_after_25s=p2, page_after_25s=page, answer_s=ans, pid_end=p3, cpu_mean=c[0], cpu_max=c[1], cpu_samples=c[2], new_fault_files=new, freeze_lines_before=fz0, freeze_lines_after=fz1, verdict='PASS' if good else 'FAIL')
        rows.append(r); print(f"{tab} {k} {r['start']} {p1} {first} {sw} | {'same' if p1 == p2 else p2 or 'none'} {'shown' if page else 'NOT shown'} | {ans} | {c[0]}/{c[1]} ({c[2]}) | {len(new)} {new or ''} | {r['verdict']}", flush=True)
        json.dump(rows, open(os.path.join(OUT, 'cold25-trial.json' if TRY else 'cold25.json'), 'w'), indent=1)
print(f'{len(rows)} starts, {len(rows) - bad} PASS, {bad} FAIL', flush=True)
