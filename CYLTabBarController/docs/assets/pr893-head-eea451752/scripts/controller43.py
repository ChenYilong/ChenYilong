# Load controller for the PR 893 runs on eea451752 (written, NOT yet run on the real host; only the dry run was run).
# It measures the host CPU (GetSystemTimes, mean over each tick) and keeps the mean of the last up to 3 ticks inside 55..70 %
# by starting or ending busy-loop python processes that IT started (it holds their Popen objects; no other process is ever touched).
#
#   py -3 -I controller43.py run     --label A1 [--stop-file F] [--start-n 8] [--tick 5] [--max-seconds N]
#   py -3 -I controller43.py dry-run [--label dry] [--seed 1]         fake samples, fake processes, no process is started, ~5 s
#
# Files written (all in <LOGS>/r43): controller-log-<label>-eea451752.txt (one line per tick and per step), controller-pids-<label>-eea451752.txt
# (START/END of every own pid), controller-READY-<label>-eea451752.txt (written once the mean was in the band for 3 windows in a row).
# Stop: create the stop file (default <LOGS>/r43/controller.stop) or press Ctrl+C; every own process is then ended and checked.
import argparse, ctypes, datetime, os, random, subprocess, sys, time

W = '<LOGS>/r43'
SHA = 'eea451752'
PY = r'<HOME>\AppData\Local\Programs\Python\Python312\python.exe'
LOW, HIGH = 55.0, 70.0      # target band of the mean (%)
WINDOW = 3                  # ticks in the mean
SETTLE = 2                  # ticks after a change before the next decision (a window of fewer samples is not trusted)
SPIKE = 92.0                # one tick at or above this ends one own process at once, without waiting for the settle time
MAXN = 14                   # never more than 14 own busy loops (16 logical CPUs on this host)
READY_WINDOWS = 3           # consecutive in-band decisions before READY is written


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec='milliseconds')


class RealHost:
    """GetSystemTimes based CPU, real busy loops that are children of this process."""
    def __init__(self):
        self.k = ctypes.windll.kernel32
        self.last = self._times()
        self.procs = []         # [(pid, Popen)] in start order

    def _times(self):
        i, k, u = ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong()
        self.k.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
        return i.value, k.value, u.value

    def sample(self, tick_seconds):
        time.sleep(tick_seconds)
        cur = self._times()
        di, dk, du = (cur[j] - self.last[j] for j in range(3))
        self.last = cur
        total = dk + du   # kernel time includes idle
        return 100.0 * (total - di) / total if total else 0.0

    def start(self):
        p = subprocess.Popen([PY, '-c', 'while True: pass'], creationflags=0x08000000 | 0x00000020)  # no window, normal priority
        self.procs.append((p.pid, p))
        return p.pid

    def end_newest(self):
        for idx in range(len(self.procs) - 1, -1, -1):
            pid, p = self.procs[idx]
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait(timeout=5)
                del self.procs[idx]
                return pid
            del self.procs[idx]
        return None

    def alive(self):
        self.procs = [(pid, p) for pid, p in self.procs if p.poll() is None]
        return [pid for pid, _ in self.procs]


