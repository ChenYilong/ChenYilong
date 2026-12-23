# usage: cold.py <sha> <scratch> tabs <n per tab> | rounds <k>      (head HAP installed; lock held by the caller)
import sys
src = open('<LOGS>/r37/shots.py', encoding='utf-8').read().replace('\nrun()\n', '\n')
mode, nrun = sys.argv[3], int(sys.argv[4])
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], 'x', sys.argv[2]]
exec(compile(src, 'shots.py', 'exec'))
import subprocess as _sp, re as _re
def hd(*args, check=False):
    try:
        r = _sp.run([HDC, '-t', '127.0.0.1:5555', *args], cwd=OUT, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=45)
        return (r.stdout or '').replace('\r', '')
    except _sp.TimeoutExpired:
        return ''
TABS = {'city': 'cyl-tab-city', 'message': 'cyl-tab-message', 'me': 'cyl-tab-CYLMineViewController'}
PROBE = {'city': 'cyl-nav-skin-city', 'message': 'cyl-nav-skin-message', 'me': 'cyl-nav-skin-CYLMineViewController'}
FL = '/data/log/faultlog/faultlogger'
def flogs():
    return set(x.strip() for x in sh(f'ls {FL}').split('\n') if x.strip().endswith('.log'))
def safe_dump():
    try:
        sh('rm -f /data/local/tmp/l.json')
        lp = os.path.join(OUT, 'l.json')
        if os.path.exists(lp): os.remove(lp)
        return dump()
    except Exception as e: return None
def visible(nodes, nid):
    n = find(nodes, nid) if nodes else None
    return bool(n and n['box'][2] > n['box'][0] and n['box'][0] < 1316 and n['box'][2] > 0 and n['box'][1] < 2832 and n['box'][3] > 0), n
def wait_visible(nid, cap):
    t0 = time.time()
    while time.time() - t0 < cap:
        nodes = safe_dump()
        ok, n = visible(nodes, nid)
        if ok: return round(time.time() - t0, 1), n, nodes
    return None, None, None
def reason(f):
    out = sh(f'grep -h -m1 "^Reason:" {FL}/{f}').strip()
    blk = sh(f'grep -c "THREAD_BLOCK_6S" {FL}/{f}').strip()
    return out, blk
def pidof():
    return sh('pidof com.cyl.tabbar.harmony').strip()
def cold(first_probe=None):
    pid_before = pidof()
    sh(f'aa force-stop {BUNDLE}'); time.sleep(2)
    pid_stopped = pidof()
    before = flogs()
    global T0
    t0 = T0 = time.time()
    sh(f'aa start -b {BUNDLE} -a EntryAbility')
    first, n, nodes = wait_visible('cyl-tab-home', 60)
    global LASTPID
    LASTPID = dict(pid_before=pid_before, pid_after_stop=pid_stopped, pid_after_start=pidof())
    return before, first, nodes
LASTPID = {}
T0 = 0.0
import os as _os2
RUN = _os2.environ.get('RUNTAG', 'runI')
def newlogs(before):
    return sorted(flogs() - before)
rows = []
def tab_run(tab, k):
    before, first, nodes = cold()
    sw = None; ok = False; extra = ''; s2s = None
    if first is not None:
        ok0, tn = visible(nodes, TABS[tab])
        pre, _ = visible(nodes, PROBE[tab])
        if not ok0: extra = f'tab id {TABS[tab]} not in dump; '
        else:
            x, y = center(tn); sh(f'uitest uiInput click {x} {y}')
            sw, pn, nd2 = wait_visible(PROBE[tab], 40)
            ok = sw is not None
            s2s = round(time.time() - T0, 1) if ok else None
            extra += f'probe visible before tap: {pre}; '
    time.sleep(8)
    new = newlogs(before)
    rs = [reason(f) for f in new]
    r = dict(tab=tab, run=k, pids=dict(LASTPID), first_page_s=first, switch_ok='yes' if ok else 'no', switch_s=sw, start_to_switched_s=s2s, new=new, reasons=rs, note=extra)
    rows.append(r); print(r, flush=True)
def flood():
    return sh("hilog -x | grep -c 'DispatchKeyEvent failed'").strip()
def rounds(k):
    before, first, nodes = cold()
    print('cold start first page s', first, flush=True)
    seq = ['city', 'message', 'me', 'message', 'city']
    for rd in range(1, k + 1):
        res = []
        for tab in seq:
            nodes = safe_dump()
            ok0, tn = visible(nodes, TABS[tab])
            if not ok0: res.append((tab, 'tab id missing', None)); continue
            x, y = center(tn); sh(f'uitest uiInput click {x} {y}')
            s, pn, _ = wait_visible(PROBE[tab], 40)
            res.append((tab, 'shown' if s is not None else 'NOT shown', s))
        time.sleep(2)
        new = newlogs(before)
        r = dict(round=rd, steps=res, new=new, reasons=[reason(f) for f in new])
        rows.append(r); print(r, flush=True)

def fast(k):
    before, first, nodes = cold()
    print('cold start first page s', first, 'pids', LASTPID, flush=True)
    nodes = safe_dump()
    cen = {}
    for t in TABS:
        ok0, tn = visible(nodes, TABS[t]); cen[t] = center(tn) if ok0 else None
    print('tab centres', cen, flush=True)
    seq = ['city', 'message', 'me', 'message', 'city']
    for rd in range(1, k + 1):
        stamps = []
        for tab in seq:
            x, y = cen[tab]
            t0 = time.time(); sh(f'uitest uiInput click {x} {y}'); stamps.append((tab, t0, time.time()))
        gaps = [round(stamps[i + 1][1] - stamps[i][1], 2) for i in range(len(stamps) - 1)]
        s_, pn, _ = wait_visible(PROBE['city'], 20)
        new = newlogs(before)
        r = dict(round=rd, click_start_to_start_gaps_s=gaps, click_call_durations_s=[round(b - a, 2) for _, a, b in stamps], last_tab_city_probe_shown_s=s_, new=new, reasons=[reason(f) for f in new])
        rows.append(r); print(r, flush=True)
if mode == 'tabs':
    for tab in ('city', 'message', 'me'):
        print('flood', flood(), 'before', tab, flush=True)
        for k in range(1, nrun + 1): tab_run(tab, k)
    print('flood', flood(), 'end')
elif mode == 'fast':
    print('flood', flood())
    fast(nrun)
else:
    print('flood', flood())
    rounds(nrun)
import json
json.dump(rows, open(os.path.join(OUT, f'cold-{mode}-{RUN}-cf3713ebc.json'), 'w'), indent=1)
