"""One-off: rebuild the Summary section of update_status_excel.py.

Fixes three bugs in the previous recalc block:
  1. Total steps / owner split were never recalculated (stale 32 vs actual 23)
  2. Scope row duplicated (append-guard scanned rows 1-12, Scope lived at row 13)
  3. Owner labels inconsistent ("Jithin + Naman" vs "Naman + Jithin", etc.)

Replaces everything from "# Recalculate summary sheet" up to "wb.save(PATH)"
with an idempotent full rebuild. Uses chr() instead of \\u escapes to avoid
source-encoding ambiguity.
"""
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = r"D:\Projects\voice_enabled\update_status_excel.py"
START = "# Recalculate summary sheet"
END = "wb.save(PATH)"

NEW_TAIL = '''# --- Normalise owner labels so the owner split groups cleanly ---
from collections import Counter

OWNER_CANON = {
    "Jithin + Naman": "Naman + Jithin",
    "Nikhil (approver) + Naman (recorded)": "Nikhil (approver) + Naman",
}
TICK = chr(0x2714)
BOX = chr(0x2610)

owners = Counter()
for row in ws.iter_rows(min_row=2):
    if not row[0].value or row[6].value not in (TICK, BOX):
        continue  # skip phase-header rows (they carry no Done mark)
    cell = row[3]
    if isinstance(cell.value, str) and cell.value.strip() in OWNER_CANON:
        cell.value = OWNER_CANON[cell.value.strip()]
    owners[str(cell.value).strip() if cell.value else "(unassigned)"] += 1

# --- Rebuild the Summary sheet from scratch (idempotent, no duplicate rows) ---
done = sum(1 for r in ws.iter_rows(min_row=2) if r[0].value and r[6].value == TICK)
total = sum(1 for r in ws.iter_rows(min_row=2) if r[0].value and r[6].value in (TICK, BOX))
if "Summary" in wb.sheetnames:
    s = wb["Summary"]
    s.delete_rows(1, s.max_row)
    summary_rows = [
        ["Project Status Summary", None],
        ["Total steps", total],
        ["Completed (green tick)", done],
        ["Pending", total - done],
        ["Progress", f"{done / total:.0%}" if total else "0%"],
        [None, None],
        ["Owner split", None],
    ]
    summary_rows += [[name, count]
                     for name, count in sorted(owners.items(), key=lambda kv: (-kv[1], kv[0]))]
    summary_rows += [
        [None, None],
        ["Scope", "Demo (Phases 1-5); Phase 2 items live in 'Phase 2 Backlog' sheet"],
    ]
    for r in summary_rows:
        s.append(r)
    s["A1"].font = Font(bold=True)
    s["A7"].font = Font(bold=True)

'''

src = open(PATH, encoding="utf-8").read()
i0 = src.find(START)
i1 = src.find(END)
if i0 == -1 or i1 == -1 or i1 <= i0:
    print(f"MARKERS NOT FOUND: start={i0} end={i1}")
    sys.exit(1)

patched = src[:i0] + NEW_TAIL + src[i1:]
open(PATH, "w", encoding="utf-8", newline="").write(patched)
print(f"Replaced {i1 - i0} chars with new tail ({len(NEW_TAIL)} chars).")
