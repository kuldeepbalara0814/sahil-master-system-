"""Dost sheet (user, 29 Nov 2026): kal ki line ke 4 number, har ek ki alag sheet; pichle 6 mahine me wo number
aur uske dost (app wale: 3 poora, 3 teen-mahine, 3 is-mahina) palat samet rang me. Dost ka niyam app jaisa hi.
Sirf dekhne ke liye: aaj ke dost purane mahino par lagte hain; test me random jaisa (patterns/018)."""
import datetime as dt
import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from . import data, friends

MONTHS = 6
PERIODS = (("poora", "poora"), ("last3m", "3 mahine"), ("month", "is mahina"))
LABEL = {"FD": "FB"}                                    # sheet me user ka shabd: FB
COLOUR = {"self": "29B6F6", "poora": "1DE9B6", "last3m": "FFC107", "month": "FF9800"}


def _palat(n):
    return n % 10 * 10 + n // 10


def colours(x, dost):
    """{number: (kis rang, palat hai?)}. Seedha dost palat se pehle; number khud sabse upar."""
    out = {}
    for per, _ in PERIODS:
        for n in dost[per]:
            out.setdefault(n, (per, False))
    for n, (per, _) in list(out.items()):
        out.setdefault(_palat(n), (per, True))
    out[x] = ("self", False)
    if _palat(x) != x:
        out[_palat(x)] = ("self", True)
    return out


def xlsx(rows, fr=None):
    fr = fr or friends.Friends(rows)
    last = rows[-1][0]
    months = [friends.month_start(last, back) for back in range(MONTHS - 1, -1, -1)]
    by = {d: v for d, v, _ in rows}
    thin, thick = Side(style="thin", color="9E9E9E"), Side(style="thick", color="000000")
    mid, bold = Alignment(horizontal="center", vertical="center"), Font(bold=True)

    def fill(c):
        return PatternFill("solid", fgColor=c)

    def edge(g, top=False, bottom=False):          # har mahine ke chaaron taraf mota border
        return Border(left=thick if g == 0 else thin, right=thick if g == 3 else thin,
                      top=thick if top else thin, bottom=thick if bottom else thin)

    wb = Workbook()
    wb.remove(wb.active)
    for game, x in zip(data.GAMES, rows[-1][1]):
        dost = {per: [f["n"] for f in friends.top_friends(fr.cnt[per], x, 3)] for per, _ in PERIODS}
        col = colours(x, dost)
        ws = wb.create_sheet(f"{LABEL.get(game, game)} {x:02d}")
        ws["A1"] = f"{LABEL.get(game, game)} ka {x:02d} ({last.isoformat()}) aur uske dost - sirf dekhne ke liye; test me random jaisa"
        ws["A1"].font = bold
        names = [("self", f"{x:02d} / palat")] + [(per, nm + ": " + " ".join(f"{n:02d}" for n in dost[per])) for per, nm in PERIODS]
        for i, (key, text) in enumerate(names):
            ws.merge_cells(start_row=2, start_column=2 + i * 5, end_row=2, end_column=6 + i * 5)
            c = ws.cell(2, 2 + i * 5, text)
            c.fill, c.font = fill(COLOUR[key]), bold
        ws["A3"] = "Tirchha number = palat"
        ws.cell(5, 1, "Date").font = bold
        for m, first in enumerate(months):
            c0 = 2 + m * 4
            head = fill("4FC3F7" if m % 2 == 0 else "B3E5FC")
            ws.merge_cells(start_row=4, start_column=c0, end_row=4, end_column=c0 + 3)
            for g in range(4):
                c = ws.cell(4, c0 + g)
                c.border, c.fill = edge(g, top=True), head
                c = ws.cell(5, c0 + g, LABEL.get(data.GAMES[g], data.GAMES[g]))
                c.border, c.fill, c.font, c.alignment = edge(g, bottom=True), head, bold, mid
            c = ws.cell(4, c0, first.strftime("%b-%y"))
            c.font, c.alignment = bold, mid
        for day in range(1, 32):
            ws.cell(5 + day, 1, day).font = bold
            for m, first in enumerate(months):
                try:
                    vals = by.get(dt.date(first.year, first.month, day))
                except ValueError:
                    vals = None
                for g in range(4):
                    c = ws.cell(5 + day, 2 + m * 4 + g)
                    c.border, c.alignment = edge(g, bottom=day == 31), mid
                    if vals and vals[g] is not None:
                        c.value = f"{vals[g]:02d}"
                        if vals[g] in col:
                            key, palat = col[vals[g]]
                            c.fill, c.font = fill(COLOUR[key]), Font(bold=True, italic=palat)
        ws.column_dimensions["A"].width = 6
        for i in range(2, 2 + MONTHS * 4):
            ws.column_dimensions[get_column_letter(i)].width = 4.8
        ws.freeze_panes = "B6"
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()
