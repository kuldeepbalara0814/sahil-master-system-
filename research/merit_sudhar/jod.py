"""Game ke saare 15 jod: stake kram se 10/15/20/25, hit par ruk, 95 guna. Haal wali, murda (13 saal) aur app 30 (2 saal cache)."""
import sys, json, glob, itertools
sys.path.insert(0, '../sms95'); sys.path.insert(0, '../sms95/scripts')
from lab import data
import hafta_jaanch as h
rows = data.load(); S = h.computed(rows, rows[0][0])
G = ('FD', 'GB', 'GL', 'DS')
A = []
for l in sorted((json.loads(l) for f in glob.glob('raw_*.jsonl') for l in open(f)), key=lambda x: x['d']):
    A.append((l['d'], set(l['app'][:30]), l['res']))
SETS = {'haal wali 30': [(d.isoformat(), b, v) for d, b, v in S['haal wali 30']], 'murda': [(d.isoformat(), b, v) for d, b, v in S['murda (3 din, palat)']], 'app 30': A}


def play(D, games, lo, hi='9999'):
    sp = net = f = run = mx = two = n = 0
    for d, b, v in D:
        if not lo <= d < hi: continue
        n += 1; s = got = 0
        for g, st in zip(games, (10, 15, 20, 25)):
            s += st * len(b)
            if v[g] in b: got = 95 * st; break
        sp += s; net += got - s
        if got: run = 0
        else: f += 1; run += 1; mx = max(mx, run); two += run == 2
    return 100 * net / sp, 100 * (1 - f / n), two, mx


combos = [c for k in (4, 3, 2, 1) for c in itertools.combinations(range(4), k)]
for name, D in SETS.items():
    P = (('13 saal', '2013', '9999'), ('1 saal', '2025-11-29', '9999'), ('6 mah', '2026-05-29', '9999')) if name != 'app 30' else (('2 saal', '2024', '9999'), ('1 saal', '2025-11-29', '9999'), ('6 mah', '2026-05-29', '9999'))
    print(f'\n{name}: ROI% ({" | ".join(p[0] for p in P)}) | pass% | 2+ fail baar | lamba fail (pehle daur ke)')
    for c in combos:
        r = [play(D, c, lo, hi) for _, lo, hi in P]
        print(f'  {"+".join(G[i] for i in c):12s} ' + ' '.join(f'{x[0]:+6.1f}' for x in r) + f' | {r[0][1]:4.1f} | {r[0][2]:4d} | {r[0][3]}' + ('   <- teeno daur plus' if all(x[0] > 0 for x in r) else ''))
