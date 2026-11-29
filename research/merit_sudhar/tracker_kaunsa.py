"""Tracker kitni baar dekhe (roz / hafta / mahina) aur kitna peeche (30/90/182 din)? Walk-forward, aage ka data nahi.
(1) Har baar pichle daur me sabse achhi tokri chuno aur agle daur tak wahi. (2) Girawat pakadne wala alarm kitni baar bajta hai. cwd = repo."""
import sys, random, datetime as dt
sys.path.insert(0, '.')
sys.path.insert(0, 'scripts')
from lab import data
import hafta_jaanch as h

rows = data.load()
S = h.computed(rows, rows[0][0])
names = list(S)
S['random (jaanch ke liye)'] = [(d, set(random.Random(f'x{d}').sample(range(100), 30)), v) for d, _, v in S[names[0]]]
n = len(S[names[0]])
hit = {k: [sum(x in b for x in v) for _, b, v in S[k]] for k in S}
exp = {k: [4 * len(b) / 100 for _, b, v in S[k]] for k in S}
PER = {'roz': lambda d: d, 'har hafta': lambda d: d.isocalendar()[:2], 'har mahina': lambda d: (d.year, d.month)}


def total(H, E):
    return sum(H) / sum(E)


print('din', n, S[names[0]][0][0], '->', S[names[0]][-1][0])
START = 182
print('\nHAMESHA EK HI TOKRI (guna 1.00 = random):')
for k in S:
    print(f'  {k:26s} {total(hit[k][START:], exp[k][START:]):.3f}')
cands = names + ['random (jaanch ke liye)']
print('\nTRACKER JO KAHE WAHI KHELO (4 me se sabse achhi: ' + ', '.join(cands) + ')')
for look in (30, 90, 182, 365):
    for pname, key in PER.items():
        H = E = 0.0; pick = None; last = None; sw = 0
        for i in range(365, n):
            d = S[names[0]][i][0]
            if key(d) != last:
                last = key(d)
                new = max(cands, key=lambda k: sum(hit[k][i-look:i]) / sum(exp[k][i-look:i]))
                sw += pick is not None and new != pick; pick = new
            H += hit[pick][i]; E += exp[pick][i]
        print(f'  pichle {look:3d} din dekho, {pname:10s} badlo: guna {H/E:.3f} | saal me {sw/((n-365)/353):4.1f} baar badla')
print(f'  tulna: hamesha haal wali (usi daur me)           : guna {total(hit[names[0]][365:], exp[names[0]][365:]):.3f}')

print('\nGIRAWAT ALARM (8 hafte banaam pichla saal, 2.5 SE): saal me kitni baar NAYA alarm')
rng = random.Random(1)
fake = [(d, set(rng.sample(range(100), 30)), [rng.randrange(100) for _ in range(4)]) for d, _, _ in S[names[0]]]
for lbl, items in (('haal wali (asli)', S[names[0]]), ('bilkul random (yaani sab jhootha)', fake)):
    for pname, key in PER.items():
        last = None; on = False; cnt = 0
        for i in range(500, n):
            d = items[i][0]
            if key(d) == last:
                continue
            last = key(d)
            sub = items[max(0, i - 500):i]
            a, sa = h.guna(h.window(sub, sub[-1][0], h.NAYE_DIN))
            b, sb = h.guna(h.window(sub, sub[-1][0] - dt.timedelta(days=h.NAYE_DIN), h.PURANE_DIN))
            flag = abs(a - b) / (sa ** 2 + sb ** 2) ** 0.5 >= h.ALARM_Z
            cnt += flag and not on; on = flag
        print(f'  {lbl:34s} {pname:10s}: {cnt/((n-500)/353):.2f}')
