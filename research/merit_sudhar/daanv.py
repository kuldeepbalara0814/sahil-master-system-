import json, glob, csv, random
raw={}
for f in glob.glob('merit2/raw_*.jsonl'):
    for l in open(f): x=json.loads(l); raw[x['d']]=x
rows=list(csv.DictReader(open('sms95/data/results.csv')))
haal={}; last={}; t=0
for r in rows:
    if r['date'] in raw: haal[r['date']]=sorted(last,key=last.get,reverse=True)[:30]
    for k in ('fd','gb','gl','ds'): t+=1; last[int(r[k])]=t
days=sorted(raw)
def st(a,b,c,na,nb,nc): return [a]*na+[b]*nb+[c]*nc
PLAN={'ABHI 10/15/20/25 (30)':[[s]*30 for s in (10,15,20,25)],
 'A 15/10/5 dheere (30)':[st(15*m,10*m,5*m,15,7,8) for m in (1,1.5,2,2.5)],
 'B low par bhi na ghate (30)':[st(3*k,2*k,k,15,7,8) for k in (5,12,41,139)],
 'C 20 jodi 15/10/5':[st(3*k,2*k,k,10,5,5) for k in (5,5,10,19)]}
def sim(plan,order):
    cum=0; low=0; peak=0; dd=0; spent=0; hit=0; run=mx=0; bal=15000; ruk=None
    for i,d in enumerate(days):
        basket=order(d); net=0; c=0; ok=False
        for g,res in enumerate(raw[d]['res']):
            s=plan[g]; c+=sum(s)
            if res in basket[:len(s)]:
                net=95*s[basket.index(res)]-c; ok=True; break
        if not ok: net=-c
        spent+=c; cum+=net; hit+=ok; run=0 if ok else run+1; mx=max(mx,run)
        peak=max(peak,cum); dd=max(dd,peak-cum); low=min(low,cum)
        if ruk is None:
            if bal<c: ruk=(i+1,d)
            else: bal+=net
    return dict(hit=hit,fail=len(days)-hit,mx=mx,spent=spent,net=cum,roi=100*cum/spent,dd=dd,low=low,ruk=ruk)
print('din',len(days),days[0],days[-1])
orders={'APP 30':lambda d:raw[d]['app'][:30],'HAAL WALI 30':lambda d:haal[d]}
for on,o in orders.items():
    print('\n==',on)
    for pn,p in PLAN.items():
        r=sim(p,o); print(f"{pn:30s} pass {r['hit']} fail {r['fail']} lamba {r['mx']} | laga {r['spent']:,.0f} net {r['net']:+,.0f} ({r['roi']:+.1f}%) | sabse badi girawat {r['dd']:,.0f} | 15k khatam: {r['ruk'] or 'nahi'}")
print('\n== RANDOM 30 (300 alag random, beech ka natija)')
for pn,p in PLAN.items():
    R=[]
    for s in range(300):
        rng=random.Random(s); b={d:rng.sample(range(100),30) for d in days}
        R.append(sim(p,lambda d:b[d]))
    med=lambda k: sorted(r[k] for r in R)[150]
    nets=sorted(r['net'] for r in R)
    print(f"{pn:30s} net beech {med('net'):+,.0f} ({med('roi'):+.1f}%) | 90% beech {nets[15]:+,.0f} se {nets[285]:+,.0f} | girawat {med('dd'):,.0f} | 15k khatam {sum(r['ruk'] is not None for r in R)/3:.0f}%")
