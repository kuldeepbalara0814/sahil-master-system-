import sys, os, json, datetime as dt
res=json.load(open('merit2/dost_chain.json'))
os.chdir('sms95'); sys.path.insert(0,'.')
from lab import data, friends
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
rows=data.load(); fr=friends.Friends(rows)
pal=lambda v:v%10*10+v//10
fill=lambda c:PatternFill('solid',fgColor=c)
COL={'self':'29B6F6','poora':'1DE9B6','last3m':'FFC107','month':'FF9800'}
thin=Side(style='thin',color='999999'); box=Border(left=thin,right=thin,top=thin,bottom=thin); mid=Alignment(horizontal='center')
by={r[0]:r[1] for r in rows}; months=[(2026,m) for m in range(6,12)]
wb=Workbook(); wb.remove(wb.active)
for x in rows[-1][1]:
    ds={per:[f['n'] for f in friends.top_friends(fr.cnt[per],x,3)] for per in ('poora','last3m','month')}
    colour={}
    for per in ('poora','last3m','month'):
        for n in ds[per]:
            colour.setdefault(n,(per,False))
    for n,(per,_) in list(colour.items()):
        colour.setdefault(pal(n),(per,True))
    colour[x]=('self',False)
    if pal(x)!=x: colour[pal(x)]=('self',True)
    ws=wb.create_sheet(f'Number {x:02d}')
    ws['A1']=f'Number {x:02d} aur uske dost (28 Nov tak ke data se bane) - sirf dekhne ke liye, test nahi'; ws['A1'].font=Font(bold=True)
    for i,(k,nm) in enumerate((('self',f'{x:02d} khud/palat'),('poora','poora'),('last3m','3 mahine'),('month','is mahina'))):
        c=ws.cell(2,2+i*4,nm+('' if k=='self' else ': '+' '.join(f'{n:02d}' for n in ds[k]))); c.fill=fill(COL[k])
    ws['A3']='Tirchha number = palat'
    ws.cell(5,1,'Date').font=Font(bold=True)
    for m,(y,mo) in enumerate(months):
        c0=2+m*4
        ws.merge_cells(start_row=4,start_column=c0,end_row=4,end_column=c0+3)
        h=ws.cell(4,c0,dt.date(y,mo,1).strftime('%b-%y')); h.alignment=mid; h.font=Font(bold=True); h.fill=fill('4FC3F7')
        for g,nm in enumerate(('FB','GB','GL','DS')):
            c=ws.cell(5,c0+g,nm); c.font=Font(bold=True); c.alignment=mid; c.border=box
    for day in range(1,32):
        ws.cell(5+day,1,day).font=Font(bold=True)
        for m,(y,mo) in enumerate(months):
            try: vals=by.get(dt.date(y,mo,day))
            except ValueError: vals=None
            for g in range(4):
                c=ws.cell(5+day,2+m*4+g); c.border=box; c.alignment=mid
                if vals:
                    v=vals[g]; c.value=f'{v:02d}'
                    if v in colour:
                        per,p=colour[v]; c.fill=fill(COL[per]); c.font=Font(bold=True,italic=p)
    ws.column_dimensions['A'].width=6
    for i in range(2,26): ws.column_dimensions[ws.cell(5,i).column_letter].width=4.5
    ws.freeze_panes='B6'
ws=wb.create_sheet('Test natija',0)
ws.append(['Dost chain test (har din sirf pehle ke data se dost). PASS = active hone ke baad usi din ya agli poori row me aur dost aaya.'])
ws.append(['Daur','Dost set','Active baar','PASS %','Random PASS %','farak ki had +/-','Jo nahi aaye (guna)','Random (guna)'])
for r in res:
    ws.append([r['daur'],r['set'],r['active'],round(r['pass_'],1),round(r['rand'],1),round(r['se2'],1),round(r['pend'],3),round(r['rpend'],3)])
for c in ws[2]: c.font=Font(bold=True); c.fill=fill('4FC3F7'); c.alignment=Alignment(wrap_text=True)
for i,w in enumerate((10,16,12,9,15,16,19,14)): ws.column_dimensions['ABCDEFGH'[i]].width=w
out='/sdcard/Download/Sahil_Dost_Sheet_29Nov.xlsx'; wb.save(out); print(out, wb.sheetnames)
