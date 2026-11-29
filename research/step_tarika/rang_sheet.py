"""Tarika 2 ke chune hue pattern rang me: 3 mahine side-by-side. Laal = family, narangi = number, hara = aaj khelna. Excel + PDF."""
import datetime as dt
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from PIL import Image, ImageDraw, ImageFont

from tarika2_step import GAMES, family, load, palat, plays, sheet

RED, ORANGE, GREEN, HEAD, BLUE = "FF5252", "FFB300", "69F0AE", "81D4FA", "40C4FF"
PICK = [(1, 1), (1, 2), (24, 78), (24, 8), (24, 26), (24, 37)]
rows = load('../../data/results.csv')
play = dt.date(2026, 11, 29)
lines = sheet(rows, play)
by = dict(lines)
months = sorted({(d.year, d.month) for d, _ in lines})
fmt = lambda s: " ".join(f"{x:02d}" for x in sorted(s))
F = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
thin, thick = Side(style="thin", color="9E9E9E"), Side(style="thick", color="000000")
wb = Workbook()
wb.remove(wb.active)
pages = []
for fn, num in PICK:
    fam, m = family(fn), frozenset((num, palat(num)))
    st, pl = plays(lines, fam, m)
    khelo = set().union(*[s for _, s in pl])
    cells, label = {}, {}
    for no, (i, way) in enumerate(st, 1):
        a, b = (fam, m) if way == "seedha" else (m, fam)
        for j, want in ((i, a), (i + 1, b)):
            d, v = lines[j]
            g = next(k for k in range(4) if v[k] in want)          # har line me ek hi cell
            cells[(d, g)] = RED if want == fam else ORANGE
            label[d] = f"S{no}"
    d0, v0 = lines[-1]                                       # kal ki line: aaj khelne ka ishara
    for way, _ in pl:
        for g in range(4):
            if v0[g] in (fam if way == "seedha" else m) and (d0, g) not in cells:
                cells[(d0, g)] = BLUE
    title = f"{min(fam):02d} family (laal) + {fmt(m)} (narangi) | neela = aaj ka ishara"
    today = f"AAJ 29 Nov khelo: {fmt(khelo)}   |   {len(st)} step"
    ws = wb.create_sheet(f"{min(fam):02d}F - {fmt(m).replace(' ', '-')}")
    ws["A1"], ws["A2"] = title, today
    ws["A1"].font = ws["A2"].font = Font(bold=True, size=13)
    ws["A2"].fill = PatternFill("solid", fgColor=GREEN)
    cw, rh, top = 62, 40, 190
    W = 70 + len(months) * (cw * 4 + 62 + 16) + 20
    img = Image.new("RGB", (W, top + rh * 33 + 30), "white")
    dr = ImageDraw.Draw(img)
    dr.text((20, 18), title, font=F(27), fill="black")
    dr.rectangle((14, 66, W - 14, 118), fill="#" + GREEN)
    dr.text((24, 76), today, font=F(27), fill="black")
    ws.cell(4, 1, "Date").font = Font(bold=True)
    for day in range(1, 32):
        ws.cell(4 + day, 1, day).font = Font(bold=True)
        dr.text((22, top + (day - 1) * rh + 8), str(day), font=F(20), fill="black")
    for k, (y, mo) in enumerate(months):
        c0 = 2 + k * 5
        x0 = 70 + k * (cw * 4 + 62 + 16)
        name = dt.date(y, mo, 1).strftime("%b %Y")
        ws.merge_cells(start_row=3, start_column=c0, end_row=3, end_column=c0 + 4)
        c = ws.cell(3, c0, name)
        c.font, c.alignment, c.fill = Font(bold=True), Alignment(horizontal="center"), PatternFill("solid", fgColor=HEAD)
        dr.rectangle((x0, top - 76, x0 + cw * 4 + 62, top - 40), fill="#" + HEAD)
        dr.text((x0 + 90, top - 72), name, font=F(24), fill="black")
        for g, gname in enumerate((*GAMES, "Step")):
            h = ws.cell(4, c0 + g, gname)
            h.font, h.alignment = Font(bold=True), Alignment(horizontal="center")
            dr.text((x0 + g * cw + 12, top - 32), gname, font=F(19), fill="black")
        for day in range(1, 32):
            try:
                d = dt.date(y, mo, day)
            except ValueError:
                d = None
            v = by.get(d)
            yy = top + (day - 1) * rh
            for g in range(5):
                c = ws.cell(4 + day, c0 + g)
                c.alignment = Alignment(horizontal="center")
                c.border = Border(left=thick if g == 0 else thin, right=thick if g == 4 else thin, top=thin, bottom=thick if day == 31 else thin)
                xx, w = x0 + g * cw, (cw if g < 4 else 62)
                dr.rectangle((xx, yy, xx + w, yy + rh), outline="#BDBDBD")
                text, colour = "", None
                if g == 4:
                    text = label.get(d, "")
                elif v:
                    text, colour = f"{v[g]:02d}", cells.get((d, g))
                if d == play:
                    text, colour = ("AAJ" if g == 4 else "?"), GREEN
                if text:
                    c.value = text
                if colour:
                    c.fill, c.font = PatternFill("solid", fgColor=colour), Font(bold=True)
                    dr.rectangle((xx + 1, yy + 1, xx + w - 1, yy + rh - 1), fill="#" + colour)
                if text:
                    dr.text((xx + 14, yy + 7), text, font=F(22 if g < 4 else 18), fill="black")
        dr.rectangle((x0, top - 76, x0 + cw * 4 + 62, top + 31 * rh), outline="black", width=4)
    ws.column_dimensions["A"].width = 6
    for k in range(len(months)):
        for g, w in enumerate((5, 5, 5, 5, 5.5)):
            ws.column_dimensions[ws.cell(4, 2 + k * 5 + g).column_letter].width = w
    ws.freeze_panes = "B5"
    pages.append(img.crop((0, 0, W, top + 31 * rh + 20)))
wb.save(sys.argv[1])
pages[0].save(sys.argv[2], save_all=True, append_images=pages[1:], resolution=120)
pages[2].save(sys.argv[3])
print("sheet", len(wb.sheetnames), wb.sheetnames, pages[0].size)
