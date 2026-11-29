"""Chhua nahi gaya data (Dec 2024 se PEHLE): haal wali 30 (sirf pichle result) har game par, aur chaaron banaam GB+GL. Aur saal-war."""
import csv, datetime as dt
from collections import defaultdict
R = list(csv.DictReader(open('../sms/data/results.csv')))
seen = []; Y = defaultdict(lambda: {'n': 0, 'h': [0, 0, 0, 0], 'a': [0, 0], 'g': [0, 0]})
for r in R:
    res = [int(r[k]) for k in ('fd', 'gb', 'gl', 'ds')]
    b = []
    for n in reversed(seen):
        if n not in b:
            b.append(n)
            if len(b) == 30: break
    if len(b) == 30:
        y = r['date'][:4] if r['date'] < '2024-12' else None
        if y:
            for key in (y, 'KUL purana'):
                X = Y[key]; X['n'] += 1
                for i in range(4): X['h'][i] += res[i] in set(b)
                for plan, acc in ((((0, 10), (1, 15), (2, 20), (3, 25)), 'a'), (((1, 10), (2, 15)), 'g')):
                    s = 0; got = 0
                    for g, st in plan:
                        s += 30 * st
                        if res[g] in b: got = 95 * st; break
                    X[acc][0] += s; X[acc][1] += got - s
    seen += res
print(f'{"saal":11s} din |  FD    GB    GL    DS   | sab milake (random 30.0) | chaaron ROI | GB+GL ROI')
for k in sorted(Y):
    X = Y[k]; n = X['n']
    print(f'{k:11s} {n:4d} | ' + '  '.join(f'{100*h/n:4.1f}' for h in X['h']) + f' | {100*sum(X["h"])/(4*n):.2f}% +/-{200*(0.21/(4*n))**0.5:.2f} | {100*X["a"][1]/X["a"][0]:+.1f}% | {100*X["g"][1]/X["g"][0]:+.1f}%')
