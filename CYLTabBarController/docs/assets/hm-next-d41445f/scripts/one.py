# usage: one.py <out dir> <whole run cases file> <lock tag>    every suite with a failed case again, alone in a fresh process (-s class <suite>): once, and a second time only if the result of a failed case changed. Lock held by the caller.
# hypium 1.0.21 cannot select one case whose name has spaces: "-s class" allows letters, digits, "_", "#", "," and "." only, and "-s suite" / "-s itName" do nothing without "-s class".
import subprocess, sys, re, time, json, datetime
HDC = '<SDK>/default/openharmony/toolchains/hdc.exe'; APP = 'com.cyl.tabbar.harmony'; O, C, TAG = sys.argv[1:4]
def sh(c, t=60): return subprocess.run([HDC, '-t', '127.0.0.1:5555', 'shell', c], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=t).stdout.replace('\r', '')
row = re.compile(r'(?m)^(.*?) \| (.*) (PASS|FAIL) (\d+)$'); whole = row.findall(open(C, encoding='utf-8').read())
suites = list(dict.fromkeys(s for s, n, r, ms in whole if r == 'FAIL')); print('suites with a failed case:', suites, flush=True); out = {}
for s in suites:
    failed = {n for a, n, r, ms in whole if a == s and r == 'FAIL'}; out[s] = []
    for k in (1, 2):
        if not open('<LOGS>/heavy.lock/owner').read().startswith(TAG + ' '): sys.exit('LOCK LOST')
        sh(f'aa force-stop {APP}'); time.sleep(4); a = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
        try: t = sh(f'aa test -b {APP} -m entry_test -s unittest OpenHarmonyTestRunner -s class {s} -s timeout 15000', 300)
        except subprocess.TimeoutExpired as e: t = (e.stdout or b'').decode('utf-8', 'replace') + '\nHOST TIME LIMIT of 300 s\n'
        f = f'{O}/again-{s}-{k}.log'; open(f, 'w', encoding='utf-8').write(t); subprocess.run([sys.executable, '<LOGS>/r68/cases.py', f, f[:-4] + '.cases.txt'], capture_output=True)
        got = {n: (r, int(ms)) for b, n, r, ms in row.findall(open(f[:-4] + '.cases.txt', encoding='utf-8').read())}; m = re.search(r'Tests run: (\d+)', t)
        assert m is None or int(m[1]) < 100, 'the filter did not work'
        out[s].append(dict(start=a, run=m and int(m[1]), failed=[n for n in got if got[n][0] == 'FAIL'], failed_before={n: got.get(n, ('NOT RUN', 0)) for n in failed})); print(s, k, json.dumps(out[s][-1], ensure_ascii=False), flush=True)
        if all(got.get(n, ('',))[0] == 'FAIL' for n in failed): break
json.dump(out, open(O + '/again.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
