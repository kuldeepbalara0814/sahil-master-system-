"""meri_tarah.py ki Oct sheet + neeche English details: compare S1/S2 -> hint -> PLAY -> box ke andar kya aaya."""
import sys

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

wb = load_workbook(sys.argv[1])
del wb["Sep 2026"]
ws = wb["Oct 2026"]
ws.title = "Pattern Oct 2026"
DETAILS = [
    ("DETAILS", True),
    ("S1 (05-08 Oct): red 87 | orange 24, 29, 92", False),
    ("S2 (13-16 Oct): red 87 | orange 97, 42, 29", False),
    ("COMMON in S1 and S2: box of 4 lines, one 78/87, three numbers of the 24 family", True),
    ("24 family: 24 29 42 47 74 79 92 97", False),
    ("S3 first hint: 17 Oct FD 78  ->  PLAY 24 family (all games) until 20 Oct", True),
    ("Came inside box: 19 Oct GL 47, 20 Oct FD 29. Box closed.", False),
    ("S4 first hint: 28 Oct GB 87  ->  PLAY 24 family (all games) until 01 Nov", True),
    ("Came inside box: 30 Oct FD 74. Box closed.", False),
    ("RULE: the box always starts at the FIRST hint.", True),
    ("RULE: if nothing comes inside the box, the box expires and the pattern is hidden.", False),
    ("Paper puzzle only. Not advice or a prediction.", False),
]
start = ws.max_row + 2
for i, (text, strong) in enumerate(DETAILS):
    ws.merge_cells(start_row=start + i, start_column=1, end_row=start + i, end_column=12)
    c = ws.cell(start + i, 1, text)
    c.font = Font(bold=strong, size=11)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[start + i].height = 30
    if "PLAY" in text:
        c.fill = PatternFill("solid", fgColor="B6D7A8")
for k in "GHIJKL":
    ws.column_dimensions[k].width = 4
wb.save(sys.argv[2])
print(wb.sheetnames, ws.max_row)
