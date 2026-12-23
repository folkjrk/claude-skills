"""Build an API contract sync workbook from a JSON definition.

usage: build_sync_xlsx.py definition.json out.xlsx [compare.xlsx]

The definition lists sheets in order; each has a "type":
  questions  header on row 1: # | เรื่อง | คำถาม | อธิบายสั้น | ดูชีต
  endpoint   title, request/response examples, field tables
  table      a plain table (enum values, error codes), optional title
  summary    flow, rules and a list of differences (optional sheet)
See ../references/definition-example.json.

With compare.xlsx, prints every cell whose value differs from that workbook
(non-breaking spaces and case of true/false ignored), so a definition can be
checked against a workbook the user edited by hand.
"""
import json
import sys

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink

FONT, MONO = "Tahoma", "Consolas"
HEAD = PatternFill("solid", fgColor="1F4E78")
CODE = PatternFill("solid", fgColor="F2F2F2")
YELLOW = PatternFill("solid", fgColor="FFFF00")
KIND = {
    "add": (PatternFill("solid", fgColor="C6EFCE"), "เพิ่ม"),
    "chg": (PatternFill("solid", fgColor="FCE4D6"), "เปลี่ยน"),
    "cut": (PatternFill("solid", fgColor="E7E6E6"), "ตัด"),
}
_thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)
WRAP = Alignment(wrap_text=True, vertical="top")


def put(ws, r, c, v, boxed=False, **font):
    cell = ws.cell(row=r, column=c, value=v)
    cell.font = Font(name=font.pop("name", FONT), **font)
    cell.alignment = WRAP
    if boxed:
        cell.border = BORDER
    return cell


def link(cell, sheet):
    cell.hyperlink = Hyperlink(ref=cell.coordinate, location=f"'{sheet}'!A1")
    cell.font = Font(name=FONT, color="0563C1", underline="single")


def header(ws, r, cols):
    for c, h in enumerate(cols, 1):
        put(ws, r, c, h, boxed=True, bold=True, color="FFFFFF").fill = HEAD


def widths(ws, ws_widths):
    for c, w in enumerate(ws_widths or [], 1):
        ws.column_dimensions[get_column_letter(c)].width = w


# ------------------------------------------------------------------ questions
def questions_sheet(wb, s, d):
    ws = wb.create_sheet(s["sheet"])
    cols = ["#", "เรื่อง", "คำถาม", "อธิบายสั้น", "ดูชีต"]
    if s.get("answer_col"):
        cols.append(s["answer_col"])
    header(ws, 1, cols)
    for i, row in enumerate(s["rows"], 2):
        num, topic, question, why, sheet = row
        vals = [num if num is not None else i - 1, topic, question, why, sheet]
        if s.get("answer_col"):
            vals.append("")
        for c, v in enumerate(vals, 1):
            cell = put(ws, i, c, v, boxed=True)
            if c == 6:
                cell.fill = YELLOW
        if sheet and s.get("link_sheets"):
            link(ws.cell(row=i, column=5), sheet)
    widths(ws, s.get("widths", [8, 22, 50, 50, 16, 40]))


# ------------------------------------------------------------------ endpoint
def field_table(ws, r, label, rows, partner):
    put(ws, r, 1, label, bold=True, size=12)
    header(ws, r + 1, ["ส่วน", "field", "type", "ตัวอย่าง", "คืออะไร", "เทียบ spec", f"{partner} ต้องแก้"])
    r += 2
    for row in rows:
        kind, part, field, typ, example, meaning, diff, todo = (row + [""] * 8)[:8]
        diff = (KIND[kind][1] + (": " + diff if diff else "")) if kind else (diff or "เหมือน")
        for c, v in enumerate((part, field, typ, example, meaning, diff, todo), 1):
            cut = kind == "cut" and c <= 5
            cell = put(ws, r, c, v, boxed=True, name=MONO if c in (2, 4) else FONT, size=10,
                       strike=cut, color="808080" if cut else None, bold=(c == 6 and bool(kind)))
            if kind:
                cell.fill = KIND[kind][0]
        r += 1
    return r + 1


def endpoint_sheet(wb, e, d):
    ws = wb.create_sheet(e["sheet"])
    put(ws, 1, 1, e["title"], bold=True, size=14)
    lines = 0
    for c, (label, body) in enumerate(e["examples"], 1):
        put(ws, 3, c, label, bold=True)
        put(ws, 4, c, body, name=MONO, size=10).fill = CODE
        lines = max(lines, body.count("\n") + 2)
    ws.row_dimensions[4].height = 15 * lines
    r = 6
    for t in e["tables"]:
        r = field_table(ws, r, t["label"], t["rows"], d["partner"])
    for (r_, c_, sheet) in e.get("links", []):
        link(ws.cell(row=r_, column=c_), sheet)
    widths(ws, e.get("widths", [58, 52, 16, 28, 48, 34, 32]))


