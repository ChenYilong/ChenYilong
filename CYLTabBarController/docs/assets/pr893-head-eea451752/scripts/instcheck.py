# usage: instcheck.py install <install file> <app hap> <test hap>   exit 0 only when the sections "== install app" and "== install test" each hold exactly ONE line
#                         "install bundle successfully" (not "uninstall bundle successfully") that names that HAP's file name, and there are exactly two such lines in the file
#        instcheck.py paths <bm dump text file>                       prints the device paths found in `bm dump -n` (hapPath, moduleSourceDir, codePath, ...)
#        instcheck.py devsha <host sha file> <device raw file>        compares the sha256 lines the device printed with the host sha256 of the two HAPs; prints the verdict sentence(s)
#        instcheck.py --selftest
import re, sys, os
OK = re.compile(r'(?<!un)install bundle successfully', re.I)

def sections(text):
    cur, out = None, {}
    for line in text.replace('\r', '').splitlines():
        m = re.match(r'== (\S+ \S+)', line)
        if m: cur = m.group(1); out.setdefault(cur, []); continue
        if cur: out[cur].append(line)
    return out

def check_install(text, app, test):
    sec = sections(text); problems = []
    allok = [l for l in text.replace('\r', '').splitlines() if OK.search(l)]
    if len(allok) != 2: problems.append(f'{len(allok)} success lines in the file, expected exactly 2')
    for key, hap in (('install app', app), ('install test', test)):
        lines = [l for l in sec.get(key, []) if OK.search(l)]
        base = os.path.basename(hap.replace('\\', '/'))
        if len(lines) != 1: problems.append(f'section "{key}": {len(lines)} success lines, expected 1')
        elif base not in lines[0]: problems.append(f'section "{key}": the success line does not name {base}: {lines[0].strip()[:200]}')
        bad = [l for l in sec.get(key, []) if re.search(r'fail|error|\[Fail\]', l, re.I)]
        if bad: problems.append(f'section "{key}": failure text: {bad[0].strip()[:200]}')
    return problems

def device_paths(text):
    ps = []
    for m in re.finditer(r'"(?:hapPath|moduleSourceDir|codePath|installPath|resourcePath)"\s*:\s*"([^"]+)"', text):
        if m.group(1) and m.group(1) not in ps: ps.append(m.group(1))
    return ps

def devsha_verdict(host, dev):
    """host: lines '<sha> <name>'; dev: raw text of ls/sha256sum/find on the device"""
    hs = {}
    for l in host.splitlines():
        p = l.split()
        if len(p) >= 2 and re.fullmatch(r'[0-9a-f]{64}', p[0]): hs[p[0]] = p[1]
    found = [(m.group(1), m.group(2)) for m in re.finditer(r'(?m)^([0-9a-f]{64})\s+(\S.*?)\s*$', dev.replace('\r', ''))]
    refusals = [l.strip() for l in dev.replace('\r', '').splitlines() if re.search(r'permission denied|not permitted|No such file|not found|Operation not|inaccessible|denied', l, re.I)]
    out = []; seen = set()
    for sha, path in found:
        if (sha, path) in seen: continue
        seen.add((sha, path))
        if sha in hs: out.append(f'VERIFIED on the device: {path} has the sha256 of the host file {hs[sha]}')
        else: out.append(f'DIFFERENT on the device: {path} sha256 {sha} is not the sha256 of either host HAP (the installed copy may be repacked by the installer; not verified)')
    if not found:
        out.append('NOT VERIFIED: no sha256 of an installed file could be read on the device. The device shell answered: ' + ('; '.join(refusals[:4]) if refusals else '(no sha256 line and no refusal text, see the raw output above)'))
    for sha, name in hs.items():
        if not any(f[0] == sha for f in found): out.append(f'NOT VERIFIED: host {name} (sha256 {sha}): no file on the device has this sha256 - the installed copy is not called verified')
    return out

def selftest():
    app, test = '<DRIVE>/x/outputs/emulator/entry-emulator-unsigned.hap', '<DRIVE>/x/outputs/ohosTest/entry-ohosTest-unsigned.hap'
    good = ('== uninstall\nuninstall bundle successfully.\n== install app\n[Info]App install path:<DRIVE>\\x\\outputs\\emulator\\entry-emulator-unsigned.hap msg:install bundle successfully. \r\nAppMod finish\r\n'
            '== install test\n[Info]App install path:<DRIVE>\\x\\outputs\\ohosTest\\entry-ohosTest-unsigned.hap msg:install bundle successfully. \r\nAppMod finish\r\n== aa start\nstart ability successfully.\n')
    assert check_install(good, app, test) == [], check_install(good, app, test)
    bad1 = good.replace('msg:install bundle successfully.', 'msg:install failed.', 1)           # the first install failed; the uninstall line must not count
    p = check_install(bad1, app, test); assert p and any('install app' in x for x in p), p
    bad2 = good.replace('entry-ohosTest-unsigned.hap msg', 'entry-emulator-unsigned.hap msg')   # a success line for the wrong path
    assert any('does not name' in x for x in check_install(bad2, app, test))
    assert check_install(good.replace('== install test', '== install tesx'), app, test), 'missing section must fail'
    print('install parser: good text passes, a failed install, a wrong path and a missing section fail')
    dump = '{"hapModuleInfos":[{"name":"entry","hapPath":"/data/app/el1/bundle/public/com.cyl.tabbar.harmony/entry.hap","moduleSourceDir":"/x"},{"name":"entry_test","moduleSourceDir":"/data/app/el1/bundle/public/com.cyl.tabbar.harmony/entry_test"}],"codePath":"/data/app/el1/bundle/public/com.cyl.tabbar.harmony"}'
    print('device paths:', device_paths(dump)); assert len(device_paths(dump)) == 4
    host = ('a' * 64) + ' entry-emulator-unsigned.hap\n' + ('b' * 64) + ' entry-ohosTest-unsigned.hap\n'
    for name, dev in (('equal', ('a' * 64) + '  /data/x/entry.hap\n'), ('refused', 'sha256sum: /data/app/el1/bundle/public/x/entry.hap: Permission denied\n'), ('different', ('c' * 64) + '  /data/x/entry.hap\n'), ('empty', '')):
        print(f'  devsha [{name}]:', ' | '.join(devsha_verdict(host, dev)))
    assert devsha_verdict(host, ('a' * 64) + '  /data/x\n')[0].startswith('VERIFIED') and 'NOT VERIFIED: host entry-ohosTest' in devsha_verdict(host, ('a' * 64) + '  /data/x\n')[1] and devsha_verdict(host, 'x: Permission denied')[0].startswith('NOT VERIFIED')
    print('SELFTEST OK')

if __name__ == '__main__':
    c = sys.argv[1]
    if c == '--selftest': selftest()
    elif c == 'install':
        p = check_install(open(sys.argv[2], encoding='utf-8', errors='replace').read(), sys.argv[3], sys.argv[4])
        print('INSTALL CHECK: ' + ('PASS (two success lines, one per HAP path)' if not p else 'FAIL: ' + '; '.join(p))); sys.exit(1 if p else 0)
    elif c == 'paths': print('\n'.join(device_paths(open(sys.argv[2], encoding='utf-8', errors='replace').read())))
    elif c == 'devsha': print('\n'.join(devsha_verdict(open(sys.argv[2], encoding='utf-8').read(), open(sys.argv[3], encoding='utf-8', errors='replace').read())))
