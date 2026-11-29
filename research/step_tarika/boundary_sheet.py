"""Step pattern BOUNDARY ke saath (user ke 29 Nov ke screenshot): har step ek hi lambai ka box; box ke andar indicator + jodidar."""
import datetime as dt
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from tarika2_step import GAMES, family, load, palat

rows = load('../../data/results.csv')
lines = [r for r in rows if r[0] >= dt.date(2026, 9, 1)]
D = [d for d, _ in lines]
at = lambda day: D.index(day)
F24 = family(24)
RED, ORANGE = "FF5252", "FFB300"
EDGE = ["D50000", "00C853", "2962FF", "00B8D4", "AA00FF", "6D4C41", "FF6D00", "263238"]


def box_oct(s):
    """4 line: indicator 78/87 + 24 family ke 3."""
    cells = [(i, g, lines[i][1][g]) for i in range(s, min(s + 4, len(lines))) for g in range(4)]
    red = [c for c in cells if c[2] in (78, 87)]
    org = [c for c in cells if c[2] in F24]
    return red[:1], org[:3], bool(red) and len(org) >= 3


def box_sep(s):
    """3 line: indicator 37/73 + ek same/palat jodi (do alag line me bhi, ek line me bhi)."""
    cells = [(i, g, lines[i][1][g]) for i in range(s, min(s + 3, len(lines))) for g in range(4)]
    red = [c for c in cells if c[2] in (37, 73)]
    rest = [c for c in cells if c[2] not in (37, 73)]
    pair = next(([a, b] for k, a in enumerate(rest) for b in rest[k + 1:] if b[2] in (a[2], palat(a[2]))), [])
    return red[:1], pair, bool(red) and bool(pair)


def order(red, org):
    first, last = min((i, g) for i, g, _ in org), max((i, g) for i, g, _ in org)
    r = (red[0][0], red[0][1])
    return "seedha (laal pehle)" if r < first else "ulta (laal baad me)" if r > last else "laal beech me"


def user_steps(fn, L, month, marks):
    """marks: [(box ki pehli tarikh, laal (tarikh, game), [narangi (tarikh, game)...])] - user ke apne rang."""
    out = []
    cell = lambda m, day, g: (at(dt.date(2026, m, day)), GAMES.index(g), lines[at(dt.date(2026, m, day))][1][GAMES.index(g)])
    for start, red, org in marks:
        s = at(dt.date(2026, month, start))
        r, o = [cell(month, *red)], [cell(month, *c) for c in org]
        need = 3 if L == 4 else 2
        out.append((s, r, o, len(o) >= need, "aapka"))
    return out


def later(fn, L, after):
    """aapke aakhri step ke baad: bina chadhe, poore box (pehli line se shuru jisme design ka koi cell ho)."""
    out, i = [], after
    while i + L <= len(lines):
        red, org, ok = fn(i)
        if ok and any(c[0] == i for c in red + org):
            out.append((i, red, org, ok, "software"))
            i += L
        else:
            i += 1
    return out


def sheet(wb, title, note, L, steps):
    ws = wb.create_sheet(title)
    thin = Side(style="thin", color="9E9E9E")
    ws.append([note])
    ws["A1"].font = Font(bold=True)
    ws.append(["Tarikh", *GAMES, "Step", "Disha", "Kisne"])
    for c in ws[2]:
        c.font = Font(bold=True)
    for d, v in lines:
        ws.append([d.strftime("%d %b"), *[f"{x:02d}" for x in v]])
    for r in ws.iter_rows(min_row=3, max_col=5):
        for c in r:
            c.border, c.alignment = Border(left=thin, right=thin, top=thin, bottom=thin), Alignment(horizontal="center")
    for no, (s, red, org, ok, who) in enumerate(steps, 1):
        col = Side(style="thick", color=EDGE[(no - 1) % len(EDGE)])
        end = s + L - 1
        for i in range(s, min(end + 1, len(lines))):
            for k in range(1, 6):
                c = ws.cell(i + 3, k)
                c.border = Border(left=col if k == 1 else thin, right=col if k == 5 else thin, top=col if i == s else thin, bottom=col if i == end else thin)
        for group, colour in ((red, RED), (org, ORANGE)):
            for i, g, _ in group:
                ws.cell(i + 3, g + 2).fill = PatternFill("solid", fgColor=colour)
                ws.cell(i + 3, g + 2).font = Font(bold=True)
        ws.cell(s + 3, 6, f"S{no}" + ("" if ok else " (adhura)")).font = Font(bold=True)
        ws.cell(s + 3, 7, order(red, org) if red and org else "")
        ws.cell(s + 3, 8, who)
    ws.column_dimensions["A"].width = 9
    ws.column_dimensions["F"].width = 14
    ws.column_dimensions["G"].width = 20
    ws.freeze_panes = "B3"


def show(name, L, steps):
    print(f"== {name}")
    for no, (s, red, org, ok, who) in enumerate(steps, 1):
        got = lambda g: " ".join(f"{D[i]:%d%b}:{GAMES[k]}{v:02d}" for i, k, v in g)
        print(f" S{no} {D[s]:%d %b}-{D[min(s + L - 1, len(D) - 1)]:%d %b} {who:8s} {'poora' if ok else 'ADHURA'} | laal {got(red)} | narangi {got(org)} | {order(red, org) if red and org else ''}")


d = lambda m, day: dt.date(2026, m, day)  # noqa: E731
oc = user_steps(box_oct, 4, 10, [(5, (7, "FD"), [(5, "GL"), (7, "GL"), (8, "FD")]),
                             (13, (13, "FD"), [(13, "DS"), (14, "DS"), (16, "FD")]),
                             (18, (18, "FD"), [(19, "GL"), (20, "FD"), (21, "DS")]),
                             (29, (29, "DS"), [(30, "FD")])])
extra = at(d(11, 2))
oc[3][2].append((extra, 1, lines[extra][1][1]))          # 2 Nov GB 79: box ke andar aaya (Nov ki line aapki Oct sheet me nahi thi)
oc += later(box_oct, 4, at(d(10, 29)) + 4)
se = user_steps(box_sep, 3, 9, [(3, (5, "GL"), [(3, "DS"), (4, "DS")]),
                            (15, (17, "GL"), [(15, "FD"), (16, "GB")]),
                            (20, (21, "DS"), [(20, "GB"), (22, "FD")])])
se += later(box_sep, 3, at(d(9, 20)) + 3)
show("box 4 (78/87 + 24 family x3)", 4, oc)
show("box 3 (37/73 + same/palat jodi)", 3, se)
print("last line", D[-1])
wb = Workbook()
wb.remove(wb.active)
sheet(wb, "Box4 78-87 + 24F", "Box 4 line: laal 78/87 + narangi 24 family ke 3. S1-S4 aapke; aage software ne usi box se khoje.", 4, oc)
sheet(wb, "Box3 37-73 + jodi", "Box 3 line: laal 37/73 + narangi same/palat jodi. S1-S3 aapke; aage software ne usi box se khoje.", 3, se)
wb.save(sys.argv[1])
