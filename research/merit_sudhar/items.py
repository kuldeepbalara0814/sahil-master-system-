"""Har din D (sirf D se pehle ka data): rank wale har pattern item ki pehchan + game-wise jodi. cwd = repo."""
import sys, json, datetime as dt
sys.path.insert(0, '.')
from lab import data, scanner

rows = data.load()
START, END = dt.date(2024, 12, 1), dt.date(2026, 11, 28)
w, n = int(sys.argv[1]), int(sys.argv[2])
days = [i for i, r in enumerate(rows) if START <= r[0] <= END]
KEYS = ('naksha', 'naksha2', 'family', 'copy', 'dana', 'steps')
with open(f'../merit2/items_{w}.jsonl', 'w') as out:
    for i in days[w::n]:
        d, v, _ = rows[i]
        past = rows[:i]
        rep = scanner.run(past)
        items = []
        for p in rep['patterns']:
            if p.get('key') not in KEYS:
                continue
            for it in p.get('items', []):
                if it.get('targets'):
                    items.append({'k': p['key'], 'id': it['id'], 'st': it.get('strength'), 'steps': it.get('steps'), 'z': it.get('z'), 'rank': it.get('rank'),
                                  'end': it.get('end'), 'tdate': (it.get('target') or {}).get('date'),
                                  't': [[t['game'], sorted({int(x) for x in t['numbers']})] for t in it['targets']]})
        out.write(json.dumps({'d': d.isoformat(), 'res': v, 'items': items, 'err': len(rep['errors'])}) + '\n')
        out.flush()
print('worker', w, 'poora')
