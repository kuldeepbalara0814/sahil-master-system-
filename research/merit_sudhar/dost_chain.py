import sys, os, json, random, math, datetime as dt
os.chdir('sms95'); sys.path.insert(0,'.')
from lab import data, friends
rows=data.load(); N=len(rows)
pal=lambda v:v%10*10+v//10
def dost_of(fr,x): 
    return {per:[f['n'] for f in friends.top_friends(fr.cnt[per],x,3)] for per in ('poora','last3m','month')}
def chain(S,i):
    act=None
    for d in (i,i+1):
        for g,v in enumerate(rows[d][1]):
            if v in S: act=(d,g,v); break
        if act: break
    if not act: return None
    a,g,v=act
    win=rows[a][1][g+1:]+rows[a+1][1]
    came={v,pal(v)}
    extra=sum(x in S for x in rows[a][1][g+1:]); d=a+1
    while d<N and any(x in S for x in rows[d][1]):
        extra+=sum(x in S for x in rows[d][1]); d+=1
    pend=S-came-{q for w in rows[i:a] for q in w[1]}
    return dict(ok=any(x in S for x in win), extra=extra, win=win, pend=pend, came=S&came)
START=next(i for i,r in enumerate(rows) if r[0]>=dt.date(2024,12,1))
six=dt.date(2026,5,29)
rec=[]; rng=random.Random(7)
for i in range(START,N-2):
    fr=friends.Friends(rows[:i])
    for g,x in enumerate(rows[i-1][1]):
        ds=dost_of(fr,x)
        base={n for l in ds.values() for n in l}; base|={pal(n) for n in base}
        for name,S in (('bina mukhiya',base-{x,pal(x)}),('mukhiya samet',base|{x,pal(x)})):
            r=chain(S,i)
            rnd=[]
            pool=[n for n in range(100) if name=='mukhiya samet' or n not in (x,pal(x))]
            for _ in range(30):
                q=chain(set(rng.sample(pool,len(S))),i)
                if q: rnd.append(q)
            rec.append((rows[i][0],name,len(S),r,rnd))
def hitrate(items,key):
    h=e=0
    for q in items:
        s=q[key]
        h+=sum(v in s for v in q['win']); e+=len(s)*len(q['win'])/100
    return h/e if e else float('nan')
out=[]
for label,since in (('6 mahine',six),('2 saal',dt.date(2024,12,1))):
    for name in ('bina mukhiya','mukhiya samet'):
        R=[r for r in rec if r[1]==name and r[0]>=since]
        A=[r[3] for r in R if r[3]]; B=[q for r in R for q in r[4]]
        p=sum(a['ok'] for a in A)/len(A); pr=sum(q['ok'] for q in B)/len(B); se=math.sqrt(pr*(1-pr)/len(A))
        dist=lambda L:' / '.join(f"{100*sum(min(q['extra'],4)==k for q in L)/len(L):.0f}" for k in range(5))
        row=dict(daur=label,set=name,signal=len(R),active=len(A),size=sum(r[2] for r in R)/len(R),pass_=100*p,rand=100*pr,se2=200*se,
                 dist=dist(A),rdist=dist(B),pend=hitrate(A,'pend'),rpend=hitrate(B,'pend'))
        out.append(row)
        print(f"{label:9s} {name:14s} mauke {row['signal']} active {row['active']} set {row['size']:.1f} | PASS {row['pass_']:.1f}% banaam random {row['rand']:.1f}% (+/-{row['se2']:.1f}) | aur kitne 0/1/2/3/4+: {row['dist']} (random {row['rdist']}) | jo nahi aaye guna {row['pend']:.3f} (random {row['rpend']:.3f})")
json.dump(out,open('../merit2/dost_chain.json','w'))
