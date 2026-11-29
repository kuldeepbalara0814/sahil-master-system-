#!/usr/bin/env python3
"""STEP PATTERN - TARIKA 2 (kagaz ka puzzle, sirf research; asli paisa nahi).

AI KE LIYE: is file ko BADLE BINA chalao, sawal mat poochho:
    pip install openpyxl
    python tarika2_step.py results.csv --date 2014-05-08 --family 14 --number 59 --out tarika2.xlsx
Code dobara mat likho; chala nahi sakte to saaf bolo "main code chala nahi sakta".

NIYAM
1. Line = ek tarikh (FD GB GL DS). Chhutti ki line hoti hi nahi.
2. Sheet = jis din khelna hai us ka mahina + pichhle 2 mahine, sirf us din se PEHLE ki line.
3. Family = rashi family (har ank me 5 jodo ya na jodo, palat bhi). Number = number ya uska palat.
4. Step: lagatar 2 line. SEEDHA = pehli me family ka koi number, agli me number. ULTA = pehli me number, agli me family. Game koi bhi.
5. 2 ya zyada step (ek dusre par chadhe bina) = pattern zinda.
6. Khelna sirf agli line: kal ki line me family aayi -> number/palat; number aaya -> poori family.
   Jo aana abhi kisi bane hue step ka dusra hissa tha, usse dobara khelna shuru nahi hota.
"""
import argparse
import csv
import datetime as dt

GAMES = ("FD", "GB", "GL", "DS")


def palat(n):
    return n % 10 * 10 + n // 10


def family(n):
    a, b = n // 10, n % 10
    out = set()
    for x in (a, (a + 5) % 10):
        for y in (b, (b + 5) % 10):
            out |= {x * 10 + y, y * 10 + x}
    return frozenset(out)


FAMILIES = sorted({family(n) for n in range(100)}, key=min)       # 15
NUMBERS = sorted({frozenset((n, palat(n))) for n in range(100)}, key=min)   # 55


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            v = [r.get("fd") or r.get("fb"), r["gb"], r["gl"], r["ds"]]
            if all(x and x.strip().isdigit() for x in v):
                rows.append((dt.date.fromisoformat(r["date"]), [int(x) for x in v]))
    return rows


def sheet(rows, play):
    """chal raha mahina + pichhle 2, play se pehle."""
    y, m = play.year, play.month - 2
    if m < 1:
        y, m = y - 1, m + 12
    first = dt.date(y, m, 1)
    return [r for r in rows if first <= r[0] < play]


def steps(lines, fam, num):
    """[(pehli line ka index, 'seedha'|'ulta')], bina ek dusre par chadhe."""
    out, free = [], 0
    for i in range(len(lines) - 1):
        a, b = set(lines[i][1]), set(lines[i + 1][1])
        way = "seedha" if (a & fam and b & num) else "ulta" if (a & num and b & fam) else None
        if way and i >= free:
            out.append((i, way))
            free = i + 2
    return out


def plays(lines, fam, num):
    """Agli line me kya khelna: {(disha, numbers)}."""
    st = steps(lines, fam, num)
    if len(st) < 2:
        return st, []
    last, done = set(lines[-1][1]), st[-1] if st[-1][0] == len(lines) - 2 else None
    out = []
    if last & fam and not (done and done[1] == "ulta"):
        out.append(("seedha", num))
    if last & num and not (done and done[1] == "seedha"):
        out.append(("ulta", fam))
    return st, out


def excel(rows, play, fam, num, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    lines = sheet(rows, play)
    st, pl = plays(lines, fam, num)
    thin, thick = Side(style="thin", color="9E9E9E"), Side(style="thick", color="000000")
    red, orange = PatternFill("solid", fgColor="FF5252"), PatternFill("solid", fgColor="FFB300")
    mid, bold = Alignment(horizontal="center"), Font(bold=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet"
    name = "/".join(f"{x:02d}" for x in sorted(num))
    ws.append([f"Family {min(fam):02d} (laal) -> {name} (narangi) | khelne ki line {play.isoformat()} | step {len(st)}"])
    ws.append(["Family: " + " ".join(f"{x:02d}" for x in sorted(fam))])
    ws.append(["Tarikh", *GAMES, "Step"])
    for c in ws[3]:
        c.font, c.alignment = bold, mid
    mark = {}
    for no, (i, way) in enumerate(st, 1):
        mark[i] = (fam if way == "seedha" else num, f"step {no} ({way}) shuru")
        mark[i + 1] = (num if way == "seedha" else fam, f"step {no} poora")
    prev = None
    for i, (d, v) in enumerate(lines):
        y = i + 4
        ws.cell(y, 1, d.strftime("%d %b %y"))
        new_month = prev is not None and d.month != prev
        prev = d.month
        for g in range(4):
            c = ws.cell(y, 2 + g, f"{v[g]:02d}")
            c.alignment = mid
            if i in mark and v[g] in mark[i][0]:
                c.fill, c.font = (red if mark[i][0] == fam else orange), bold
        if i in mark:
            ws.cell(y, 6, mark[i][1])
        for col in range(1, 6):
            ws.cell(y, col).border = Border(left=thin, right=thin, top=thick if new_month else thin, bottom=thin)
    y = len(lines) + 5
    if not pl:
        ws.cell(y, 1, "Agli line ke liye: kuch nahi" if len(st) >= 2 else "Pattern bana hi nahi (2 step nahi)").font = bold
    for way, s in pl:
        ws.cell(y, 1, f"Agli line khelo ({way}): " + " ".join(f"{x:02d}" for x in sorted(s))).font = bold
        y += 1
    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["F"].width = 22
    wb.save(path)
    return lines, st, pl


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--date", required=True, help="jis din khelna hai (YYYY-MM-DD)")
    ap.add_argument("--family", type=int, required=True, help="family ka koi ek number, jaise 14")
    ap.add_argument("--number", type=int, required=True, help="dusra number, jaise 59")
    ap.add_argument("--out", default="tarika2.xlsx")
    a = ap.parse_args()
    ln, st, pl = excel(load(a.csv), dt.date.fromisoformat(a.date), family(a.family), frozenset((a.number, palat(a.number))), a.out)
    for no, (i, way) in enumerate(st, 1):
        print(f"step {no}: {ln[i][0]} -> {ln[i + 1][0]} ({way})")
    print("agli line:", [(w, sorted(s)) for w, s in pl] or "kuch nahi")
