"""User: sirf GB+GL khele, FD aur DS chhode to farak? 30 jodi, har jodi par stake, hit par us din ruk, 95 guna."""
import json, glob, random, csv
exec(open('streak.py').read().split("def show")[0])
G = ('FD', 'GB', 'GL', 'DS')
B = {'app': lambda x: set(x['app'][:30]), 'haal wali': lambda x: set(recent(x['d'])), 'random': lambda x: set(random.Random('sahil-' + x['d']).sample(range(100), 30))}
PER = (('Dec24-Aug26', lambda d: d < '2026-09'), ('Sep-Nov26', lambda d: d >= '2026-09'))
print('HAR GAME alag hit % (30 jodi; random 30.0; barabar paisa 31.6)')
for pn, sel in PER:
    D = [x for x in days if sel(x['d'])]
    se = 200 * (0.3 * 0.7 / len(D)) ** 0.5
    for nm, f in B.items():
        print(f'  {pn} {nm:10s}', ' | '.join(f'{g} {100*sum(x["res"][i] in f(x) for x in D)/len(D):.1f}' for i, g in enumerate(G)), f'| jhool +/-{se:.1f}')
print('\nKHELNE KE TARIKE (har jodi stake)')
PLANS = (('chaaron 10/15/20/25', ((0, 10), (1, 15), (2, 20), (3, 25))), ('sirf GB,GL 10/15', ((1, 10), (2, 15))), ('sirf GB,GL 15/20', ((1, 15), (2, 20))), ('sirf FD,DS 10/15 (tulna)', ((0, 10), (3, 15))))
for pn, sel in PER:
    D = [x for x in days if sel(x['d'])]
    print(' ', pn, len(D), 'din')
    for nm, f in B.items():
        for pl, steps in PLANS:
            sp = net = 0; fail = []; low = run = 0
            for x in D:
                b = f(x); s = 0; got = None
                for g, st in steps:
                    s += st * 30
                    if x['res'][g] in b: got = st * 95; break
                day = (got or 0) - s; sp += s; net += day; fail.append(got is None); run += day; low = min(low, run)
            fr = runs(fail); pr = runs([not v for v in fail])
            print(f'    {nm:10s} {pl:26s} pass {100*(1-sum(fail)/len(D)):4.1f}% | lambi pass {max(pr, default=0):2d} | lambi fail {max(fr, default=0)} | 2+fail {sum(v >= 2 for v in fr):2d} | ek fail din -{30*sum(s for _, s in steps)} | laga {sp} | net {net:+d} ({100*net/sp:+.1f}%) | sabse gehra gaddha {low}')
