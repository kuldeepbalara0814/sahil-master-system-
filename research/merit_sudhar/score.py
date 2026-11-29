"""raw_*.jsonl se variants. Pehle se tay: A app, B har pattern type ki barabar awaaz, C item ka vote 1/jodi-ginti, D Naksha-Rashi bahar.
Tune = 2024-12..2026-08, Check = 2026-09..11. Mapdand: ek-ek result hit % banaam k% (random), SE ke saath."""
import json, glob, random, math, csv, datetime as dt
# PEHLE SE TAY (natija dekhne se pehle): mukhya paimana = 30 jodi me ek-ek result hit, Tune hisse me; baaki sab sirf jaankari.
# D = app jaisa hi (vote, fir chhota number) par naksha2 bahar. E = seedhi tulna: sabse haal me aayi 30 jodi.
_R = list(csv.DictReader(open('../sms/data/results.csv')))
_PREV = {}
_seen = []
for r in _R:
    _PREV[r['date']] = list(_seen)
    _seen += [int(r[k]) for k in ('fd', 'gb', 'gl', 'ds')]


def recency(day):
    out = []
    for n in reversed(_PREV[day]):
        if n not in out:
            out.append(n)
    return out + [n for n in range(100) if n not in set(out)]
from collections import defaultdict

days = sorted((json.loads(l) for f in glob.glob('raw_*.jsonl') for l in open(f)), key=lambda x: x['d'])
LADDER = (10, 15, 20, 25)


def full_order(score, rng):
    keys = {n: (score.get(n, 0.0), rng.random()) for n in range(100)}
    return sorted(range(100), key=lambda n: (-keys[n][0], keys[n][1]))


def orders(day):
    rng = random.Random('merit-' + day['d'])
    items, dost, bk = day['items'], {int(k): v for k, v in day['dost'].items()}, set(day['baar'])
    # A: app ka asli kram (jo vote me nahi wo ankon ke kram se aakhir me - app jaisa)
    a = day['app'] + [n for n in range(100) if n not in set(day['app'])]
    # B: har type (naksha, naksha2, family, copy, dana, steps, dost, baar) ko barabar awaaz
    types = defaultdict(list)
    for k, nums in items:
        types[k].append(nums)
    sb = defaultdict(float)
    for k, lst in types.items():
        for nums in lst:
            for n in nums:
                sb[n] += 1 / len(lst)
    mx = max(dost.values()) if dost else 1
    for n, c in dost.items():
        sb[n] += c / mx
    for n in bk:
        sb[n] += 1
    # C: item ka vote = 1 / uski jodi ginti
    sc = defaultdict(float)
    for k, nums in items:
        for n in nums:
            sc[n] += 1 / len(nums)
    for n, c in dost.items():
        sc[n] += c / 12
    for n in bk:
        sc[n] += 2 / 12
    # D: app jaisa par naksha2 bahar
    sd = defaultdict(float)
    for k, nums in items:
        if k != 'naksha2':
            for n in nums:
                sd[n] += 1
    for n, c in dost.items():
        sd[n] += c
    for n in bk:
        sd[n] += 2
    od = sorted((n for n in range(100) if sd.get(n, 0) > 0), key=lambda n: (-(sd[n] + 0), -(sd[n] - (2 if n in bk else 0)), n))
    od += [n for n in range(100) if n not in set(od)]
    sg = defaultdict(float)
    for k, nums in items:
        if k not in ('naksha2', 'family'):
            for n in nums:
                sg[n] += 1
    for n, c in dost.items():
        sg[n] += c
    for n in bk:
        sg[n] += 2
    og = sorted((n for n in range(100) if sg.get(n, 0) > 0), key=lambda n: (-sg[n], -(sg[n] - (2 if n in bk else 0)), n))
    og += [n for n in range(100) if n not in set(og)]
    return {'G rashi+family bahar': og, 'A app': a, 'B barabar awaaz': full_order(sb, rng), 'C kam jodi = zyada': full_order(sc, rng), 'D rashi bahar': od, 'E haal wali 30': recency(day['d']),
            'R random': random.Random('sahil-' + day['d']).sample(range(100), 100)}


def money(basket, res):
    k, spent, net = len(basket), 0, 0
    mult = 95                         # user (29 Nov): 95 guna hi milta hai
    for g, st in enumerate(LADDER):
        spent += st * k
        if res[g] in basket:
            return spent, st * mult - spent
    return spent, -spent


