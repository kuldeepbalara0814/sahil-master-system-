"""(1) Haal wali 30: pichle 6 mahine achhe the to AGLE 6 mahine / agla 1 mahina? (2) kaunse game khele."""
import csv
R = list(csv.DictReader(open('../sms/data/results.csv')))
seen = []; D = []
for r in R:
    res = [int(r[k]) for k in ('fd', 'gb', 'gl', 'ds')]
    b = []
    for n in reversed(seen):
        if n not in b:
            b.append(n)
            if len(b) == 30: break
    if len(b) == 30: D.append((r['date'], res, set(b)))
    seen += res
months = sorted({d[:7] for d, _, _ in D})
def rate(ms):
    s = set(ms); X = [(res, b) for d, res, b in D if d[:7] in s]
    return 100 * sum(x in b for res, b in X for x in res) / (4 * len(X))
for nxt, name in ((1, 'agla 1 mahina'), (6, 'agle 6 mahine')):
    P = []
    for i in range(6, len(months) - nxt + 1):
        P.append((rate(months[i-6:i]), rate(months[i:i+nxt])))
    for lbl, sel in (('pichle 6 mahine 31.6% se UPAR', [b for a, b in P if a >= 31.6]), ('pichle 6 mahine 31.6% se NEECHE', [b for a, b in P if a < 31.6])):
        print(f'{name:14s} | {lbl:32s}: {len(sel):3d} baar | aage ausat {sum(sel)/len(sel):.1f}% | aage bhi 31.6 se upar {100*sum(x >= 31.6 for x in sel)/len(sel):.0f}%')
    a = [p[0] for p in P]; b = [p[1] for p in P]; ma = sum(a)/len(a); mb = sum(b)/len(b)
    c = sum((x-ma)*(y-mb) for x, y in P) / (sum((x-ma)**2 for x in a) * sum((y-mb)**2 for y in b)) ** 0.5
    print(f'               rishta (pichla -> agla): {c:+.2f}  (+1 = bilkul chalta rehta, 0 = koi rishta nahi)')
G = ('FD', 'GB', 'GL', 'DS')
print('\nKAUNSE GAME (haal wali 30, 95 guna, hit par ruk)')
for pl, steps in (('chaaron', ((0,10),(1,15),(2,20),(3,25))), ('GB,GL,DS', ((1,10),(2,15),(3,20))), ('GB,GL', ((1,10),(2,15)))):
    for lbl, lo in (('13 saal', '2013'), ('1 saal', '2025-11-29'), ('6 mahine', '2026-05-29')):
        sp = net = fail = run = mx = two = n = 0
        for d, res, b in D:
            if d < lo: continue
            s = got = 0; n += 1
            for g, st in steps:
                s += 30*st
                if res[g] in b: got = 95*st; break
            sp += s; net += got - s
            if got: run = 0
            else:
                fail += 1; run += 1; mx = max(mx, run); two += run == 2
        print(f'  {pl:9s} {lbl:9s} pass {100*(1-fail/n):4.1f}% | 2+ fail {two:3d} baar | lamba fail {mx} | ek fail din -{30*sum(s for _, s in steps)} | ROI {100*net/sp:+.1f}%')
