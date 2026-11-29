exec(open('merit2/review_jaanch.py').read().split('def run')[0].split("print('\\n1)")[0])
cnt=[0]*100; res={}
for d,(date,line) in enumerate(rows):
    if d>=365:
        top=set(sorted(range(100),key=lambda n:(-cnt[n],n))[:30])
        for key in ('sab', '2014-19' if date<'2020' else '2020-26', 'Dec24+' if date>='2024-12' else None):
            if key:
                for v in line:
                    if v is not None:
                        a=res.setdefault(key,[0,0]); a[0]+=v in top; a[1]+=1
    for v in line:
        if v is not None: cnt[v]+=1
for k,(h,n) in res.items(): print('all-time top30',k,f'{100*h/n:.2f}% of {n} (+/-{200*(.21/n)**.5:.2f})')