class FakeHost:
    """Fake samples for the dry run: CPU as a function of the number of own loops (the measured non-linear curve of this host), noise, and
    scripted disturbances. No process is started or ended; the pids are fake numbers. pid 999 is a 'foreign' process that must never be ended."""
    CURVE = {0: 6, 8: 30, 9: 36, 10: 43, 11: 64, 12: 90, 13: 95, 14: 98, 15: 99, 16: 100}

    def __init__(self, seed):
        self.rnd = random.Random(seed)
        self.n = 0
        self.tick = 0
        self.fake = []
        self.next_pid = 1000
        self.ended_foreign = False
        self.events = {20: 'spike', 30: 'die', 40: 'drop', 41: 'drop', 42: 'drop', 43: 'drop', 44: 'drop', 45: 'drop', 55: 'rise', 56: 'rise', 57: 'rise', 58: 'rise', 59: 'rise', 60: 'rise'}

    def base(self, n):
        ks = sorted(self.CURVE)
        if n <= 0:
            return self.CURVE[0] + 0.0
        lo = max(k for k in ks if k <= n); hi = min(k for k in ks if k >= n)
        if lo == hi:
            return float(self.CURVE[lo])
        return self.CURVE[lo] + (self.CURVE[hi] - self.CURVE[lo]) * (n - lo) / (hi - lo)

    def sample(self, tick_seconds):
        time.sleep(0.02)
        self.tick += 1
        ev = self.events.get(self.tick)
        if ev == 'die' and self.fake:
            self.fake.pop(0)                                   # an own process dies by itself
        v = self.base(len(self.fake)) + self.rnd.uniform(-7, 7)
        if ev == 'spike':
            v += 40
        if ev == 'drop':
            v -= 25                                            # another program stops using CPU for 6 ticks
        if ev == 'rise':
            v += 15                                            # and starts again
        return max(0.0, min(100.0, v))

    def start(self):
        self.next_pid += 1
        self.fake.append(self.next_pid)
        return self.next_pid

    def end_newest(self):
        return self.fake.pop() if self.fake else None

    def alive(self):
        return list(self.fake)


def control(host, label, tick, stop_check, max_ticks, start_n, dry):
    log = open(f'{W}/controller-log-{label}-{SHA}.txt', 'a', encoding='utf-8')
    pidf = open(f'{W}/controller-pids-{label}-{SHA}.txt', 'a', encoding='utf-8')
    ready_path = f'{W}/controller-READY-{label}-{SHA}.txt'

    def say(s):
        line = f'{now()} {s}'
        log.write(line + '\n'); log.flush()
        if dry:
            print(line)

    def pidline(kind, pid):
        pidf.write(f'{now()} {kind} pid={pid}\n'); pidf.flush()

    say(f'BEGIN label={label} band={LOW}-{HIGH} window={WINDOW} settle={SETTLE} maxn={MAXN} tick={tick}s dry={dry} start_n={start_n}')
    started, ended = [], []
    samples = []        # cpu per tick
    since_change = 0
    in_band = 0
    ready = False
    n_ticks = 0
    for _ in range(start_n):
        pid = host.start(); started.append(pid); pidline('START', pid)
    if start_n:
        say(f'STEP start_n={start_n} own={len(host.alive())}')
    history = []        # (cpu, own after the tick's decision)
    try:
        while not stop_check() and (max_ticks is None or n_ticks < max_ticks):
            cpu = host.sample(tick)
            n_ticks += 1
            samples.append(cpu)
            since_change += 1
            own_before = len(host.alive())
            # a dead own process is recorded, never restarted silently
            dead = [p for p in started if p not in host.alive() and p not in ended]
            for p in dead:
                ended.append(p); pidline('END', p); say(f'NOTE own pid {p} was not alive any more (counted as ended)')
            win = samples[-min(WINDOW, since_change):]
            mean = sum(win) / len(win)
            own = len(host.alive())
            action = 'hold'
            if cpu >= SPIKE and own > 0:
                pid = host.end_newest(); action = f'end pid={pid} (spike {cpu:.1f}%)'
                if pid is not None:
                    ended.append(pid); pidline('END', pid)
                since_change = 0; in_band = 0
            elif since_change < SETTLE and own_before == own:
                action = f'settle ({since_change}/{SETTLE})'
            elif mean < LOW and own < MAXN:
                k = 2 if mean < LOW - 25 and own + 2 <= MAXN else 1
                pids = []
                for _i in range(k):
                    pid = host.start(); started.append(pid); pidline('START', pid); pids.append(pid)
                action = f'add {k} pid={pids}'
                since_change = 0; in_band = 0
            elif mean > HIGH and own > 0:
                pid = host.end_newest(); action = f'end pid={pid}'
                if pid is not None:
                    ended.append(pid); pidline('END', pid)
                since_change = 0; in_band = 0
            elif LOW <= mean <= HIGH:
                in_band += 1; action = f'in band ({in_band})'
            else:
                action = f'cannot act (own={own}, mean={mean:.1f})'
            say(f'tick={n_ticks} cpu={cpu:.1f} mean{len(win)}={mean:.1f} own_before={own_before} action={action} own_after={len(host.alive())}')
            history.append((mean, len(host.alive()), action))
            if in_band >= READY_WINDOWS and not ready:
                ready = True
                with open(ready_path, 'w') as f:
                    f.write(f'{now()} READY after {n_ticks} ticks, own={len(host.alive())}, mean={mean:.1f}\n')
                say(f'READY own={len(host.alive())} mean={mean:.1f}')
    except KeyboardInterrupt:
        say('INTERRUPTED (Ctrl+C)')
    finally:
        # end exactly the processes this run started, newest first, and check that none is left
        while True:
            pid = host.end_newest()
            if pid is None:
                break
            if pid not in ended:
                ended.append(pid); pidline('END', pid)
            say(f'CLEANUP ended own pid={pid}')
        left = host.alive()
        say(f'END ticks={n_ticks} started={len(started)} ended={len(ended)} own_left={len(left)}')
        log.close(); pidf.close()
    return started, ended, history, ready


