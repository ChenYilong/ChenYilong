# The assertion of the back-tap check (imported by backids43.py; `py -3 -I backassert.py --selftest` runs it on sample dumps).
# The expected ids are written down BEFORE the tap, from the sources of eea451752:
#   every row action (Index.ets cylApplyLaunchOptions: `row.action()` -> `this.push('pages/ParityBatchN', ...)`) pushes the page over the entry's pages/Index and does not change
#   `selectedIndex` (0), so after the page's back tap (`getRouter().back()`) the entry Index shows the FIRST tab: CYL_TABS[0].identifier = DEMO_HOME = 'home' (demo/DemoRows.ets:49).
#   The page builder gives the shown page the id `cyl-page-<identifier>` (Index.ets:1358 / 1363) and the tab bar gives each tab the id `cyl-tab-<identifier>` (CYLTabBarController.ets:2047).
#   So for EVERY screen the expected ids are cyl-page-home and cyl-tab-home (the row's own tab, city / message / CYLMineViewController, is NOT shown after back).
SCREENS = [   # (cylScreen row id, back id of the page, expected ids on the page that opens)
    ('parity-batch-2-5', 'cyl-all-back', ['cyl-page-home', 'cyl-tab-home']),
    ('parity-batch-2',   'cyl-back',     ['cyl-page-home', 'cyl-tab-home']),
    ('parity-batch-3',   'cyl-p3-back',  ['cyl-page-home', 'cyl-tab-home']),
    ('parity-batch-4',   'cyl-p4-back',  ['cyl-page-home', 'cyl-tab-home']),
    ('parity-batch-5',   'cyl-p5-back',  ['cyl-page-home', 'cyl-tab-home']),
]
def judge(screen, back_id, expected, ids_after):
    """ids_after: the set of ids in the layout dump after the tap. A missing expected id is FAIL (not a note); the back id must be gone."""
    present = [i for i in expected if i in ids_after]; missing = [i for i in expected if i not in ids_after]
    gone = back_id not in ids_after
    ok = not missing and gone
    return ok, f'BACKID {screen} {"PASS" if ok else "FAIL"} expected={expected} present={present} missing={missing} back_id {back_id} gone={gone}'
if __name__ == '__main__':
    import sys
    assert sys.argv[1:] == ['--selftest']
    home = {'cyl-page-home', 'cyl-tab-home', 'cyl-tab-city', 'cyl-row-home-x'}
    ok, l = judge('parity-batch-3', 'cyl-p3-back', ['cyl-page-home', 'cyl-tab-home'], home); print(l); assert ok
    ok, l = judge('parity-batch-3', 'cyl-p3-back', ['cyl-page-home', 'cyl-tab-home'], home | {'cyl-p3-back'}); print(l); assert not ok
    ok, l = judge('parity-batch-5', 'cyl-p5-back', ['cyl-page-home', 'cyl-tab-home'], {'cyl-tab-home'}); print(l); assert not ok
    ok, l = judge('parity-batch-2', 'cyl-back', ['cyl-page-home', 'cyl-tab-home'], set()); print(l); assert not ok
    print('SELFTEST OK')