O = [(d, orders(d)) for d in days]
periods = {'Tune (Dec24-Aug26)': lambda d: d < '2026-09', 'Check (Sep-Nov26)': lambda d: d >= '2026-09'}
print('din', len(days), days[0]['d'], '->', days[-1]['d'], '| scan galti', sum(d['err'] for d in days))
print('vote wali alag jodi/din (ausat):', round(sum(len(d['app']) for d in days) / len(days), 1))
cnt = defaultdict(int)
for d in days:
    for k, _ in d['items']:
        cnt[k] += 1
print('ausat item/din:', {k: round(v / len(days), 1) for k, v in cnt.items()})
for pname, sel in periods.items():
    P = [(d, o) for d, o in O if sel(d['d'])]
    print(f'\n===== {pname}: {len(P)} din, {4*len(P)} result')
    for k in (24, 30, 40):
        se = 100 * math.sqrt(k / 100 * (1 - k / 100) / (4 * len(P)))
        print(f'-- tokri {k} jodi | random ek-ek {k}% (+/- {2*se:.1f} aam), pass din {100*(1-(1-k/100)**4):.1f}% | barabar-paisa ke liye ek-ek {100*k/95:.1f}% chahiye')
        for name in P[0][1]:
            h = ph = sp = net = 0
            for d, o in P:
                b = set(o[name][:k]); n = sum(x in b for x in d['res']); h += n; ph += n > 0
                s, m = money(b, d['res']); sp += s; net += m
            rate = 100 * h / (4 * len(P))
            print(f'   {name:20s} ek-ek {rate:5.1f}%  z {((rate-k)/se):+.1f} | pass din {100*ph/len(P):5.1f}% | paisa ROI {100*net/sp:+.1f}%')
# result kis jagah (decile) - score me jankari hai ya nahi
print('\nresult kis daswe hisse me (har hissa 10% hona chahiye agar score bekaar):')
for name in ('A app', 'B barabar awaaz', 'C kam jodi = zyada', 'D rashi bahar', 'E haal wali 30'):
    b = [0] * 10
    for d, o in O:
        pos = {n: i for i, n in enumerate(o[name])}
        for x in d['res']:
            b[pos[x] // 10] += 1
    t = sum(b)
    print(f'   {name:20s}', ' '.join(f'{100*v/t:4.1f}' for v in b))

print('\n30 jodi, har tareeka banaam A (ek hi dino par jodi-war farak; +/- do SE):')
for pname, sel in periods.items():
    P = [(d, o) for d, o in O if sel(d['d'])]
    print(' ', pname)
    for name in ('B barabar awaaz', 'C kam jodi = zyada', 'D rashi bahar', 'E haal wali 30', 'R random'):
        diff = []
        for d, o in P:
            a, b = set(o['A app'][:30]), set(o[name][:30])
            diff.append(sum(x in b for x in d['res']) - sum(x in a for x in d['res']))
        m = sum(diff) / len(diff); se = (sum((x - m) ** 2 for x in diff) / (len(diff) - 1) / len(diff)) ** 0.5
        print(f'    {name:20s} {100*m/4:+.1f} point (+/- {200*se/4:.1f})')
print('\nasli result ki ausat jagah (49.5 = bilkul random; chhoti = achhi):')
for name in ('A app', 'B barabar awaaz', 'C kam jodi = zyada', 'D rashi bahar', 'E haal wali 30'):
    for pname, sel in periods.items():
        v = [o[name].index(x) for d, o in O if sel(d['d']) for x in d['res']]
        print(f'   {name:20s} {pname:20s} {sum(v)/len(v):.2f} (+/- {2*28.9/len(v)**0.5:.2f})')

print('\nHAR PATTERN AKELA: uski di hui jodi me asli result kitni baar (guna 1.00 = random jaisa; +/- do SE):')
NAMES = {'naksha': 'Naksha', 'naksha2': 'Naksha-Rashi 2b', 'family': 'Family', 'copy': 'Jodi-Copy', 'dana': 'Dana-Farak', 'steps': 'Puzzle-Steps 007', 'dost': 'Dost', 'baar': 'Baar'}
for key, nm in NAMES.items():
    for pname, sel in periods.items():
        h = e = v = cnt = nd = 0.0
        for d, _ in O:
            if not sel(d['d']):
                continue
            if key == 'dost':
                S = {int(x) for x in d['dost']}
            elif key == 'baar':
                S = set(d['baar'])
            else:
                S = {n for k, nums in d['items'] if k == key for n in nums}
            if not S:
                continue
            p = len(S) / 100
            h += sum(x in S for x in d['res']); e += 4 * p; v += 4 * p * (1 - p); cnt += len(S); nd += 1
        if e:
            print(f'   {nm:18s} {pname:20s} din {int(nd):3d} | ausat {cnt/nd:5.1f} jodi | {h/e:.3f} guna (+/- {2*v**0.5/e:.3f})')
