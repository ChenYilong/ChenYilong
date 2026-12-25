#!/usr/bin/env python3
"""Android emulator steps of the More sheet and the tab card (<LOGS>/r39-android-device-steps.md): A1-A18, B1-B9, C1-C9.

    py run.py selftest              parsers and geometry on made-up dumps, no device
    py run.py all --commit=<sha> [--apk=<path>]   every step, in order (the header line gets the commit and the sha256 of the installed APK)
    py run.py A4 B3 --commit=<sha>  only these steps
    py run.py restore               put font scale, night mode, rotation, layout direction, language, animations back
    py run.py build <commit>        extract the commit to <LOGS>/r64-dev/src and run :app:installDebug (see build())

Everything is written to <LOGS>/r64-dev: results.jsonl (first line of a run: the header; then one JSON line per step and attempt,
nothing is ever overwritten), pictures (a4-after-drop.png ...), logs. Nothing goes into the repository.
Only generic names appear: the demo's own tab names, "Row 1", "New item".
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

ADB = os.environ.get("ADB", r"<DRIVE>/Android/Sdk/platform-tools/adb.exe")
EMULATOR = os.environ.get("EMULATOR", r"<DRIVE>/Android/Sdk/emulator/emulator.exe")
AVD = "CYL_Second_API_37"
PKG = "com.cyl.tabbar.demo"
LAUNCH = PKG + "/.MainActivity"
OUT = Path(os.environ.get("R64_OUT", "<LOGS>/r64-dev"))
BUDGET_S = 25 * 60

TITLES = ["Home", "Message", "Discover", "Me", "Home 5", "Message 6", "Discover 7", "Me 8"]
PAGE_TEXT = [f"{t.split(' ')[0]} {i + 1}" for i, t in enumerate(TITLES)]  # the page of tab i says "<title> <i+1>"
PLUS_PAGE_TEXT = "plusChildViewController"
LANG = {
    "en": dict(more="More", explainer="Drag the handles", not_in_bar="Not in the bar", pinned="Pinned", restore="Restore order", ok="OK", plus="Plus button"),
    "de": dict(more="Mehr", explainer="Ziehe an den Griffen", not_in_bar="Nicht in der Leiste", pinned="Angeheftet", restore="Reihenfolge wiederherstellen", ok="OK", plus="Plus button"),
}
MORE_LABELS = {v["more"] for v in LANG.values()} | {"المزيد"}


# ---------------------------------------------------------------------------------------------------------------- dump model
BACK = {}   # a text in the language the app runs in -> the English text of the same resource (the step code reads English); raw_text / raw_desc keep what the dump said
BACK_EXTRA = {"ar": ["حسنًا", "حسنا", "حسناً", "موافق"], "de": []}   # the system's "OK" (android.R.string.ok) is in no resource file of the project


def back_translate(s):
    if not BACK or not s:
        return s
    if s in BACK:
        return BACK[s]
    if "," in s:
        parts = re.split(r"(,\s*)", s)
        if any(p in BACK for p in parts[::2]):
            return "".join(BACK.get(p, p) if i % 2 == 0 else p for i, p in enumerate(parts))
    return s


def load_back(tag, root=None):
    """Fill BACK from the resource files of the extracted commit: values-b+<tag> against values, by resource name."""
    import glob
    BACK.clear()
    if tag is None:
        return 0
    root = root or sorted(glob.glob(str(OUT / "src" / "*" / "Example-Android")), key=os.path.getmtime)[-1]

    def load(path):
        out = {}
        try:
            for el in ET.parse(path).getroot().iter("string"):
                out[el.get("name")] = "".join(el.itertext())
        except Exception:
            pass
        return out
    en, loc = {}, {}
    for f in glob.glob(root + "/*/src/main/res/values/*.xml"): en.update(load(f))
    for f in glob.glob(root + f"/*/src/main/res/values-b+{tag}/*.xml"): loc.update(load(f))
    seen = {}
    for name, e in en.items():
        l = loc.get(name)
        if not l or not e or l == e or "%" in e or "%" in l: continue
        if l in seen and seen[l] != e: seen[l] = None
        else: seen.setdefault(l, e)
    BACK.update({l: e for l, e in seen.items() if e})
    for x in BACK_EXTRA.get(tag, []): BACK[x] = "OK"
    return len(BACK)


class Node:
    __slots__ = ("raw_text", "raw_desc", "text", "desc", "rid", "cls", "l", "t", "r", "b", "clickable", "selected", "checked", "focused", "enabled", "scrollable",
                 "children", "parent", "package")

    def __init__(self, el):
        a = el.attrib
        self.raw_text, self.raw_desc = a.get("text", ""), a.get("content-desc", "")
        self.text, self.desc, self.rid, self.cls = back_translate(self.raw_text), back_translate(self.raw_desc), a.get("resource-id", ""), a.get("class", "")
        self.package = a.get("package", "")
        m = re.match(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]", a.get("bounds", "[0,0][0,0]"))
        self.l, self.t, self.r, self.b = (int(x) for x in m.groups())
        tf = lambda k: a.get(k) == "true"
        self.clickable, self.selected, self.checked, self.focused = tf("clickable"), tf("selected"), tf("checked"), tf("focused")
        self.enabled, self.scrollable = a.get("enabled", "true") == "true", tf("scrollable")
        self.children, self.parent = [], None

    (at)property
    def cx(self): return (self.l + self.r) // 2
    (at)property
    def cy(self): return (self.t + self.b) // 2
    (at)property
    def w(self): return self.r - self.l
    (at)property
    def h(self): return self.b - self.t

    def __repr__(self):
        return f"<{self.cls.split('.')[-1]} text={self.text!r} desc={self.desc!r} rid={self.rid!r} [{self.l},{self.t}][{self.r},{self.b}]{' sel' if self.selected else ''}>"


def overlap(a, b):
    return a.l < b.r and b.l < a.r and a.t < b.b and b.t < a.b


class Dump:
    def __init__(self, xml_text):
        i = xml_text.find("<?xml")
        j = xml_text.rfind("</hierarchy>")
        if i < 0 or j < 0:
            raise ValueError("no hierarchy in the dump: " + xml_text[:120])
        root = ET.fromstring(xml_text[i:j + len("</hierarchy>")])
        self.rotation = int(root.attrib.get("rotation", "0"))
        self.nodes = []

        def walk(el, parent):
            for child in el:
                if child.tag != "node":
                    continue
                n = Node(child)
                n.parent = parent
                if parent is not None:
                    parent.children.append(n)
                self.nodes.append(n)
                walk(child, n)
        walk(root, None)
        top = [n for n in self.nodes if n.parent is None]
        self.W = max((n.r for n in top), default=0)
        self.H = max((n.b for n in top), default=0)

    def find(self, desc=None, text=None, rid=None, cls=None, desc_re=None, text_re=None, rid_re=None, pred=None):
        out = []
        for n in self.nodes:
            if desc is not None and n.desc != desc: continue
            if text is not None and n.text != text: continue
            if rid is not None and n.rid != rid: continue
            if cls is not None and n.cls != cls: continue
            if desc_re is not None and not re.search(desc_re, n.desc): continue
            if text_re is not None and not re.search(text_re, n.text): continue
            if rid_re is not None and not re.search(rid_re, n.rid): continue
            if pred is not None and not pred(n): continue
            out.append(n)
        return out

    def one(self, **kw):
        found = self.find(**kw)
        return found[0] if found else None

    def texts(self):
        return [n.text for n in self.nodes if n.text]


# ---------------------------------------------------------------------------------------------------------------- the bar
def bar_items(d, dev_h=None):
    """The items of the tab bar: nodes in the bottom band whose content description is a tab, the PlusButton or "More".
    Sorted by x (a right to left layout is therefore reversed on purpose: the caller reads `rtl`)."""
    H = dev_h or d.H
    names = set(TITLES) | MORE_LABELS | {v["plus"] for v in LANG.values()}
    items = [n for n in d.nodes if n.desc in names and n.cy > H * 0.80 and n.w > 0]
    # a tab can show its label twice (button and label): keep the biggest node of one description at one place
    seen, out = set(), []
    for n in sorted(items, key=lambda n: -(n.w * n.h)):
        key = (n.desc, n.cx // 20)
        if key in seen: continue
        seen.add(key); out.append(n)
    return sorted(out, key=lambda n: n.cx)


def bar_summary(d, rtl=False):
    items = bar_items(d)
    if rtl: items = items[::-1]
    names = [n.desc for n in items]
    plus = next((n for n in items if n.desc in {v["plus"] for v in LANG.values()}), None)
    more = next((n for n in items if n.desc in MORE_LABELS), None)
    tabs = [n.desc for n in items if n is not plus and n is not more]
    sel = [n.desc for n in items if n.selected]
    ip = items.index(plus) if plus else None
    return dict(names=names, tabs=tabs, plus=plus, more=more, selected=sel, left=ip if ip is not None else None,
                right=(len(items) - 1 - ip) if ip is not None else None, items=items)


def page_text(d):
    """Which tab page shows: the text of the page ("Home 1" ...), the PlusButton page text, or None."""
    for n in d.nodes:
        if PLUS_PAGE_TEXT in n.text: return "plus"
    for n in d.nodes:
        if n.cls.endswith("TextView") and n.text in PAGE_TEXT and n.cy < d.H * 0.8 and n.cy > d.H * 0.35: return n.text
    return None


def summary_text(d):
    n = d.one(text_re=r"^(Tabs: \d+|Chosen: .*)$")
    return n.text if n else None


def tab_count(d):
    s = summary_text(d)
    m = re.match(r"Tabs: (\d+)", s or "")
    return int(m.group(1)) if m else None


# ---------------------------------------------------------------------------------------------------------------- the sheet
class Sheet:
    def __init__(self, d, density, rtl=False, lang="en"):
        T = LANG[lang]
        self.d, self.T, self.rtl, self.density = d, T, rtl, density
        dp = lambda v: v * density / 160.0
        self.dp = dp
        self.ok = d.one(text=T["ok"], cls="android.widget.Button")
        self.restore = d.one(text=T["restore"])
        self.title = d.one(text=T["more"], pred=lambda n: n.cls.endswith("TextView") and n.t > d.H * 0.04 and n.cy < d.H * 0.8 and (self.ok is None or abs(n.cy - self.ok.cy) < dp(30)))
        self.explainer = d.one(text_re="^" + re.escape(T["explainer"]))
        self.divider = d.one(text=T["not_in_bar"])
        names = {n for n in TITLES}
        rows = []
        for n in d.nodes:
            if n.cls == "android.widget.Button" and n.desc and n.text == "" and n.desc.split(",")[0] in names and (self.title is None or n.t >= self.title.b) and n.w >= 0.8 * d.W:      # the bar's own buttons stay in the dump behind the sheet: they are narrow
                rows.append(n)
        self.rows = sorted(rows, key=lambda n: n.t)
        self.names = [n.desc.split(",")[0] for n in self.rows]
        self.pinned = [bool(re.search(r",\s*" + re.escape(T["pinned"]), n.desc)) for n in self.rows]
        self.grip_nodes = d.find(text="\u2261")

    (at)property
    def open(self):
        return self.ok is not None and (self.title is not None)

    (at)property
    def detent(self):
        if self.title is None: return None
        r = self.title.cy / float(self.d.H)
        return "large" if r < 0.30 else ("medium" if 0.38 <= r <= 0.70 else "?")

    (at)property
    def slots(self):
        """Rows above the divider (the bar's slots), counted among the visible rows."""
        if self.divider is None: return None
        return sum(1 for n in self.rows if n.t < self.divider.t)

    def row(self, name):
        for n in self.rows:
            if n.desc.split(",")[0] == name: return n
        return None

    def grip(self, name):
        """The grip has no id or label: the 56 dp at the trailing end of a movable row (the left end in right to left)."""
        n = self.row(name)
        if n is None: return None
        s = int(round(self.dp(56)))
        if self.rtl:
            x0, x1 = n.l, n.l + s
        else:
            x0, x1 = n.r - s, n.r
        top = max(n.t, n.cy - s // 2)
        bot = min(n.b, n.cy + s // 2)
        return (x0 + x1) // 2, (top + bot) // 2


def tab_names(order_desc):
    return [x.split(",")[0] for x in order_desc]


def expected_after_move(order, src, dst_index):
    o = [x for x in order if x != src]
    o.insert(dst_index, src)
    return o


# ---------------------------------------------------------------------------------------------------------------- multi touch parsing
def parse_getevent(text):
    """`getevent -lp` -> the touch device with ABS_MT_SLOT and positions: dict(path, name, xmax, ymax, key_touch, slots) or None."""
    devs, cur = [], None
    for line in text.splitlines():
        m = re.match(r"add device \d+: (\S+)", line)
        if m:
            cur = dict(path=m.group(1), name="", abs={}, keys=set())
            devs.append(cur); continue
        if cur is None: continue
        m = re.match(r"\s*name:\s*\"(.*)\"", line)
        if m: cur["name"] = m.group(1)
        m = re.search(r"(ABS_[A-Z_0-9]+)\s*:\s*value\s*(-?\d+), min\s*(-?\d+), max\s*(-?\d+)", line)
        if m: cur["abs"][m.group(1)] = (int(m.group(3)), int(m.group(4)))
        m = re.search(r"\b(BTN_TOUCH)\b", line)
        if m: cur["keys"].add("BTN_TOUCH")
    for dv in devs:
        a = dv["abs"]
        if "ABS_MT_SLOT" in a and "ABS_MT_POSITION_X" in a and "ABS_MT_POSITION_Y" in a:
            return dict(path=dv["path"], name=dv["name"], xmax=a["ABS_MT_POSITION_X"][1], ymax=a["ABS_MT_POSITION_Y"][1],
                        slots=a["ABS_MT_SLOT"][1] + 1, key_touch="BTN_TOUCH" in dv["keys"], tracking="ABS_MT_TRACKING_ID" in a)
    return None


def mt_script(dev, actions, screen_w, screen_h):
    """Shell text for sendevent. actions: ("down", finger, x, y) ("move", finger, x, y) ("up", finger) ("sleep", seconds); finger = slot number.
    Coordinates are screen pixels in the natural (portrait) orientation."""
    ABS, KEY, SYN = 3, 1, 0
    SLOT, TRK, PX, PY = 47, 57, 53, 54
    BTN_TOUCH = 330
    down = set()
    lines = []
    ev = lambda t, c, v: lines.append(f"sendevent {dev['path']} {t} {c} {v}")
    sx = dev["xmax"] / float(max(screen_w - 1, 1))
    sy = dev["ymax"] / float(max(screen_h - 1, 1))
    tid = 100
    for a in actions:
        if a[0] == "sleep":
            lines.append(f"sleep {a[1]}"); continue
        kind, f = a[0], a[1]
        ev(ABS, SLOT, f)
        if kind == "down":
            tid += 1
            ev(ABS, TRK, tid)
            ev(ABS, PX, int(round(a[2] * sx))); ev(ABS, PY, int(round(a[3] * sy)))
            if not down and dev["key_touch"]: ev(KEY, BTN_TOUCH, 1)
            down.add(f)
        elif kind == "move":
            ev(ABS, PX, int(round(a[2] * sx))); ev(ABS, PY, int(round(a[3] * sy)))
        elif kind == "up":
            ev(ABS, TRK, 4294967295)
            down.discard(f)
            if not down and dev["key_touch"]: ev(KEY, BTN_TOUCH, 0)
        ev(SYN, 0, 0)
    return "; ".join(lines)


# ---------------------------------------------------------------------------------------------------------------- parsers of settings
def parse_wm_size(text):
    m = re.findall(r"(\d+)x(\d+)", text)
    return tuple(int(x) for x in m[-1]) if m else None


def parse_wm_density(text):
    m = re.findall(r"(\d+)", text.split("Override")[-1] if "Override" in text else text)
    return int(m[-1]) if m else None


def png_size_ok(path):
    b = Path(path).read_bytes()[:24]
    return b[:8] == b"\x89PNG\r\n\x1a\n"


# ---------------------------------------------------------------------------------------------------------------- device
class Dev:
    def __init__(self, serial):
        self.serial = serial
        self.density = 420
        self.size = (1080, 2400)
        self.api = 0
        self.mt = None
        self.mt_checked = False
        self.motion_ok = None
        self.log = open(OUT / "adb.log", "a", encoding="utf-8")

    # -- raw adb
    def adb(self, *args, timeout=60, raw=False):
        cmd = [ADB, "-s", self.serial, *args]
        t0 = time.time()
        r = subprocess.run(cmd, capture_output=True, timeout=timeout)
        self.log.write(f"[{time.strftime('%H:%M:%S')}] {' '.join(args)[:200]} -> rc={r.returncode} {time.time() - t0:.2f}s\n")
        return r.stdout if raw else r.stdout.decode("utf-8", "replace")

    def sh(self, cmd, timeout=60):
        return self.adb("shell", cmd, timeout=timeout)

    def prop(self, name):
        return self.sh(f"getprop {name}").strip()

    # -- identity and geometry
    def probe(self):
        self.api = int(self.prop("ro.build.version.sdk") or 0)
        w = parse_wm_size(self.sh("wm size"))
        if w: self.size = w
        dn = parse_wm_density(self.sh("wm density"))
        if dn: self.density = dn

    def dp(self, v):
        return int(round(v * self.density / 160.0))

    # -- screen
    def dump(self, retries=3):
        last = None
        for _ in range(retries):
            out = self.adb("exec-out", "uiautomator", "dump", "/dev/tty", timeout=40)
            try:
                return Dump(out)
            except ValueError as e:
                last = e
                tmp = "/sdcard/r64-dump.xml"
                self.sh(f"uiautomator dump {tmp}", timeout=40)
                try:
                    return Dump(self.adb("exec-out", "cat", tmp))
                except ValueError as e2:
                    last = e2
                    time.sleep(0.4)
        raise RuntimeError(f"no uiautomator dump: {last}")

    def shot(self, name):
        data = self.adb("exec-out", "screencap", "-p", raw=True, timeout=40)
        p = OUT / name
        p.write_bytes(data)
        return name

    def pixel(self, points):
        """RGB of screen pixels from a raw screencap: header (w,h,format) then RGBA rows."""
        data = self.adb("exec-out", "screencap", raw=True, timeout=40)
        w, h = int.from_bytes(data[0:4], "little"), int.from_bytes(data[4:8], "little")
        off = 12 if int.from_bytes(data[8:12], "little") in range(1, 9) and len(data) >= 12 + 4 * w * h else 16
        out = []
        for x, y in points:
            i = off + 4 * (y * w + x)
            out.append(tuple(data[i:i + 3]))
        return out

    # -- touch
    def tap(self, x, y): self.sh(f"input tap {int(x)} {int(y)}")
    def key(self, code): self.sh(f"input keyevent {code}")
    def hold(self, x, y, ms=700): self.sh(f"input swipe {int(x)} {int(y)} {int(x)} {int(y)} {ms}", timeout=30)
    def swipe(self, x1, y1, x2, y2, ms=300): self.sh(f"input swipe {int(x1)} {int(y1)} {int(x2)} {int(y2)} {ms}")

    def motion(self, kind, x, y):
        self.sh(f"input motionevent {kind} {int(x)} {int(y)}")

    def drag(self, pts, pause_s=0.0):
        """DOWN at the first point, MOVE through the others, UP at the last, in one shell call."""
        parts = [f"input motionevent DOWN {int(pts[0][0])} {int(pts[0][1])}"]
        for (x, y) in pts[1:-1]:
            parts.append(f"input motionevent MOVE {int(x)} {int(y)}")
        parts.append(f"input motionevent MOVE {int(pts[-1][0])} {int(pts[-1][1])}")
        if pause_s: parts.append(f"sleep {pause_s}")
        parts.append(f"input motionevent UP {int(pts[-1][0])} {int(pts[-1][1])}")
        self.sh("; ".join(parts), timeout=60)

    def hold_motion(self, x, y, hold_s, move=None):
        parts = [f"input motionevent DOWN {int(x)} {int(y)}", f"sleep {hold_s}"]
        ex, ey = x, y
        if move:
            ex, ey = x + move[0], y + move[1]
            parts.append(f"input motionevent MOVE {int(ex)} {int(ey)}")
        parts.append(f"input motionevent UP {int(ex)} {int(ey)}")
        self.sh("; ".join(parts), timeout=30)

    def check_motion(self):
        if self.motion_ok is None:
            out = self.sh("input motionevent 2>&1 | head -3")
            self.motion_ok = not re.search(r"Unknown command", out, re.I)
        return self.motion_ok

    def multitouch(self):
        if not self.mt_checked:
            self.mt_checked = True
            txt = self.sh("getevent -lp 2>&1")
            self.mt = parse_getevent(txt)
            if self.mt:
                # permission: a write to the device node must work for the shell user
                probe = self.sh(f"test -w {self.mt['path']} && echo yes || echo no").strip()
                if probe != "yes": self.mt = None; self.mt_reason = f"{self.mt_reason if hasattr(self, 'mt_reason') else ''} the touch device node is not writable by the shell user"
            else:
                self.mt_reason = "getevent -lp shows no multi touch device with ABS_MT_SLOT"
        return self.mt

    def mt_run(self, actions):
        mt = self.multitouch()
        w, h = self.size
        self.sh(mt_script(mt, actions, w, h), timeout=60)

    # -- app
    def pid(self): return self.sh(f"pidof {PKG}").strip()
    def crash_clear(self): self.adb("logcat", "-b", "crash", "-c")
    def crash_log(self): return self.adb("logcat", "-b", "crash", "-d").strip()


# ---------------------------------------------------------------------------------------------------------------- step context
class Skip(Exception):
    pass


class Ctx:
    def __init__(self, dev, step, attempt):
        self.dev, self.step, self.attempt = dev, step, attempt
        self.checks, self.values, self.pictures, self.looks, self.reasons = [], {}, [], [], []
        self.skip_reason = None
        self.lang, self.rtl = "en", False
        self.clean_end = False
        self.t0 = time.time()

    # results
    def check(self, name, ok, detail=""):
        self.checks.append(dict(name=name, ok=bool(ok), detail=str(detail)[:300]))
        if not ok: self.reasons.append(f"{name}: {detail}"[:300])
        return bool(ok)

    def val(self, key, value): self.values[key] = value
    def look(self, what): self.looks.append(what)
    def skip(self, reason): raise Skip(reason)

    def pic(self, label):
        name = f"{self.step.lower()}-{label}" + (f"-try{self.attempt}" if self.attempt > 1 else "") + ".png"
        self.dev.shot(name)
        self.pictures.append(name)
        return name

    # reading the screen
    def d(self): return self.dev.dump()
    def sheet(self, d=None): return Sheet(d or self.d(), self.dev.density, self.rtl, self.lang)
    def bar(self, d=None): return bar_summary(d or self.d(), self.rtl)

    def wait(self, pred, timeout=6.0, poll=0.15, what="state"):
        """Wait for a state in the dump: pred(dump) true. Returns the dump or None."""
        end = time.time() + timeout
        last = None
        while True:
            last = self.d()
            try:
                if pred(last): return last
            except Exception:
                pass
            if time.time() > end: return None
            time.sleep(poll)

    # flows
    def start_app(self, clear=True):
        dev = self.dev
        dev.sh(f"am force-stop {PKG}")
        if clear: dev.sh(f"pm clear {PKG}")
        dev.sh(f"am start -n {LAUNCH}")

    def go_page(self, tabs=8):
        """From the app's start to the page "keepsTabBarItemsSymmetric" with `tabs` tabs."""
        dev = self.dev
        d = self.wait(lambda d: d.one(desc="Discover") is not None and d.one(desc="Discover").cy > d.H * 0.8, 12, what="main tab bar")
        if d is None: raise RuntimeError("the demo's main page did not show a Discover tab")
        for _try in range(3):      # the tap can be lost while the app is still settling: the action bar title must read Discover
            n = d.one(desc="Discover"); dev.tap(n.cx, n.cy)
            t = self.wait(lambda d: any(x.text == "Discover" and x.cy < d.H * 0.15 for x in d.nodes), 3)
            if t is not None:
                d = t; break
            d = self.d()
        row = None
        H, W = dev.size[1], dev.size[0]
        for direction in (1, -1):      # down to the end of the list; if the row was not met, back up to the top
            if row is not None: break
            last = None
            for _ in range(60):
                d = self.wait(lambda d: d.one(text="keepsTabBarItemsSymmetric") is not None, 1.5)
                if d is not None:
                    row = d.one(text="keepsTabBarItemsSymmetric"); break
                shown = tuple(n.text for n in self.d().nodes if n.text and n.cy < H * 0.85)
                if shown == last: break      # the dump did not change: the end of the list
                last = shown
                a, b = (0.78, 0.28) if direction > 0 else (0.28, 0.78)      # the list's own height, slowly: a quick swipe flings past the row
                dev.swipe(W // 2, int(H * a), W // 2, int(H * b), 1400)
                time.sleep(0.4)
        if row is None: raise RuntimeError("row keepsTabBarItemsSymmetric not found (to the end of the list and back)")
        dev.tap(row.cx, row.cy)
        d = self.wait(lambda d: tab_count(d) is not None and d.one(desc="Add a tab") is not None, 8)
        if d is None: raise RuntimeError("the page did not show the summary 'Tabs: n'")
        return self.ensure_tabs(tabs, d)

    def ensure_tabs(self, n, d=None):
        d = d or self.d()
        k = tab_count(d)
        if k is None: raise RuntimeError("no tab count on the screen")
        if k != n:
            node = d.one(desc="Add a tab" if n > k else "Remove a tab")
            cmds = []
            for _ in range(abs(n - k)):
                cmds.append(f"input tap {node.cx} {node.cy}")
            self.dev.sh("; sleep 0.35; ".join(cmds))
            d = self.wait(lambda d: tab_count(d) == n, 6)
            if d is None: raise RuntimeError(f"tab count did not reach {n}")
        # the bar must be on the screen
        d = self.wait(lambda d: bar_summary(d, self.rtl)["more"] is not None or n < 6, 6) or self.d()
        return d

    def soft_ok(self):
        """The previous step ended clean (no move, no overlay): is the page really in the start state? Then no restart is needed."""
        if not SOFT["ok"]: return None
        try:
            d = self.d()
            b = bar_summary(d)
            good = (tab_count(d) == 8 and d.W < d.H and not self.sheet(d).open and self.card_node(d) is None and b["selected"] == ["Home"]
                    and b["tabs"][:3] == ["Home", "Message", "Discover"] and page_text(d) == PAGE_TEXT[0]
                    and d.one(text="Symmetric: on") is not None and d.one(text="PlusButton page: on") is not None
                    and self.dev.pid() == SOFT["pid"] and self.dev.pid() != "")
            return d if good else None
        except Exception:
            return None

    def fresh(self, clear=True, tabs=8):
        self.dev.crash_clear()
        if clear and tabs == 8:
            d = self.soft_ok()
            SOFT["ok"] = False
            if d is not None:
                self.pid0 = self.dev.pid()
                self.val("soft_start", True)
                return d
        SOFT["ok"] = False
        self.start_app(clear)
        d = self.go_page(tabs)
        self.pid0 = self.dev.pid()
        return d

    def more_node(self, d=None):
        b = self.bar(d)
        if b["more"] is None: raise RuntimeError("no More item in the bar: " + str(b["names"]))
        return b["more"]

    def open_sheet(self, d=None):
        m = self.more_node(d)
        self.dev.tap(m.cx, m.cy)
        d = self.wait(lambda d: self.sheet(d).open, 6)
        if d is None: raise RuntimeError("the sheet did not open")
        return self.sheet(d)

    def sheet_gone(self, timeout=4.0):
        d = self.wait(lambda d: not self.sheet(d).open, timeout)
        return d

    def close_ok(self, sh=None):
        sh = sh or self.sheet()
        self.dev.tap(sh.ok.cx, sh.ok.cy)
        return self.sheet_gone()

    def card_node(self, d):
        return d.one(rid="cyl.tabCard.card")

    def card_rows(self, d):
        rows = d.find(rid_re=r"^cyl\.tabCard\.row\.")
        return sorted(rows, key=lambda n: n.t)

    def open_card(self, node, ms=700):
        self.dev.hold(node.cx, node.cy, ms)
        return self.wait(lambda d: self.card_node(d) is not None, 5)

    def close_card(self):
        self.dev.key(4)
        return self.wait(lambda d: self.card_node(d) is None, 4)

    def finish_state(self):
        """After a step: crash buffer and the process id."""
        crash = self.dev.crash_log()
        self.check("no crash in logcat -b crash", crash == "", crash[:200])
        pid = self.dev.pid()
        self.val("pid_start", getattr(self, "pid0", None)); self.val("pid_end", pid)
        if pid == "": self.check("the app is still running", False, "no process id")


# ---------------------------------------------------------------------------------------------------------------- drags in the sheet
def drag_row(c, src, dst, above=True, settle=0.6, max_polls=8):
    """Drag the grip of row `src` until the row's top meets the top of row `dst` (that is where the model drops it).
    With the list scrolled the finger waits at the edge until the target row is on screen (the list scrolls at its edges)."""
    dev = c.dev
    sh = c.sheet()
    g = sh.grip(src)
    if g is None: raise RuntimeError(f"row {src} not visible: {sh.names}")
    x, y = g
    dev.motion("DOWN", x, y)
    time.sleep(0.15)
    cur_y = y
    scrolled = False
    for i in range(max_polls):
        sh = c.sheet()
        a, b = sh.row(src), sh.row(dst)
        if a is not None and b is not None:
            want = cur_y + (b.t - a.t) + (-2 if above else 2) * dev.dp(1) // 2
            steps = max(4, abs(want - cur_y) // dev.dp(14))
            for k in range(1, steps + 1):
                dev.motion("MOVE", x, cur_y + (want - cur_y) * k // steps)
            cur_y = want
            time.sleep(settle)
            break
        # the target is out of sight: wait at the edge the target lies beyond
        list_top = sh.ok.b + dev.dp(24) if sh.ok else dev.dp(300)
        list_bottom = dev.size[1] - dev.dp(60)
        ref = sh.names.index(src) if src in sh.names else 0
        order_all = TITLES
        dst_after = (dst in TITLES and src in TITLES and TITLES.index(dst) > TITLES.index(src))
        edge = list_bottom - dev.dp(20) if dst_after else list_top + dev.dp(20)
        steps = max(4, abs(edge - cur_y) // dev.dp(14))
        for k in range(1, steps + 1):
            dev.motion("MOVE", x, cur_y + (edge - cur_y) * k // steps)
        cur_y = edge
        scrolled = True
        time.sleep(0.5)
    dev.motion("UP", x, cur_y)
    c.val("drag_" + src.replace(" ", "_") + "_edge_wait", scrolled)
    time.sleep(0.4)
    return scrolled


def order_of(sh):
    return list(sh.names)


# ---------------------------------------------------------------------------------------------------------------- global state to restore
SOFT = {"ok": False, "pid": ""}  # the last step ended in the start state: the next one may skip the restart when the dump agrees


SETTINGS = [("system", "font_scale"), ("global", "animator_duration_scale"), ("global", "transition_animation_scale"),
            ("global", "window_animation_scale"), ("system", "accelerometer_rotation"), ("system", "user_rotation"),
            ("global", "debug.force_rtl")]


def snapshot_state(dev):
    snap = {}
    for ns, key in SETTINGS:
        snap[f"{ns}:{key}"] = dev.sh(f"settings get {ns} {key}").strip()
    snap["night"] = dev.sh("cmd uimode night").strip()
    snap["force_rtl_prop"] = dev.sh("getprop debug.force_rtl").strip()
    return snap


def restore_state(dev, snap):
    """Put back font scale, night mode, rotation, layout direction, language and animation scale."""
    for ns, key in SETTINGS:
        v = snap.get(f"{ns}:{key}", "null")
        if v in ("", "null"):
            dev.sh(f"settings delete {ns} {key}")
        else:
            dev.sh(f"settings put {ns} {key} {v}")
    night = snap.get("night", "")
    mode = "yes" if "yes" in night else ("auto" if "auto" in night else "no")
    dev.sh(f"cmd uimode night {mode}")
    dev.sh(f"setprop debug.force_rtl {snap.get('force_rtl_prop') or 0}")
    dev.sh(f"cmd locale set-app-locales {PKG}")  # no --locales: the app follows the system again


# ---------------------------------------------------------------------------------------------------------------- A: layout, sheet, order
STEPS = {}


def step(fn):
    STEPS[fn.__name__.upper()] = fn
    return fn


def swap_rows(c, upper, lower):
    """Move `lower` above `upper` (adjacent rows, both visible)."""
    return drag_row(c, lower, upper, above=True)


def bar_tab_names(c, d=None):
    return c.bar(d)["tabs"]


(at)step
def a1(c):
    """Open the page with 5, then 8 tabs; switch the style: PlusButton in the middle, equal sides, More last."""
    c.fresh(clear=True, tabs=5)
    dev = c.dev
    c.val("api", dev.api)
    for tabs in (5, 8):
        d = c.ensure_tabs(tabs)
        b = c.bar(d)
        c.val(f"tabs{tabs}_bar", b["names"])
        c.check(f"{tabs} tabs: a PlusButton in the bar", b["plus"] is not None, b["names"])
        if b["plus"] is not None:
            c.check(f"{tabs} tabs: the same number of items on both sides of the PlusButton", b["left"] == b["right"], f"left {b['left']} right {b['right']}")
            c.check(f"{tabs} tabs: the PlusButton's center is the bar's center", abs(b["plus"].cx - dev.size[0] // 2) <= dev.dp(8), f"x {b['plus'].cx}")
        if tabs == 8:
            c.check("8 tabs: More is last", b["items"] and b["items"][-1].desc in MORE_LABELS, b["names"])
            c.check("8 tabs: the same number of items on both sides", b["left"] == b["right"], f"{b['left']} / {b['right']}")
        c.pic(f"tabs{tabs}-classic")
    # the page starts below the action bar: the summary is not under the status bar
    d = c.d()
    s = d.one(text_re=r"^Tabs: \d+$")
    c.val("summary_top_px", s.t if s else None)
    c.check("the page starts below the action bar (summary below 12% of the height)", s is not None and s.t > d.H * 0.08, s.t if s else None)
    # styles
    for style in ("Flat Design", "Liquid Glass"):
        d = c.d()
        item = d.one(desc_re=rf"(?i)^(✓ )?{style}$") or d.one(text_re=rf"(?i)^(✓ )?{style}$")
        if item is None:
            more = d.one(desc="More options")
            if more is None:
                c.check(f"{style}: the action bar item was found", False, "no item and no overflow")
                continue
            dev.tap(more.cx, more.cy)
            d = c.wait(lambda d: d.one(text_re=rf"(?i)^(✓ )?{style}$") is not None, 3)
            item = d.one(text_re=rf"(?i)^(✓ )?{style}$") if d else None
        if item is None:
            c.check(f"{style}: the action bar item was found", False, "not found")
            continue
        dev.tap(item.cx, item.cy)
        d = c.wait(lambda d: tab_count(d) is not None, 6)
        d = c.ensure_tabs(8, d)
        b = c.bar(d)
        c.val(f"{style}_bar", b["names"])
        c.check(f"{style}: PlusButton in the middle, equal sides, More last",
                b["plus"] is not None and b["left"] == b["right"] and b["items"][-1].desc in MORE_LABELS, f"{b['left']}/{b['right']} {b['names']}")
        c.pic(style.lower().replace(" ", "-"))
        c.look(f"{style}: the look of the bar (picture)")
    c.look("note the API level in the header: only API 37 was measured for the page inset")


(at)step
def a2(c):
    """8 tabs: tap More: one sheet, half height, over the bar; selection unchanged; title, explainer, 'Home, Pinned' first without a grip, divider, no Restore."""
    d = c.fresh()
    before = c.bar(d)
    sel0 = before["selected"]
    sh = c.open_sheet(d)
    d2 = sh.d
    c.pic("sheet-open")
    c.check("one sheet (one OK button)", len(d2.find(text="OK", cls="android.widget.Button")) == 1)
    c.check("half height", sh.detent == "medium", f"title at {sh.title.cy / d2.H:.2f} of the height")
    c.check("title 'More'", sh.title is not None)
    c.check("explainer shown", sh.explainer is not None)
    c.check("'Home, Pinned' is the first row", bool(sh.rows) and sh.rows[0].desc.startswith("Home") and sh.pinned[0], [r.desc for r in sh.rows][:3])
    c.check("the divider 'Not in the bar' is shown", sh.divider is not None)
    c.check("no 'Restore order'", sh.restore is None)
    grips = [g for g in sh.grip_nodes]
    c.val("grip_nodes_in_dump", len(grips))
    if grips:
        c.check("no grip on the pinned row", not any(overlap(g, sh.rows[0]) for g in grips))
        c.check("a grip on every other visible row", all(any(overlap(g, r) for g in grips) for r in sh.rows[1:]))
    else:
        c.look("grips are not in the dump: the pinned row without a grip is judged from the picture")
    c.val("rows", [r.desc for r in sh.rows]); c.val("bar_slots", sh.slots)
    # the sheet covers the bar: the bar is hidden from the dump, the sheet's panel starts at half height
    c.close_ok(sh)
    after = c.bar()
    c.check("selection unchanged after closing", after["selected"] == sel0, f"{sel0} -> {after['selected']}")
    c.val("selected", after["selected"])
    c.clean_end = True


(at)step
def a3(c):
    """Drag the header up, then down, then down again: large, medium, gone."""
    c.fresh()
    dev = c.dev
    sh = c.open_sheet()
    x, y = sh.title.cx, sh.title.cy
    c.check("starts at medium", sh.detent == "medium")
    dev.drag([(x, y), (x, y - dev.dp(40)), (x, y - dev.dp(90)), (x, y - dev.dp(150))])
    d = c.wait(lambda d: c.sheet(d).detent == "large", 3)
    sh = c.sheet(d) if d else c.sheet()
    c.check("after a drag up: large", sh.detent == "large", f"{sh.detent}")
    c.pic("large")
    x, y = sh.title.cx, sh.title.cy
    dev.drag([(x, y), (x, y + dev.dp(40)), (x, y + dev.dp(90)), (x, y + dev.dp(150))])
    d = c.wait(lambda d: c.sheet(d).detent == "medium", 3)
    sh = c.sheet(d) if d else c.sheet()
    c.check("after a drag down: medium", sh.detent == "medium", f"{sh.detent}")
    c.pic("medium")
    x, y = sh.title.cx, sh.title.cy
    dev.drag([(x, y), (x, y + dev.dp(40)), (x, y + dev.dp(90)), (x, y + dev.dp(150))])
    c.check("after a drag down again: gone", c.sheet_gone(4) is not None)
    c.pic("gone")
    c.clean_end = True


(at)step
def a4(c):
    """Drag the grip of 'Me 8' above 'Message'; then a row above 'Home'."""
    c.fresh()
    dev = c.dev
    sh = c.open_sheet()
    start = list(TITLES)
    # bring Me 8 into view: swipe the list up (a swipe on a row's text, not on the grip)
    for _ in range(4):
        sh = c.sheet()
        if sh.row("Me 8") is not None: break
        dev.swipe(sh.rows[1].cx - dev.dp(60), dev.size[1] - dev.dp(140), sh.rows[1].cx - dev.dp(60), sh.ok.b + dev.dp(80), 350)
        time.sleep(0.2)
    sh = c.sheet()
    c.check("'Me 8' is reachable by scrolling", sh.row("Me 8") is not None, sh.names)
    c.pic("before-drop")
    edge = drag_row(c, "Me 8", "Message", above=True)
    sh = c.sheet()
    c.pic("after-drop")
    c.val("order_visible", sh.names)
    exp = expected_after_move(start, "Me 8", 1)
    # only the visible rows can be compared: they must be a window of the expected order
    c.check("the drop landed above 'Message'", "Me 8" in sh.names and sh.names.index("Me 8") + 1 < len(sh.names) and sh.names[sh.names.index("Me 8") + 1] == "Message",
            f"visible {sh.names}")
    c.val("expected_order", exp)
    c.check("'Restore order' appears", sh.restore is not None)
    c.val("list_scrolled_at_edge", edge)
    # a row above Home
    for _ in range(4):
        sh = c.sheet()
        if sh.row("Home") is not None: break
        dev.swipe(sh.rows[0].cx - dev.dp(60), sh.ok.b + dev.dp(100), sh.rows[0].cx - dev.dp(60), dev.size[1] - dev.dp(160), 350)
    sh = c.sheet()
    if sh.row("Message") is not None and sh.row("Home") is not None:
        drag_row(c, "Message", "Home", above=True)
        sh = c.sheet()
        c.pic("above-home")
        c.check("nothing goes above 'Home'", sh.rows and sh.rows[0].desc.startswith("Home"), sh.names)
    else:
        c.check("'Home' and 'Message' visible for the second drag", False, sh.names)
    c.close_ok()


(at)step
def a5(c):
    """A second finger on another grip while dragging: nothing else moves (raw touch events)."""
    c.fresh()
    dev = c.dev
    if not dev.multitouch():
        c.skip("no raw multi touch: " + getattr(dev, "mt_reason", "unknown"))
    sh = c.open_sheet()
    names = list(sh.names)
    a, b = sh.grip("Message"), sh.grip("Home 5") if sh.row("Home 5") else sh.grip(sh.names[-1])
    other = "Home 5" if sh.row("Home 5") else sh.names[-1]
    row_h = sh.row("Message").h
    acts = [("down", 0, a[0], a[1]), ("sleep", 0.1)]
    for k in range(1, 5): acts += [("move", 0, a[0], a[1] + row_h * k // 4), ("sleep", 0.03)]
    acts += [("down", 1, b[0], b[1]), ("sleep", 0.1)]
    for k in range(1, 5): acts += [("move", 1, b[0], b[1] - row_h * k // 2), ("move", 0, a[0], a[1] + row_h + row_h * k // 8), ("sleep", 0.03)]
    acts += [("up", 1), ("sleep", 0.1), ("up", 0)]
    dev.mt_run(acts)
    time.sleep(0.5)
    sh = c.sheet()
    c.pic("after-two-fingers")
    c.val("order_before", names); c.val("order_after", sh.names)
    # the first finger drags "Message"; nothing else moves: the other rows keep their relative order, and the second finger's row stays
    rest_before = [n for n in names if n != "Message"]
    rest_after = [n for n in sh.names if n != "Message"]
    c.val("first_finger_moved_its_row", sh.names != names)
    c.check("nothing but the first finger's row moved", rest_after == rest_before, f"{rest_after} vs {rest_before}")
    c.check("the row of the second finger did not move", other in sh.names and sh.names.index(other) - (1 if sh.names.index("Message") < sh.names.index(other) else 0)
            == names.index(other) - (1 if names.index("Message") < names.index(other) else 0))


(at)step
def a6(c):
    """Tap OK: the bar shows the new order, the same tab is selected, no flash."""
    d = c.fresh()
    sel0 = c.bar(d)["selected"]
    sh = c.open_sheet(d)
    start = list(sh.names)
    swap_rows(c, "Message", "Discover")
    sh = c.sheet()
    c.check("the sheet shows the new order", sh.names[:3] == ["Home", "Discover", "Message"], sh.names)
    c.close_ok(sh)
    b = c.bar()
    c.pic("after-ok")
    c.val("bar_tabs", b["tabs"])
    c.check("the bar shows the new order", b["tabs"][:2] == ["Home", "Discover"], b["tabs"])
    c.check("the selected tab is the same", b["selected"] == sel0, f"{sel0} -> {b['selected']}")
    c.look("no flash while the bar changes: compare the picture; a flash cannot be read from a dump")


(at)step
def a7(c):
    """Tap More, tap a folded row: the sheet closes, that tab is selected, More looks selected."""
    c.fresh()
    sh = c.open_sheet()
    folded = [n for n in sh.names[sh.slots:]]
    target = folded[0]
    r = sh.row(target)
    c.dev.tap(r.cx - c.dev.dp(40), r.cy)
    c.check("the sheet closes", c.sheet_gone() is not None)
    d = c.d()
    b = c.bar(d)
    c.val("chosen", target); c.val("selected", b["selected"]); c.val("page", page_text(d))
    c.check("that tab's page shows", page_text(d) == PAGE_TEXT[TITLES.index(target)], page_text(d))
    c.check("More is selected", b["more"] is not None and b["more"].selected, b["selected"])
    c.pic("after-choice")


(at)step
def a8(c):
    """Select a tab that will fold, open the sheet, drag it under the divider, OK: stays selected, More looks selected."""
    c.fresh()
    dev = c.dev
    b = c.bar()
    t = b["tabs"][2]  # "Discover"
    n = next(i for i in b["items"] if i.desc == t)
    dev.tap(n.cx, n.cy)
    d = c.wait(lambda d: page_text(d) == PAGE_TEXT[TITLES.index(t)], 4)
    c.check(f"{t} is selected before", d is not None)
    sh = c.open_sheet(d)
    drag_row(c, t, "Me", above=False)
    sh = c.sheet()
    c.val("order_after_drag", sh.names)
    c.check(f"{t} is now below the divider", sh.divider is not None and sh.row(t) is not None and sh.row(t).t > sh.divider.t, sh.names)
    c.close_ok(sh)
    d = c.d()
    b = c.bar(d)
    c.check("it stays selected: its page still shows", page_text(d) == PAGE_TEXT[TITLES.index(t)], page_text(d))
    c.check("More looks selected", b["more"] is not None and b["more"].selected, b["selected"])
    c.pic("after-ok")


def reopen_page(c, tabs=8):
    """Force-stop and open the page again without clearing the data."""
    c.start_app(clear=False)
    return c.go_page(tabs)


def stored_order(c):
    out = c.dev.sh(f"run-as {PKG} cat shared_prefs/cyl_tab_order.xml 2>&1")
    m = re.search(r'name="cyl\.tabOrder\.symmetryDemo">([^<]*)<', out) or re.search(r'name="cyl\.tabOrder\.symmetryDemo"[^>]*value="([^"]*)"', out)
    return m.group(1) if m else (None if "run-as" in out or "Unknown" in out or "not debuggable" in out else out[:200])


(at)step
def a9(c):
    """Reorder, OK, force-stop, open the page, 8 tabs: the stored order."""
    c.fresh()
    sh = c.open_sheet()
    swap_rows(c, "Message", "Discover")
    c.close_ok()
    b1 = c.bar()["tabs"]
    c.val("stored", stored_order(c)); c.val("bar_before", b1)
    reopen_page(c)
    b2 = c.bar()["tabs"]
    c.val("bar_after", b2)
    c.check("the bar shows the stored order after a restart", b2 == b1 and b2[:2] == ["Home", "Discover"], f"{b1} -> {b2}")
    sh = c.open_sheet()
    c.val("sheet_order", sh.names)
    c.check("the sheet shows the stored order", sh.names[:3] == ["Home", "Discover", "Message"], sh.names)
    c.pic("after-restart")
    c.close_ok(sh)


(at)step
def a10(c):
    """Restore order, OK; force-stop, open again: the app's order, both times."""
    c.fresh()
    swap_rows_sh = c.open_sheet()
    swap_rows(c, "Message", "Discover")
    c.close_ok()
    sh = c.open_sheet()
    c.check("Restore order is offered after the move", sh.restore is not None)
    c.dev.tap(sh.restore.cx, sh.restore.cy)
    d = c.wait(lambda d: c.sheet(d).restore is None, 3)
    sh = c.sheet(d) if d else c.sheet()
    c.val("order_after_restore", sh.names)
    c.check("the sheet shows the app's order", sh.names[:3] == ["Home", "Message", "Discover"], sh.names)
    c.check("Restore order is gone", sh.restore is None)
    c.close_ok(sh)
    c.check("the bar shows the app's order", c.bar()["tabs"][:3] == ["Home", "Message", "Discover"], c.bar()["tabs"])
    c.val("stored", stored_order(c))
    reopen_page(c)
    c.check("after a restart: the app's order", c.bar()["tabs"][:3] == ["Home", "Message", "Discover"], c.bar()["tabs"])
    c.pic("after-restart")


(at)step
def a11(c):
    """Open the sheet; Back; again, tap the dimmed part; again, OK: each closes and keeps the moves."""
    c.fresh()
    dev = c.dev
    for how in ("back", "dim", "ok"):
        sh = c.open_sheet()
        before = list(sh.names)
        # Message and Discover change places each time (the first row is pinned)
        if before.index("Message") < before.index("Discover"):
            swap_rows(c, "Message", "Discover")
        else:
            swap_rows(c, "Discover", "Message")
        sh = c.sheet()
        moved = list(sh.names)
        c.check(f"[{how}] a move was made", moved != before, f"{before[:4]} -> {moved[:4]}")
        if how == "back":
            dev.key(4)
        elif how == "dim":
            dev.tap(dev.size[0] // 2, int(dev.size[1] * 0.18))
        else:
            dev.tap(sh.ok.cx, sh.ok.cy)
        c.check(f"[{how}] the sheet closes", c.sheet_gone() is not None)
        bt = c.bar()["tabs"]
        c.check(f"[{how}] the bar keeps the move", bt[:2] == moved[:2], f"{bt} vs {moved[:3]}")
        c.pic(f"after-{how}")


(at)step
def a12(c):
    """Open the sheet; Home key; return: the sheet is still there."""
    c.fresh()
    dev = c.dev
    sh = c.open_sheet()
    dev.key(3)
    time.sleep(0.8)
    d = c.d()
    c.check("the app is in the background", not any(n.package == PKG for n in d.nodes), "")
    dev.sh(f"am start -n {LAUNCH}")
    d = c.wait(lambda d: c.sheet(d).open, 6)
    c.check("the sheet is still there after returning", d is not None)
    c.pic("after-return")
    if d is not None: c.close_ok()


(at)step
def a13(c):
    """Open the sheet; rotate: the sheet closes, no crash."""
    c.fresh()
    dev = c.dev
    sh = c.open_sheet()
    dev.sh("settings put system accelerometer_rotation 0; settings put system user_rotation 1")
    d = c.wait(lambda d: not c.sheet(d).open and d.W > d.H, 8)
    c.check("the screen is rotated", d is not None, "")
    sh2 = c.sheet(d) if d else c.sheet()
    c.check("the sheet is closed", not sh2.open)
    c.pic("rotated")
    dev.sh("settings put system user_rotation 0")


(at)step
def a14(c):
    """Symmetric: off, tap More: the previous release's More page, no sheet."""
    c.fresh()
    dev = c.dev
    d = c.d()
    sw = d.one(text_re=r"^Symmetric: on$")
    dev.tap(sw.cx, sw.cy)
    d = c.wait(lambda d: d.one(text="Symmetric: off") is not None, 4)
    d = c.ensure_tabs(8, d)
    b = c.bar(d)
    c.val("bar_off", b["names"])
    more = b["more"] or b["items"][-1]
    dev.tap(more.cx, more.cy)
    time.sleep(0.8)
    d = c.d()
    sh = c.sheet(d)
    c.check("no sheet", not sh.open and d.one(text_re=r"^Drag the handles") is None)
    folded = [t for t in TITLES if d.one(text=t) is not None and d.one(text=t).cy < d.H * 0.8]
    c.val("texts_of_tab_names_on_screen", folded)
    c.check("the folded tabs are listed (the plain More page)", len(folded) >= 1, folded)
    c.pic("old-more-page")


(at)step
def a15(c):
    """Reorder, OK, then Symmetric off, then on: off: the app's order; on: the stored order again."""
    c.fresh()
    dev = c.dev
    c.open_sheet()
    swap_rows(c, "Message", "Discover")
    c.close_ok()
    on1 = c.bar()["tabs"]
    d = c.d(); sw = d.one(text="Symmetric: on")
    dev.tap(sw.cx, sw.cy)
    d = c.wait(lambda d: d.one(text="Symmetric: off") is not None, 4); d = c.ensure_tabs(8, d)
    off = c.bar(d)["tabs"]
    c.pic("symmetric-off")
    sw = d.one(text="Symmetric: off"); dev.tap(sw.cx, sw.cy)
    d = c.wait(lambda d: d.one(text="Symmetric: on") is not None, 4); d = c.ensure_tabs(8, d)
    on2 = c.bar(d)["tabs"]
    c.val("on_before", on1); c.val("off", off); c.val("on_after", on2)
    c.check("on, after the reorder: the stored order", on1[:2] == ["Home", "Discover"], on1)
    c.check("off: the app's order", off[:len(off)] == TITLES[:len(off)], off)
    c.check("on again: the stored order again", on2[:2] == ["Home", "Discover"], on2)


def tap_item(c, name):
    n = next((i for i in c.bar()["items"] if i.desc == name), None)
    if n is None: raise RuntimeError(f"no bar item {name}")
    c.dev.tap(n.cx, n.cy)


(at)step
def a16(c):
    """Tap the PlusButton (its page shows), tap More, reorder, OK: the PlusButton page stays."""
    c.fresh()
    dev = c.dev
    b = c.bar(); dev.tap(b["plus"].cx, b["plus"].cy)
    d = c.wait(lambda d: page_text(d) == "plus", 5)
    c.check("the PlusButton page shows", d is not None)
    sh = c.open_sheet(d)
    swap_rows(c, "Message", "Discover")
    c.close_ok()
    d = c.d()
    c.check("the PlusButton page stays", page_text(d) == "plus", page_text(d))
    c.check("no tab page text on the screen", not any(n.text in PAGE_TEXT for n in d.nodes))
    c.pic("plus-page-after-ok")


(at)step
def a17(c):
    """On the PlusButton page open the sheet and tap the row of the tab selected before: that tab's page shows."""
    c.fresh()
    dev = c.dev
    b = c.bar(); dev.tap(b["plus"].cx, b["plus"].cy)
    d = c.wait(lambda d: page_text(d) == "plus", 5)
    sh = c.open_sheet(d)
    r = sh.row("Home")
    dev.tap(r.cx - dev.dp(40), r.cy)
    c.check("the sheet closes", c.sheet_gone() is not None)
    d = c.d()
    c.check("the page of the tab selected before shows", page_text(d) == PAGE_TEXT[0], page_text(d))
    c.pic("after-row")


(at)step
def a18(c):
    """8 tabs, medium, scrolled list: press the grip of the last visible row without moving, lift: nothing moves, no Restore order."""
    c.fresh()
    dev = c.dev
    sh = c.open_sheet()
    for _ in range(3):
        sh = c.sheet()
        dev.swipe(sh.rows[1].cx - dev.dp(60), dev.size[1] - dev.dp(140), sh.rows[1].cx - dev.dp(60), sh.ok.b + dev.dp(80), 300)
        time.sleep(0.15)
    sh = c.sheet()
    c.val("rows_before", sh.names)
    last = max(sh.rows, key=lambda n: n.t)
    name = last.desc.split(",")[0]
    lim = dev.size[1] - dev.dp(56)
    gx, gy = sh.grip(name)
    gy = min(gy, lim - dev.dp(4))
    pos_before = {r.desc: (r.t, r.b) for r in sh.rows}
    c.pic("before-press")
    dev.hold_motion(gx, gy, 0.9)
    time.sleep(0.4)
    sh2 = c.sheet()
    c.pic("after-press")
    c.check("the order did not change", sh2.names == sh.names, sh2.names)
    c.check("nothing scrolled", {r.desc: (r.t, r.b) for r in sh2.rows} == pos_before, "positions changed")
    c.check("no 'Restore order'", sh2.restore is None)
    c.close_ok(sh2)
    c.clean_end = True


# ---------------------------------------------------------------------------------------------------------------- B: card
def card_check(c, d, anchor_top=None):
    card = c.card_node(d)
    rows = c.card_rows(d)
    return card, rows


(at)step
def b1(c):
    """Long press each of the first three tabs (700 ms), lift: the card above the pressed tab; 1, 2 (dot on Row 1) and 5 rows; nothing selected."""
    d = c.fresh()
    dev = c.dev
    b = c.bar(d)
    sel0 = b["selected"]
    tabs = [n for n in b["items"] if n.desc in TITLES][:3]
    expect = [1, 2, 5]
    for i, (tab, want) in enumerate(zip(tabs, expect)):
        card = c.open_card(tab, 700)
        if card is None:
            c.check(f"{tab.desc}: a card opened", False, ""); continue
        rows = c.card_rows(card)
        cn = c.card_node(card)
        c.val(f"card_{tab.desc}", [r.desc for r in rows])
        c.check(f"{tab.desc}: {want} row(s)", len(rows) == want, [r.desc for r in rows])
        c.check(f"{tab.desc}: the card is above the pressed tab", cn.b <= tab.t + dev.dp(24), f"card bottom {cn.b}, tab top {tab.t}")
        if want == 2:
            c.check("a dot on Row 1", "," in rows[0].desc, rows[0].desc)
        c.pic(f"card-tab{i + 1}")
        c.close_card()
        sel = c.bar()["selected"]
        c.check(f"{tab.desc}: nothing selected on lift/close", sel == sel0, f"{sel0} -> {sel}")
    c.look("the veil with the bar kept sharp (pictures card-tab1..3)")
    c.clean_end = True


(at)step
def b2(c):
    """Long press the PlusButton: the same card, Row 1 and New item."""
    d = c.fresh()
    b = c.bar(d)
    card = c.open_card(b["plus"], 700)
    c.check("a card opened", card is not None)
    if card is not None:
        rows = c.card_rows(card)
        texts = [r.desc for r in rows]
        c.val("rows", texts)
        c.check("Row 1 and New item", len(rows) == 2 and texts[0].startswith("Row 1") and texts[1].startswith("New item"), texts)
        c.pic("card-plus")
        c.close_card()
        c.clean_end = True


(at)step
def b3(c):
    """Long press More, lift: the folded tabs, no sheet; a row selects that tab."""
    d = c.fresh()
    m = c.more_node(d)
    card = c.open_card(m, 700)
    c.check("a card opened", card is not None)
    if card is None: return
    rows = c.card_rows(card)
    names = [r.desc.split(",")[0] for r in rows]
    c.val("card_rows", names)
    c.check("the folded tabs are listed", names == TITLES[3:], names)
    c.check("no sheet", not c.sheet(card).open)
    c.pic("card-more")
    c.look("More looks selected while the card is open (picture card-more)")
    target = rows[-1]
    c.dev.tap(target.cx, target.cy)
    d = c.wait(lambda d: c.card_node(d) is None, 4)
    c.check("the card closes", d is not None)
    d = c.d()
    want = PAGE_TEXT[TITLES.index(names[-1])]
    c.check("the row selects that tab", page_text(d) == want, page_text(d))


(at)step
def b4(c):
    """With a card open tap, one at a time: another tab, the current tab, the PlusButton, More, the veil, Back, rotation, Home: each only closes."""
    c.fresh()
    dev = c.dev
    d = c.d()
    b = c.bar(d)
    sel0, page0 = b["selected"], page_text(d)
    geo = {i.desc: (i.cx, i.cy) for i in b["items"]}
    tab2 = geo["Message"]
    plus = (b["plus"].cx, b["plus"].cy)
    more = (b["more"].cx, b["more"].cy)
    cases = ["tap another tab", "tap the current tab", "tap the PlusButton", "tap More", "tap the veil", "Back", "rotation", "Home key"]
    for case in cases:
        d = c.d()
        if tab_count(d) != 8:
            c.ensure_tabs(8, d)
        b = c.bar()
        card = c.open_card(next(i for i in b["items"] if i.desc == "Message"), 700)
        if card is None:
            c.check(f"[{case}] a card opened first", False, ""); continue
        if case == "tap another tab": dev.tap(*geo["Discover"])
        elif case == "tap the current tab": dev.tap(*geo["Home"])
        elif case == "tap the PlusButton": dev.tap(*plus)
        elif case == "tap More": dev.tap(*more)
        elif case == "tap the veil": dev.tap(dev.size[0] // 2, int(dev.size[1] * 0.12))
        elif case == "Back": dev.key(4)
        elif case == "rotation": dev.sh("settings put system accelerometer_rotation 0; settings put system user_rotation 1")
        elif case == "Home key": dev.key(3)
        gone = c.wait(lambda d: c.card_node(d) is None, 5)
        c.check(f"[{case}] the card closes", gone is not None)
        if case == "rotation":
            dev.sh("settings put system user_rotation 0")
            time.sleep(1.0)
            c.ensure_tabs(8)
            continue
        if case == "Home key":
            dev.sh(f"am start -n {LAUNCH}"); time.sleep(1.0)
            c.ensure_tabs(8)
        d = c.d()
        c.check(f"[{case}] nothing is selected", c.bar(d)["selected"] == sel0 and page_text(d) == page0, f"{c.bar(d)['selected']} {page_text(d)}")
        c.check(f"[{case}] no sheet", not c.sheet(d).open)
    c.pic("end")
    c.look("no look is left on any tab or on More after a closed card (picture end)")


(at)step
def b5(c):
    """Tap the card's padding above the first row: nothing; a row: the card goes, the summary shows the row's title."""
    d = c.fresh()
    dev = c.dev
    b = c.bar(d)
    t3 = b["items"][2]
    card = c.open_card(t3, 700)
    c.check("a card opened", card is not None)
    if card is None: return
    cn = c.card_node(card); rows = c.card_rows(card)
    pad_y = (cn.t + rows[0].t) // 2
    dev.tap(cn.cx, pad_y)
    time.sleep(0.5)
    d = c.d()
    c.check("padding: the card stays", c.card_node(d) is not None, f"tapped y {pad_y}, card top {cn.t}, row top {rows[0].t}")
    rows = c.card_rows(d)
    r = rows[0]
    dev.tap(r.cx, r.cy)
    d = c.wait(lambda d: c.card_node(d) is None, 4)
    c.check("a row: the card goes", d is not None)
    d = c.d()
    c.val("summary", summary_text(d))
    c.check("the summary shows the row's title", summary_text(d) == "Chosen: Row 1", summary_text(d))
    c.pic("after-row")


(at)step
def b6(c):
    """screenrecord while opening and closing: 200 ms in from the near corner, 150 ms fade out (an eye judges: LOOK)."""
    d = c.fresh()
    dev = c.dev
    b = c.bar(d)
    t = b["items"][2]
    remote = "/sdcard/r64-b6.mp4"
    rec = subprocess.Popen([ADB, "-s", dev.serial, "shell", f"screenrecord --time-limit 8 --bit-rate 6000000 {remote}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    card = c.open_card(t, 700)
    time.sleep(0.6)
    c.close_card()
    time.sleep(0.8)
    rec.wait(timeout=20)
    name = f"b6-card-open-close{'-try' + str(c.attempt) if c.attempt > 1 else ''}.mp4"
    dev.adb("pull", remote, str(OUT / name), timeout=60)
    dev.sh(f"rm {remote}")
    c.pictures.append(name)
    c.check("a card opened and closed", card is not None)
    c.look("200 ms in from the near corner, 150 ms fade out: watch the recording frame by frame")


def raw_bar(d):
    """Every item of a bar whose descriptions are not known (the demo's own bar): nodes with a description in the bottom band, by x.
    The PlusButton is the one nearest to the middle of the screen."""
    items = [n for n in d.nodes if n.desc and n.cy > d.H * 0.80 and n.w > 0 and n.w < d.W * 0.4]
    seen, out = set(), []
    for n in sorted(items, key=lambda n: -(n.w * n.h)):
        key = (n.desc, n.cx // 20)
        if key in seen: continue
        seen.add(key); out.append(n)
    out = sorted(out, key=lambda n: n.cx)
    plus = min(out, key=lambda n: abs(n.cx - d.W // 2)) if out else None
    return out, plus


(at)step
def b7(c):
    """The demo app's own bar (no rows supplied): long press a tab: no card; the PlusButton hold ends as a click; a slide after a hold still swipes."""
    dev = c.dev

    def home():
        c.start_app(clear=True)
        return c.wait(lambda d: len(raw_bar(d)[0]) >= 4, 14)

    sig = lambda d: sorted((n.desc or n.text, n.selected) for n in d.nodes if (n.desc or n.text) and n.cy > d.H * 0.6)
    d = home()
    c.check("the demo's own bar is shown", d is not None)
    if d is None: return
    items, plus = raw_bar(d)
    c.val("bar", [n.desc for n in items])
    tab = next(n for n in items if n is not plus and not n.selected)
    dev.hold(tab.cx, tab.cy, 800)
    time.sleep(0.4)
    d2 = c.d()
    c.check("long press on a tab: no card", c.card_node(d2) is None)
    c.pic("tab-hold")
    before = sig(c.d()) if False else sig(d)
    # a tap on the PlusButton, then the same from the start state with a hold
    home()
    d = c.d(); items, plus = raw_bar(d); start = sig(d)
    dev.tap(plus.cx, plus.cy); time.sleep(0.9)
    after_tap = c.d(); s_tap = sig(after_tap)
    c.pic("plus-tap")
    d = home(); items, plus = raw_bar(d)
    dev.hold(plus.cx, plus.cy, 800); time.sleep(0.9)
    d2 = c.d()
    c.check("PlusButton hold: no card", c.card_node(d2) is None)
    c.val("effect_of_tap", [x for x in s_tap if x not in start][:6]); c.val("effect_of_hold", [x for x in sig(d2) if x not in start][:6])
    c.check("the hold ends as a click (the same screen as after a tap)", sig(d2) == s_tap, "differs")
    c.pic("plus-hold")
    if s_tap == start:
        c.look("a tap on the PlusButton changes nothing the dump shows: compare plus-tap and plus-hold by eye")
    # a slide after a hold on a tab, against the same slide without the hold
    results = {}
    for how in ("slide", "hold+slide"):
        d = home(); items, plus = raw_bar(d)
        a_ = items[0]; z_ = [n for n in items if n is not plus][-1]
        mid = (a_.cx + z_.cx) // 2
        if how == "slide":
            dev.drag([(a_.cx, a_.cy), (mid, a_.cy), (z_.cx, z_.cy)])
        else:
            dev.sh(f"input motionevent DOWN {a_.cx} {a_.cy}; sleep 0.8; input motionevent MOVE {mid} {a_.cy}; input motionevent MOVE {z_.cx} {z_.cy}; input motionevent UP {z_.cx} {z_.cy}", timeout=30)
        time.sleep(0.7)
        dd = c.d()
        results[how] = sig(dd)
        c.pic(how.replace("+", "-") + "-end")
    c.val("slide_changed_the_screen", results["slide"] != start)
    c.check("a slide after a hold behaves as the slide alone (previous behavior)", results["hold+slide"] == results["slide"], "differs")


(at)step
def b8(c):
    """Hold a tab with one finger, tap More with another within half a second: the sheet, no card over it (raw touch)."""
    d = c.fresh()
    dev = c.dev
    if not dev.multitouch():
        c.skip("no raw multi touch: " + getattr(dev, "mt_reason", "unknown"))
    b = c.bar(d)
    tab = b["items"][1]; more = b["more"]
    acts = [("down", 0, tab.cx, tab.cy), ("sleep", 0.25), ("down", 1, more.cx, more.cy), ("sleep", 0.06), ("up", 1), ("sleep", 1.0), ("up", 0)]
    dev.mt_run(acts)
    time.sleep(0.5)
    d = c.d()
    sh = c.sheet(d)
    c.check("the sheet is open", sh.open)
    c.check("no card over it", c.card_node(d) is None)
    c.pic("after-two-fingers")
    if sh.open: c.close_ok(sh)
    c.clean_end = True


(at)step
def b9(c):
    """Long press More, move the finger a little, lift: the card stays."""
    d = c.fresh()
    dev = c.dev
    m = c.more_node(d)
    dev.hold_motion(m.cx, m.cy, 0.9, move=(dev.dp(6), -dev.dp(4)))
    time.sleep(0.4)
    d = c.d()
    c.check("the card stays after the lift", c.card_node(d) is not None)
    c.check("no sheet", not c.sheet(d).open)
    c.pic("card-after-drift")
    if c.card_node(d) is not None: c.close_card()
    c.clean_end = True


# ---------------------------------------------------------------------------------------------------------------- C: looks and accessibility
(at)step
def c1(c):
    """Night mode yes, then no: sheet and card in dark and light; an open one closes on the change."""
    dev = c.dev
    c.fresh()
    dev.sh("cmd uimode night yes")
    time.sleep(1.5)
    d = c.d()
    c.val("after_night_yes_summary", summary_text(d))
    c.check("the page is back after the change", tab_count(d) is not None, summary_text(d))
    c.ensure_tabs(8)
    sh = c.open_sheet()
    c.pic("sheet-dark")
    px = dev.pixel([(dev.dp(6), sh.title.cy)])[0]
    c.val("dark_surface_pixel", px)
    c.check("the sheet surface is dark", sum(px) < 3 * 90, px)
    # an open sheet closes on the change
    dev.sh("cmd uimode night no")
    gone = c.sheet_gone(6)
    c.check("an open sheet closes when the mode changes", gone is not None)
    c.ensure_tabs(8)
    sh = c.open_sheet()
    c.pic("sheet-light")
    px = dev.pixel([(dev.dp(6), sh.title.cy)])[0]
    c.val("light_surface_pixel", px)
    c.check("the sheet surface is light", sum(px) > 3 * 200, px)
    c.close_ok(sh)
    b = c.bar()
    card = c.open_card(b["items"][2], 700)
    c.pic("card-light")
    dev.sh("cmd uimode night yes")
    gone = c.wait(lambda d: c.card_node(d) is None, 6)
    c.check("an open card closes when the mode changes", gone is not None)
    c.ensure_tabs(8)
    b = c.bar()
    card = c.open_card(b["items"][2], 700)
    c.pic("card-dark")
    dev.sh("cmd uimode night no")
    c.look("colors of the sheet and the card, dark and light (pictures sheet-dark, sheet-light, card-light, card-dark)")


(at)step
def c2(c):
    """Font scale 2.0: sheet and card: rows grow, nothing clipped, the list scrolls."""
    dev = c.dev
    c.fresh()
    sh = c.open_sheet()
    h1 = sh.rows[1].h
    c.val("row_height_scale1", h1)
    c.close_ok(sh)
    b = c.bar(); card = c.open_card(b["items"][2], 700)
    r1 = c.card_rows(card)[0].h if card else None
    c.val("card_row_height_scale1", r1)
    c.close_card()
    dev.sh("settings put system font_scale 2.0")
    time.sleep(1.5)
    c.fresh()
    sh = c.open_sheet()
    h2 = sh.rows[1].h
    c.val("row_height_scale2", h2)
    c.check("sheet rows do not shrink", h2 >= h1, f"{h1} -> {h2}")
    c.pic("sheet-scale2")
    first = list(sh.names)
    dev.swipe(sh.rows[1].cx - dev.dp(60), dev.size[1] - dev.dp(140), sh.rows[1].cx - dev.dp(60), sh.ok.b + dev.dp(80), 300)
    time.sleep(0.4)
    c.check("the list scrolls", c.sheet().names != first, f"{first} -> {c.sheet().names}")
    c.close_ok()
    b = c.bar(); card = c.open_card(b["items"][2], 700)
    r2 = c.card_rows(card)[0].h if card else None
    c.val("card_row_height_scale2", r2)
    c.check("card rows grow (or stay) at scale 2.0", r1 is not None and r2 is not None and r2 >= r1, f"{r1} -> {r2}")
    c.pic("card-scale2")
    c.look("nothing clipped in the sheet and the card at font scale 2.0 (pictures sheet-scale2, card-scale2)")


def force_rtl(c, on):
    dev = c.dev
    v = 1 if on else 0
    dev.sh(f"settings put global debug.force_rtl {v}; setprop debug.force_rtl {v}")


def start_localized(c, tag):
    """Clear the app, give it the per-app language `tag` while it is stopped (a clear would drop it), start it, and go to the page.
    The dump is read back into English (load_back), so the step code works; raw_text / raw_desc keep what the app showed."""
    dev = c.dev
    SOFT["ok"] = False
    dev.sh(f"am force-stop {PKG}")
    dev.sh(f"pm clear {PKG}")
    dev.sh(f"cmd locale set-app-locales {PKG} --locales {tag}")
    time.sleep(0.8)
    c.val("get_app_locales", dev.sh(f"cmd locale get-app-locales {PKG}").strip())
    c.val("back_translations", load_back(tag))
    dev.crash_clear()
    dev.sh(f"am start -n {LAUNCH}")
    d = c.go_page(8)
    c.pid0 = dev.pid()
    return d


def end_localized(c):
    c.rtl, c.lang = False, "en"
    BACK.clear()
    SOFT["ok"] = False
    c.dev.sh(f"cmd locale set-app-locales {PKG}")      # no --locales: the app follows the system again


def bottom_raw(d):
    return [n.raw_desc for n in sorted((n for n in d.nodes if n.raw_desc and n.cy > d.H * 0.80 and n.w > 0), key=lambda n: n.cx)]


(at)step
def c3(c):
    """Arabic (the demo's own language page offers only the system language, English and Chinese; the same per-app language
    mechanism, AppCompatDelegate.setApplicationLocales, is set to Arabic here): layout direction right to left; sheet and card mirrored."""
    dev = c.dev
    try:
        d = start_localized(c, "ar")
        c.rtl = True
        raw = bottom_raw(d)
        c.val("bar_raw_descs", raw)
        b = bar_summary(d, True)
        more = b["more"]
        if more is None:
            c.skip("the bar did not show the Arabic More item (raw bar texts: %s; get-app-locales %s)" % (raw, c.values.get("get_app_locales")))
        c.val("more_raw", more.raw_desc)
        c.val("more_x", more.cx)
        mirrored = more.cx < d.W // 2
        c.val("more_left_of_center", mirrored)
        c.check("the library's text follows: More reads المزيد", more.raw_desc == "المزيد", more.raw_desc)
        c.check("the layout direction follows: More is at the left (right to left)", mirrored, f"x {more.cx} of {d.W}")
        items = b["items"]
        home = next((n for n in items if n.desc == "Home"), None)
        disc = next((n for n in items if n.desc == "Discover"), None)
        if home is not None and disc is not None:
            c.check("the bar is mirrored (the first tab is right of Discover)", home.cx > disc.cx, f"{home.cx} {disc.cx}")
        c.pic("bar-arabic")
        sh = c.open_sheet(d)
        c.val("sheet_raw", dict(title=sh.title.raw_text if sh.title else None, ok=sh.ok.raw_text if sh.ok else None,
                                restore=sh.restore.raw_text if sh.restore else None, divider=sh.divider.raw_text if sh.divider else None))
        g = sh.grip("Message")
        if g is not None:
            c.check("the grip is at the left (the trailing end in right to left)", g[0] < dev.size[0] // 2, g)
        if sh.grip_nodes:
            c.check("the marks are on the left", all(n.cx < dev.size[0] // 2 for n in sh.grip_nodes), [n.cx for n in sh.grip_nodes][:3])
        if sh.ok is not None:
            c.check("the OK button is at the left (the leading end in right to left)", sh.ok.cx < dev.size[0] // 2, sh.ok.cx)
        c.pic("sheet-arabic")
        c.close_ok(sh)
        card = c.open_card(next(i for i in c.bar()["items"] if i.desc == "Discover"), 700)
        c.pic("card-arabic")
        c.look("Arabic: grips and marks on the left, the content mirrored, the texts in Arabic (pictures bar-arabic, sheet-arabic, card-arabic)")
    finally:
        end_localized(c)


(at)step
def c4(c):
    """Animations off: card: fade only, no scale."""
    dev = c.dev
    dev.sh("settings put global animator_duration_scale 0")
    c.fresh()
    b = c.bar()
    t = b["items"][2]
    dev.hold_motion(t.cx, t.cy, 0.75)
    # a still frame as early as possible: the dump takes a while, the screenshot is quicker
    c.pic("card-first-frame")
    d = c.d()
    card = c.card_node(d)
    c.check("a card opened", card is not None)
    b1 = (card.l, card.t, card.r, card.b) if card else None
    time.sleep(0.5)
    d = c.d(); card2 = c.card_node(d)
    b2 = (card2.l, card2.t, card2.r, card2.b) if card2 else None
    c.val("bounds_early", b1); c.val("bounds_later", b2)
    c.check("the card has its final size from the start (no scale)", b1 == b2, f"{b1} vs {b2}")
    c.pic("card-later")
    c.look("a fade only, no scale: compare card-first-frame and card-later")


def talkback_skip(c, what):
    dev = c.dev
    pk = dev.sh("pm list packages | grep -i -E 'talkback|marvin'").strip()
    c.val("accessibility_suite_installed", bool(pk))
    c.skip((f"TalkBack is installed ({pk.splitlines()[0]}) but " if pk else "no Android Accessibility Suite on this image, and ") +
           f"{what} cannot be read from a uiautomator dump (node actions, roles and the focus order are not in it) and touch exploration cannot be driven from adb")


(at)step
def c5(c):
    """TalkBack: the actions of the sheet's rows."""
    talkback_skip(c, "the actions menu (Move up / Move down) of a row")


(at)step
def c6(c):
    """TalkBack: a card is announced as a menu; focus on its first row."""
    talkback_skip(c, "the role 'menu' and the accessibility focus of a card")


(at)step
def c7(c):
    """TalkBack: a row moved past the visible part stays visible and focused; focus on More after closing."""
    talkback_skip(c, "the accessibility focus after a move and after closing")


(at)step
def c8(c):
    """Keys: focus More, Enter, arrows; arrows in a card opened by touch."""
    dev = c.dev
    c.fresh()
    d = c.d()
    got = None
    for _ in range(25):
        dev.key("KEYCODE_TAB")
        d = c.d()
        more = c.bar(d)["more"]
        if more is not None and more.focused:
            got = more; break
    c.check("Tab key reaches 'More'", got is not None)
    if got is None:
        return
    dev.key("KEYCODE_ENTER")
    d = c.wait(lambda d: c.sheet(d).open, 5)
    c.check("Enter on More opens the sheet", d is not None)
    if d is None: return
    sh = c.sheet(d)
    foc = [r for r in sh.rows if r.focused]
    c.val("focused_row_on_open", [r.desc for r in foc])
    c.check("a row has the focus (the first row, not 'Restore order')", len(foc) == 1, [r.desc for r in foc])
    dev.key("KEYCODE_DPAD_DOWN")
    sh = c.sheet()
    foc2 = [r.desc for r in sh.rows if r.focused]
    c.val("focused_row_after_down", foc2)
    c.check("the arrow key moves the focus to the next row", len(foc2) == 1 and foc and foc2[0] != foc[0].desc, foc2)
    dev.key("KEYCODE_ENTER")
    c.check("Enter chooses: the sheet closes", c.sheet_gone() is not None)
    d = c.d()
    c.val("page_after_enter", page_text(d))
    c.check("a tab was selected by Enter", page_text(d) is not None and page_text(d) != PAGE_TEXT[0], page_text(d))
    # a card opened by touch
    b = c.bar(d)
    card = c.open_card(b["items"][2], 700)
    c.check("a card opened by touch", card is not None)
    if card is not None:
        dev.key("KEYCODE_DPAD_DOWN"); time.sleep(0.3)
        d = c.d(); rows = c.card_rows(d)
        foc = [r.desc for r in rows if r.focused]
        c.val("card_focus", foc)
        c.check("an arrow key puts the focus on a row of the card", len(foc) == 1, foc)
        dev.key("KEYCODE_DPAD_DOWN"); time.sleep(0.3)
        foc2 = [r.desc for r in c.card_rows(c.d()) if r.focused]
        c.check("another arrow key moves it", len(foc2) == 1 and foc2 != foc, foc2)
        dev.key("KEYCODE_ENTER")
        c.check("Enter chooses a row: the card closes", c.wait(lambda d: c.card_node(d) is None, 4) is not None)
    c.pic("end")


(at)step
def c9(c):
    """German (per-app language, as in C3), 8 tabs, move a row: Restore order does not overlap the title."""
    dev = c.dev
    try:
        d = start_localized(c, "de")
        c.lang = "en"       # the dump is read back into English
        raw = bottom_raw(d)
        c.val("bar_raw_descs", raw)
        b = bar_summary(d)
        more = b["more"]
        if more is None:
            c.skip("the bar did not show the German More item (raw bar texts: %s)" % raw)
        c.val("more_raw", more.raw_desc)
        c.check("the library's text follows: More reads Mehr", more.raw_desc == "Mehr", more.raw_desc)
        c.pic("bar-german")
        sh = c.open_sheet(d)
        swap_rows(c, "Message", "Discover")
        sh = c.sheet()
        c.val("sheet_raw", dict(title=sh.title.raw_text if sh.title else None, ok=sh.ok.raw_text if sh.ok else None,
                                restore=sh.restore.raw_text if sh.restore else None, divider=sh.divider.raw_text if sh.divider else None,
                                explainer=sh.explainer.raw_text[:40] if sh.explainer else None))
        c.check("'Reihenfolge wiederherstellen' is shown after a move", sh.restore is not None and sh.restore.raw_text == "Reihenfolge wiederherstellen", sh.restore.raw_text if sh.restore else None)
        c.check("the title 'Mehr' is shown", sh.title is not None and sh.title.raw_text == "Mehr", sh.title.raw_text if sh.title else None)
        if sh.restore is not None and sh.title is not None:
            c.check("Restore order does not overlap the title", not overlap(sh.restore, sh.title), f"{sh.restore} {sh.title}")
            c.check("nor the OK button", sh.ok is None or not overlap(sh.restore, sh.ok))
        c.pic("sheet-german")
        c.look("the German header (picture sheet-german): no text over text, nothing cut")
        if sh.ok: c.close_ok(sh)
    finally:
        end_localized(c)


# ---------------------------------------------------------------------------------------------------------------- runner
DIRTY = {"A13", "B4", "C1", "C2", "C3", "C4", "C9"}  # the steps that change a system setting
ORDER = [f"A{i}" for i in range(1, 19)] + [f"B{i}" for i in range(1, 10)] + [f"C{i}" for i in range(1, 10)]
# The order of a full run: steps that end in the start state and do not change it (A2, A3, A18; B1, B2, B9, B8) are put next to each other and
# to the steps that need the start state, so that one start serves several of them. A step reuses the running app only when the dump proves the
# start state (8 tabs, Home selected, app order, no sheet or card, same process); a step that failed, or ended dirty, always gets a restart.
RUN_ORDER = (["A1", "A2", "A3", "A18", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "A11", "A12", "A13", "A14", "A15", "A16", "A17"]
             + ["B1", "B2", "B9", "B8", "B3", "B4", "B5", "B6", "B7"] + [f"C{i}" for i in range(1, 10)])


def pick_device():
    out = subprocess.run([ADB, "devices"], capture_output=True).stdout.decode()
    serials = [l.split()[0] for l in out.splitlines()[1:] if l.strip().endswith("device")]
    for s in serials:
        r = subprocess.run([ADB, "-s", s, "shell", "getprop ro.boot.qemu.avd_name; getprop ro.kernel.qemu.avd_name"], capture_output=True).stdout.decode()
        if AVD in r.split():
            return s, serials
    return None, serials


def ensure_emulator():
    s, serials = pick_device()
    if s: return s
    # not there: start it (a window-less start is the user's choice; the default window is used), then wait for the boot
    flags = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    subprocess.Popen([EMULATOR, "-avd", AVD, "-no-snapshot-save", "-no-boot-anim"], creationflags=flags, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    end = time.time() + 240
    while time.time() < end:
        time.sleep(4)
        s, _ = pick_device()
        if s:
            r = subprocess.run([ADB, "-s", s, "shell", "getprop sys.boot_completed"], capture_output=True).stdout.decode().strip()
            if r == "1": return s
    raise RuntimeError(f"{AVD} did not boot in 4 minutes")


def header(dev, commit, apk):
    sha = None
    path = None
    out = dev.sh(f"pm path {PKG}").strip().splitlines()
    if out:
        path = out[0].replace("package:", "")
        tmp = OUT / "installed-base.apk"
        dev.adb("pull", path, str(tmp), timeout=120)
        if tmp.exists(): sha = hashlib.sha256(tmp.read_bytes()).hexdigest()
    if sha is None and apk and Path(apk).exists():
        sha = hashlib.sha256(Path(apk).read_bytes()).hexdigest()
    flags = dev.sh(f"dumpsys package {PKG} | grep -m1 -E 'flags=\\[|pkgFlags'").strip()
    variant = "debug" if "DEBUGGABLE" in flags else ("release" if flags else "unknown")
    w, h = dev.size
    return dict(header=True, run=time.strftime("%Y-%m-%d %H:%M:%S"), commit=commit, apk_sha256=sha, fingerprint=dev.prop("ro.build.fingerprint"),
                api=dev.api, screen=f"{w}x{h}", density=dev.density, variant=variant, serial=dev.serial, avd=AVD)


def attempt_number(step_name):
    f = OUT / "results.jsonl"
    n = 0
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                j = json.loads(line)
            except ValueError:
                continue
            if j.get("step") == step_name: n += 1
    return n + 1


def run_step(dev, name, snap):
    fn = STEPS[name]
    attempt = attempt_number(name)
    c = Ctx(dev, name, attempt)
    result, reason = "PASS", ""
    try:
        fn(c)
        c.finish_state()
    except Skip as s:
        result, reason = "NOT POSSIBLE HERE", str(s)
    except Exception as e:  # a harness or device error: the step did not finish, so it is not a PASS
        c.checks.append(dict(name="step ran to its end", ok=False, detail=f"{type(e).__name__}: {e}"[:300]))
        c.reasons.append(f"harness: {type(e).__name__}: {e}"[:300])
        (OUT / "errors.log").open("a", encoding="utf-8").write(f"--- {name} attempt {attempt}\n{traceback.format_exc()}\n")
        try:
            c.pic("error-state")
            c.finish_state()
        except Exception:
            pass
    finally:
        if name in DIRTY:
            try:
                restore_state(dev, snap)
            except Exception as e:
                c.reasons.append(f"restore: {e}")
    if result != "NOT POSSIBLE HERE":
        failed = [k for k in c.checks if not k["ok"]]
        if failed: result, reason = "FAIL", "; ".join(c.reasons)[:600]
        elif c.looks: result, reason = "LOOK", "; ".join(c.looks)[:600]
    SOFT["ok"] = bool(c.clean_end and result in ("PASS", "LOOK"))
    if SOFT["ok"]: SOFT["pid"] = dev.pid()
    line = dict(step=name, attempt=attempt, result=result, values=c.values, checks=c.checks, pictures=c.pictures, reason=reason, seconds=round(time.time() - c.t0, 1))
    with (OUT / "results.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
    print(f"{name:4} {result:18} {line['seconds']:6.1f}s  {reason[:140]}")
    return line


def cmd_all(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    args = [a for a in argv if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    names = RUN_ORDER if (not args or args == ["all"]) else [a.upper() for a in args]
    for n in names:
        if n not in STEPS: raise SystemExit(f"unknown step {n}")
    serial = ensure_emulator()
    dev = Dev(serial)
    dev.probe()
    base = OUT / "baseline.json"
    if base.exists() and (OUT / "dirty").exists():
        restore_state(dev, json.loads(base.read_text()))  # an earlier run died in the middle: put the settings back first
    snap = snapshot_state(dev)
    if not base.exists(): base.write_text(json.dumps(snap))
    (OUT / "dirty").write_text("1")
    started = time.time()
    try:
        head = header(dev, opts.get("commit", "unknown"), opts.get("apk"))
        with (OUT / "results.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(head, ensure_ascii=False) + "\n")
        print(json.dumps(head, ensure_ascii=False))
        if not dev.check_motion():
            print("note: `input motionevent` is not available; drags fall back to nothing - report it")
        for n in names:
            run_step(dev, n, snap)
            if time.time() - started > BUDGET_S:
                print(f"note: {int(time.time() - started)} s used, over the {BUDGET_S} s of the lock")
    finally:
        restore_state(dev, snap)
        try: (OUT / "dirty").unlink()
        except OSError: pass
    print(f"done in {int(time.time() - started)} s")


def cmd_restore(argv):
    serial, _ = pick_device()
    if not serial: raise SystemExit("no CYL_Second_API_37 emulator is running")
    dev = Dev(serial)
    base = OUT / "baseline.json"
    if not base.exists(): raise SystemExit("no baseline.json: nothing to restore")
    restore_state(dev, json.loads(base.read_text()))
    print("restored")


def cmd_build(argv):
    """git archive of the commit into <LOGS>/r64-dev/src/<sha> (nothing in the repository's working tree), then, apart from each other:
    the build log (build.log: env.sh, gradle :app:assembleDebug) and the installation (adb -s <serial> install -r). Never `gradlew --stop`: the daemon is shared."""
    commit = argv[0]
    repo = os.environ.get("R64_REPO", "<LOGS>/r31card")
    dest = OUT / "src" / commit[:12]
    if dest.exists():
        import shutil; shutil.rmtree(dest)
    dest.mkdir(parents=True)
    tar = OUT / "src" / f"{commit[:12]}.tar"
    paths = ["Example-Android", "Example-Shared", "docs", "scripts", "CrossPlatform/harmonyos-cyltabbar/classifymenu.pin", "CYLTabBarController.podspec", "LICENSE"]
    subprocess.run(["git", "-c", "core.autocrlf=false", "-C", repo, "archive", "-o", str(tar), commit, *paths], check=True)
    subprocess.run(["tar", "-xf", str(tar), "-C", str(dest)])      # symbolic links of other platforms cannot be made on this computer: exit code ignored, blobs checked below
    for p_ in paths:
        want = subprocess.run(["git", "-C", repo, "ls-tree", "-r", "--name-only", commit, "--", p_], capture_output=True, text=True).stdout.split("\n")
        want = [w for w in want if w]
        miss = [w for w in want if not (dest / w).exists()]
        print(p_, len(want), "files in the commit,", len(miss), "missing on disk", miss[:3])
    src = str(dest).replace("\\", "/")
    with (OUT / "build.log").open("w", encoding="utf-8") as log:
        r = subprocess.run(["bash", "-c", f". <LOGS>/r31a/env.sh && gradle -p '{src}/Example-Android' --console=plain :app:assembleDebug"], stdout=log, stderr=subprocess.STDOUT)
    if r.returncode: raise SystemExit(f"gradle failed ({r.returncode}), see {OUT / 'build.log'}")
    apk = dest / "Example-Android/app/build/outputs/apk/debug/app-debug.apk"
    serial = ensure_emulator()
    out = subprocess.run([ADB, "-s", serial, "install", "-r", str(apk)], capture_output=True).stdout.decode()
    (OUT / "install.log").write_text(out)
    print(out.strip(), "\napk sha256", hashlib.sha256(apk.read_bytes()).hexdigest())
    raise SystemExit(0 if "Success" in out else 1)


# ---------------------------------------------------------------------------------------------------------------- self test
def _xml(nodes):
    out = ["<?xml version='1.0' encoding='UTF-8' standalone='yes' ?><hierarchy rotation=\"0\">"]
    out.append('<node index="0" text="" resource-id="" class="android.widget.FrameLayout" package="com.cyl.tabbar.demo" content-desc="" checkable="false" checked="false" clickable="false" enabled="true" focusable="false" focused="false" scrollable="false" long-clickable="false" selected="false" bounds="[0,0][1080,2400]">')
    for n in nodes:
        text, desc, cls, b = n[:4]
        flags = n[4] if len(n) > 4 else {}
        rid = flags.get("rid", "")
        out.append(f'<node index="0" text="{text}" resource-id="{rid}" class="{cls}" package="com.cyl.tabbar.demo" content-desc="{desc}" checkable="false" '
                   f'checked="{str(flags.get("checked", False)).lower()}" clickable="{str(flags.get("click", False)).lower()}" enabled="true" focusable="false" '
                   f'focused="{str(flags.get("focused", False)).lower()}" scrollable="false" long-clickable="false" '
                   f'selected="{str(flags.get("sel", False)).lower()}" bounds="[{b[0]},{b[1]}][{b[2]},{b[3]}]" />')
    out.append("</node></hierarchy>UI hierchary dumped to: /dev/tty")
    return "".join(out)


class FakeDev(Dev):
    """A stand-in for the device: the page with 8 tabs and the sheet at medium height, enough to run the plumbing of A2, A6 and A7 without an emulator."""

    def __init__(self):
        self.serial = "fake"; self.density = 420; self.size = (1080, 2400); self.api = 37; self.mt = None; self.mt_checked = True; self.motion_ok = True
        self.order = list(TITLES); self.sheet = False; self.sel = "Home"; self.drag = None; self.log = open(os.devnull, "w")
        self.rh = int(round(56 * 420 / 160.0)); self.mt_reason = "fake"

    def sh(self, cmd, timeout=60): return ""
    def adb(self, *a, **k): return b"" if k.get("raw") else ""
    def shot(self, name): return name
    def pid(self): return "1234"
    def crash_clear(self): pass
    def crash_log(self): return ""
    def multitouch(self): return None
    def check_motion(self): return True

    def _rows(self):
        top, out = 1400, []
        for i, n in enumerate(self.order):
            if i == 3:
                out.append(("div", top)); top += 40
            out.append((n, top)); top += self.rh
        return out

    def dump(self, retries=3):
        T, B = "android.widget.TextView", "android.widget.Button"
        nodes = [(f"Tabs: 8", "", T, (40, 300, 400, 360)), ("", "Add a tab", B, (400, 300, 500, 400), dict(click=True)),
                 ("Symmetric: on", "", B, (40, 420, 500, 500), dict(click=True)), ("PlusButton page: on", "", B, (500, 420, 1000, 500), dict(click=True))]
        if not self.sheet:
            slots = [n for n in self.order[:3]]
            pos = [20, 210, 690]
            for n, x in zip(slots, pos):
                nodes.append(("", n, B, (x, 2200, x + 180, 2330), dict(sel=(n == self.sel), click=True)))
            nodes.append(("", "Plus button", B, (450, 2160, 630, 2330), dict(click=True)))
            nodes.append(("", "More", B, (880, 2200, 1060, 2330), dict(sel=(self.sel not in slots), click=True)))
            nodes.append((f"{self.sel.split(' ')[0]} {TITLES.index(self.sel) + 1}", "", T, (300, 1000, 800, 1060)))
        else:
            nodes += [("More", "", T, (440, 1230, 640, 1290)), ("OK", "", B, (900, 1210, 1060, 1300), dict(click=True)),
                      ("Drag the handles to change the order. Rows above the line take the bar's slots.", "", T, (0, 1320, 1080, 1400))]
            if self.order != TITLES:
                nodes.append(("Restore order", "", B, (20, 1210, 300, 1300), dict(click=True)))
            for n, top in self._rows():
                if n == "div":
                    nodes.append(("Not in the bar", "", T, (0, top, 1080, top + 40)))
                elif top < 2400:
                    d = n + (", Pinned" if n == self.order[0] else "")
                    dy = 0
                    if self.drag and self.drag["name"] == n: dy = self.drag["dy"]
                    nodes.append(("", d, B, (0, top + dy, 1080, min(top + dy + self.rh, 2400)), dict(click=True)))
        return Dump(_xml(nodes))

    def tap(self, x, y):
        if not self.sheet:
            d = self.dump()
            for n in bar_items(d):
                if n.l <= x <= n.r and n.t <= y <= n.b:
                    if n.desc in MORE_LABELS: self.sheet = True
                    elif n.desc in TITLES: self.sel = n.desc
            return
        if x > 900 and 1210 < y < 1300: self.sheet = False; return
        for n, top in self._rows():
            if n != "div" and top <= y < top + self.rh and x < 1080 - self.rh:
                self.sel = n; self.sheet = False; return
        if y < 1100: self.sheet = False

    def motion(self, kind, x, y):
        if kind == "DOWN":
            for n, top in self._rows():
                if n != "div" and top <= y < top + self.rh and x > 1080 - self.rh and n != self.order[0]:
                    self.drag = dict(name=n, y0=y, top=top, dy=0)
        elif kind == "MOVE" and self.drag:
            self.drag["dy"] = y - self.drag["y0"]
        elif kind == "UP" and self.drag:
            dr = self.drag; self.drag = None
            rows = [(n, t) for n, t in self._rows() if n != "div"]
            want = dr["top"] + dr["dy"]
            idx = min(range(len(rows)), key=lambda i: abs(rows[i][1] - want))
            if idx >= 1:
                o = [n for n in self.order if n != dr["name"]]; o.insert(idx, dr["name"]); self.order = o

    def key(self, code): self.sheet = False if self.sheet and code == 4 else self.sheet
    def hold(self, x, y, ms=700): pass
    def swipe(self, *a, **k): pass


def fake_flow_test(eq):
    global OUT
    import tempfile
    OUT = Path(tempfile.mkdtemp(prefix="r64-selftest-"))
    dev = FakeDev()
    c = Ctx(dev, "A2", 1)
    c.pid0 = "1234"
    sh = c.open_sheet()
    eq("fake flow: the sheet opens", sh.open, True)
    swap_rows(c, "Message", "Discover")
    eq("fake flow: a drag by the grip reorders", c.sheet().names[:3], ["Home", "Discover", "Message"])
    eq("fake flow: Restore order shows after the move", c.sheet().restore is not None, True)
    c.close_ok()
    eq("fake flow: the bar shows the new order", c.bar()["tabs"][:2], ["Home", "Discover"])
    sh = c.open_sheet()
    r = sh.row("Me"); dev.tap(r.cx - dev.dp(40), r.cy)
    eq("fake flow: a folded row is chosen", (c.sheet_gone() is not None, page_text(c.d())), (True, "Me 4"))
    # the soft start: a clean stand-in is accepted, a stand-in with a changed order is not
    SOFT["ok"] = True; SOFT["pid"] = "1234"
    cs = Ctx(FakeDev(), "A3", 1)
    eq("soft start: the start state is accepted", cs.soft_ok() is not None, True)
    cs.dev.order = ["Home", "Discover", "Message"] + TITLES[3:]
    eq("soft start: a changed order is refused", cs.soft_ok(), None)
    SOFT["ok"] = False
    # the step functions run to their end against the stand-in
    for name in ("a2", "a6", "a7"):
        dev2 = FakeDev(); cc = Ctx(dev2, name.upper(), 1); cc.pid0 = "1234"
        cc.fresh = lambda clear=True, tabs=8, _c=cc: _c.d()
        try:
            STEPS[name.upper()](cc)
            bad = [k["name"] for k in cc.checks if not k["ok"]]
            eq(f"fake flow: step {name.upper()} runs and its checks hold", bad, [])
        except Exception as e:
            eq(f"fake flow: step {name.upper()} runs", repr(e), "no error")


def selftest():
    ok = []

    def eq(name, got, want):
        good = got == want
        ok.append(good)
        print(("ok   " if good else "FAIL ") + name + ("" if good else f": got {got!r}, want {want!r}"))

    B, T = "android.widget.Button", "android.widget.TextView"
    density = 420
    dp = lambda v: int(round(v * density / 160.0))
    # a bar: Home Message [Plus] Discover More, Home selected
    bar = [("", "Home", B, (20, 2200, 200, 2330), dict(sel=True, click=True)), ("", "Message", B, (210, 2200, 390, 2330), dict(click=True)),
           ("", "Plus button", B, (450, 2160, 630, 2330), dict(click=True)), ("", "Discover", B, (690, 2200, 870, 2330), dict(click=True)),
           ("", "More", B, (880, 2200, 1060, 2330), dict(click=True)), ("Tabs: 8", "", T, (40, 300, 400, 360)), ("Home 1", "", T, (400, 1000, 700, 1060))]
    d = Dump(_xml(bar))
    s = bar_summary(d)
    eq("dump parsed: screen size", (d.W, d.H), (1080, 2400))
    eq("bar names in order", s["names"], ["Home", "Message", "Plus button", "Discover", "More"])
    eq("bar tabs without plus and More", s["tabs"], ["Home", "Message", "Discover"])
    eq("selected tab", s["selected"], ["Home"])
    eq("PlusButton in the middle: left and right count", (s["left"], s["right"]), (2, 2))
    eq("tab count from the summary", tab_count(d), 8)
    eq("page text", page_text(d), "Home 1")
    # back translation of the language steps (C3, C9)
    import tempfile
    tmp = tempfile.mkdtemp()
    for sub, body in (("values", '<resources><string name="a">Home</string><string name="b">More</string><string name="c">Pinned</string><string name="d">Same</string></resources>'),
                      ("values-b+de", '<resources><string name="a">Start</string><string name="b">Mehr</string><string name="c">Angeheftet</string><string name="d">Same</string></resources>')):
        dd = Path(tmp) / "mod" / "src" / "main" / "res" / sub
        dd.mkdir(parents=True); (dd / "x.xml").write_text(body, encoding="utf-8")
    eq("load_back counts the changed texts only", load_back("de", tmp), 3)
    eq("back_translate: a whole text", back_translate("Mehr"), "More")
    eq("back_translate: a row description with a pinned mark", back_translate("Start, Angeheftet"), "Home, Pinned")
    eq("back_translate: an unknown text stays", back_translate("Home 5"), "Home 5")
    nd = Node(ET.fromstring('<node text="" content-desc="Mehr" class="android.widget.Button" bounds="[0,0][10,10]" />'))
    eq("Node keeps the raw text and reads English", (nd.raw_desc, nd.desc), ("Mehr", "More"))
    load_back(None)
    eq("no translation without a language", back_translate("Mehr"), "Mehr")
    # a mirrored bar is reversed when rtl
    mirrored = [("", n[1], B, (1080 - n[3][2], n[3][1], 1080 - n[3][0], n[3][3]), n[4]) for n in bar[:5]]
    sm = bar_summary(Dump(_xml(mirrored)), rtl=True)
    eq("rtl: names read in the bar's own order", sm["names"], ["Home", "Message", "Plus button", "Discover", "More"])
    # a sheet at medium: rows of 56 dp, header, explainer, divider
    rowh = dp(56)
    top = 1200 + dp(64) + dp(40)
    rows, y = [], top
    sheet_names = ["Home", "Message", "Discover", "Me", "Home 5", "Message 6", "Discover 7", "Me 8"]
    nodes = [("More", "", T, (440, 1230, 640, 1290)), ("OK", "", B, (900, 1210, 1060, 1300), dict(click=True)),
             ("Drag the handles to change the order. Rows above the line take the bar's slots.", "", T, (0, 1320, 1080, 1400))]
    y = 1400
    for i, nme in enumerate(sheet_names):
        if i == 3:
            nodes.append(("Not in the bar", "", T, (0, y, 1080, y + dp(40)))); y += dp(40)
        desc = nme + (", Pinned" if i == 0 else "")
        nodes.append(("", desc, B, (0, y, 1080, y + rowh), dict(click=True, sel=(i == 1))))
        y += rowh
    sh = Sheet(Dump(_xml(nodes)), density)
    eq("sheet open", sh.open, True)
    eq("sheet detent medium", sh.detent, "medium")
    eq("sheet rows by name", sh.names, sheet_names)
    eq("pinned row", sh.pinned[:2], [True, False])
    eq("bar slots above the divider", sh.slots, 3)
    eq("no Restore order", sh.restore, None)
    g = sh.grip("Message")
    eq("grip: 56 dp at the trailing end (LTR)", (abs(g[0] - (1080 - dp(56) // 2)) <= 1, g[1]), (True, sh.row("Message").cy))
    shr = Sheet(Dump(_xml(nodes)), density, rtl=True)
    eq("grip: leading end in RTL", shr.grip("Message")[0], dp(56) // 2)
    eq("expected order after a move", expected_after_move(sheet_names, "Me 8", 1)[:4], ["Home", "Me 8", "Message", "Discover"])
    large = [("More", "", T, (440, 200, 640, 260)), ("OK", "", B, (900, 180, 1060, 270), dict(click=True))]
    eq("sheet detent large", Sheet(Dump(_xml(large)), density).detent, "large")
    # a card
    card = [("", "", "android.widget.FrameLayout", (100, 1300, 900, 1900), dict(rid="cyl.tabCard.card")),
            ("", "Row 1", B, (100, 1340, 900, 1500), dict(rid="cyl.tabCard.row.row1", click=True)),
            ("", "New item", B, (100, 1500, 900, 1660), dict(rid="cyl.tabCard.row.create", click=True))]
    dc = Dump(_xml(card))
    eq("card found by resource id", dc.one(rid="cyl.tabCard.card") is not None, True)
    eq("card rows by resource id, in order", [n.desc for n in sorted(dc.find(rid_re=r"^cyl\.tabCard\.row\."), key=lambda n: n.t)], ["Row 1", "New item"])
    # getevent
    ge = """add device 1: /dev/input/event2
  name:     "Android Virtual Keyboard"
add device 2: /dev/input/event3
  name:     "virtio_input_multi_touch_1"
  events:
    KEY (0001): BTN_TOUCH
    ABS (0003): ABS_MT_SLOT           : value 0, min 0, max 9, fuzz 0, flat 0, resolution 0
                ABS_MT_TOUCH_MAJOR    : value 0, min 0, max 1000, fuzz 0, flat 0, resolution 0
                ABS_MT_POSITION_X     : value 0, min 0, max 32767, fuzz 0, flat 0, resolution 0
                ABS_MT_POSITION_Y     : value 0, min 0, max 32767, fuzz 0, flat 0, resolution 0
                ABS_MT_TRACKING_ID    : value 0, min 0, max 10, fuzz 0, flat 0, resolution 0
"""
    mt = parse_getevent(ge)
    eq("getevent: touch device found", (mt or {}).get("path"), "/dev/input/event3")
    eq("getevent: ranges and slots", (mt["xmax"], mt["ymax"], mt["slots"], mt["key_touch"]), (32767, 32767, 10, True))
    eq("getevent: none when there is no multi touch", parse_getevent("add device 1: /dev/input/event2\n  name: \"k\"\n"), None)
    script = mt_script(mt, [("down", 0, 0, 0), ("down", 1, 1079, 2399), ("move", 1, 540, 1200), ("up", 1), ("up", 0)], 1080, 2400)
    eq("sendevent: slot 1 down at the far corner", "sendevent /dev/input/event3 3 53 32767; sendevent /dev/input/event3 3 54 32767" in script, True)
    eq("sendevent: BTN_TOUCH only for the first down and the last up", (script.count(" 1 330 1"), script.count(" 1 330 0")), (1, 1))
    eq("sendevent: two tracking ids released", script.count("3 57 4294967295"), 2)
    eq("sendevent: the middle of the screen", "3 53 16399" in script, True)
    eq("wm size", parse_wm_size("Physical size: 1080x2400\nOverride size: 1080x2340"), (1080, 2340))
    eq("wm density", parse_wm_density("Physical density: 420"), 420)
    eq("wm density override", parse_wm_density("Physical density: 420\nOverride density: 480"), 480)
    # a dump that has the hierarchy after a banner line, and a dump with the footer only
    eq("dump with leading noise", Dump("warning: x\n" + _xml([])).W, 1080)
    n = Node(ET.fromstring('<node text="a" resource-id="" class="x" content-desc="" clickable="true" selected="true" bounds="[10,20][110,220]"/>'))
    eq("node bounds and centre", (n.w, n.h, n.cx, n.cy, n.selected), (100, 200, 60, 120, True))
    eq("overlap", (overlap(n, Node(ET.fromstring('<node bounds="[100,200][300,400]"/>'))), overlap(n, Node(ET.fromstring('<node bounds="[110,220][300,400]"/>')))), (True, False))
    fake_flow_test(eq)
    print(f"{sum(ok)} of {len(ok)} self tests passed")
    return all(ok)


def main():
    argv = sys.argv[1:]
    if not argv:
        print(__doc__); return 2
    if argv[0] == "selftest":
        return 0 if selftest() else 1
    if argv[0] == "restore":
        OUT.mkdir(parents=True, exist_ok=True); cmd_restore(argv[1:]); return 0
    if argv[0] == "build":
        OUT.mkdir(parents=True, exist_ok=True); cmd_build(argv[1:]); return 0
    cmd_all(argv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
