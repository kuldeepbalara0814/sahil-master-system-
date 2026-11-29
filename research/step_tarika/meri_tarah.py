"""User ke format me Excel: mahine ka tab; Day FD GB GL DS; har step ka apne rang ka box; S1.. box ke bagal me. Koi extra column ya extra step nahi."""
import datetime as dt
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from tarika2_step import GAMES, load

by = dict(load('../../data/results.csv'))
d = dt.date
RED, ORANGE = "FF0000", "FF9900"
# (tab, kab se, kab tak, [(box ka rang, box ki tarikhen, laal cell, narangi cell)])
TABS = [
    ("Sep 2026", d(2026, 9, 1), d(2026, 9, 29), [
        ("00C853", (3, 4, 5), [(5, "GL")], [(3, "DS"), (4, "DS")]),
        ("00E5FF", (15, 16, 17), [(17, "GL")], [(15, "FD"), (16, "GB")]),
        ("2962FF", (20, 21, 22), [(21, "DS")], [(20, "GB"), (22, "FD")])]),
    ("Oct 2026", d(2026, 10, 1), d(2026, 11, 2), [
        ("D50000", (5, 6, 7, 8), [(7, "FD")], [(5, "GL"), (7, "GL"), (8, "FD")]),
        ("00C853", (13, 14, 15, 16), [(13, "FD")], [(13, "DS"), (14, "DS"), (16, "FD")]),
        ("2962FF", (18, 19, 20, 21), [(18, "FD")], [(19, "GL"), (20, "FD"), (21, "DS")]),
        ("00E5FF", (29, 30, 101, 102), [(29, "DS")], [(30, "FD"), (102, "GB")])]),   # 101/102 = 1, 2 Nov
]
if "--pehla-hint" in sys.argv:          # user 30 Nov: box HAMESHA pehle hint (indicator) se
    TABS[1][3][2] = ("2962FF", (17, 18, 19, 20), [(17, "FD")], [(19, "GL"), (20, "FD")])
    TABS[1][3][3] = ("00E5FF", (28, 29, 30, 101), [(28, "GB")], [(30, "FD")])
thin = Side(style="thin", color="9E9E9E")
mid = Alignment(horizontal="center")
wb = Workbook()
wb.remove(wb.active)
for tab, first, last, boxes in TABS:
    ws = wb.create_sheet(tab)
    ws.append(["Day", *GAMES, "Step"])
    for c in ws[1]:
        c.font, c.alignment, c.fill = Font(bold=True), mid, PatternFill("solid", fgColor="9FC5E8")
    row_of, day = {}, first
    while day <= last:
        if day in by:
            ws.append([day.day, *[f"{x:02d}" for x in by[day]]])
            row_of[day.day if day.month == first.month else 100 + day.day] = ws.max_row
            for c in ws[ws.max_row][:5]:
                c.alignment, c.border = mid, Border(left=thin, right=thin, top=thin, bottom=thin)
        day += dt.timedelta(1)
    for no, (colour, days, red, orange) in enumerate(boxes, 1):
        edge = Side(style="thick", color=colour)
        rows = [row_of[x] for x in days]
        for r in rows:
            for k in range(2, 6):
                ws.cell(r, k).border = Border(left=edge if k == 2 else thin, right=edge if k == 5 else thin,
                                              top=edge if r == rows[0] else thin, bottom=edge if r == rows[-1] else thin)
        for cells, fill in ((red, RED), (orange, ORANGE)):
            for x, game in cells:
                c = ws.cell(row_of[x], 2 + GAMES.index(game))
                c.fill, c.font = PatternFill("solid", fgColor=fill), Font(bold=True, color="FFFFFF")
        ws.cell(rows[0], 6, f"S{no}").font = Font(bold=True)
    ws.column_dimensions["A"].width = 6
    for k in "BCDEF":
        ws.column_dimensions[k].width = 7
    ws.freeze_panes = "A2"
wb.save(sys.argv[1])
for ws in wb.worksheets:
    print(ws.title, [(ws.cell(r, 1).value, ws.cell(r, k).value) for r in range(2, ws.max_row + 1) for k in range(2, 6) if ws.cell(r, k).fill.fill_type == "solid"])
