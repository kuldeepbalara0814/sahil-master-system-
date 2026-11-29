"""User ka niyam: jo cheez lagatar 2+ din fail, uski jodi ko 30 me jagah. TAY (natija se pehle): fail = us cheez ki koi jodi us din kisi game me na aaye.
H1 = app score me +5 ; H2 = uski jodi pakki andar (app score ke kram se), baaki app se. Paimana: 30 jodi ek-ek hit."""
import json, glob, math, csv
from collections import defaultdict
exec(open('streak.py').read().split("def show")[0])
NM = {'naksha': 'Naksha', 'naksha2': 'Naksha-Rashi 2b', 'family': 'Family', 'copy': 'Jodi-Copy', 'dana': 'Dana-Farak', 'steps': 'Steps 007', 'dost': 'Dost', 'baar': 'Baar'}
def sets(d):
    S = defaultdict(set)
    for k, nums in d['items']:
        S[k] |= set(nums)
    S['dost'] = {int(x) for x in d['dost']}
    S['baar'] = set(d['baar'])
    return S
SS = [sets(d) for d in days]
cond = {k: defaultdict(lambda: [0, 0.0, 0.0]) for k in NM}          # pichla fail ladi -> [pass, umeed, var]
streak = {k: 0 for k in NM}
res = {n: [] for n in ('app', 'H1 +5 point', 'H2 pakka andar')}
trig_days = 0
for d, S in zip(days, SS):
    score = defaultdict(float)
    for k, nums in d['items']:
        for n in nums: score[n] += 1
    for n, c in d['dost'].items(): score[int(n)] += c
    for n in d['baar']: score[n] += 2
    due = set()
    for k in NM:
        if streak[k] >= 2 and S.get(k): due |= S[k]
    trig_days += bool(due)
    app = d['app'] + [n for n in range(100) if n not in set(d['app'])]
    pos = {n: i for i, n in enumerate(app)}
    h1 = sorted(range(100), key=lambda n: (-(score[n] + (5 if n in due else 0)), pos[n]))
    h2 = sorted(range(100), key=lambda n: (n not in due, pos[n]))
    for nm, o in (('app', app), ('H1 +5 point', h1), ('H2 pakka andar', h2)):
        res[nm].append((d['d'], set(o[:30]), d['res']))
    for k in NM:
        if not S.get(k): continue
        p = 1 - (1 - len(S[k]) / 100) ** 4
        hit = any(v in S[k] for v in d['res'])
        c = cond[k][min(streak[k], 3)]; c[0] += hit; c[1] += p; c[2] += p * (1 - p)
        streak[k] = 0 if hit else streak[k] + 1
print('SAWAAL 1: pichle kitne din fail -> aaj pass, random umeed ke mukable (1.00 = koi asar nahi; +/- 2SE; n=din)')
for k, nm in NM.items():
    row = []
    for s in range(4):
        h, e, v = cond[k][s]; n = round(e)
        row.append(f'{("0","1","2","3+")[s]} fail: ' + (f'{h/e:.2f}+/-{2*v**0.5/e:.2f} (n~{h}/{e:.0f})' if e >= 5 else 'data kam'))
    print(f'  {nm:16s} ' + ' | '.join(row))
t = [sum(cond[k][s][i] for k in NM if k not in ('naksha2', 'dost') for s in (2, 3)) for i in range(3)]
print(f'  SAB MILA KE (2b, Dost chhod ke) 2+ fail ke baad: {t[0]/t[1]:.3f} guna +/- {2*t[2]**0.5/t[1]:.3f}  (pass {t[0]}, umeed {t[1]:.0f})')
print(f'\nSAWAAL 2: 30 jodi (niyam {trig_days}/{len(days)} din laga)')
for pname, sel in (('Dec24-Aug26', lambda x: x < '2026-09'), ('Sep-Nov26', lambda x: x >= '2026-09')):
    print(' ', pname)
    for nm, L in res.items():
        L2 = [(b, r) for d, b, r in L if sel(d)]
        hit = sum(x in b for b, r in L2 for x in r)
        fail = [not any(x in b for x in r) for b, r in L2]
        fr = runs(fail); pr = runs([not f for f in fail])
        print(f'    {nm:15s} ek-ek {100*hit/(4*len(L2)):.1f}% | fail din {sum(fail):3d} | lagatar 2+ fail {sum(x>=2 for x in fr):2d} | lamba fail {max(fr)} | lambi pass {max(pr)}')
bach = lost = 0
for (d, a, r), (_, b, _) in zip(res['app'], res['H2 pakka andar']):
    x = any(v in a for v in r); y = any(v in b for v in r); bach += (not x) and y; lost += x and not y
print(f'\nH2 ne bachaye (app fail tha, niyam se pass): {bach} din | bigaade (app pass tha, niyam se fail): {lost} din')
