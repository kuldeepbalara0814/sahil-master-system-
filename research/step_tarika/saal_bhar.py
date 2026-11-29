"""Current 3 Month Pattern, pichhla 1 saal (walk-forward): har hint par sirf pehle ka data (chal raha + 2 mahine).
S1,S2 = do poore box (bina chadhe); hint = indicator; box = hint wali line se L line; ginti = hint ke BAAD ke khane."""
import datetime as dt
import sys
from math import comb

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from tarika2_step import FAMILIES, GAMES, NUMBERS, load

rows = load('../../data/results.csv')
D = [r[0] for r in rows]
V = [r[1] for r in rows]
START = dt.date(2025, 11, 29)
i0 = next(i for i, d in enumerate(D) if d >= START)


def cross(fam):
    a, b = min(fam) // 10, min(fam) % 10
    if (a - b) % 5 == 0:                          # jodi / half jodi: cross nahi
        return frozenset()
    return frozenset(y for d in (a, b) for y in (d * 10 + (d + 5) % 10, (d + 5) % 10 * 10 + d)) - fam


def win_start(d):
    y, m = d.year, d.month - 2
    if m < 1:
        y, m = y - 1, m + 12
    return dt.date(y, m, 1)


def events(ind, fam, L, k):
    """[(S1 start, S2 start, hint line, hint game, [family aaye (line, game)], [cross aaye])]"""
    has_i = [any(v in ind for v in row) for row in V]
    cnt = [sum(v in fam for v in row) for row in V]
    full = [s + L <= len(V) and any(has_i[s:s + L]) and sum(cnt[s:s + L]) >= k for s in range(len(V))]
    cr = cross(fam)
    out, busy = [], 0
    for h in range(i0, len(V)):
        if h < busy or not has_i[h]:
            continue
        first = win_start(D[h])
        boxes, s = [], next(j for j in range(max(0, h - 100), h + 1) if D[j] >= first)
        while s + L <= h:
            if full[s]:
                boxes.append(s)
                s += L
            else:
                s += 1
        if len(boxes) < 2:
            continue
        g = next(j for j in range(4) if V[h][j] in ind)
        after = [(x, j) for x in range(h, min(h + L, len(V))) for j in range(4) if (x, j) > (h, g)]
        if h + L > len(V):
            continue
        out.append((boxes[-2], boxes[-1], h, g, [c for c in after if V[c[0]][c[1]] in fam], [c for c in after if V[c[0]][c[1]] in cr], len(after)))
        busy = h + L
    return out


def tail(n, k, p):
    return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def summary(ev, k, p=0.08):
    n = len(ev)
    return (n, sum(len(e[4]) >= 1 for e in ev), sum(tail(e[6], 1, p) for e in ev), sum(len(e[4]) >= k for e in ev), sum(tail(e[6], k, p) for e in ev),
            sum(not e[4] and bool(e[5]) for e in ev))


