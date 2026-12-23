---
name: api-contract-sync
description: Build an Excel sync sheet that agrees an API contract with another team — what we send and receive on each endpoint, compared field by field with the spec they gave us (OpenAPI .yaml), what they must change, and the questions they must answer. One sheet per endpoint, generated from a JSON definition by a bundled script. Use when the user wants to confirm an integration with a partner team ("sync กับทีม OCR", "ทำ excel confirm", "เทียบกับ spec ที่เขาให้มา"), or to update such a workbook.
user-invocable: true
---

# API Contract Sync Sheet

The workbook is for the **partner team**. Someone on it must open one endpoint
sheet and see at once: what is sent, what is returned, what differs from their
spec, and what they must change. Everything else is noise.

## Inputs to collect

1. The partner's spec (`.yaml` / `.json` OpenAPI): read it whole first. Every
   "เทียบ spec" cell is checked against it, never from memory.
2. Our side: the endpoints we call and expose, from our code or design docs.
3. Names: our system (`us`, e.g. DPP) and the partner (`partner`, e.g. OCR).

## Workbook layout

| Sheet | Contents |
|---|---|
| `สรุป` | Flow (step, direction, endpoint, when, sheet link) · rules (short bullets) · colour legend · **list of differences from spec**, one row each, with yellow cells for the partner to confirm |
| one per endpoint, named like `POST claims`, `webhook`, `GET inquiry` | the endpoint layout below |
| value tables (e.g. `ค่าที่ DPP ส่ง`, `error code`) | enum values we send / codes we need, with a yellow column for the partner |
| `ถาม` | only questions whose answer changes what we build; yellow answer column; link to the sheet it is about |

### Endpoint sheet (final layout — do not add rows or columns)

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

- No intro line, no "บังคับ" column, no legend on endpoint sheets (the legend is on `สรุป`).
- The example is one cell per side: HTTP request/status line, headers, blank line, pretty JSON (or `name = value` lines for multipart). Consolas, grey fill.
- `ส่วน`: `header`, `path`, `query`, `form`, `body`, `202 body`, `error`, `status`, `URL`.
- Webhooks we host: the request table is what the partner sends, the response table is our status codes.

### Colours and the เทียบ spec column

| Row kind | Fill | เทียบ spec text |
|---|---|---|
| same as spec | none | `เหมือน` |
| added beyond spec | green `C6EFCE` | `เพิ่ม` (+ `: reason` if not obvious) |
| changed from spec | orange `FCE4D6` | `เปลี่ยน: <what the spec says now>` |
| in spec, we don't use | grey `E7E6E6`, strikethrough grey text | `ตัด: <us> ไม่ส่ง` |
| partner fills in | yellow `FFFF00` | — |

## Writing rules (learned the hard way)

- **`<partner> ต้องแก้` is filled only on coloured rows.** A `เหมือน` row leaves it blank.
  Behaviour the partner already has (retry, not retry) goes in `คืออะไร`, not there.
- **Every claim must exist.** Do not describe calls, fields or behaviour that neither
  side has (e.g. a delete endpoint). When a user action in *our* system triggers a
  call, name it as ours: "ผู้ใช้ลบหน้าใน DPP → DPP ส่งคำขอใหม่", never "ลบ", which
  reads as an API call to the partner.
- **Do not push our internal decisions onto the partner** unless their output depends
  on it. Ask the user before stating "partner must use our names/values".
- **Ask only what changes our build.** Drop questions about things we can't use or
  already decided; drop sections the user says are not needed, everywhere they appear
  (row, linked sheet, summary row, links).
- Short Thai phrases, one fact per cell. Keep technical names (`field`, `status`, codes) in English.
- `ตัวอย่าง` holds a value, not a sentence; long IDs truncated `5b116824-…`.
- Spec quotes: cite what the spec actually says (`spec รับ file 1 ไฟล์`, `spec บังคับเสมอ`).
- A response that is the same body as another endpoint: one row pointing to that sheet
  (`เหมือน body ของ webhook`), not a repeated table.

## Build

The script turns a JSON definition into the workbook. Write the definition to the
scratchpad, then build:

```bash
python3 -m venv <scratch>/xlvenv && <scratch>/xlvenv/bin/pip install -q openpyxl   # once; system pip may be blocked (PEP 668)
<scratch>/xlvenv/bin/python <skill-dir>/scripts/build_sync_xlsx.py definition.json out.xlsx
```

Definition format: [references/definition-example.json](references/definition-example.json)
(a full `GET inquiry` sheet, a summary, a value table and questions). Row kinds:
`null` (same), `"add"`, `"chg"`, `"cut"`.

After building:
1. Check every internal link points at an existing sheet (the script prints `bad links: []`).
2. Spot-check each endpoint sheet against the spec once more.
3. If the target file is open in Excel (`~$<name>.xlsx` lock file exists), tell the
   user to close it **without saving** and reopen; saving from Excel overwrites the build.
   Never stage the `~$…xlsx` lock file.
4. Back up the previous workbook to the scratchpad before overwriting it, and give the path.
5. Keep the definition JSON next to the backup so later edits rebuild instead of patching cells.

Small edits to an existing workbook (delete a row, fix a cell) may be done in place
with openpyxl: back up first, assert the row's key text before deleting, shift row
heights and reset hyperlink refs after `delete_rows`, then update the definition JSON
so the next build matches.
