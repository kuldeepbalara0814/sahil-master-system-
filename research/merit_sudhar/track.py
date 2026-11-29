"""Har pattern ke item ki parakh (items_*.jsonl). Paimana README G me pehle se likha: MAZBOOT = tune me guna-2SE>1 aur check me >1; KAMZOR = tune me guna+2SE<1."""
import json, glob, csv
from collections import defaultdict
days = sorted((json.loads(l) for f in glob.glob('items_*.jsonl') for l in open(f)), key=lambda x: x['d'])
G = ('FB', 'GB', 'GL', 'DS')
NM = {'naksha': 'Naksha', 'naksha2': 'Naksha-Rashi 2b', 'family': 'Family', 'copy': 'Jodi-Copy', 'dana': 'Dana-Farak', 'steps': 'Steps 007'}
bad = defaultdict(int)


def judge(item, res):
    """-> (seedha pass, seedha umeed, kahin bhi pass, kahin umeed, jodi)"""
    miss = 1.0; hit = False; union = set()
    per = defaultdict(set)
    for g, nums in item['t']:
        for gg in (G if g == 'ALL' else [x.strip().split()[0] for x in g.split(',')]):
            if gg not in G:
                bad['anjaan game ' + gg] += 1; continue
            per[gg] |= set(nums)
        union |= set(nums)
    for gg, s in per.items():
        miss *= 1 - len(s) / 100
        hit |= res[G.index(gg)] in s
    return hit, 1 - miss, any(v in union for v in res), 1 - (1 - len(union) / 100) ** 4, len(union)


def runs(flags):
    out, c = [], 0
    for f in flags:
        if f: c += 1
        elif c: out.append(c); c = 0
    if c: out.append(c)
    return out


def table(title, keyf):
    D = defaultdict(lambda: defaultdict(dict))            # group -> din -> [koi item pass, ...]
    S = defaultdict(lambda: {'T': [0, 0.0, 0.0, 0, 0.0, 0], 'C': [0, 0.0, 0.0, 0, 0.0, 0]})
    for day in days:
        part = 'T' if day['d'] < '2026-09' else 'C'
        for it in day['items']:
            k = keyf(it)
            if k is None: continue
            h, p, h2, p2, n = judge(it, day['res'])
            x = S[k][part]
            x[0] += h; x[1] += p; x[2] += p * (1 - p); x[3] += h2; x[4] += p2; x[5] += 1
            D[k][day['d']][0] = D[k][day['d']].get(0, False) or h2
    print(f'\n== {title}')
    print(f'{"group":34s} {"item-din":>8s} | Tune seedha guna (+/-) | kahin bhi | Check seedha | din | pass% | lambi pass | lambi fail | 2+fail baar | THAPPA')
    for k in sorted(S):
        t, c = S[k]['T'], S[k]['C']
        if t[1] < 3: continue
        g = t[0] / t[1]; se = t[2] ** 0.5 / t[1]; cg = c[0] / c[1] if c[1] else 0
        stamp = 'MAZBOOT' if g - 2 * se > 1 and cg > 1 else 'KAMZOR' if g + 2 * se < 1 else 'random jaisa'
        flags = [D[k][d][0] for d in sorted(D[k])]
        pr, fr = runs(flags), runs([not f for f in flags])
        print(f'{k:34s} {t[5]+c[5]:8d} | {g:.2f} (+/-{2*se:.2f}) | {t[3]/t[4]:.2f} | {cg:.2f} | {len(flags):3d} | {100*sum(flags)/len(flags):3.0f} | {max(pr, default=0):3d} | {max(fr, default=0):3d} | {sum(x >= 2 for x in fr):3d} | {stamp}')


print('din', len(days), '| scan galti', sum(d['err'] for d in days))
table('PATTERN', lambda i: NM[i['k']])
table('NAKSHA lambai', lambda i: f"Naksha {i['id'].split(':')[1]} line" if i['k'] == 'naksha' else None)
table('NAKSHA app ka thappa', lambda i: f"Naksha app-{i['st']}" if i['k'] == 'naksha' else None)
table('NAKSHA rank', lambda i: f"Naksha rank {'1-3' if i['rank'] <= 3 else '4-6' if i['rank'] <= 6 else '7+'}" if i['k'] == 'naksha' else None)
table('NAKSHA kitne jode (step)', lambda i: f"Naksha step {i['steps'] if i['steps'] < 5 else '5+'}" if i['k'] == 'naksha' else None)
table('RASHI 2b lambai', lambda i: f"2b {i['id'].split(':')[1]} line" if i['k'] == 'naksha2' else None)
table('RASHI 2b app ka thappa', lambda i: f"2b app-{i['st']}" if i['k'] == 'naksha2' else None)
table('FAMILY roop', lambda i: f"Family {i['id'].split(':')[2]}" if i['k'] == 'family' else None)
table('DANA kism', lambda i: f"Dana {i['id'].split(':')[1]}" if i['k'] == 'dana' else None)
table('STEPS box', lambda i: f"Steps {i['id'].split(':')[1]} box" if i['k'] == 'steps' else None)

print('\n== BUG JAANCH')
for day in days:
    seen = defaultdict(int)
    for it in day['items']:
        if it['tdate'] and it['tdate'] != day['d']: bad[it['k'] + ': target ki tarikh us din ki nahi'] += 1
        if it['end'] and it['end'] < day['d']: bad[it['k'] + ': khatam (end < aaj) fir bhi vote'] += 1
        if any(not n for _, n in it['t']): bad[it['k'] + ': khali jodi'] += 1
        seen[(it['k'], json.dumps(it['t']))] += 1
    for (k, _), c in seen.items():
        if c > 1: bad[k + ': hu-ba-hu dohra item (extra vote)'] += c - 1
    ids = [i['id'] for i in day['items']]
    bad['ek hi id do baar'] += len(ids) - len(set(ids))
for k, v in sorted(bad.items()):
    print(f'  {k}: {v}')
