# usage: coldsum.py <runI|runD> -> cold-summary-<run>-cf3713ebc.txt (per tab and per run: first page, tap-to-switched, start-to-switched)
import json, sys
RUN = sys.argv[1]
r = json.load(open(f'<LOGS>/r37/cold-tabs-{RUN}-cf3713ebc.json')); fa = json.load(open(f'<LOGS>/r37/cold-fast-{RUN}-cf3713ebc.json'))
out = [f'{RUN}: 30 cold starts (force-stop, then aa start; first page = start to the first page visible; tap-to-switched = tap of the tab to its page visible; start-to-switched = aa start to the tab page visible)', '']
allv = []
for t, name in (('city', 'City cyl-tab-city'), ('message', 'Message cyl-tab-message'), ('me', 'Me cyl-tab-CYLMineViewController')):
    x = [a for a in r if a['tab'] == t]
    f = [a['first_page_s'] for a in x]; s = [a['start_to_switched_s'] for a in x if a['start_to_switched_s'] is not None]; sw = [a['switch_s'] for a in x if a['switch_s'] is not None]
    pidok = sum(1 for a in x if a['pids']['pid_after_stop'] == '' and a['pids']['pid_after_start'] and a['pids']['pid_after_start'] != a['pids']['pid_before'])
    out.append(f"{name}: runs {len(x)}, switched ok {sum(a['switch_ok'] == 'yes' for a in x)}/{len(x)}, new pid after start, none after force-stop {pidok}/{len(x)}, new faultlogs {sum(len(a['new']) for a in x)}")
    out.append(f"  first page s: min {min(f)} max {max(f)} avg {sum(f)/len(f):.2f}; over 10 s: {sum(v > 10 for v in f)}")
    out.append(f"  tap-to-switched s: min {min(sw)} max {max(sw)} avg {sum(sw)/len(sw):.2f}")
    out.append(f"  start-to-switched s: min {min(s)} max {max(s)} avg {sum(s)/len(s):.2f}; over 10 s: {sum(v > 10 for v in s)}")
    out.append('  per run (first page / tap-to-switched / start-to-switched s): ' + ', '.join(f"{a['first_page_s']}/{a['switch_s']}/{a['start_to_switched_s']}" for a in x))
    allv += s
out.append(f"ALL 30: switched ok {sum(a['switch_ok'] == 'yes' for a in r)}/30, start-to-switched max {max(allv)} s, runs over 10 s start-to-switched {sum(v > 10 for v in allv)}, new faultlogs {sum(len(a['new']) for a in r)}")
g = [g for a in fa for g in a['click_start_to_start_gaps_s']]
out.append(f"fast loop: rounds {len(fa)}, click start-to-start gaps s min {min(g)} max {max(g)} ({len(g)} gaps); last page (City probe) shown after each round, s: {[a['last_tab_city_probe_shown_s'] for a in fa]}; new faultlogs {sum(len(a['new']) for a in fa)}")
open(f'<LOGS>/r37/cold-summary-{RUN}-cf3713ebc.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n'); print('\n'.join(out))
