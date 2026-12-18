"""Build the project overview document: problem, solution, architecture, users.

Run with the pipeline venv:  .venv-live\\Scripts\\python.exe build_overview_docx.py
"""
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = r"D:\Projects\voice_enabled\Voice-Integrated-BA-Agent\High_Level_Architect.docx"
LOGO = r"D:\Projects\voice_enabled\Voice-Integrated-BA-Agent\assets\image1.png"

BLUE = RGBColor(0x1F, 0x4E, 0x79)      # headings
DKBLUE = "1F4E79"
LIGHT = "DCE6F1"                        # box fill
GREY = "F2F2F2"


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def no_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        borders.append(el)
    tblPr.append(borders)


def box(doc, title, desc, fill=LIGHT):
    """One diagram box: a single-cell shaded table with bold title + description."""
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.cell(0, 0)
    c.width = Cm(15)
    shade(c, fill)
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title)
    r.bold = True
    r.font.size = Pt(12)
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    p2 = c.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run(desc)
    r2.font.size = Pt(10)
    r2.font.color.rgb = RGBColor(0x40, 0x40, 0x40)
    return t


def arrow(doc, char="\u2193"):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(char)
    r.bold = True
    r.font.size = Pt(16)
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)


def heading(doc, text):
    h = doc.add_heading(text, level=1)
    for r in h.runs:
        r.font.color.rgb = BLUE
    return h


def body(doc, text):
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(6)
    for r in p.runs:
        r.font.size = Pt(11)
    return p


def bullet(doc, text):
    p = doc.add_paragraph(text, style="List Bullet")
    for r in p.runs:
        r.font.size = Pt(11)
    return p


doc = Document()

# ---------- Header: logo + company name ----------
hdr = doc.add_paragraph()
hdr.alignment = WD_ALIGN_PARAGRAPH.CENTER
hdr.add_run().add_picture(LOGO, width=Cm(4.5))

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("Voice-to-Requirements Agent")
r.bold = True
r.font.size = Pt(22)
r.font.color.rgb = BLUE

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run("Project Overview  |  i-Connectresources")
r.font.size = Pt(12)
r.font.color.rgb = RGBColor(0x60, 0x60, 0x60)

line = doc.add_paragraph()
line.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = line.add_run("i-Connectresources \u2014 turning conversations into documents")
r.italic = True
r.font.size = Pt(10)

# ---------- 1. The problem ----------
heading(doc, "1. What is the problem?")
body(doc, "Writing a Business Requirements Document (BRD) today is slow, manual, and painful:")
bullet(doc, "A business analyst sits in long meetings, writes notes, and then types everything again.")
bullet(doc, "Notes are incomplete or contradictory \u2014 different people remember different things.")
bullet(doc, "Important details (dates, budgets, approvals) get \u201cinvented\u201d or copied from old documents.")
bullet(doc, "It takes days or weeks to produce one BRD, and nobody can trace where a requirement came from.")
bullet(doc, "Auditors ask \u201cwhere did this requirement come from?\u201d \u2014 and there is no clear answer.")
body(doc, "In short: gathering requirements is expensive, slow, and hard to trust.")

# ---------- 2. What our product does ----------
heading(doc, "2. What does our product try to solve?")
body(doc, "Our product turns a natural spoken interview into a complete, trustworthy BRD \u2014 in minutes, not weeks.")
bullet(doc, "You TALK, not type. A voice agent interviews you like a real analyst: one question at a time.")
bullet(doc, "It asks smart follow-up questions when an answer is vague \u2014 nothing important is missed.")
bullet(doc, "It never guesses. If you say \u201cI don\u2019t know\u201d, it records an open item instead of inventing an answer.")
bullet(doc, "It never fakes approval. \u201cApproved\u201d appears only when the real Decision Maker says so.")
bullet(doc, "It fills i-Connectresources\u2019 own BRD template: 8 standard sections + a traceability table.")
bullet(doc, "Every requirement can be traced back to the exact conversation it came from \u2014 audit-ready.")
body(doc, "Result: a consistent, complete, audit-ready BRD document generated from one honest conversation.")

