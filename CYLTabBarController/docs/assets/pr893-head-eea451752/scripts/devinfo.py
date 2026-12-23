# usage: py -3 -I devinfo.py <block> <out dir>        writes <out dir>/device-<block>-eea451752.txt and <LOGS>/r43/device-line-eea451752.txt (the device line of the pictures)
#        py -3 -I devinfo.py --selftest               parsers on sample text (no hdc, no process query)
# Host part: name, hmShowVersion, guest.version, image.sysdir.1, hw.cpu.arch, hmApiVersion, lcd width/height from the deployed config.ini of the Mate 70 Pro, the -hvd argument and the start time of the
# running Huawei Emulator.exe (the paths are NOT written). Device part: param get of 5 keys (hdc; the caller holds the lock and has run lk.sh check).
# Exit 0 = every value found; 2 = a value is missing or unreadable (the block stops; the device line is never filled from a fixed string).
import re, subprocess, sys, datetime
CFG = '<HOME>/AppData/Local/Huawei/Emulator/deployed/Mate 70 Pro/config.ini'
HDC = '<SDK>/default/openharmony/toolchains/hdc.exe'
CFG_KEYS = ['name', 'hmShowVersion', 'guest.version', 'image.sysdir.1', 'hw.cpu.arch', 'hmApiVersion', 'hw.lcd.width', 'hw.lcd.height']
PARAMS = ['const.product.name', 'const.product.model', 'const.ohos.apiversion', 'const.ohos.fullname', 'const.product.software.version']

def parse_config(text):
    d = {}
    for line in text.splitlines():
        m = re.match(r'\s*([^=#;\s][^=]*?)\s*=\s*(.*?)\s*$', line)
        if m and m.group(1) not in d: d[m.group(1)] = m.group(2)
    return {k: d.get(k) for k in CFG_KEYS}

def parse_hvd(cmdline):
    """the value of the -hvd argument of a Emulator.exe command line, quoted or not; None when there is none"""
    m = re.search(r'(?:^|\s)-hvd\s+(?:"([^"]+)"|(\S+))', cmdline or '')
    return (m.group(1) or m.group(2)) if m else None

def parse_param(text):
    """value of `param get`: the first non-empty line; None when hdc/param says it failed or printed nothing"""
    lines = [l.strip() for l in (text or '').replace('\r', '').splitlines() if l.strip()]
    if not lines or re.search(r'fail|error|not found|invalid|\[Fail\]', ' '.join(lines), re.I): return None
    return lines[0]

def emulator_process():
    ps = "Get-CimInstance Win32_Process -Filter \"Name='Emulator.exe'\" | Where-Object { $_.CommandLine -match '-hvd' } | ForEach-Object { $_.CreationDate.ToString('o') + '|' + $_.CommandLine }"
    r = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
    out = []
    for l in r.stdout.splitlines():
        if '|' in l:
            t, c = l.split('|', 1); out.append((t, parse_hvd(c)))
    return out

def hd(*a):
    r = subprocess.run([HDC, '-t', '127.0.0.1:5555', *a], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
    return (r.stdout or '') + (r.stderr or '')

def device_line(cfg, par):
    return (f"{cfg['name']} emulator, {cfg['hmShowVersion']} (guest {cfg['guest.version']}), {cfg['hw.cpu.arch']}, API {cfg['hmApiVersion']} (device {par['const.ohos.apiversion']}), "
            f"{cfg['hw.lcd.width']}x{cfg['hw.lcd.height']}, device {par['const.ohos.fullname']}, software {par['const.product.software.version']}, product {par['const.product.name']} / {par['const.product.model']}, "
            f"entry HAP built from a clean git archive of this sha")

def selftest():
    sample = open(CFG, encoding='utf-8', errors='replace').read()
    cfg = parse_config(sample); assert all(cfg.values()), cfg
    print('config.ini parsed:', cfg)
    c1 = '"<PROGRAMS>\\x\\Emulator.exe"  -hvd "Mate 70 Pro" -path "<DRIVE>\\a b\\deployed" -imageRoot "<DRIVE>\\s"'
    assert parse_hvd(c1) == 'Mate 70 Pro' and parse_hvd('Emulator.exe -hvd Phone -path x') == 'Phone' and parse_hvd('emulator.exe -avd x') is None
    assert parse_param('PHEMU-FD00\r\n') == 'PHEMU-FD00' and parse_param('Get parameter "const.x" fail! errNum is:106!') is None and parse_param('') is None
    fake = {'const.product.name': 'HUAWEI Mate 70 Pro', 'const.product.model': 'PHEMU-FD00', 'const.ohos.apiversion': '21', 'const.ohos.fullname': 'HarmonyOS-6.0.0.112', 'const.product.software.version': 'HarmonyOS 6.0.0.112(SP3)'}
    print('device line from sample values:', device_line(cfg, fake))
    print('SELFTEST OK')

def main():
    if sys.argv[1] == '--selftest': return selftest()
    block, outd = sys.argv[1], sys.argv[2]
    now = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
    lines = [f'device information for block {block}, host time {now}, sha eea4517520efafdce77709638e6d1b4013fbd603', '', '[host] deployed config.ini of the Mate 70 Pro (path not written)']
    cfg = parse_config(open(CFG, encoding='utf-8', errors='replace').read()); bad = []
    for k in CFG_KEYS:
        lines.append(f'  {k} = {cfg[k]}')
        if not cfg[k]: bad.append(k)
    procs = emulator_process()
    lines.append('[host] running Huawei Emulator.exe (command line with -hvd; paths not written)')
    for t, hvd in procs: lines.append(f'  -hvd "{hvd}"  process start time {t}')
    if not procs: lines.append('  NONE FOUND'); bad.append('emulator process')
    par = {}
    lines.append('[device] param get')
    for k in PARAMS:
        raw = hd('shell', 'param', 'get', k); v = parse_param(raw); par[k] = v
        lines.append(f'  {k} = {v if v is not None else "UNREADABLE: " + raw.strip()[:120]}')
        if v is None: bad.append(k)
    if not bad:
        line = device_line(cfg, par); lines += ['', 'device line for the pictures:', line]
        open('<LOGS>/r43/device-line-eea451752.txt', 'w', encoding='utf-8').write(line + '\n')
    else:
        lines += ['', 'STOP: missing or unreadable: ' + ', '.join(bad)]
    open(f'{outd}/device-{block}-eea451752.txt', 'w', encoding='utf-8').write('\n'.join(lines) + '\n'); print('\n'.join(lines))
    return 2 if bad else 0
if __name__ == '__main__': sys.exit(main() or 0)
