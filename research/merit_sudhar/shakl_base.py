import csv
D=[[int(r[k]) for k in ('fd','gb','gl','ds')] for r in csv.DictReader(open('sms95/data/results.csv'))]
N=len(D); c=lambda v:min(v,v%10*10+v//10)
L=[{c(v) for v in x} for x in D]
rev={}
for I in sorted({c(v) for v in range(100)}):
    shape=[False]*N                      # shape[n]: line n se 3 lagatar line me ye shakl (seedha ya ulta)
    for n in range(N-2):
        a,b,d=L[n],L[n+1],L[n+2]
        shape[n]=(I in a and bool(b&d)) or (bool(a&b) and I in d)
    rev[I]=shape
for W in (26,78):
    hit=tot=0
    for I,s in rev.items():
        pre=[0]
        for v in s: pre.append(pre[-1]+v)
        for t in range(0,N-W-2):
            tot+=1; hit+=pre[t+W]-pre[t]>0
    print(f'agli {W} line me (mahina ~26) kisi bhi chune hue indicator ki shakl phir banne ka mauka: {100*hit/tot:.1f}%')
print('ek line se shakl shuru hone ka mauka: %.2f%%'%(100*sum(sum(s) for s in rev.values())/(len(rev)*(N-2))))
