"""Read a sync workbook (built by build_sync_xlsx.py, then edited by hand in Excel)
back into a JSON definition, so the next build keeps the hand edits.

usage: import_sync_xlsx.py workbook.xlsx definition.json --us DPP --partner OCR --spec "<spec file (version)>"

Row kinds on endpoint sheets come from the "เทียบ spec" text (เพิ่ม / เปลี่ยน / ตัด),
not from cell colours, because Excel may store an edited fill as a theme colour.
"""
import argparse
import json

from openpyxl import load_workbook


def val(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).replace("\xa0", " ").strip()


def row_vals(ws, r, n):
    return [val(ws.cell(r, c).value) for c in range(1, n + 1)]


def col_widths(ws, n):
    out = []
    for c in range(1, n + 1):
        dim = ws.column_dimensions.get(chr(64 + c))
        out.append(round(dim.width, 1) if dim and dim.width else 13)
    return out


def is_fill(cell, rgb):
    return cell.fill.fill_type == "solid" and isinstance(cell.fill.fgColor.rgb, str) and cell.fill.fgColor.rgb.endswith(rgb)


def read_questions(ws):
    rows = []
    for r in range(2, ws.max_row + 1):
        num, topic, q, why, sheet = row_vals(ws, r, 5)
        if not (topic or q):
            continue
        rows.append([int(num) if num.isdigit() else num or None, topic, q, why, sheet])
    s = {"type": "questions", "sheet": ws.title, "rows": rows, "widths": col_widths(ws, 5)}
    answer = val(ws.cell(1, 6).value)
    if answer:
        s["answer_col"] = answer
        s["widths"] = col_widths(ws, 6)
    return s


KINDS = {"เพิ่ม": "add", "เปลี่ยน": "chg", "ตัด": "cut"}


def read_endpoint(ws):
    examples = []
    c = 1
    while val(ws.cell(3, c).value):
        examples.append([val(ws.cell(3, c).value), str(ws.cell(4, c).value or "").replace("\xa0", " ")])
        c += 1
    tables, r = [], 6
    while r <= ws.max_row:
        label = val(ws.cell(r, 1).value)
        if label and val(ws.cell(r + 1, 1).value) == "ส่วน":
            rows, r = [], r + 2
            while r <= ws.max_row and any(row_vals(ws, r, 7)):
                part, field, typ, example, meaning, diff, todo = row_vals(ws, r, 7)
                kind, _, rest = diff.partition(":")
                kind = KINDS.get(kind.strip())
                rows.append([kind, part, field, typ, example, meaning, rest.strip() if kind else ("" if diff == "เหมือน" else diff), todo])
                r += 1
            tables.append({"label": label, "rows": rows})
        r += 1
    return {"type": "endpoint", "sheet": ws.title, "title": val(ws["A1"].value),
            "examples": examples, "tables": tables, "widths": col_widths(ws, 7)}


def read_table(ws):
    titled = not any(row_vals(ws, 2, ws.max_column)) and any(row_vals(ws, 3, ws.max_column))
    hr = 3 if titled else 1
    headers = [h for h in row_vals(ws, hr, ws.max_column) if h]
    n = len(headers)
    data = [row_vals(ws, r, n) for r in range(hr + 1, ws.max_row + 1)]
    while data and not any(data[-1]) and not is_fill(ws.cell(hr + len(data), 1), "FFFF00"):
        data.pop()
    # a column left blank under a value (form spans several rows) is a group column
    group = [c for c in range(1, n + 1)
             if any(not row[c - 1] and any(row) for row in data[1:]) and data and data[0][c - 1]]
    prev = None
    for row in data:
        if prev and any(row):
            for c in group:
                if not row[c - 1]:
                    row[c - 1] = prev[c - 1]
        if any(row):
            prev = row
    first = hr + 1
    t = {"type": "table", "sheet": ws.title, "headers": headers, "rows": data, "widths": col_widths(ws, n),
         "fill_cols": [c for c in range(1, n + 1) if is_fill(ws.cell(first, c), "FFFF00")],
         "mono_cols": [c for c in range(1, n + 1) if (ws.cell(first, c).font.name or "") == "Consolas"]}
    if group:
        t["group_cols"] = group
    if titled:
        t["title"] = val(ws["A1"].value)
        note = val(ws["A2"].value)
        if note:
            t["note"] = note
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workbook")
    ap.add_argument("out")
    ap.add_argument("--us", required=True)
    ap.add_argument("--partner", required=True)
    ap.add_argument("--spec", default="")
    a = ap.parse_args()
    wb = load_workbook(a.workbook)
    sheets = []
    for ws in wb:
        if val(ws["A1"].value) == "#":
            sheets.append(read_questions(ws))
        elif val(ws["A7"].value) == "ส่วน":
            sheets.append(read_endpoint(ws))
        elif val(ws["A1"].value).startswith("ลำดับ") or val(ws["A4"].value) == "ลำดับการทำงาน":
            raise SystemExit(f"{ws.title}: summary sheets are not imported; keep them in the definition by hand")
        else:
            sheets.append(read_table(ws))
    d = {"us": a.us, "partner": a.partner, "spec": a.spec, "sheets": sheets}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("imported", [(s["type"], s["sheet"]) for s in sheets])


if __name__ == "__main__":
    main()