DESIGNS = [("78-87 + 24F (box 4, 3 number)", frozenset((78, 87)), 4, 3), ("37-73 + 24F (box 3, 2 number)", frozenset((37, 73)), 3, 2)]
fam24 = next(f for f in FAMILIES if 24 in f)
print("1 saal:", D[i0], "se", D[-1], "| 24 family cross:", sorted(cross(fam24)))
wb = Workbook()
top = wb.active
top.title = "Summary"
top.append(["Pattern", "Kitni baar bana (S1+S2 ke baad hint)", "Box me kam se kam 1 aaya", "itne number random se ummeed", "Poori ginti aayi", "random se ummeed", "Sirf cross (half) aaya"])
thin = Side(style="thin", color="9E9E9E")
COL = ["D50000", "00C853", "2962FF", "00B8D4", "AA00FF", "FF6D00"]
for name, ind, L, k in DESIGNS:
    ev = events(ind, fam24, L, k)
    n, one, eone, full, efull, half = summary(ev, k)
    top.append([name, n, one, round(eone, 1), full, round(efull, 1), half])
    print(f"{name}: bana {n} | kam se kam 1: {one} (random {eone:.1f}) | poori ginti: {full} (random {efull:.1f}) | sirf cross: {half}")
    ws = wb.create_sheet(name.split(" (")[0].replace(" + ", " "))
    ws.append(["Har baar: S1, S2 (pehle ke do poore box), S3 = hint wala box. Laal = indicator, narangi = family, PEELA = box ke andar par hint se pehle aaya (khel nahi sakte the), halka = cross (half)."])
    for no, (a, b, h, g, got, half_c, _) in enumerate(ev, 1):
        ws.append([])
        ws.append([f"Baar {no}: hint {D[h]:%d %b %Y} -> PLAY 24 family till {D[h + L - 1]:%d %b} | hint ke baad {len(got)}, hint se pehle usi line me {sum(V[h][j] in fam24 for j in range(g))}" + ("" if got else " (hint ke baad kuch nahi)")])
        ws.cell(ws.max_row, 1).font = Font(bold=True)
        ws.append(["Date", *GAMES, "Step"])
        for c in ws[ws.max_row]:
            c.font = Font(bold=True)
        for si, s in enumerate((a, b, h), 1):
            edge = Side(style="thick", color=COL[si - 1])
            red_done, org = False, 0
            for x in range(s, s + L):
                ws.append([D[x].strftime("%d %b"), *[f"{v:02d}" for v in V[x]], f"S{si}" if x == s else ""])
                y = ws.max_row
                for j in range(4):
                    c = ws.cell(y, j + 2)
                    c.alignment = Alignment(horizontal="center")
                    c.border = Border(left=edge if j == 0 else thin, right=edge if j == 3 else thin, top=edge if x == s else thin, bottom=edge if x == s + L - 1 else thin)
                    v = V[x][j]
                    if v in ind and not red_done and (si < 3 or (x, j) == (h, g)):
                        c.fill, red_done = PatternFill("solid", fgColor="FF0000"), True
                    elif v in fam24:                            # box ke andar ka HAR family number rangna (user, 30 Nov: 19 Apr ka 79 chhuta tha)
                        before = si == 3 and (x, j) < (h, g)
                        c.fill = PatternFill("solid", fgColor="FFFF00" if before else "FF9900")
                        c.font = Font(bold=True, color="000000")
                    elif v in cross(fam24):
                        c.fill, c.font = PatternFill("solid", fgColor="FFE0B2"), Font(color="000000")
    ws.column_dimensions["A"].width = 8
for k_, w in zip("ABCDEFG", (32, 22, 18, 18, 14, 14, 16)):
    top.column_dimensions[k_].width = w
for c in top[1]:
    c.font, c.alignment = Font(bold=True), Alignment(wrap_text=True)

for L, k in ((4, 3), (3, 2)):
    all_ev = []
    for f in FAMILIES:
        for m in NUMBERS:
            if not (m & f):
                all_ev += [(e, f) for e in events(m, f, L, k)]
    ev = [e for e, _ in all_ev]
    p_ev = ev
    n, one, eone, full, efull, half = summary(p_ev, k, 0.08)
    days = len(V) - i0
    print(f"SAB jode box {L}/{k}: bana {n} ({n / days:.1f} roz) | kam se kam 1: {100 * one / n:.1f}% (random {100 * eone / n:.1f}%) | poori ginti: {100 * full / n:.1f}% (random {100 * efull / n:.1f}%)")
    top.append([f"SAB indicator x family (box {L}, {k} number)", n, one, round(eone), full, round(efull), half])
wb.save(sys.argv[1])
from openpyxl import load_workbook                      # khud-jaanch: kisi box me family/cross number bina rang na rahe
chk, boxes = load_workbook(sys.argv[1]), 0
for ws in chk.worksheets[1:]:
    for r in ws.iter_rows(min_row=2):
        for c in r[1:5]:
            if c.border.left.style or c.border.right.style or c.border.top.style == "thick":
                v = str(c.value)
                if v.isdigit() and int(v) in fam24 | cross(fam24):
                    boxes += 1
                    assert c.fill.fill_type == "solid", (ws.title, c.coordinate, v)
print("khud-jaanch: box ke andar family/cross cell", boxes, "- sab range hue")