# ---------- 3. Architecture ----------
heading(doc, "3. High-level architecture")
body(doc, "How the pieces work together, from your voice to the final Word document:")

box(doc, "1. User (Stakeholder)",
    "Speaks into a microphone \u2014 e.g. Sponsor, SME, Business Analyst or End User")
arrow(doc)
box(doc, "2. Microsoft Foundry Voice Agent",
    "Listens, greets, asks for consent, then interviews one question at a time (AI voice model)")
arrow(doc)
box(doc, "3. Conversation Stored in Microsoft Foundry",
    "Full transcript + conversation ID saved securely \u2014 this is the evidence / audit trail")
arrow(doc)
box(doc, "4. Python Pipeline (gpt-4o-1)",
    "Fetches the transcript and structures it: sections, requirements, gaps, open items")
arrow(doc)
box(doc, "5. i-Connectresources BRD Template",
    "Org-provided Word template is filled \u2014 8 sections + traceability table, branded output")
arrow(doc)
box(doc, "6. BRD .docx Deliverable",
    "Ready to review, share and send for formal approval", "E2EFDA")

arrow(doc, "\u2192")
side = doc.add_paragraph()
side.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = side.add_run("Safety rules built into every step: no fabricated content \u00b7 honest statuses only \u00b7 "
                 "APPROVED only by explicit Decision Maker approval \u00b7 every requirement traceable to the talk")
r.italic = True
r.font.size = Pt(10)
r.font.color.rgb = RGBColor(0x60, 0x60, 0x60)

# ---------- 4. Users ----------
heading(doc, "4. Who uses our product?")
body(doc, "Two groups of people use it every day:")

t = doc.add_table(rows=1, cols=3)
t.style = "Table Grid"
t.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr_cells = t.rows[0].cells
for i, txt in enumerate(("Who", "Role with our product", "What they do")):
    hdr_cells[i].text = txt
    shade(hdr_cells[i], DKBLUE)
    for p in hdr_cells[i].paragraphs:
        for r in p.runs:
            r.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            r.font.size = Pt(10)

rows = [
    ("Project Sponsor / Owner", "Interviewee",
     "Answers strategic questions: goals, budget, deadlines, risks."),
    ("Subject Matter Expert (SME)", "Interviewee",
     "Explains the current process, rules and exceptions."),
    ("Business Analyst", "Interviewee + consumer",
     "Answers BA questions, then receives the finished BRD to review."),
    ("End User", "Interviewee",
     "Describes daily work, pain points and what the tool should do easier."),
    ("Decision Maker (e.g. Steering Committee)", "Approver",
     "The only role that can formally approve the BRD."),
    ("BA / Consulting team", "Consumer",
     "Uses the generated BRD as the starting point for further analysis."),
    ("Auditor / Compliance", "Reader",
     "Checks the traceability table and conversation evidence."),
    ("System Administrator (i-Connectresources)", "Operator",
     "Configures the agent, model and template in Microsoft Foundry."),
]
for who, role, what in rows:
    cells = t.add_row().cells
    for i, txt in enumerate((who, role, what)):
        cells[i].text = txt
        for p in cells[i].paragraphs:
            for r in p.runs:
                r.font.size = Pt(10)
t.columns[0].width = Cm(5)
t.columns[1].width = Cm(4)
t.columns[2].width = Cm(7)

doc.add_paragraph()
foot = doc.add_paragraph()
foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = foot.add_run("\u00a9 i-Connectresources \u00b7 Voice-to-Requirements Agent (BRD Generation Agent)")
r.font.size = Pt(9)
r.font.color.rgb = RGBColor(0x80, 0x80, 0x80)

doc.save(OUT)
print("Saved:", OUT)

# Verify
d2 = Document(OUT)
print(f"Verified: {len(d2.paragraphs)} paragraphs, {len(d2.tables)} tables")
