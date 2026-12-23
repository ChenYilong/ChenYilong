# usage: lang.py <out dir>   force-stop, start without CYLDemoLanguage, read the texts on the first page and take a picture. Lock held by the caller.
import subprocess, sys, json, re, time, os
HDC = '<SDK>/default/openharmony/toolchains/hdc.exe'; APP = 'com.cyl.tabbar.harmony'; O = sys.argv[1]
def hd(*a): return subprocess.run([HDC, '-t', '127.0.0.1:5555', *a], cwd=O, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60).stdout.replace('\r', '')
sh = lambda c: hd('shell', c)
for p in ('persist.global.language', 'const.global.language', 'persist.global.locale', 'const.global.locale'): print(p, '=', sh('param get ' + p).strip())
sh(f'aa force-stop {APP}'); time.sleep(3); print(sh(f'aa start -b {APP} -a EntryAbility').strip()); time.sleep(12)
print(sh('uitest dumpLayout -p /data/local/tmp/lang.json').strip()); hd('file', 'recv', '/data/local/tmp/lang.json', 'language-layout.json'); print(sh('uitest screenCap -p /data/local/tmp/lang.png').strip()); hd('file', 'recv', '/data/local/tmp/lang.png', 'language-after-run.png')
t = []
def walk(n):
    a = n.get('attributes', {}); s = a.get('text') or a.get('description') or ''
    if s.strip() and a.get('bundleName', APP) in ('', APP): t.append(s.strip())
    for c in n.get('children', []): walk(c)
walk(json.load(open(O + '/language-layout.json', encoding='utf-8')))
cn = [s for s in t if re.search('[\u4e00-\u9fff]', s)]; ar = [s for s in t if re.search('[\u0600-\u06ff]', s)]
print('texts', len(t), 'with Chinese', len(cn), 'with Arabic', len(ar)); print(t[:40])
