import sys, os, datetime as dt
os.chdir('sms95'); sys.path.insert(0,'.')
from lab import data, scanner as S, band
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
allr=data.load()
FIRST,CUT,END=dt.date(2025,3,1),dt.date(2025,5,15),dt.date(2025,5,31)
rows=[r for r in allr if r[0]<=CUT]; N=len(rows)
V=np.array([r[1] for r in rows])
CN=np.minimum(V,(V%10)*10+V//10); CR=S.RID[V]
VARIANTS=[('1 Sikhaya hua',CN,[(0,1,2,3)],'n','Same ya palat number, same jagah (game), same duri. App yahi karti hai.'),
 ('2 Rashi wala',CR,[(0,1,2,3)],'r','Link rashi ka (002b), same jagah, same duri.'),
 ('3 Game khisak kar',CN,[(1,2,3,0),(2,3,0,1),(3,0,1,2)],'n','NAYA (sikhaya nahi): wahi duri, par purane me game ek-do-teen khana khiska hua.'),
 ('4 Aaina',CN,[(3,2,1,0)],'n','NAYA (sikhaya nahi): purane me game ulte kram me (FD<->DS, GB<->GL).')]
thin,thick=Side(style='thin',color='9E9E9E'),Side(style='thick',color='000000')
mid=Alignment(horizontal='center'); bold=Font(bold=True)
fill=lambda c:PatternFill('solid',fgColor=c)
G=data.GAMES
wb=Workbook(); idx=wb.active; idx.title='Pehle padho'
for line in ['Naksha 4 tarike - sirf dekhne ke liye (kagaz ka puzzle).',f'Naya tukda: {FIRST:%d %b} se {CUT:%d %b %Y} tak ka data; purana naksha sirf is se PEHLE se khoja.',
             'Baayein 3 mahine ki sheet, daayein purana tukda. Ek rang = jude hue khane. Mota laal dabba = andaze wali agli line.',
             'Har tarike me: 12 achhe milan (har lambai) me se sabse zyada jude khano wala jo andaza de.','Tarika 3 aur 4 maine naye banaye hai; ye app me nahi hai. Aankh se achha dikhna saboot nahi (har tarike me 4000+ jagah me se sabse achhi chuni jaati hai).']: idx.append([line])
idx.append([]); idx.append(['Tarika','Lambai','Purana kab se','Jude jode','z','Andaza (agli line)','Asli aaya','Andaze me aaya?']); 
for c in idx[idx.max_row]: c.font=bold; c.fill=fill('4FC3F7')
nxt=next(r for r in allr if r[0]>CUT)
for name,C,perms,mode,desc in VARIANTS:
    best=None
    for L in S.LENS:                                   # app jaisa: har lambai ke 12 achhe milan; unme sabse zyada jode wala jo andaza de
        sc=N-L; Lk=S._links(C[sc:sc+L])
        if len(Lk)<4: continue
        for p in perms:
            Cp=C[:,list(p)]
            m=S._scores(Cp,Lk,L); valid=np.zeros(len(m),bool); valid[:max(0,sc-L-1)]=True
            z=(m-m[valid].mean())/(m[valid].std()+1e-9); zz=np.where(valid,z,-9)
            picks=[]
            for i in S.best_order(zz):
                if zz[i]<0 or len(picks)>=S.TOP: break
                if all(abs(int(i)-j)>=20 for j in picks): picks.append(int(i))
            for so in picks:
                comps,_=S._comps(S._links(C[sc:sc+L]),S._links(Cp[so:so+L]),4*L)
                has=any(Cp[so+L,c]==Cp[so:so+L].reshape(-1)[g[0]] for g in comps for c in range(4))
                key=(has,sum(len(g) for g in comps),float(zz[so]))
                if best is None or key>best[0]: best=(key,float(zz[so]),L,so,p,sc)
    _,z,L,so,p,sc=best
    Cp=C[:,list(p)]
    comps,ncommon=S._comps(S._links(C[sc:sc+L]),S._links(Cp[so:so+L]),4*L)
    colour_new={}; colour_old={}; targets={}
    for k,g in enumerate(comps):
        col=S.RPAL[k%len(S.RPAL)]
        for cell in g:
            r,c=divmod(cell,4); colour_new[(sc+r,c)]=col; colour_old[(so+r,p[c])]=col
        oc=Cp[so:so+L].reshape(-1)[g[0]]; nc=C[sc:sc+L].reshape(-1)[g[0]]
        for c in range(4):
            if Cp[so+L,c]==oc:
                nums=sorted(band.RASHIS[S.RKEYS[nc]]) if mode=='r' else sorted({int(nc),S.pal(int(nc))})
                targets[c]=(nums,col); colour_old[(so+L,p[c])]=col
    ws=wb.create_sheet(name)
    ws['A1']=name+' - '+desc; ws['A1'].font=bold
    ws['A2']=f'Lambai {L} line | purana: {rows[so][0]:%d %b %Y} se {rows[so+L-1][0]:%d %b %Y} | jude jode {len(comps)} | z={z:.1f}'
    def block(c0,title,lines,colours,piece,target_row):
        ws.cell(3,c0,title).font=bold
        for j,h in enumerate(('Tarikh',)+G):
            c=ws.cell(4,c0+j,h); c.font=bold; c.fill=fill('4FC3F7'); c.alignment=mid; c.border=Border(left=thin,right=thin,top=thick,bottom=thick)
        for i,(d,vals,idxr) in enumerate(lines):
            y=5+i
            for j in range(5):
                c=ws.cell(y,c0+j); c.alignment=mid
                first=idxr==piece[0]; last=idxr==piece[1]
                side=Side(style='thick',color='D50000') if idxr==target_row else None
                c.border=Border(left=thick if j==0 else thin,right=thick if j==4 else thin,top=side or (thick if first else thin),bottom=side or (thick if last else thin))
                if j==0: c.value=d.strftime('%d %b %y'); continue
                if vals is not None: c.value=f'{vals[j-1]:02d}'
                if (idxr,j-1) in colours: c.fill=fill(colours[(idxr,j-1)]); c.font=bold
    new_lines=[(r[0],r[1],i) for i,r in enumerate(allr) if FIRST<=r[0]<=END]
    block(1,'NAYA: 3 mahine (mota dabba = naksha wala tukda)',new_lines,colour_new,(sc,N-1),N)
    old_lines=[(allr[i][0],allr[i][1],i) for i in range(so-3,so+L+4)]
    block(7,'PURANA jo mila',old_lines,colour_old,(so,so+L-1),so+L)
    row=3; ws.cell(row,13,f'Andaza: agli line {nxt[0]:%d %b %Y}').font=bold
    hit=[]
    for i,c in enumerate(range(4)):
        nums,col=targets.get(c,(None,None))
        a=ws.cell(4+i,13,G[c]); a.font=bold
        b=ws.cell(4+i,14,' '.join(f'{n:02d}' for n in nums) if nums else '-')
        if col: b.fill=fill(col)
        ws.cell(4+i,15,f'asli {nxt[1][c]:02d}')
    alln={n for nums,_ in targets.values() for n in nums}
    same=any(nxt[1][c] in nums for c,(nums,_) in targets.items()); anyg=any(v in alln for v in nxt[1])
    for k,w in zip('ABCDEFGHIJKLMNO',(10,5,5,5,5,3,10,5,5,5,5,3,8,34,9)): ws.column_dimensions[k].width=w
    ws.freeze_panes='A5'
    pred='; '.join(f"{G[c]}: {' '.join(f'{n:02d}' for n in nums)}" for c,(nums,_) in sorted(targets.items())) or 'koi andaza nahi'
    verdict='usi game me HAAN' if same else ('doosre game me haan' if anyg else 'nahi')
    if not targets: verdict='-'
    idx.append([name,L,rows[so][0].strftime('%d %b %Y'),len(comps),round(z,1),pred,' '.join(f'{v:02d}' for v in nxt[1]),verdict])
    print(name,'| L',L,'| purana',rows[so][0],'| jode',len(comps),'| z %.1f'%z,'| andaza',pred,'| asli',nxt[1],'|',verdict)
for k,w in zip('ABCDEFGH',(20,8,15,11,6,60,16,20)): idx.column_dimensions[k].width=w
wb.save('/sdcard/Download/Sahil_Naksha_4_tarike_29Nov.xlsx')
