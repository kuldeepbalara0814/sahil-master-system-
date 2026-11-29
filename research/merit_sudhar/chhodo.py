"""3 game khelo: (a) FD/GB/GL/DS me se ek hamesha chhodo, (b) pichle 182 din me jo game sabse kamzor tha use aaj chhodo (aage ka data nahi). Stake 10/15/20, hit par ruk, 95 guna."""
import json, glob, random, csv
exec(open('streak.py').read().split("def show")[0])
G = ('FD', 'GB', 'GL', 'DS')
H = []
seen = []
for r in R:
    res = [int(r[k]) for k in ('fd', 'gb', 'gl', 'ds')]
    b = []
    for n in reversed(seen):
        if n not in b:
            b.append(n)
            if len(b) == 30: break
    if len(b) == 30: H.append((r['date'], res, set(b)))
    seen += res
A = [(x['d'], x['res'], set(x['app'][:30])) for x in days]


def play(D, chooser, lo):
    sp = net = fail = run = mx = two = n = 0
    for i, (d, res, b) in enumerate(D):
        if d < lo or i < 182: continue
        games = chooser(D, i)
        s = got = 0; n += 1
        for g, st in zip(games, (10, 15, 20, 25)):
            s += 30 * st
            if res[g] in b: got = 95 * st; break
        sp += s; net += got - s
        if got: run = 0
        else:
            fail += 1; run += 1; mx = max(mx, run); two += run == 2
    return f'pass {100*(1-fail/n):4.1f}% | 2+ fail {two:3d} | lamba fail {mx} | ROI {100*net/sp:+5.1f}% | din {n}'


def weakest(D, i):
    h = [sum(res[g] in b for _, res, b in D[i-182:i]) for g in range(4)]
    return [g for g in range(4) if g != h.index(min(h))]


PLANS = [('chaaron', lambda D, i: [0, 1, 2, 3])] + [(f'{G[k]} chhod ke', lambda D, i, k=k: [g for g in range(4) if g != k]) for k in range(4)] + [('kamzor chhod ke', weakest)]
for title, D, periods in (('HAAL WALI 30', H, (('13 saal', '2013'), ('1 saal', '2025-11-29'), ('6 mahine', '2026-05-29'))),
                          ('APP 30 (2 saal ka cache; pehle 182 din sirf seekhne ko)', A, (('Jun25-Nov26', '2025-06'), ('6 mahine', '2026-05-29')))):
    print('\n' + title)
    for lbl, lo in periods:
        for nm, f in PLANS:
            print(f'  {lbl:12s} {nm:16s} ' + play(D, f, lo))
