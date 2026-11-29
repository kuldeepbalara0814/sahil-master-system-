"""2 saal: roz sirf 3 mahine ki sheet me sabhi (15 family x 55 number) pattern; kitne zinda, kitne number, kitne aaye."""
import datetime as dt
from tarika2_step import FAMILIES, NUMBERS, load, sheet, plays
rows = load('../../data/results.csv')
days = [i for i, r in enumerate(rows) if r[0] >= dt.date(2024, 12, 1)]
alive_t = nums_t = hit = exp = none = all100 = 0
for i in days:
    play, res = rows[i]
    lines = sheet(rows[max(0, i - 100):i], play)
    fl = [[bool(set(v) & f) for _, v in lines] for f in FAMILIES]
    nl = [[bool(set(v) & m) for _, v in lines] for m in NUMBERS]
    alive = 0
    S = set()
    for a, f in enumerate(FAMILIES):
        for b, m in enumerate(NUMBERS):
            x, y = fl[a], nl[b]
            if not (x[-1] or y[-1]):
                st = [k for k in range(len(lines) - 1) if (x[k] and y[k + 1]) or (y[k] and x[k + 1])]
                alive += bool(st) and st[-1] - st[0] >= 2
                continue
            st, pl = plays(lines, f, m)
            alive += len(st) >= 2
            for _, s in pl:
                S |= s
    alive_t += alive
    nums_t += len(S)
    none += not S
    all100 += len(S) >= 90
    hit += sum(v in S for v in res)
    exp += 4 * len(S) / 100
n = len(days)
print(f'din {n} | roz zinda pattern ausat {alive_t / n:.0f} (825 me se) | roz khelne wale number ausat {nums_t / n:.1f} (100 me se) | 90+ number wale din {all100} | "kuch nahi" wale din {none}')
print(f'result list me aaya {hit} | itne number random se ummeed {exp:.0f} | guna {hit / exp:.3f}')
