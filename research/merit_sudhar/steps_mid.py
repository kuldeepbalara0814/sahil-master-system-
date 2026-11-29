import sys, os, datetime as dt
os.chdir('sms95'); sys.path.insert(0,'.')
from lab import data, steps, scan_view
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
allr=data.load(); CUT=dt.date(2025,5,15); rows=[r for r in allr if r[0]<=CUT]; by={r[0]:r[1] for r in allr}
found=steps.find(rows); N=len(rows); fut=steps._fut(rows[-1][0])
wb=Workbook(); idx=wb.active; idx.title='Pehle padho'
idx.append(['Puzzle-Steps (007, aapka step wala tarika) - Mar se May 2025, sirf 15 May tak ke data se. Sirf dekhne ke liye.'])
idx.append(["Halke rang ka '?' = andaza. PASS = wo number (ya palat) USI tarikh ki line me kisi bhi game me aaye."])
idx.append([]); idx.append(['Design','Andaza number','Tarikh','Us din aaya (FD GB GL DS)','Natija'])
for c in idx[4]: c.font=Font(bold=True); c.fill=PatternFill('solid',fgColor='4FC3F7')
uniq={}
for n,r in enumerate(found,1):
    it=steps.item(r,rows,data.play_date(rows))
    v=scan_view.view(rows,it['id']); ws=wb.create_sheet(f'Design {n}'); scan_view.fill_sheet(ws,v)
    for k,cl in r['pend']:
        row=r['c']+k[2]
        if row<N: continue
        d=fut[row-N]; nums={cl,steps.pal(cl)}; res=by.get(d)
        ok=None if res is None else any(x in nums for x in res)
        txt='/'.join(f'{x:02d}' for x in sorted(nums))
        idx.append([n,txt,d.strftime('%d %b %Y'),' '.join(f'{x:02d}' for x in res) if res else '-','PASS' if ok else 'FAIL'])
        uniq[(txt,d)]=(ok,len(nums))
passed=sum(bool(o) for o,_ in uniq.values()); exp=sum(1-(1-k/100)**4 for _,k in uniq.values())
idx.append([]); idx.append([f'Alag-alag andaze {len(uniq)}: PASS {passed} | itne hi random number se ummeed {exp:.1f}'])
for k,w in zip('ABCDE',(10,18,14,28,9)): idx.column_dimensions[k].width=w
wb.save('/sdcard/Download/Sahil_Steps_MarMay2025.xlsx')
print('design',len(found),'| sheets',wb.sheetnames); print('alag andaze',[(k[0],str(k[1]),v[0]) for k,v in uniq.items()],'| pass',passed,'ummeed %.2f'%exp)
for r in idx.iter_rows(min_row=5,values_only=True): print(r)
