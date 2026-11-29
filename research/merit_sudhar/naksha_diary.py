"""Har Naksha (pehchan = lambai + purane record ki shuru tarikh) ka hisaab. Pass = usi din di hui game me uski jodi aayi. cwd = merit2."""
import json, glob, sys, datetime as dt
from collections import defaultdict, Counter
sys.path.insert(0, '../sms95')
from lab.scanner import name_for
G = ('FB', 'GB', 'GL', 'DS')
days = sorted((json.loads(l) for f in glob.glob('items_*.jsonl') for l in open(f)), key=lambda x: x['d'])
life = defaultdict(list)          # id -> [(din, pass, umeed, jodi ginti, kahan)]
perday = []
for day in days:
    n = 0; allnums = set(); passed = 0
    for it in day['items']:
        if it['k'] != 'naksha': continue
        miss = 1.0; got = []; cnt = set()
        for g, nums in it['t']:
            for gg in [x.strip() for x in g.split(',')]:
                if gg not in G: continue
                miss *= 1 - len(set(nums)) / 100
                if day['res'][G.index(gg)] in nums: got.append(f"{gg} {day['res'][G.index(gg)]:02d}")
            cnt |= set(nums)
        life[it['id']].append((day['d'], bool(got), 1 - miss, len(cnt), got, it['t']))
        n += 1; allnums |= cnt; passed += bool(got)
    perday.append((day['d'], n, len(allnums), passed))
print(f"Naksha ({len(days)} din): roz ausat {sum(p[1] for p in perday)/len(days):.1f} naksha | milake {sum(p[2] for p in perday)/len(days):.1f} alag jodi | roz {sum(p[3] for p in perday)/len(days):.2f} naksha pass | jis din koi pass nahi {100*sum(p[3]==0 for p in perday)/len(days):.0f}%")
lens = Counter(len(v) for v in life.values())
print(f"alag-alag naksha pehchan: {len(life)} | kitne din dikha:", {k: lens[k] for k in sorted(lens)[:6]}, '| sabse zyada din', max(lens))
tot = sum(x[2] for v in life.values() for x in v); got = sum(x[1] for v in life.values() for x in v)
print(f"kul pass {got} | random umeed {tot:.0f} | guna {got/tot:.2f}")
# kya 'pehle pass hua naksha' aage behtar? (usi pehchan ka pichla record dekh kar, aage ka data nahi)
B = defaultdict(lambda: [0, 0.0, 0.0])
for v in life.values():
    p = 0
    for i, x in enumerate(v):
        k = 'pehli baar dikha' if i == 0 else ('pehle kabhi pass hua' if p else 'pehle dikha par pass nahi')
        c = B[k]; c[0] += x[1]; c[1] += x[2]; c[2] += x[2] * (1 - x[2]); p += x[1]
for k, c in B.items():
    print(f"  {k:28s}: pass {c[0]:4d} | umeed {c[1]:6.1f} | guna {c[0]/c[1]:.2f} (+/-{2*c[2]**0.5/c[1]:.2f})")
rep = [(k, v) for k, v in life.items() if len(v) >= 8]
print(f"8+ din dikhne wale naksha: {len(rep)}; unme sabse upar (kismat se bhi kuch aise nikalte hai):")
for k, v in sorted(rep, key=lambda t: -(sum(x[1] for x in t[1]) / sum(x[2] for x in t[1])))[:5]:
    L = k.split(':')[1]
    print(f"   {name_for('Naksha', k.split(':',1)[1]):22s} {L} line, purana {k.split(':')[2]} | {len(v)} din me {sum(x[1] for x in v)} pass (umeed {sum(x[2] for x in v):.1f}) | aakhri {v[-1][0]}")
with open('naksha_diary_nov.txt', 'w') as f:
    f.write('NAKSHA DIARY - November 2026 (har din: kaunsa naksha, kitni jodi, pass/fail). Sirf kagaz ka puzzle.\n')
    for day in days:
        if not day['d'].startswith('2026-11'): continue
        rows = [(k, x) for k, v in life.items() for x in v if x[0] == day['d']]
        f.write(f"\n{day['d']}  result FD {day['res'][0]:02d} GB {day['res'][1]:02d} GL {day['res'][2]:02d} DS {day['res'][3]:02d} | naksha {len(rows)} | pass {sum(x[1] for _, x in rows)}\n")
        for k, x in sorted(rows, key=lambda t: not t[1][1]):
            gives = ' ; '.join(f"{g}: {'/'.join(f'{n:02d}' for n in nums)}" for g, nums in x[5])
            f.write(f"   {'PASS' if x[1] else 'fail'}  {name_for('Naksha', k.split(':',1)[1]):22s} {k.split(':')[1]:>2s} line | {gives}" + (f"  -> {', '.join(x[4])}" if x[1] else '') + '\n')
print('Nov diary: naksha_diary_nov.txt')
