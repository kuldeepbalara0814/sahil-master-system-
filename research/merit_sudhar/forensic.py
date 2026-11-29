import csv, math, datetime as dt, collections
rows=[]
for r in csv.DictReader(open('sms95/data/results.csv')):
    rows.append((dt.date.fromisoformat(r['date']),[int(r[k]) if r[k].strip().isdigit() else None for k in ('fd','gb','gl','ds')]))
G=('FD','GB','GL','DS'); D=[x for _,x in rows]; N=len(D)
print('== 1) nakal jaanch')
same=[0,0,0,0]; tot=[0,0,0,0]; two=0; full=0
for a,b in zip(D,D[1:]):
    m=sum(x is not None and x==y for x,y in zip(a,b)); two+=m>=2; full+=a==b
    for i in range(4):
        if a[i] is not None and b[i] is not None: tot[i]+=1; same[i]+=a[i]==b[i]
print('kal wala hi number usi game me %:',' '.join(f'{G[i]} {100*same[i]/tot[i]:.2f}' for i in range(4)),'(umeed 1.00)')
print('lagatar din 2+ game same:',two,'(umeed ~',round(6e-4*(N-1),1),') | poori line dohri:',full)
gaps=collections.Counter()
for (a,_),(b,_) in zip(rows,rows[1:]):
    d=a+dt.timedelta(1)
    while d<b:
        gaps['mahine ka aakhri din' if (d+dt.timedelta(1)).day==1 else 'beech ka din']+=1; d+=dt.timedelta(1)
print('gayab tarikh:',dict(gaps))
print('== 2) kitne din purana number (guna; 1.00 = random) seedha | palat samet')
pal=lambda v:v%10*10+v//10
for k in [1,2,3,4,5,6,7,10,15,30]:
    h=e=h2=e2=0
    for t in range(k,N):
        s={v for v in D[t-k] if v is not None}; s2=s|{pal(v) for v in s}
        for v in D[t]:
            if v is None: continue
            h+=v in s; e+=len(s)/100; h2+=v in s2; e2+=len(s2)/100
    print(f'  {k:>2} din pehle: {h/e:.3f} | {h2/e2:.3f}  (+/-{2/math.sqrt(e):.3f})')
print('== 3) haal30: saal x game hit% | barabar-daanv ROI | seedhi(10/15/20/25, hit par ruk) ROI')
Y=collections.defaultdict(lambda:[[0,0] for _ in range(4)]); L=collections.defaultdict(lambda:[0,0])
B=[(0,5),(5,10),(10,15),(15,20),(20,30),(30,50),(50,100)]; bh=[0]*len(B); bn=0
last={}; t=0
for d,(date,line) in enumerate(rows):
    if d>=30:
        order=sorted(last,key=last.get,reverse=True); order+=[n for n in range(100) if n not in last]
        pos={n:i for i,n in enumerate(order)}; haal=set(order[:30])
        spent=won=0; done=False
        for i,v in enumerate(line):
            if v is None: continue
            Y[date.year][i][0]+=v in haal; Y[date.year][i][1]+=1
            bn+=1
            for j,(a,b) in enumerate(B): bh[j]+=a<=pos[v]<b
            if not done:
                st=(10,15,20,25)[i]; spent+=30*st
                if v in haal: won+=95*st; done=True
        L[date.year][0]+=spent; L[date.year][1]+=won
    for v in line:
        if v is not None: t+=1; last[v]=t
for y in sorted(Y):
    h=sum(a for a,_ in Y[y]); n=sum(b for _,b in Y[y]); s,w=L[y]
    print(f'  {y}: '+' '.join(f'{G[i]} {100*a/b:.1f}' for i,(a,b) in enumerate(Y[y]))+f' | sab {100*h/n:.1f} | flat {100*(95*h/n/30-1):+.1f} | seedhi {100*(w/s-1):+.1f}')
print('== 4) rank-hissa (sabse naya = rank 1): har jodi ka hit % (random 1.00, barabar paisa 1.053)')
for (a,b),h in zip(B,bh): print(f'  rank {a+1}-{b}: {100*h/bn/(b-a):.3f}  (+/-{200*math.sqrt(.01*(b-a)/bn)/(b-a):.3f})')
p=1-(1-.332)**4
tail=lambda n,k,p: sum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(k,n+1))
print(f'== 5) 33.2% par din-pass {100*p:.1f}% | Dec 28/30 mauka {100*tail(30,28,p):.1f}% | Dec aur Jan dono {100*tail(30,28,p)*tail(30,26,p):.1f}%')
