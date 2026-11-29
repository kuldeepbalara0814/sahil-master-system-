import sys, json, glob, math, datetime as dt
sys.path.insert(0,'sms95')  # scratchpad ki raw files chahiye
from lab import data, rank
rows=data.load('sms95/data/results.csv') if 'path' in data.load.__code__.co_varnames else None
import os
if rows is None:
    os.chdir('sms95'); rows=data.load(); os.chdir('..')
idx={r[0].isoformat():i for i,r in enumerate(rows)}
raw={}; it={}
for f in glob.glob('merit2/raw_*.jsonl'):
    for l in open(f): x=json.loads(l); raw[x['d']]=x
for f in glob.glob('merit2/items_*.jsonl'):
    for l in open(f): x=json.loads(l); it[x['d']]=x
res={}; match=0
for d in sorted(raw):
    x=raw[d]; past=rows[:idx[d]]
    dost={n:len(set(l)) for n,l in rank.dost_labels(past).items()}
    bk=set(x['baar'])
    def order(use_baar,dedupe):
        votes={}; seen=set(); v=lambda n: votes.get(n,0)
        for item in it[d]['items']:
            sig=(item['k'],tuple(sorted((g,tuple(ns)) for g,ns in item['t'])))
            if dedupe and sig in seen: continue
            seen.add(sig)
            for n in {n for g,ns in item['t'] for n in ns}: votes[n]=v(n)+1
        for n,c in dost.items(): votes[n]=v(n)+c
        score={n:c+(2 if use_baar and n in bk else 0) for n,c in votes.items()}
        o=sorted(votes,key=lambda n:(-score[n],-votes[n],n))
        return o+[n for n in range(100) if n not in votes]
    V={'A app':order(1,0),'P baar hata':order(0,0),'Q dohre ek baar':order(1,1),'R dono':order(0,1)}
    match+=set(V['A app'][:30])==set(x['app'][:30])
    res[d]=(x['res'],{k:set(o[:30]) for k,o in V.items()})
print('din',len(res),'| A = asli app 30 wale din:',match)
for pname,sel in (('Dec24-Aug26',lambda d:d<'2026-09'),('Sep-Nov26',lambda d:d>='2026-09')):
    P=[res[d] for d in sorted(res) if sel(d)]
    print(pname,len(P),'din')
    for k in P[0][1]:
        hits=[sum(v in b[k] for v in r) for r,b in P]
        diff=[h-sum(v in b['A app'] for v in r) for h,(r,b) in zip(hits,P)]
        m=sum(diff)/len(diff); se=(sum((a-m)**2 for a in diff)/(len(diff)-1)/len(diff))**.5
        fail=run=mx=0
        for h in hits:
            run=run+1 if h==0 else 0; mx=max(mx,run); fail+=h==0
        badli=sum(30-len(b[k]&b['A app']) for r,b in P)/len(P)
        print(f'  {k:16s} hit {100*sum(hits)/(4*len(P)):.2f}% | A se farak {100*m/4:+.2f} (+/-{200*se/4:.2f}) | fail din {fail}, lamba {mx} | badli jodi/din {badli:.1f}')
