"""Aaj (khelne ki line) ke liye tarika 2 ke sab pattern, jinpar kal ki line se khelna banta hai. Chunne ki shart abhi user se seekhni hai."""
import sys
import datetime as dt
from collections import Counter

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from tarika2_step import FAMILIES, GAMES, NUMBERS, load, plays, sheet

rows = load('../../data/results.csv')
play = dt.date(2026, 11, 29)
lines = sheet(rows, play)
fmt = lambda s: " ".join(f"{x:02d}" for x in sorted(s))
out = []
for f in FAMILIES:
    for m in NUMBERS:
        st, pl = plays(lines, f, m)
        for way, S in pl:
            desc, games = [], []
            for i, w in st:
                first, second = (f, m) if w == "seedha" else (m, f)
                a = next(g for g in range(4) if lines[i][1][g] in first)
                b = next(g for g in range(4) if lines[i + 1][1][g] in second)
                games.append((GAMES[a], GAMES[b]))
                desc.append(f"{lines[i][0]:%d %b} {GAMES[a]} {lines[i][1][a]:02d} -> {GAMES[b]} {lines[i + 1][1][b]:02d} ({w})")
            out.append(dict(f=f, m=m, way=way, S=S, n=len(st), all_way=all(w == way for _, w in st),
                            same_game=len(set(games[-2:])) == 1, gap=st[-1][0] - st[-2][0], age=len(lines) - 2 - st[-1][0], desc=desc))
out.sort(key=lambda r: (not r["same_game"], not r["all_way"], r["n"] != 2, r["age"], min(r["f"]), min(r["m"])))
nums = set().union(*[r["S"] for r in out]) if out else set()
print("kal ki line", lines[-1][0], lines[-1][1], "| pattern jinpar aaj khelna banta hai:", len(out), "| alag number:", len(nums))
print("sirf 2 step wale:", sum(r["n"] == 2 for r in out), "| aakhri 2 step ek hi game-jodi:", sum(r["same_game"] for r in out))
strict = [r for r in out if r["same_game"] and r["all_way"]]
print("same game + ek hi disha:", len(strict), "| number:", len(set().union(*[r["S"] for r in strict])) if strict else 0)
for r in strict:
    print(" ", f"{min(r['f']):02d} family / {fmt(r['m'])} | khelo {fmt(r['S'])} | step {r['n']} | " + " ; ".join(r["desc"][-3:]))
wb = Workbook()
ws = wb.active
ws.title = "Aaj ke pattern"
ws.append([f"Khelne ki line {play:%d %b %Y} (data {lines[-1][0]:%d %b} tak) - tarika 2; {len(out)} pattern, {len(nums)} alag number. Chunne ki shart abhi baaki."])
head = ["Khelo", "Family", "Number", "Disha", "Kitne step", "Aakhri 2 step same game?", "Sab step ek disha?", "Aakhri 2 step ki duri (line)", "Aakhri step kitni line pehle", "Step (purane se naye)"]
ws.append(head)
for c in ws[2]:
    c.font, c.fill, c.alignment = Font(bold=True), PatternFill("solid", fgColor="4FC3F7"), Alignment(wrap_text=True)
for r in out:
    ws.append([fmt(r["S"]), fmt(r["f"]), fmt(r["m"]), r["way"], r["n"], "haan" if r["same_game"] else "", "haan" if r["all_way"] else "", r["gap"], r["age"], " ; ".join(r["desc"])])
for k, w in zip("ABCDEFGHIJ", (24, 26, 9, 8, 8, 12, 10, 12, 12, 110)):
    ws.column_dimensions[k].width = w
ws.freeze_panes = "B3"
ws.auto_filter.ref = f"A2:J{ws.max_row}"
wn = wb.create_sheet("Number ginti")
wn.append(["Number", "Kitne pattern ne diya"])
for n, c in sorted(Counter(x for r in out for x in r["S"]).items(), key=lambda t: (-t[1], t[0])):
    wn.append([f"{n:02d}", c])
wb.save(sys.argv[1])
