"""Har din D: sirf D se pehle ka data -> scan -> rank ke KACCHE vote (item wise) + dost + baar. Variants baad me score.py se.
cwd = repo. Chalana: python collect.py <worker> <workers>"""
import sys, json, datetime as dt
sys.path.insert(0, '.')
from lab import data, scanner, rank, baar, friends

rows = data.load()
START, END = dt.date(2024, 12, 1), dt.date(2026, 11, 28)
w, n = int(sys.argv[1]), int(sys.argv[2])
days = [i for i, r in enumerate(rows) if START <= r[0] <= END]
out = open(f'../merit2/raw_{w}.jsonl', 'a')
done = {json.loads(l)['d'] for l in open(f'../merit2/raw_{w}.jsonl')}
for i in days[w::n]:
    d, v, _ = rows[i]
    if d.isoformat() in done:
        continue
    past = rows[:i]
    assert past[-1][0] < d and data.play_date(past) == d
    rep = scanner.run(past)
    items = []
    for p in rep['patterns']:
        if p.get('key') not in [k for k, _ in rank.GROUPS]:
            continue
        for it in p.get('items', []):
            nums = sorted({int(x) for t in it.get('targets') or [] for x in t['numbers']})
            if nums:
                items.append([p['key'], nums])
    dost = {int(k): len(l) for k, l in rank.dost_labels(past).items()}
    tk = sorted(set(baar.tokri(past, d.weekday(), asof=d)['numbers']))
    allr = next(g for g in rank.build(rep, past)['groups'] if g['key'] == 'all')['lists']['ALL']
    out.write(json.dumps({'d': d.isoformat(), 'res': v, 'items': items, 'dost': dost, 'baar': tk,
                          'app': [r['n'] for r in allr], 'err': len(rep['errors'])}) + '\n')
    out.flush()
print('worker', w, 'poora')
