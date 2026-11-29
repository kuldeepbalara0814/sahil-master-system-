import json,glob,random,csv
days=sorted((json.loads(l) for f in glob.glob('raw_*.jsonl') for l in open(f)),key=lambda x:x['d'])
R=list(csv.DictReader(open('../sms/data/results.csv'))); prev={}; seen=[]
for r in R:
    prev[r['date']]=list(seen); seen+=[int(r[k]) for k in ('fd','gb','gl','ds')]
def recent(d):
    o=[]
    for n in reversed(prev[d]):
        if n not in o: o.append(n)
        if len(o)==30: return o
def runs(flags):
    out=[];c=0
    for f in flags:
        if f: c+=1
        elif c: out.append(c); c=0
    if c: out.append(c)
    return out
def show(nm,flags):
    r=runs(flags)
    print(f'{nm:14s} fail din {sum(flags):3d}/{len(flags)} | akela fail {sum(x==1 for x in r):3d} | lagatar 2 din {sum(x==2 for x in r):2d} | 3 din {sum(x==3 for x in r):2d} | 4+ din {sum(x>=4 for x in r):2d} | sabse lamba {max(r)}')
for nm,fn in (('app 30 jodi',lambda x:set(x['app'][:30])),('haal wali 30',lambda x:set(recent(x['d']))),('random 30',lambda x:set(random.Random('sahil-'+x['d']).sample(range(100),30)))):
    show(nm,[not any(v in fn(x) for v in x['res']) for x in days])
# kismat se kya umeed (pass 76%)
sim=[];rng=random.Random(7)
for _ in range(4000):
    r=runs([rng.random()<0.7**4 for _ in range(len(days))]); sim.append((sum(x==1 for x in r),sum(x==2 for x in r),sum(x==3 for x in r),sum(x>=4 for x in r),max(r)))
m=[sum(s[i] for s in sim)/len(sim) for i in range(5)]
print('sirf kismat  : akela %.0f | 2 din %.0f | 3 din %.1f | 4+ %.1f | sabse lamba ausat %.1f'%tuple(m))
for k,st in enumerate((10,15,20,25)):
    cost=30*sum((10,15,20,25)[:k+1]); print(f'  hit {("FD","GB","GL","DS")[k]}: laga {cost}, mila {95*st}, bacha {95*st-cost:+d}')
print('  poora fail din: -', 30*70)

print('\n--- lagatar PASS ---')
def pshow(nm,fail):
    r=runs([not f for f in fail])
    print(f'{nm:14s} pass din {sum(r)} | pass ki ladi {len(r)} | ausat {sum(r)/len(r):.1f} din | 7+ din wali {sum(x>=7 for x in r)} | sabse lambi {max(r)}')
for nm,fn in (('app 30 jodi',lambda x:set(x['app'][:30])),('haal wali 30',lambda x:set(recent(x['d']))),('random 30',lambda x:set(random.Random('sahil-'+x['d']).sample(range(100),30)))):
    pshow(nm,[not any(v in fn(x) for v in x['res']) for x in days])
s=[runs([rng.random()>=0.7**4 for _ in range(len(days))]) for _ in range(4000)]
print('sirf kismat: ausat ladi %.1f | 7+ wali %.0f | sabse lambi ausat %.0f'%(sum(sum(r)/len(r) for r in s)/4000, sum(sum(x>=7 for x in r) for r in s)/4000, sum(max(r) for r in s)/4000))
