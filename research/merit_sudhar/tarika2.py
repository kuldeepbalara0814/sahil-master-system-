import csv
R=[(r['date'],[int(r[k]) for k in ('fd','gb','gl','ds')]) for r in csv.DictReader(open('sms95/data/results.csv'))]
G=('FD','GB','GL','DS'); R14={14,19,41,46,64,69,91,96}; O={59,95}
idx={d:i for i,(d,_) in enumerate(R)}
print('sheet jaanch:')
for d in ('2014-04-26','2014-04-27','2014-05-02','2014-05-03','2014-05-06','2014-05-07'): print(' ',d,' '.join(f'{v:02d}' for v in R[idx[d]][1]))
print('jan se 10 may tak: 14-rashi line -> agli line me 59/95')
for i in range(idx['2014-01-01'] if '2014-01-01' in idx else 0, idx['2014-05-10']):
    a=[(G[g],v) for g,v in enumerate(R[i][1]) if v in R14]; b=[(G[g],v) for g,v in enumerate(R[i+1][1]) if v in O]
    if a and b: print(' ',R[i][0][5:],a,'->',R[i+1][0][5:],b,'| line no',i)
n=len(R); a=sum(any(v in R14 for v in R[i][1]) and any(v in O for v in R[i+1][1]) for i in range(n-1))
t=sum(any(v in R14 for v in R[i][1]) for i in range(n-1))
print(f'13 saal: 14-rashi wali line ke baad agli line me 59/95: {100*a/t:.1f}% (random 1-0.98^4 = 7.8%)')
