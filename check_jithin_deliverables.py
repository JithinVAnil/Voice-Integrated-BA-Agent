"""Check Jithin's delivered question_bank.json + prompt_v3.md markers."""
import json
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PKG = r"D:\Projects\voice_enabled\iConnect_BRD_Template_Package"

# --- question bank ---
d = json.load(open(rf"{PKG}\question_bank.json", encoding="utf-8"))
print("VALID JSON | top-level keys:", list(d.keys()))
print("version:", d.get("version") or d.get("schema_version"))

for k in ("opening_questions", "role_question_sets", "follow_up_rules",
          "general_prompts", "closing_questions"):
    v = d.get(k)
    if isinstance(v, dict):
        print(f"  {k}: dict keys={list(v.keys())[:8]}")
    elif isinstance(v, list):
        print(f"  {k}: list len={len(v)}")
    else:
        print(f"  {k}: *** MISSING ***")

rqs = d.get("role_question_sets") or {}
for role, val in rqs.items():
    if isinstance(val, dict):
        n = len(val.get("questions") or val.get("core_questions") or [])
        print(f"    role '{role}': keys={list(val.keys())}, questions={n}")
    elif isinstance(val, list):
        print(f"    role '{role}': list len={len(val)}")

fu = d.get("follow_up_rules") or {}
if isinstance(fu, dict):
    print("  follow_up_rules.triggers:", len(fu.get("triggers") or []))
    print("  follow_up_rules keys:", list(fu.keys()))

# counts of question ids
def count_ids(obj):
    n = 0
    if isinstance(obj, dict):
        if "id" in obj and ("question" in obj or "text" in obj or "prompt" in obj):
            n += 1
        for v in obj.values():
            n += count_ids(v)
    elif isinstance(obj, list):
        for v in obj:
            n += count_ids(v)
    return n

print("total question-like items with id:", count_ids(d))

# --- prompt markers ---
text = open(rf"{PKG}\prompt_v3.md", encoding="utf-8").read()
b = re.search(r"^#? ?BEGIN_AGENT_PROMPT\s*$", text, re.M)
e = re.search(r"^#? ?END_AGENT_PROMPT\s*$", text, re.M)
print()
print("prompt_v3.md | BEGIN:", bool(b), "| END:", bool(e))
if b and e:
    inner = text[b.end():e.start()].strip()
    print("extracted instructions chars:", len(inner))
    print("first line:", inner.splitlines()[0])
    print("last line:", inner.splitlines()[-1])
    open(rf"{PKG}\agent_instructions_v3.txt", "w", encoding="utf-8", newline="\n").write(inner + "\n")
    print("wrote:", rf"{PKG}\agent_instructions_v3.txt")
