"""One-off: rewrite the summary/recalc + Phase-2-backlog section of update_status_excel.py.

The file stores tick/box marks as literal \\u2714 / \\u2610 escape text, which makes
the edit tool's exact matching awkward, so this patcher locates the section by line
markers and replaces it wholesale.
"""
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = r"D:\Projects\voice_enabled\update_status_excel.py"
START = "# Recalculate summary sheet"
END = 'wb.save(PATH)'

NEW_SECTION = '''# --- Move Phase 2 / post-demo rows to their own sheet (demo scope = Phases 1-5) ---
PHASE2_STEPS = {"28", "29", "30", "31", "32"}
if "Phase 2 Backlog" in wb.sheetnames:
    backlog = wb["Phase 2 Backlog"]
else:
    backlog = wb.create_sheet("Phase 2 Backlog")
    backlog.append(["Step", "What is this step", "Tools/Model used", "Owner",
                    "How much left", "Notes", "Done"])
    for c in backlog[1]:
        c.font = Font(bold=True)

moved = 0
rows_to_delete = []
for row in ws.iter_rows(min_row=2):
    v = row[0].value
    if isinstance(v, str) and v.split(".")[0].strip() in PHASE2_STEPS:
        values = [c.value for c in row[:7]]
        if not any(b[0].value == values[0] for b in backlog.iter_rows(min_row=2)):
            backlog.append(values)
            moved += 1
        rows_to_delete.append(row[0].row)
for ridx in sorted(rows_to_delete, reverse=True):
    ws.delete_rows(ridx)
if moved:
    print(f"Phase 2 backlog: moved {moved} rows (steps 28-32) to 'Phase 2 Backlog' sheet")

# Recalculate summary sheet
done = sum(1 for r in ws.iter_rows(min_row=2) if r[0].value and r[6].value == "\\u2714")
total = sum(1 for r in ws.iter_rows(min_row=2) if r[0].value and r[6].value in ("\\u2714", "\\u2610"))
if "Summary" in wb.sheetnames:
    s = wb["Summary"]
    scope_updated = False
    for row in s.iter_rows(min_row=1, max_row=12):
        if row[0].value == "Completed (green tick)":
            row[1].value = done
        elif row[0].value == "Pending":
            row[1].value = total - done
        elif row[0].value == "Progress" and total:
            row[1].value = f"{done / total:.0%}"
        elif row[0].value == "Scope":
            row[1].value = "Demo (Phases 1-5); Phase 2 items live in 'Phase 2 Backlog' sheet"
            scope_updated = True
    if not scope_updated:
        s.append(["Scope", "Demo (Phases 1-5); Phase 2 items live in 'Phase 2 Backlog' sheet"])

'''

src = open(PATH, encoding="utf-8").read()
i0 = src.find(START)
i1 = src.find(END)
if i0 == -1 or i1 == -1 or i1 <= i0:
    print(f"MARKERS NOT FOUND: start={i0} end={i1}")
    sys.exit(1)

patched = src[:i0] + NEW_SECTION + src[i1:]
open(PATH, "w", encoding="utf-8", newline="").write(patched)
print(f"Replaced {i1 - i0} chars with new section ({len(NEW_SECTION)} chars).")