def dry_run(label, seed):
    for suffix in ('controller-log', 'controller-pids', 'controller-READY'):
        pth = f'{W}/{suffix}-{label}-{SHA}.txt'
        if os.path.exists(pth):
            os.remove(pth)
    host = FakeHost(seed)
    started, ended, history, ready = control(host, label, 5, lambda: False, 75, 8, True)
    problems = []
    if not ready:
        problems.append('READY was never written')
    if max(n for _, n, _ in history) > MAXN:
        problems.append('more than MAXN own loops')
    if sorted(started) != sorted(set(ended)):
        problems.append(f'started {len(started)} but ended {len(set(ended))}')
    if host.alive():
        problems.append('own loops left after the end')
    if 999 in ended or host.ended_foreign:
        problems.append('a foreign pid was ended')
    # after READY: share of ticks whose window mean is inside the band, and the longest run outside it
    first = next(i for i, (_, _, a) in enumerate(history) if a.startswith('in band (3)')) if ready else 0
    tail = history[first:]
    inside = sum(1 for m, _, _ in tail if LOW <= m <= HIGH)
    longest = cur = 0
    for m, _, _ in tail:
        cur = cur + 1 if not (LOW <= m <= HIGH) else 0
        longest = max(longest, cur)
    print(f'DRYRUN seed={seed}: ticks={len(history)}, after READY {len(tail)} ticks, window mean inside {LOW}-{HIGH} %: {inside} ({100*inside/max(1,len(tail)):.0f} %), longest outside run: {longest} ticks, started={len(started)}, ended={len(set(ended))}')
    if inside < 0.7 * len(tail):
        problems.append('less than 70 % of the ticks after READY inside the band')
    print('DRYRUN RESULT:', 'OK' if not problems else 'PROBLEMS: ' + '; '.join(problems))
    return 0 if not problems else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['run', 'dry-run'])
    ap.add_argument('--label', default='X')
    ap.add_argument('--stop-file', default=f'{W}/controller.stop')
    ap.add_argument('--start-n', type=int, default=8)
    ap.add_argument('--tick', type=float, default=5.0)
    ap.add_argument('--max-seconds', type=float, default=None)
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    if a.mode == 'dry-run':
        sys.exit(dry_run(a.label if a.label != 'X' else 'dry', a.seed))
    if os.path.exists(a.stop_file):
        os.remove(a.stop_file)
    host = RealHost()
    max_ticks = int(a.max_seconds / a.tick) if a.max_seconds else None
    control(host, a.label, a.tick, lambda: os.path.exists(a.stop_file), max_ticks, a.start_n, False)


if __name__ == '__main__':
    main()