# ------------------------------------------------------------------ table
def table_sheet(wb, t, d):
    ws = wb.create_sheet(t["sheet"])
    hr = 1
    if t.get("title"):
        put(ws, 1, 1, t["title"], bold=True, size=14)
        if t.get("note"):
            put(ws, 2, 1, t["note"], size=10, italic=True, color="595959")
        hr = 3
    header(ws, hr, t["headers"])
    yellow, mono, group = set(t.get("fill_cols", [])), set(t.get("mono_cols", [])), t.get("group_cols", [])
    prev = None
    for i, row in enumerate(t["rows"], hr + 1):
        shown = list(row)
        # group_cols: a value equal to the row above is left blank, so a form spans its rows
        if prev is not None and group and all(row[c - 1] == prev[c - 1] for c in group):
            for c in group:
                shown[c - 1] = None
        prev = row
        for c, v in enumerate(shown, 1):
            cell = put(ws, i, c, v, boxed=True, name=MONO if c in mono else FONT)
            if c in yellow or not any(row):
                cell.fill = YELLOW
    widths(ws, t.get("widths"))


# ------------------------------------------------------------------ summary
def legend(ws, r):
    put(ws, r, 1, "สี:", bold=True)
    items = [("add", "เพิ่มจาก spec"), ("chg", "เปลี่ยนจาก spec"), ("cut", "ตัด (ไม่ส่ง / ไม่ใช้)"),
             (None, "ไม่มีสี = เหมือน spec"), ("yellow", "สีเหลือง = ให้ทีมนั้นเติม")]
    for c, (k, label) in enumerate(items, 2):
        cell = put(ws, r, c, label, boxed=True, size=10)
        if k == "yellow":
            cell.fill = YELLOW
        elif k:
            cell.fill = KIND[k][0]


def summary_sheet(wb, s, d):
    ws = wb.create_sheet(s["sheet"])
    put(ws, 1, 1, s["title"], bold=True, size=14)
    put(ws, 2, 1, f"spec ที่เทียบ: {d['spec']}", size=10, color="595959")
    r = 4
    put(ws, r, 1, "ลำดับการทำงาน", bold=True, size=12)
    header(ws, r + 1, ["ขั้น", "ทิศ", "endpoint", "เมื่อไหร่", "ดูชีต"])
    r += 2
    for i, (direction, endpoint, when, sheet) in enumerate(s["flow"], 1):
        for c, v in enumerate((str(i), direction, endpoint, when, sheet), 1):
            put(ws, r, c, v, boxed=True, name=MONO if c == 3 else FONT)
        if sheet:
            link(ws.cell(row=r, column=5), sheet)
        r += 1
    if s.get("rules"):
        r += 1
        put(ws, r, 1, "กติกา", bold=True, size=12)
        for rule in s["rules"]:
            r += 1
            put(ws, r, 1, "•")
            put(ws, r, 2, rule)
            ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=8)
        r += 1
    r += 1
    put(ws, r, 1, f"สิ่งที่ต่างจาก spec ({d['partner']} ต้องแก้)", bold=True, size=12)
    legend(ws, r + 1)
    header(ws, r + 2, ["#", "endpoint", "ประเภท", "ต่างอย่างไร", "เพื่ออะไร", "ดูชีต",
                       f"{d['partner']} ยืนยัน (ได้ / ไม่ได้)", f"หมายเหตุ {d['partner']}"])
    r += 3
    for i, (kind, endpoint, what, why, sheet) in enumerate(s["diffs"], 1):
        for c, v in enumerate([str(i), endpoint, KIND[kind][1], what, why, sheet, "", ""], 1):
            cell = put(ws, r, c, v, boxed=True, name=MONO if c == 2 else FONT, bold=(c == 3))
            if c == 3:
                cell.fill = KIND[kind][0]
            if c in (7, 8):
                cell.fill = YELLOW
        if sheet:
            link(ws.cell(row=r, column=6), sheet)
        r += 1
    widths(ws, [6, 26, 12, 60, 44, 16, 22, 36])


BUILD = {"questions": questions_sheet, "endpoint": endpoint_sheet, "table": table_sheet, "summary": summary_sheet}


# ------------------------------------------------------------------ checks
def check_links(path):
    wb = load_workbook(path)
    names = set(wb.sheetnames)
    return [(s.title, c.coordinate) for s in wb for row in s.iter_rows() for c in row
            if c.hyperlink and (c.hyperlink.location or "").split("!")[0].strip("'") not in names]


def norm(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return str(v).lower()
    return str(v).replace("\xa0", " ").strip()


def compare(built, other):
    a, b = load_workbook(built), load_workbook(other)
    diffs = []
    if a.sheetnames != b.sheetnames:
        diffs.append(("sheets", a.sheetnames, b.sheetnames))
    for name in a.sheetnames:
        if name not in b.sheetnames:
            continue
        wa, wb_ = a[name], b[name]
        for r in range(1, max(wa.max_row, wb_.max_row) + 1):
            for c in range(1, max(wa.max_column, wb_.max_column) + 1):
                x, y = norm(wa.cell(r, c).value), norm(wb_.cell(r, c).value)
                if x != y:
                    diffs.append((f"{name}!{get_column_letter(c)}{r}", x, y))
    return diffs


def main():
    src, out = sys.argv[1], sys.argv[2]
    with open(src, encoding="utf-8") as f:
        d = json.load(f)
    wb = Workbook()
    wb.remove(wb.active)
    for s in d["sheets"]:
        BUILD[s["type"]](wb, s, d)
    wb.save(out)
    print("saved", out, wb.sheetnames)
    print("bad links:", check_links(out))
    if len(sys.argv) > 3:
        diffs = compare(out, sys.argv[3])
        for x in diffs:
            print("  diff", x)
        print("differences from", sys.argv[3], ":", len(diffs))


if __name__ == "__main__":
    main()
