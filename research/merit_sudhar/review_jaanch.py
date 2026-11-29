import csv, random, math, collections
rows=[]
for r in csv.DictReader(open('sms95/data/results.csv')):
    rows.append((r['date'],[int(r[k]) if r[k].strip().isdigit() else None for k in ('fd','gb','gl','ds')]))
print('din',len(rows),rows[0][0],rows[-1][0])
G=('FD','GB','GL','DS')
print('\n1) ank ka hissa % (barabar = 10.0) : dahai ya ikai ka sabse kam-zyada')
for i,g in enumerate(G):
    v=[x[i] for _,x in rows if x[i] is not None]
    for nm,f in (('dahai',lambda n:n//10),('ikai',lambda n:n%10)):
        c=collections.Counter(map(f,v)); p=[100*c[d]/len(v) for d in range(10)]
        print(f'  {g} {nm}: {min(p):.1f} - {max(p):.1f}')
    c=collections.Counter(v); chi=sum((c[n]-len(v)/100)**2/(len(v)/100) for n in range(100))
    print(f'  {g} 100 number chi2={chi:.0f} (barabar ho to ~99, +/-28)')

def run(data):
    # data: list of 4-lists; haal30 and murda3 (palat) using only earlier days
    hh=[0]*4; mh=[0]*4; me=[0]*4; n=[0]*4
    last={}; t=0
    for d,line in enumerate(data):
        if d>=30:
            haal=set(sorted(last,key=last.get,reverse=True)[:30])
            mur=set()
            for old in data[d-3:d]:
                for v in old:
                    if v is not None: mur.add(v); mur.add(v%10*10+v//10)
            for i,v in enumerate(line):
                if v is None: continue
                n[i]+=1; hh[i]+=v in haal; mh[i]+=v in mur; me[i]+=len(mur)/100
        for v in line:
            if v is not None: t+=1; last[v]=t
    return [100*hh[i]/n[i] for i in range(4)], 100*sum(hh)/sum(n), sum(mh)/sum(me)

def shuf(data,block,rng):
    out=[list(x) for x in data]
    for i in range(4):
        col=[x[i] for x in data]
        for s in range(0,len(col),block):
            seg=col[s:s+block]; rng.shuffle(seg); col[s:s+block]=seg
        for d,v in enumerate(col): out[d][i]=v
    return out

data=[x for _,x in rows]
per,tot,mg=run(data)
print('\n2) ASLI: haal30 hit %.2f%% (%s) | murda guna %.3f'%(tot,' '.join(f'{g} {p:.1f}' for g,p in zip(G,per)),mg))
rng=random.Random(29)
for name,block,N in (('poora kram mitaya (har game ka number-hissa wahi)',len(data),200),('sirf 1 saal ke andar kram mitaya',365,200),('sirf 60 din ke andar kram mitaya',60,200)):
    a=[];b=[]
    for _ in range(N):
        _,t2,m2=run(shuf(data,block,rng)); a.append(t2); b.append(m2)
    a.sort(); b.sort()
    print(f'  {name}: haal ausat {sum(a)/N:.2f}, 99% had {a[int(N*.99)]:.2f}, max {a[-1]:.2f} | murda ausat {sum(b)/N:.3f}, 99% had {b[int(N*.99)]:.3f}, max {b[-1]:.3f}')

def tail(n,k,p): return sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(k,n+1))
print('\n3) Dec 28/30: pass-dar .766 par %.1f%%, .80 par %.1f%%, .85 par %.1f%%, .90 par %.1f%%'%tuple(100*tail(30,28,p) for p in (.766,.80,.85,.90)))
print('   Jan 26/30 .766 par %.1f%%'%(100*tail(30,26,.766)))
