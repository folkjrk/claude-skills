---
name: api-contract-sync
description: Build an Excel sync sheet that agrees an API contract with another team — what we send and receive on each endpoint, compared field by field with the spec they gave us (OpenAPI .yaml), what they must change, and the questions they must answer. One sheet per endpoint, generated from a JSON definition by a bundled script, and imported back from the workbook after hand edits. Use when the user wants to confirm an integration with a partner team ("sync กับทีม OCR", "ทำ excel confirm", "เทียบกับ spec ที่เขาให้มา"), or to update such a workbook.
user-invocable: true
---

# API Contract Sync Sheet

The workbook is for the **partner team**. Someone on it must open one endpoint
sheet and see at once: what is sent, what is returned, what differs from their
spec, and what they must change. Everything else is noise.

**The workbook is the source of truth.** The user edits it by hand in Excel.
Before any change, import the current workbook into a definition, edit the
definition, rebuild, and diff — never rebuild from an old definition.

## Inputs to collect

1. The partner's spec (`.yaml` / `.json` OpenAPI): read it whole first. Every
   "เทียบ spec" cell is checked against it, never from memory.
2. Our side: the endpoints we call and expose, from our code or design docs.
3. Names: our system (`us`, e.g. DPP) and the partner (`partner`, e.g. OCR).
4. An existing workbook, if there is one (often in `~/Downloads`, edited by the user).

## Workbook layout (final, agreed with the user — do not add sheets, rows or columns)

Sheet order: `Question`, then each endpoint in call order, with value tables
placed next to the endpoint that uses them, then `error_code`. Example:
`Question · POST claims · claims_form · webhook · GET inquiry · error_code`.
No summary sheet, no legend sheet, no intro lines.

### `Question`

```
row 1   # | เรื่อง | คำถาม | อธิบายสั้น | ดูชีต        (dark blue header)
row 2+  one question per row; ดูชีต = sheet name as plain text
```

Only questions whose answer changes what we build. No answer column unless the user asks.

### Endpoint sheet (one per endpoint, named like `POST claims`, `webhook`, `GET inquiry`)

```
A1   <METHOD> <path>  (<from> → <to>)
     (blank)
A3   Request ที่ <us> ส่ง           B3   Response <code> ที่ <partner> ตอบ
A4   <one cell: HTTP lines + JSON>   B4   <one cell: HTTP lines + JSON>
     (blank)
     Request
     ส่วน | field | type | ตัวอย่าง | คืออะไร | เทียบ spec | <partner> ต้องแก้
     ...
     (blank)
     Response
     ส่วน | field | type | ตัวอย่าง | คืออะไร | เทียบ spec | <partner> ต้องแก้
     ...
```

- No intro line, no "บังคับ" column, no legend.
- The example is one cell per side: request/status line, headers, blank line, pretty JSON
  (or `name = value` lines for multipart). Consolas, grey fill. A webhook we host shows
  two request examples side by side (ผลผ่าน / ผลไม่ผ่าน).
- `ส่วน`: `header`, `path`, `query`, `form`, `body`, `202 body`, `error`, `status`, `URL`.
- Webhooks we host: the request table is what the partner sends, the response table is
  our status codes; `<partner> ต้องแก้` there says what the partner does (`ไม่ส่งซ้ำ`).

### Value tables (e.g. `claims_form`, `error_code`)

- `claims_form`: header on row 1 (`formtype | ชื่อฟอร์ม | ruleId | doc_type ที่รับ`); a form's
  code and name appear on its first row only (`group_cols`); several doc_types of one
  ruleId go in one cell as `CODE (ชื่อไทย), CODE (ชื่อไทย)`.
- `error_code`: title on row 1, header on row 3; the partner's column is yellow, plus
  six blank yellow rows for codes we did not list.

### Colours and the เทียบ spec column

| Row kind | Fill | เทียบ spec text |
|---|---|---|
| same as spec | none | `เหมือน` |
| added beyond spec | green `C6EFCE` | `เพิ่ม` (+ `: reason` if not obvious) |
| changed from spec | orange `FCE4D6` | `เปลี่ยน: <what the spec says now>` |
| in spec, we don't use | grey `E7E6E6`, strikethrough grey text | `ตัด: <us> ไม่ส่ง` |
| partner fills in | yellow `FFFF00` | — |

## Writing rules (learned the hard way)

- **Every claim must exist.** Do not describe calls, fields or behaviour that neither
  side has (e.g. a delete endpoint). When a user action in *our* system triggers a
  call, name it as ours: "ผู้ใช้ลบหน้าใน DPP → DPP ส่งคำขอใหม่", never "ลบ", which
  reads as an API call to the partner.
- **Do not push our internal decisions onto the partner** unless their output depends
  on it. Ask the user before stating "partner must use our names/values".
- **Ask only what changes our build.** Drop questions about things we can't use or
  already decided; drop sections the user says are not needed, everywhere they appear.
- Short Thai phrases, one fact per cell. Keep technical names (`field`, `status`, codes) in English.
- `ตัวอย่าง` holds a value, not a sentence; long IDs truncated `5b116824-…`.
- Spec quotes: cite what the spec actually says (`spec รับ file 1 ไฟล์`, `spec บังคับเสมอ`).
- A response that is the same body as another endpoint: one row pointing to that sheet
  (`เหมือน body ของ webhook`), not a repeated table.
- When the user hands over a workbook or a CSV export and says "this is what I want",
  copy it as-is to the target path and make the definition reproduce it (diff = 0).
  Do not restyle or "improve" it.

## Scripts

```bash
python3 -m venv <scratch>/xlvenv && <scratch>/xlvenv/bin/pip install -q openpyxl   # once; system pip may be blocked (PEP 668)
PY=<scratch>/xlvenv/bin/python; S=<skill-dir>/scripts

# 1. workbook (maybe hand-edited) -> definition
$PY $S/import_sync_xlsx.py current.xlsx def.json --us DPP --partner OCR --spec "<spec file (version)>"
# 2. edit def.json
# 3. definition -> workbook; the third argument diffs the result against a workbook, cell by cell
$PY $S/build_sync_xlsx.py def.json out.xlsx [current.xlsx]
```

Definition format: [references/definition-example.json](references/definition-example.json)
(the real DPP × OCR workbook). `sheets` is ordered; each has `type`:
`questions`, `endpoint`, `table`, or `summary` (optional, not in the agreed layout).
Field rows are `[kind, ส่วน, field, type, ตัวอย่าง, คืออะไร, diff, ต้องแก้]` with kind
`null` (same), `"add"`, `"chg"`, `"cut"`; `diff` is the text after `เพิ่ม:` / `เปลี่ยน:` / `ตัด:`.

After building:
1. `bad links: []` and, when diffing, only the differences you meant to make.
2. Spot-check each endpoint sheet against the spec once more.
3. If the target is open in Excel (`~$<name>.xlsx` lock file exists), tell the user to
   close it **without saving** and reopen; saving from Excel overwrites the build.
   Never stage the `~$…xlsx` lock file.
4. Back up the previous workbook to the scratchpad before overwriting it, and give the path.

Small edits (delete a row, fix a cell) may be done in place with openpyxl instead:
back up first, assert the row's key text before deleting, shift row heights and reset
hyperlink refs after `delete_rows`.
