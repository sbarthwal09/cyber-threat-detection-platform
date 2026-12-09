"""Build the Cyber Threat Detection Platform report from the university synopsis template."""

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "report"
TEMPLATE = OUT / "templates" / "Synopsis.docx"
ASSETS = OUT / "assets"
DOCS = ROOT / "docs"
OUT.mkdir(exist_ok=True)

OUTPUT = OUT / "Cyber_Threat_Detection_Platform_Report.docx"
PAGES_FILE = OUT / "toc_pages.json"
PAGES = json.loads(PAGES_FILE.read_text(encoding="utf-8")) if PAGES_FILE.exists() else {}

TOC_ENTRIES = [
    ("1. Cover Page", "cover"),
    ("Part A: Candidate and Supervisor", "part_a"),
    ("Declaration", "declaration"),
    ("Table of Contents", "toc"),
    ("2. Abstract", "2. ABSTRACT"),
    ("3. Introduction", "3. INTRODUCTION"),
    ("4. Problem Statement", "4. PROBLEM STATEMENT"),
    ("5. Objectives", "5. OBJECTIVES"),
    ("6. Theoretical Background", "6. THEORETICAL BACKGROUND"),
    ("7. Proposed Methodology / Design", "7. PROPOSED METHODOLOGY / DESIGN"),
    ("8. Transition Diagram with Explanation", "8. TRANSITION DIAGRAM WITH EXPLANATION"),
    ("9. Detailed Explanation of States and Transitions", "9. DETAILED EXPLANATION OF STATES AND TRANSITIONS"),
    ("10. Algorithm / Working Procedure", "10. ALGORITHM / WORKING PROCEDURE"),
    ("11. Implementation Details", "11. IMPLEMENTATION DETAILS"),
    ("12. Working Model Screenshots / Output", "12. WORKING MODEL SCREENSHOTS / OUTPUT"),
    ("13. Test Cases and Results", "13. TEST CASES AND RESULTS"),
    ("14. Applications", "14. APPLICATIONS"),
    ("15. Limitations / Future Scope", "15. LIMITATIONS / FUTURE SCOPE"),
    ("16. Conclusion", "16. CONCLUSION"),
    ("17. References / Bibliography", "17. REFERENCES / BIBLIOGRAPHY"),
]
FIXED_PAGES = {"cover": 1, "part_a": 2, "declaration": 3, "toc": 4}

doc = Document(str(TEMPLATE))
paras = list(doc.paragraphs)
styles = doc.styles

# The body begins in the final template section. Give it a slightly wider text area
# than the synopsis form while leaving the cover and front matter untouched.
content_section = doc.sections[4]
content_section.top_margin = Inches(0.8)
content_section.bottom_margin = Inches(0.55)
content_section.left_margin = Inches(0.9)
content_section.right_margin = Inches(0.85)


def set_font(style_or_run, name="Times New Roman", size=None, bold=None, italic=None, underline=None):
    target = style_or_run
    target.font.name = name
    if size is not None:
        target.font.size = Pt(size)
    if bold is not None:
        target.font.bold = bold
    if italic is not None:
        target.font.italic = italic
    if underline is not None:
        target.font.underline = underline


# Global typography: keep the template's Times New Roman identity but make it report-ready.
set_font(styles["Normal"], size=11)
body_style = styles["Body Text"]
set_font(body_style, size=11)
body_style.paragraph_format.line_spacing = 1.3
body_style.paragraph_format.space_after = Pt(4.5)
body_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

h1_style = styles["Heading 1"]
set_font(h1_style, size=18, bold=True, underline=False)
h1_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
h1_style.paragraph_format.space_before = Pt(14)
h1_style.paragraph_format.space_after = Pt(7)
h1_style.paragraph_format.keep_with_next = True

h2_style = styles["Heading 2"]
set_font(h2_style, size=14, bold=True, underline=False)
h2_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
h2_style.paragraph_format.space_before = Pt(10)
h2_style.paragraph_format.space_after = Pt(4)
h2_style.paragraph_format.keep_with_next = True

h3_style = styles["Heading 3"]
set_font(h3_style, size=12, bold=True, underline=False)
h3_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
h3_style.paragraph_format.space_before = Pt(8)
h3_style.paragraph_format.space_after = Pt(3)
h3_style.paragraph_format.keep_with_next = True

toc_style = styles["toc 1"]
set_font(toc_style, size=10.5)
toc_style.paragraph_format.line_spacing = 1.15
toc_style.paragraph_format.space_after = Pt(4)


def set_text(paragraph, text, size=None, bold=None, align=None, font="Times New Roman"):
    """Replace a paragraph's text while retaining its first run's direct formatting."""
    for run in paragraph.runs[1:]:
        run._element.getparent().remove(run._element)
    if paragraph.runs:
        run = paragraph.runs[0]
        run.text = text
    else:
        run = paragraph.add_run(text)
    set_font(run, name=font, size=size, bold=bold)
    if align is not None:
        paragraph.alignment = align


# ---------------------------------------------------------------------------
# Cover page
# ---------------------------------------------------------------------------
set_text(paras[0], "PROJECT REPORT", 18, True, WD_ALIGN_PARAGRAPH.CENTER)
set_text(paras[3], "“CYBER THREAT DETECTION PLATFORM”", 18, True, WD_ALIGN_PARAGRAPH.CENTER)
set_text(paras[8], "in Computer Science and Engineering", 10, True, WD_ALIGN_PARAGRAPH.CENTER)

subject = paras[9].insert_paragraph_before()
subject.alignment = WD_ALIGN_PARAGRAPH.CENTER
subject.paragraph_format.space_before = Pt(4)
subject.paragraph_format.space_after = Pt(0)
subject_run = subject.add_run("Subject: Minor Project (CSE)")
set_font(subject_run, size=10, bold=True)

set_text(paras[12], "Shivam Naugain", 11, True, WD_ALIGN_PARAGRAPH.CENTER)
set_text(paras[13], "Roll No.: ____________", 10, False, WD_ALIGN_PARAGRAPH.CENTER)
set_text(paras[14], "S Barthwal", 11, True, WD_ALIGN_PARAGRAPH.CENTER)
set_text(paras[15], "Roll No.: ____________", 10, False, WD_ALIGN_PARAGRAPH.CENTER)
set_text(paras[16], "Under the Supervision of", 10, False, WD_ALIGN_PARAGRAPH.CENTER)
set_text(paras[17], "Faculty Coordinator", 10, True, WD_ALIGN_PARAGRAPH.CENTER)
set_text(paras[18], "Group: CSE4-G11", 9, False, WD_ALIGN_PARAGRAPH.CENTER)
set_text(paras[23], "2026 – 2027", None, True, WD_ALIGN_PARAGRAPH.CENTER)

# ---------------------------------------------------------------------------
# Part A: candidate and supervisor table
# ---------------------------------------------------------------------------
table = doc.tables[0]


def set_cell(cell, text, size=10, bold=False):
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(text)
    set_font(run, size=size, bold=bold)


set_cell(table.cell(0, 1), "Title of Report: Cyber Threat Detection Platform", 10, True)
set_cell(table.cell(1, 2), "UTTARANCHAL UNIVERSITY", 10)
set_cell(table.cell(2, 2), "COMPUTER SCIENCE & ENGINEERING (MINOR PROJECT)", 10)
set_cell(table.cell(3, 2), "Shivam Naugain (Roll No.: ____________)\nS Barthwal (Roll No.: ____________)", 10)
set_cell(table.cell(4, 2), "2026 – 2027", 10)
set_cell(table.cell(5, 2), "Dehradun, Uttarakhand\nEmail: ____________\nMobile: ____________", 10)
set_cell(table.cell(6, 2), "Faculty Coordinator\nDepartment of Computer Science and Engineering\nUttaranchal Institute of Technology", 10)

# ---------------------------------------------------------------------------
# Declaration
# ---------------------------------------------------------------------------
set_text(
    paras[37],
    "We, hereby declare that the minor project report titled “Cyber Threat Detection Platform”, "
    "submitted by us in partial fulfilment of the academic requirements under the guidance of our "
    "faculty coordinator, is an original work carried out by us.",
)
set_text(
    paras[38],
    "The work embodied in this report has not been submitted, either in part or in full, to any other "
    "university or organization for the award of any degree, diploma, or fellowship.",
)
set_text(paras[45], "Shivam Naugain  ·  S Barthwal\n(Signature of the Students)", None, None, WD_ALIGN_PARAGRAPH.RIGHT)
set_text(paras[46], "Date: December 2026")
set_text(paras[47], "Address: Dehradun, Uttarakhand")
set_text(paras[48], "Pin: 248001")

# ---------------------------------------------------------------------------
# Table of contents
# ---------------------------------------------------------------------------
# The synopsis template carries a cached TOC field with the old chapter names.
# Remove that field before placing the report's own contents table.
for sdt in list(doc.element.body.findall(qn("w:sdt"))):
    text = " ".join("".join(sdt.itertext()).split())
    if "Certificate" in text and "Acknowledgement" in text:
        sdt.getparent().remove(sdt)

set_text(paras[50], "TABLE OF CONTENTS", 16, True, WD_ALIGN_PARAGRAPH.CENTER)
set_text(paras[51], "", 10.5)
paras[51].style = styles["toc 1"]


def toc_page(key: str) -> int:
    if key in FIXED_PAGES:
        return FIXED_PAGES[key]
    return int(PAGES.get(key, 0))


def format_toc(paragraph, label: str, page: int):
    paragraph.paragraph_format.tab_stops.add_tab_stop(Inches(6.25), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    paragraph.paragraph_format.line_spacing = 1.15
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.paragraph_format.left_indent = Inches(0)
    run = paragraph.add_run(f"{label}\t{page:02d}")
    set_font(run, size=10.5)


format_toc(paras[51], *TOC_ENTRIES[0][:1], toc_page(TOC_ENTRIES[0][1]))
for label, key in TOC_ENTRIES[1:]:
    entry = paras[52].insert_paragraph_before()
    entry.style = styles["toc 1"]
    format_toc(entry, label, toc_page(key))

note = paras[52].insert_paragraph_before()
note.paragraph_format.space_before = Pt(8)
note_run = note.add_run("Page numbers refer to the printed footer.")
set_font(note_run, size=8.5, italic=True)

# Remove the synopsis chapter placeholder; content is appended after the index section.
for paragraph in (paras[53], paras[54]):
    paragraph._element.getparent().remove(paragraph._element)

# ---------------------------------------------------------------------------
# Helpers for report body
# ---------------------------------------------------------------------------


def h1(text, new_page=False):
    paragraph = doc.add_paragraph(style="Heading 1")
    paragraph.paragraph_format.page_break_before = new_page
    paragraph.add_run(text)
    return paragraph


def h2(text, new_page=False):
    paragraph = doc.add_paragraph(style="Heading 2")
    paragraph.paragraph_format.page_break_before = new_page
    paragraph.add_run(text)
    return paragraph


def body(text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=5):
    paragraph = doc.add_paragraph(style="Body Text")
    paragraph.alignment = align
    paragraph.paragraph_format.space_after = Pt(space_after)
    for part in re.split(r"(\*\*.*?\*\*)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        else:
            paragraph.add_run(part)
    return paragraph


def bullets(items):
    for item in items:
        paragraph = doc.add_paragraph(style="Body Text")
        paragraph.paragraph_format.left_indent = Inches(0.32)
        paragraph.paragraph_format.first_line_indent = Inches(-0.18)
        paragraph.paragraph_format.space_after = Pt(3)
        run = paragraph.add_run("•  ")
        run.bold = True
        for part in re.split(r"(\*\*.*?\*\*)", item):
            if not part:
                continue
            if part.startswith("**") and part.endswith("**"):
                run = paragraph.add_run(part[2:-2])
                run.bold = True
            else:
                paragraph.add_run(part)


def code(lines, caption):
    cap = doc.add_paragraph(style="Body Text")
    cap.paragraph_format.space_before = Pt(4)
    cap.paragraph_format.space_after = Pt(2)
    cap.paragraph_format.keep_with_next = True
    run = cap.add_run(caption)
    run.bold = True
    run.font.size = Pt(10)
    for line in lines:
        paragraph = doc.add_paragraph(style="Body Text")
        paragraph.paragraph_format.left_indent = Inches(0.3)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(line)
        set_font(run, name="Courier New", size=9)


def shade(cell, fill):
    cell_properties = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    cell_properties.append(shd)


def table_borders(table):
    """The template has no Table Grid style, so draw a clean border set explicitly."""
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "808080")
        borders.append(element)
    table._tbl.tblPr.append(borders)


def add_table(caption, headers, rows, widths, font_size=8.8):
    cap = doc.add_paragraph(style="Body Text")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    run = cap.add_run(caption)
    run.italic = True
    run.font.size = Pt(9)

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Normal Table"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.allow_autofit = False
    table_borders(table)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    table._tbl.tblPr.append(layout)

    header_cells = table.rows[0].cells
    for index, header in enumerate(headers):
        header_cells[index].text = ""
        paragraph = header_cells[index].paragraphs[0]
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.0
        run = paragraph.add_run(header)
        run.bold = True
        run.font.size = Pt(font_size)
        shade(header_cells[index], "DCE6F1")
        header_cells[index].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        header_cells[index].width = Inches(widths[index])

    row_properties = table.rows[0]._tr.get_or_add_trPr()
    row_properties.append(OxmlElement("w:tblHeader"))
    row_properties.append(OxmlElement("w:cantSplit"))

    for values in rows:
        cells = table.add_row().cells
        row_properties = table.rows[-1]._tr.get_or_add_trPr()
        row_properties.append(OxmlElement("w:cantSplit"))
        for index, value in enumerate(values):
            cells[index].text = ""
            paragraph = cells[index].paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.0
            run = paragraph.add_run(str(value))
            run.font.size = Pt(font_size)
            cells[index].width = Inches(widths[index])

    spacer = doc.add_paragraph(style="Body Text")
    spacer.paragraph_format.space_after = Pt(2)


def figure(filename, caption, width=6.1):
    path = Path(filename)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run().add_picture(str(path), width=Inches(width))
    cap = doc.add_paragraph(style="Body Text")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(8)
    run = cap.add_run(caption)
    run.italic = True
    run.font.size = Pt(9)


# ---------------------------------------------------------------------------
# 2. Abstract
# ---------------------------------------------------------------------------
h1("2. ABSTRACT")
body(
    "Network intrusion detection is a foundational control in modern computer security, yet many "
    "academic prototypes stop at a trained model and never become a system that a person can operate. "
    "This report presents the Cyber Threat Detection Platform, a complete minor-project implementation "
    "that classifies NSL-KDD connection records, persists every decision, and exposes the results through "
    "a browser dashboard. The platform combines two supervised models: a binary XGBoost classifier that "
    "decides whether a record is Normal or Attack, and a five-class XGBoost classifier that assigns a "
    "detected attack to DoS, Probe, R2L, or U2R. The binary decision gates the alert, while the category "
    "model supplies the displayed attack type and a raw category score. "
)
body(
    "The models were trained on the 125,973-row NSL-KDD training file and evaluated on the untouched "
    "22,544-row official test file. The binary model reached 80.56% accuracy, 0.7993 F1 and 0.9635 "
    "ROC-AUC; the five-class model reached 78.45% accuracy and 0.5686 macro F1. The deployed cascade "
    "reached 78.77% accuracy and 0.5457 macro F1. Recall on R2L and U2R remained low at 10.82% and "
    "4.50%, which is consistent with the small number of training examples in those classes. A threshold "
    "study, a calibration analysis and a five-fold stability check are included so that the reported "
    "numbers can be interpreted honestly. "
)
body(
    "The serving layer uses FastAPI, SQLAlchemy and SQLite. It validates CSV uploads against the 41-feature "
    "schema, limits batches to 2 MiB and 5,000 records, stores predictions and alerts in one transaction, "
    "and supports a timed replay of the held-out test set. The front end is a five-view responsive dashboard "
    "built with plain HTML, CSS, JavaScript and a locally bundled Chart.js. Security headers, an upload rate "
    "limit, model-bundle validation and a minimal schema migration path are included. The test suite contains "
    "31 tests and all pass. The result is a reproducible classroom platform that connects data preparation, "
    "model comparison, inference, persistence, investigation and deployment in one codebase."
)
body(
    "**Keywords:** network intrusion detection, NSL-KDD, XGBoost, class imbalance, FastAPI, SQLite, "
    "alert triage, calibration, reproducible machine learning."
)

# ---------------------------------------------------------------------------
# 3. Introduction
# ---------------------------------------------------------------------------
h1("3. INTRODUCTION", new_page=True)
h2("3.1 Background")
body(
    "Digital services generate connection records continuously. Each record describes who communicated, "
    "which service was used, how many bytes were exchanged and how the connection ended. An intrusion "
    "detection system (IDS) inspects these records for evidence of misuse. Signature-based tools compare "
    "traffic against known patterns and are effective for familiar attacks, but they cannot recognise a "
    "new pattern until a rule is written [16], [17]. Anomaly-based and machine-learning approaches instead "
    "learn a decision boundary from labelled examples and can generalise to unseen combinations of features "
    "[18], [19]. "
)
body(
    "The NSL-KDD dataset is a widely used benchmark for this problem [1], [2]. It contains 41 input features, "
    "a label and a difficulty score for each row. The features describe basic connection properties, content "
    "and login behaviour, recent activity within a two-second window, and destination-host history. The "
    "labels can be grouped into five classes: Normal, DoS, Probe, R2L and U2R. The official training and test "
    "files come from different distributions, so a model that performs extremely well on a random split of "
    "the training file can still perform much worse on the official test file. That gap is central to the "
    "evaluation reported here. "
)
h2("3.2 Motivation")
body(
    "A security team needs more than a notebook that prints an accuracy value. It needs an interface that "
    "shows current totals, lists alerts, allows a suspicious record to be inspected, and exports evidence. "
    "It also needs predictable behaviour when a file is malformed, when a model file is missing, or when a "
    "browser is left open during a demonstration. The motivation for this project was therefore twofold: "
    "reproduce a credible NSL-KDD comparison, and place the selected models behind a small but complete "
    "operational surface. "
)
body(
    "The project is intentionally scoped for a single process and a classroom deployment. That constraint is "
    "useful because it forces every part of the path to be explicit: data validation, feature cleaning, model "
    "selection, probability capture, database transactions, replay state, browser polling and deployment "
    "configuration. The implementation is small enough to explain in a viva and complete enough to demonstrate "
    "end to end. "
)
h2("3.3 Contributions")
bullets([
    "**Reproducible benchmark:** both official NSL-KDD files are checksum-verified, the training file is split "
    "80/20, and Logistic Regression, Decision Tree, Random Forest and XGBoost are compared for two tasks [1], [4].",
    "**Two-stage cascade:** a binary gate controls alerts and a five-class model chooses the displayed category, "
    "while the raw category probability is preserved rather than inflated.",
    "**Operational API:** FastAPI routes cover health, statistics, paginated alert search, alert detail, atomic "
    "CSV prediction, timed replay, CSV export and data clearing.",
    "**Persistent evidence:** SQLite stores each prediction, its alert, and the original record plus both "
    "probability vectors for new attack alerts.",
    "**Tested front end:** a five-view dashboard with a searchable table, deep-linkable alert drawer, filter "
    "chips, page-size control, theme persistence and chart fallbacks.",
    "**Honest evaluation:** threshold trade-offs, calibration error and five-fold stability are reported alongside "
    "the headline test scores.",
    "**Safe deployment:** security headers, upload limits, model validation, a schema version and Docker/Compose "
    "manifests are included.",
])
h2("3.4 Organisation of the Report")
body(
    "Section 4 defines the problem in operational and technical terms. Section 5 states the objectives. Section 6 "
    "summarises the theoretical background: intrusion detection, the dataset, the four candidate algorithms, the "
    "preprocessing steps and the evaluation measures. Section 7 presents the proposed architecture and design. "
    "Sections 8 and 9 describe the replay controller as a state machine and explain every state and transition. "
    "Section 10 gives the working algorithms, Section 11 describes the implementation, and Section 12 shows the "
    "running interface. Section 13 reports the test cases, model results and analyses. Sections 14–16 discuss "
    "applications, limitations, future scope and conclusions. Section 17 lists the references."
)

# ---------------------------------------------------------------------------
# 4. Problem Statement
# ---------------------------------------------------------------------------
h1("4. PROBLEM STATEMENT")
h2("4.1 The Operational Problem")
body(
    "A network analyst receives far more connection records than can be inspected manually. The useful signal "
    "is sparse: most traffic is normal, attacks are a minority, and the rarest categories are the most damaging. "
    "A detector that misses R2L or U2R activity creates a false sense of coverage, while a detector that raises "
    "too many false alerts causes analysts to ignore the queue. The problem is therefore not only classification "
    "accuracy; it is the ability to present a decision, its evidence and its uncertainty in a form that supports "
    "triage. "
)
body(
    "Existing classroom projects often stop after training a model on a CSV file. They do not validate the full "
    "feature schema, do not preserve the scores behind an alert, and do not show how the model behaves when the "
    "same input is replayed. This makes the result difficult to demonstrate, compare or extend. "
)
h2("4.2 Technical Gaps")
bullets([
    "**Class imbalance:** U2R has only 42 fitting examples and R2L has 796; a model optimised for overall accuracy "
    "will neglect them unless sample weights and macro metrics are used.",
    "**Distribution shift:** the official test file contains a different attack mix from the training file, so "
    "validation scores are not a reliable estimate of test performance.",
    "**Threshold choice:** the binary argmax at 0.50 is only one operating point; lowering it detects more attacks "
    "but also raises more false alerts.",
    "**Probability interpretation:** raw XGBoost scores are not calibrated probabilities, and a confidence value "
    "without a calibration check can mislead an investigator.",
    "**Serving correctness:** the application must reject malformed or oversized batches atomically, avoid partial "
    "writes, and keep the replay cursor consistent with the database.",
    "**Reproducibility and safety:** model files, dataset checksums, dependency versions and deployment settings "
    "must be explicit, and a hosted instance must not expose an unbounded upload endpoint.",
])
h2("4.3 Formal Problem Statement")
body(
    "Let a connection record be a vector x containing 38 numeric features and three categorical features "
    "(protocol_type, service and flag). The system must learn a binary function f_b: X → {Normal, Attack} and a "
    "five-class function f_c: X → {Normal, DoS, Probe, R2L, U2R}. The deployed decision is:"
)
body(
    "**decision(x) = f_b(x)**, and if the decision is Attack, **category(x) = argmax over the four attack classes "
    "of f_c(x)**. The binary probability of the chosen decision is reported as **confidence**, and the raw "
    "five-class probability of the chosen category is reported as **category_score**. The system must retain the "
    "input record, both probability vectors and the decision in SQLite, expose them through a paginated API, and "
    "maintain a consistent replay state while processing at most 200 test rows per run. "
)

# ---------------------------------------------------------------------------
# 5. Objectives
# ---------------------------------------------------------------------------
h1("5. OBJECTIVES")
body("The project has one primary objective and several supporting objectives.")
h2("5.1 Primary Objective")
body(
    "Design, implement and evaluate a complete cyber threat detection platform that classifies NSL-KDD "
    "connection records, presents the results in a browser, and allows a reviewer to inspect the evidence "
    "behind each alert."
)
h2("5.2 Specific Objectives")
bullets([
    "Verify the two official NSL-KDD files with SHA-256 and build a reproducible 80/20 fit-validation split.",
    "Train and compare Logistic Regression, Decision Tree, Random Forest and XGBoost for binary and five-class "
    "classification, selecting each task's model by validation F1.",
    "Implement a cascade that uses the binary decision as the alert gate and the five-class model only for the "
    "attack category.",
    "Build a FastAPI service with atomic CSV prediction, alert persistence, filtering, pagination, detail and CSV "
    "export.",
    "Implement a timed replay controller with pause, resume, stop and reset, and prove that its state transitions "
    "are deterministic.",
    "Deliver a responsive dashboard with overview charts, a live feed, a searchable alert table, CSV upload, model "
    "performance and an About page.",
    "Add security headers, upload limits, model validation and a migration path suitable for a small hosted demo.",
    "Write automated tests for the API, preprocessing, configuration and schema, and document the measured "
    "results, calibration and stability.",
])
h2("5.3 Scope Boundaries")
body(
    "The project does not capture live packets, does not train on modern enterprise traffic, and does not implement "
    "user accounts or a multi-tenant case-management workflow. It is a benchmark-driven academic platform that "
    "demonstrates the complete path from labelled data to an investigated alert. Those exclusions are revisited in "
    "Section 15."
)

# ---------------------------------------------------------------------------
# 6. Theoretical Background
# ---------------------------------------------------------------------------
h1("6. THEORETICAL BACKGROUND", new_page=True)
h2("6.1 Intrusion Detection Systems")
body(
    "An IDS observes network or host activity and raises an alert when the activity matches a policy violation or "
    "deviates from learned normal behaviour [16]. Network-based systems inspect packets or flow records; host-based "
    "systems inspect processes, files and logs. Detection methods are commonly divided into signature-based and "
    "anomaly-based approaches. Signature methods are precise for known attacks but require timely rules. Anomaly "
    "methods learn a model of normal behaviour and can detect novel activity, at the cost of a higher false-positive "
    "rate and a greater dependence on representative training data [17], [18]. "
)
body(
    "Machine learning turns the detection problem into a supervised classification problem when labelled attacks are "
    "available. The model learns a mapping from feature vectors to labels; evaluation must then separate fitting, "
    "model selection and final testing. The separation is particularly important for NSL-KDD because the official "
    "test file is not a random sample of the training file. "
)
h2("6.2 The NSL-KDD Dataset")
body(
    "NSL-KDD is a cleaned version of KDD CUP 99 [1], [2]. It removes duplicate records and provides explicit "
    "training and test files so that reported scores can be compared across work. Each record has 41 predictors, "
    "the original label and a difficulty score. The predictors are 38 numeric fields and three categorical fields: "
    "protocol_type, service and flag. The original labels are mapped into five classes using the grouping in "
    "ml/data.py. Table 6.1 shows the composition used in this project. "
)
add_table(
    "Table 6.1: NSL-KDD class composition after the project's label mapping.",
    ["Split", "Total", "Normal", "DoS", "Probe", "R2L", "U2R"],
    [
        ["Fit", "100,778", "53,874", "36,741", "9,325", "796", "42"],
        ["Validation", "25,195", "13,469", "9,186", "2,331", "199", "10"],
        ["Test", "22,544", "9,711", "7,458", "2,421", "2,754", "200"],
    ],
    [0.9, 0.85, 0.85, 0.85, 0.85, 0.8, 0.8],
    font_size=8.8,
)
body(
    "The test file contains 2,754 R2L records and 200 U2R records, but the training file contains only 796 and 42 "
    "in those classes. The test distribution is intentionally different, and a model can therefore appear strong on "
    "validation while missing many rare attacks on test. This is a property of the benchmark, not an implementation "
    "defect, and it motivates the per-class reporting in Section 13. "
)
h2("6.3 Candidate Algorithms")
body(
    "Four supervised classifiers were compared. Each was wrapped in the same preprocessing pipeline so that the "
    "comparison measured the estimator rather than differences in feature handling. "
)
add_table(
    "Table 6.2: Candidate algorithms and their role in the comparison.",
    ["Model", "How it works", "Why it was included", "Main limitation"],
    [
        ["Logistic Regression", "A linear score followed by a logistic link.", "Fast, interpretable baseline; scaling matters.", "Cannot represent complex feature interactions."],
        ["Decision Tree", "A sequence of axis-aligned splits.", "Easy to explain; captures interactions.", "A single deep tree can memorise the fit set."],
        ["Random Forest", "An average of many randomised trees.", "Reduces the variance of one tree.", "Larger model and slower inference."],
        ["XGBoost", "Boosted trees fitted sequentially to reduce loss.", "Strong tabular performance and regularisation.", "More hyperparameters; less transparent than one tree."],
    ],
    [1.1, 1.7, 1.8, 1.8],
    font_size=8.5,
)
body(
    "Logistic Regression provides an interpretable linear reference [7]. A Decision Tree partitions the feature "
    "space with yes/no questions [6]. Random Forest averages many decorrelated trees and is robust to individual "
    "split noise [5]. XGBoost builds trees sequentially, each one correcting the current ensemble's residual, and "
    "adds regularisation that helps on tabular data [3]. All four were fitted with inverse-frequency sample weights "
    "so that the rare classes contributed more to the loss. "
)
h2("6.4 Preprocessing")
body(
    "Categorical values are one-hot encoded with handle_unknown='ignore', so a service or flag absent from the "
    "training rows becomes an all-zero indicator block rather than an error. Numeric fields are standardised with "
    "StandardScaler. The transformer is fitted only on the fit subset and saved inside each model pipeline. This "
    "prevents test information from leaking into scaling or encoding. The cleaning function also trims categorical "
    "strings, upper-cases flags, lower-cases services and protocols, rejects missing values, and bounds numeric "
    "fields to finite, nonnegative values. Rate fields must lie between 0 and 1. "
)
h2("6.5 Evaluation Measures")
body(
    "Accuracy is the share of correct decisions, but it is dominated by the majority class. Precision asks how many "
    "flagged attacks were real; recall asks how many real attacks were found; F1 is their harmonic mean. For the "
    "five-class task the project reports macro averages so that each class counts equally, and per-class recall is "
    "reported separately. ROC-AUC measures how well the binary score ranks attacks above normal records across all "
    "thresholds [8]. The confusion matrix exposes the exact error pattern. Table 6.3 summarises the measures used. "
)
add_table(
    "Table 6.3: Evaluation measures used in the report.",
    ["Measure", "Meaning", "Why it matters here"],
    [
        ["Accuracy", "Correct decisions divided by all records.", "Useful summary, but hides rare-class errors."],
        ["Precision", "True attacks among predicted attacks.", "Controls the false-alert workload."],
        ["Recall", "True attacks among all real attacks.", "Controls missed detections."],
        ["F1", "Harmonic mean of precision and recall.", "Balances the two alert costs."],
        ["ROC-AUC", "Probability that a random attack outranks a random normal record.", "Threshold-independent ranking quality."],
        ["Brier / ECE", "Probability error and calibration gap.", "Tests whether displayed confidence is meaningful."],
    ],
    [1.1, 2.7, 2.5],
    font_size=8.8,
)
h2("6.6 Cascade, Threshold and Calibration")
body(
    "A cascade separates two questions: is this record an attack, and if so, what kind? The binary model is trained "
    "on Normal versus Attack. The five-class model is trained on all five labels. At inference the binary decision "
    "gates the alert; if it says Attack, the category model's four attack-class probabilities choose the label. The "
    "category score is the raw probability of the chosen class, not a renormalised conditional probability, so the "
    "display does not exaggerate confidence. "
)
body(
    "The default decision rule is argmax, equivalent to a 0.50 Attack score with ties going to Normal. A threshold "
    "study on the validation split shows what happens when the cutoff is lowered. Calibration is a separate question: "
    "a model can rank well and still be overconfident. The project therefore measures Brier score and expected "
    "calibration error (ECE) on the test split and compares raw scores with isotonic maps fitted on validation [20]. "
    "Five-fold cross-validation on the training file checks whether the selected settings are stable across different "
    "splits, while the official test file remains the reported benchmark."
)

# ---------------------------------------------------------------------------
# 7. Proposed Methodology / Design
# ---------------------------------------------------------------------------
h1("7. PROPOSED METHODOLOGY / DESIGN", new_page=True)
h2("7.1 System Architecture")
body(
    "The platform is organised into three planes. The data plane verifies and cleans records, then applies the saved "
    "preprocessing. The inference plane contains the two XGBoost pipelines and the decision rules. The serving plane "
    "persists results in SQLite, exposes them through FastAPI and renders the dashboard. Figure 7.1 shows the flow. "
)
figure(ASSETS / "architecture.png", "Figure 7.1: End-to-end architecture of the Cyber Threat Detection Platform.", 6.25)
body(
    "The design deliberately keeps inference deterministic and stateless. A request or a replay row enters the same "
    "scoring function, and the result is written through one transaction. The replay controller owns only the cursor "
    "and the playback state; it does not own model logic. This separation makes the API testable and lets the dashboard "
    "poll simple JSON resources. "
)
add_table(
    "Table 7.1: Responsibilities of each architecture layer.",
    ["Layer", "Responsibility", "Main components"],
    [
        ["Data plane", "Validate files, clean 41 fields, encode and scale.", "csv_input.py, ml/data.py, ml/preprocess.py"],
        ["Inference plane", "Produce binary and five-class probabilities; combine them.", "ml/predict.py, backend/scoring.py"],
        ["Serving plane", "Persist results; expose REST resources; enforce limits.", "backend/main.py, db.py, alert_views.py, security.py"],
        ["Presentation plane", "Show overview, alerts, upload, performance and About.", "frontend/index.html, frontend/js/*"],
    ],
    [1.1, 2.8, 2.4],
    font_size=8.8,
)
h2("7.2 Data Preparation Pipeline")
body(
    "The training command first verifies the SHA-256 digest of both NSL-KDD files. It then loads the 43 columns "
    "(41 features plus label and difficulty), maps the original labels into the five categories, and cleans every "
    "field. The official training file is split with a stratified 80/20 split using seed 42, producing 100,778 fit "
    "rows and 25,195 validation rows. The official test file is never used for fitting or model selection. "
)
body(
    "For each task, the fit rows are used to fit the preprocessing and the estimator; the validation rows are used to "
    "compare candidates. Inverse-frequency sample weights are computed inside each fold or split so that rare classes "
    "receive proportionally more weight. The winner is the candidate with the highest validation F1. Only after both "
    "winners are locked does the pipeline score the official test file, generate the figures and write the joblib "
    "bundle. "
)
h2("7.3 Model Training and Selection")
body(
    "Four estimators are compared for each task with fixed, modest settings: Logistic Regression with up to 2,400 "
    "iterations, a Decision Tree of depth 16 with at least three samples per leaf, a Random Forest of 120 trees of "
    "depth 18, and XGBoost with 120 trees, depth 5, learning rate 0.14 and histogram-based splits. The settings are "
    "small enough to reproduce on a laptop and are not tuned on the test set. XGBoost is trained with dense numeric "
    "input because its histogram method treats sparse zeros as missing values; the other pipelines keep the sparse "
    "one-hot output. "
)
body(
    "The validation winner for both tasks was XGBoost, with validation F1 0.9988 for binary and 0.9703 for five-class. "
    "The test comparison is reported in Section 13 because validation and test rankings need not agree: the Decision "
    "Tree actually had the highest binary test F1, while XGBoost had the best validation F1 and was therefore the "
    "model selected by the stated protocol. That distinction is important and is stated explicitly rather than hidden. "
)
h2("7.4 Serving and Persistence Design")
body(
    "At startup the application loads the joblib bundle, checks that it contains both pipelines and the selected-model "
    "names, prepares the replay file if it is available, opens SQLite and creates the tables, indexes and schema "
    "metadata. The scoring function captures each pipeline's predict_proba output, calls the same cascade used in "
    "training, and returns one decision per row. A write lock serialises database writes from the upload thread and "
    "the replay task. "
)
body(
    "Predictions and alerts are committed together. Each attack alert receives a severity from its category: Probe "
    "is Low, DoS is Medium, and R2L and U2R are High. New attack alerts also store the input record and both "
    "probability vectors in an additive alert_context table, so the investigation drawer can show the evidence even "
    "though the core prediction table remains unchanged. "
)
h2("7.5 API and Interface Design")
body(
    "The API is intentionally resource-oriented. GET endpoints return statistics, alerts, a single alert or the "
    "committed metrics. POST endpoints accept a CSV file, start or control a replay, or clear data after confirmation. "
    "Pagination, search, sorting and date filters are expressed as query parameters, which makes the alert table "
    "bookmarkable and the export endpoint reuse the same filter definition. The front end is a single HTML document "
    "with five sections; a hash route selects the visible section and keeps the browser's back button meaningful. "
)
h2("7.6 Security and Deployment Design")
body(
    "The serving layer adds a same-origin Content Security Policy, X-Content-Type-Options, X-Frame-Options, "
    "Referrer-Policy and Permissions-Policy. It rejects request bodies above the multipart allowance, validates the "
    "CSV schema and limits uploads to 2 MiB and 5,000 records, applies a per-client upload rate limit, and requires "
    "an explicit confirmation plus a password or loopback origin before clearing data [15]. The model bundle is "
    "validated at startup so a missing or malformed file produces a clear setup state instead of a crash. "
)
body(
    "The deployment image uses Python 3.11.18, installs only the runtime requirements, runs as an unprivileged user "
    "and exposes /health for container checks. Compose, Render and Railway manifests are included. The application "
    "uses one Uvicorn worker because the replay cursor and the SQLite write lock live in one process; that constraint "
    "is documented rather than hidden."
)

# ---------------------------------------------------------------------------
# 8. Transition Diagram
# ---------------------------------------------------------------------------
h1("8. TRANSITION DIAGRAM WITH EXPLANATION", new_page=True)
h2("8.1 Why a State Diagram")
body(
    "The classifier itself is a pure function, but the replay feature is a small concurrent system. A reviewer can "
    "start a run, pause it, resume it, stop it or reset it, while the server is writing rows in a worker thread. "
    "Without an explicit state model, a second start could overwrite the cursor, a pause could lose the row in "
    "flight, or a stop could leave the database and the status endpoint disagreeing. The replay controller is "
    "therefore modelled as a state machine and tested through its transitions. "
)
h2("8.2 Transition Diagram")
figure(ASSETS / "state_machine.png", "Figure 8.1: Replay controller states and transitions implemented in backend/replay.py.", 6.15)
body(
    "The controller has six states: Idle, Running, Paused, Completed, Stopped and Error. A run starts at Idle, "
    "advances one row at a time, and either reaches the requested total, is paused, is stopped, or fails. Reset "
    "returns a terminal state to Idle without deleting the committed predictions; clearing history is a separate "
    "destructive operation. "
)
h2("8.3 Reading the Notation")
body(
    "Each arrow is an event accepted by the controller. The label names the operation or condition; the guard and "
    "side effects are described in Section 9. The initial marker points to Idle. Solid arrows are normal control "
    "operations; the dashed arrow represents an inference or database failure. Reset transitions are listed in the "
    "diagram footer because they apply to every terminal state and drawing three long return arrows would obscure "
    "the main flow. The diagram is a design model of the code, not an additional protocol: the same names appear in "
    "the API responses, the UI status line and the tests. "
)

# ---------------------------------------------------------------------------
# 9. States and Transitions
# ---------------------------------------------------------------------------
h1("9. DETAILED EXPLANATION OF STATES AND TRANSITIONS")
h2("9.1 State Definitions")
add_table(
    "Table 9.1: State definitions for the replay controller.",
    ["State", "Meaning", "Entry condition", "Exit / next"],
    [
        ["Idle", "No run has started, or a terminal run was reset.", "Startup; reset from a terminal state.", "Start → Running."],
        ["Running", "Rows are being scored and written at the configured pace.", "Start from Idle or resume from Paused.", "Pause, stop, completion or failure."],
        ["Paused", "The cursor is held after the in-flight write finishes.", "Pause while Running.", "Resume, stop or failure."],
        ["Completed", "The requested total has been written.", "Last row of the run is committed.", "Reset → Idle."],
        ["Stopped", "The user ended the run before completion.", "Stop from Running or Paused.", "Reset → Idle."],
        ["Error", "Inference or persistence raised an exception.", "Unhandled exception in the replay task.", "Reset → Idle."],
    ],
    [0.85, 2.3, 1.9, 1.35],
    font_size=8.6,
)
h2("9.2 Transition Table")
add_table(
    "Table 9.2: Events, guards and side effects for each transition.",
    ["From", "Event", "To", "Guard and action"],
    [
        ["Idle", "start(count, speed)", "Running", "Reject if rows are unavailable; reset cursor if not resuming; create task."],
        ["Running", "start(...)", "Running", "Reject with 409; one run at a time."],
        ["Running", "pause()", "Paused", "Set phase, wake timer, drain the in-flight row, keep cursor."],
        ["Paused", "start(count, speed)", "Running", "Resume from cursor; count is ignored while paused."],
        ["Running", "last row written", "Completed", "Set phase after the final commit; no further rows."],
        ["Running", "stop()", "Stopped", "Drain the in-flight row, retain predictions, do not reset cursor."],
        ["Paused", "stop()", "Stopped", "Set phase and wake the task; retain predictions."],
        ["Running", "exception", "Error", "Log the failure; stop advancing; expose Replay error in the UI."],
        ["Completed / Stopped / Error", "reset()", "Idle", "Set idle, clear processed/total; optionally clear history first."],
    ],
    [1.0, 1.4, 0.9, 3.1],
    font_size=8.5,
)
h2("9.3 Concurrency and Guards")
body(
    "Two locks protect the important invariants. A command_lock serialises start, pause, stop, reset and speed changes, "
    "so two browser clicks cannot interleave a state change with a task creation. A write_lock serialises SQLite "
    "writes from the upload thread and the replay worker, so an upload cannot interleave a partial transaction with "
    "a replay row. The pause and stop operations set the target phase, wake the timer through an asyncio.Event and "
    "await the running task, which means a state response is never sent while a row is still being written. "
)
body(
    "Inference runs through asyncio.to_thread so the event loop remains free to answer status requests. The loop "
    "checks the phase after each write; changing speed only replaces the wait interval and wakes the timer, so the "
    "cursor does not jump. Starting while Running returns HTTP 409. Starting from Paused ignores the requested count "
    "and resumes the existing total. Reset is the only transition that clears processed and total. "
)
h2("9.4 Failure Handling and UI Mapping")
body(
    "An exception in the replay task is caught, logged and converted to Error. The last committed row remains in the "
    "database, the cursor does not advance silently, and the UI shows Replay error. Reset returns to Idle and allows a "
    "fresh run; clearing history remains a separate confirmation dialog. The same state names drive the status pill, "
    "the progress bar and the enabled/disabled state of Start, Pause, Stop and Reset, so the interface cannot offer an "
    "action that the server would reject. "
)

# ---------------------------------------------------------------------------
# 10. Algorithm / Working Procedure
# ---------------------------------------------------------------------------
h1("10. ALGORITHM / WORKING PROCEDURE")
h2("10.1 CSV Ingestion")
body(
    "The upload path validates the whole batch before writing anything. The request-size middleware rejects oversized "
    "bodies, the CSV parser checks the header, duplicate names and field counts, and the cleaning function checks the "
    "41-feature schema and every value. A single invalid row rejects the entire batch, which prevents a partially "
    "stored upload. "
)
code(
    [
        "READ payload, reject if larger than 2 MiB",
        "PARSE header and rows with strict CSV rules",
        "REJECT duplicate headers, unknown columns, wrong field counts, empty files",
        "READ at most 5,000 rows; reject the 5,001st",
        "CLEAN categorical fields and numeric fields; reject missing or invalid values",
        "SCORE every row with the binary and five-class pipelines",
        "OPEN one transaction; insert predictions, alerts and alert_context",
        "COMMIT; return per-row predictions and counts",
    ],
    "Algorithm 10.1: Atomic CSV ingestion.",
)
h2("10.2 Cascade Prediction")
body(
    "The scoring function deliberately captures the probabilities it actually uses. This avoids recomputing them for "
    "the detail drawer and keeps the binary and category scores consistent with the decision. "
)
code(
    [
        "p_binary = binary_model.predict_proba(X)",
        "b = argmax(p_binary, axis=1)",
        "p_category = category_model.predict_proba(X)",
        "for each row i:",
        "    if b[i] == Normal: c[i] = Normal",
        "    else: c[i] = 1 + argmax(p_category[i, 1:])",
        "confidence[i] = p_binary[i, b[i]]",
        "attack_score[i] = p_binary[i, Attack]",
        "category_score[i] = p_category[i, c[i]]",
        "if b[i] == Attack: save record and both probability vectors",
    ],
    "Algorithm 10.2: Two-model cascade and evidence capture.",
)
body(
    "The binary gate is the only source of the alert decision. The category model cannot create an alert on its own. "
    "This matters because a five-class model may assign a high DoS score to a record that the binary model considers "
    "Normal; the cascade reports Normal and does not raise an alert. The design therefore keeps the alert rate and "
    "the category explanation aligned. "
)
h2("10.3 Replay Loop")
body(
    "The replay loop processes a bounded prefix of the test file. It records one row, increments the cursor, and "
    "waits for the configured interval divided by the speed. A pause or stop wakes the wait immediately; the task "
    "then finishes the current write before the state response is returned. "
)
code(
    [
        "while phase == Running and processed < total:",
        "    index = processed",
        "    result = await to_thread(record, rows.iloc[[index]], 'replay')",
        "    processed += 1",
        "    if processed == total:",
        "        phase = Completed; break",
        "    wait for interval / speed, or until phase changes",
    ],
    "Algorithm 10.3: Timed replay loop.",
)
h2("10.4 Alert Query and Export")
body(
    "The alert page and the CSV export share one filter builder. The filter applies severity, category, date bounds "
    "and a search term across labels, source, ID and saved categorical fields. The page adds a count, a safe page "
    "clamp, a sort column and a page size; the export streams the same ordered query in chunks so a large result does "
    "not need to fit in memory. "
)
code(
    [
        "base = select(Alert, Prediction).join(...).outerjoin(AlertContext, ...)",
        "apply filters: severity, category, since <= created_at <= until",
        "if q: search severity, category, displayed source, id, protocol, service, flag",
        "total = count(base); page = min(requested_page, ceil(total / size))",
        "rows = order_by(sort, direction).offset((page-1)*size).limit(size)",
        "export: stream the same ordered query with context and scores",
    ],
    "Algorithm 10.4: Shared alert filtering and export.",
)
h2("10.5 Complexity")
body(
    "Inference is linear in the number of rows and the number of trees. A 5,000-row upload is bounded by the request "
    "limit, and the database write is one transaction with batched inserts. Alert queries are indexed on created_at "
    "and on the filter columns added by the schema upgrade; the page size is capped at 100 and the page number at "
    "10,000. Replay adds one row per interval, so its load is predictable and does not depend on the size of the test "
    "file. "
)

# ---------------------------------------------------------------------------
# 11. Implementation Details
# ---------------------------------------------------------------------------
h1("11. IMPLEMENTATION DETAILS", new_page=True)
h2("11.1 Technology Stack")
add_table(
    "Table 11.1: Runtime and development stack.",
    ["Layer", "Technology", "Role in this project"],
    [
        ["Language", "Python 3.11", "Training, inference and API."],
        ["Web framework", "FastAPI 0.165.1", "Typed routes, OpenAPI, lifespan startup."],
        ["ASGI server", "Uvicorn 0.35.0", "Single-worker serving."],
        ["ORM / database", "SQLAlchemy 2.1.10, SQLite", "Predictions, alerts and context."],
        ["Data / models", "pandas 2.2.3, NumPy 2.2.6, scikit-learn 1.6.1", "Cleaning, preprocessing and comparison."],
        ["Gradient boosting", "XGBoost 3.0.5", "Selected binary and five-class models."],
        ["Serialisation", "joblib 1.4.2", "Trusted model bundle."],
        ["Front end", "HTML, CSS, JavaScript, Chart.js 4.4.9", "Five-view dashboard with local assets."],
        ["Testing", "pytest 8.4.2, httpx 0.28.1", "API and preprocessing tests."],
        ["Linting", "Ruff 0.17.6", "Static checks and import order."],
        ["Deployment", "Docker, Compose, Render, Railway", "Runtime image and health checks."],
    ],
    [1.1, 2.4, 2.8],
    font_size=8.6,
)
h2("11.2 Project Structure")
body(
    "The repository is divided by responsibility. backend/ contains the FastAPI app, replay controller, database "
    "models, validation, alert views and security middleware. ml/ contains the shared schema, downloader, "
    "preprocessing, training, evaluation, prediction, calibration and stability scripts. frontend/ contains the "
    "single-page interface, its ES modules, the vendored Chart.js build and the team metadata. data/ holds the "
    "downloaded files and the demo CSV, artifacts/ holds the trusted model bundle, docs/ holds generated results and "
    "figures, and tests/ holds the automated checks. "
)
h2("11.3 Key Modules")
bullets([
    "**backend/main.py:** creates the FastAPI app, loads and validates the bundle, wires SQLite and replay, and "
    "defines the readiness, statistics, prediction, replay and clearing routes.",
    "**backend/scoring.py:** wraps each pipeline's predict_proba so the exact scores used for a decision can be saved "
    "with an attack alert.",
    "**backend/replay.py:** owns the state machine, cursor, speed and interval described in Sections 8 and 9.",
    "**backend/db.py:** defines the tables, severity mapping, transaction helpers, dashboard aggregates, alert filters "
    "and the additive schema/index upgrade.",
    "**backend/alert_views.py:** implements paginated search, sorting, detail and streamed export with one filter "
    "definition.",
    "**backend/security.py:** adds response headers and the per-client upload limiter.",
    "**ml/train.py:** verifies the data, splits it, fits four candidates per task, selects by validation F1, scores "
    "the test file and regenerates the reports and model bundle.",
    "**frontend/js/alerts.js and app.js:** manage the table, deep links, upload results and replay controls.",
])
h2("11.4 API Surface")
add_table(
    "Table 11.2: Main HTTP endpoints.",
    ["Method and route", "Purpose"],
    [
        ["GET /", "Dashboard shell with all five views."],
        ["GET /api/health, GET /health", "Model/replay readiness and database check."],
        ["GET /api/ui", "Replay counts, speeds, page cap and upload limits."],
        ["GET /api/stats", "Totals, categories, severity and ten one-minute alert bins."],
        ["GET /api/alerts", "Legacy array of recent alerts with basic filters."],
        ["GET /api/alerts/page", "Search, filter, sort and paginate alerts."],
        ["GET /api/alerts/export.csv", "Stream matching alerts with context and scores."],
        ["GET /api/alerts/{id}", "One alert with record, probabilities and severity reason."],
        ["POST /api/predict/csv", "Validate a CSV and store one prediction per row."],
        ["GET /api/demo.csv", "Download the benchmark-derived sample."],
        ["GET/POST /api/replay/*", "Status, start, pause, speed, stop and reset."],
        ["POST /api/data/clear", "Stop replay and delete observations after confirmation."],
        ["GET /api/metrics, /figures/*", "Committed evaluation and saved figures."],
    ],
    [2.15, 4.15],
    font_size=8.6,
)
h2("11.5 Database Schema")
add_table(
    "Table 11.3: SQLite tables and their purpose.",
    ["Table", "Purpose", "Key fields"],
    [
        ["predictions", "One row per decision.", "created_at, source, prediction, category, confidence, attack_score, category_score"],
        ["alerts", "One row per attack decision.", "prediction_id (unique), created_at, severity"],
        ["alert_context", "Evidence for new attack alerts.", "prediction_id, record JSON, probabilities JSON"],
        ["schema_meta", "Additive schema version.", "key, value"],
    ],
    [1.2, 1.9, 3.2],
    font_size=8.6,
)
body(
    "Predictions and alerts are committed together; if the prediction insert fails, the whole batch rolls back. "
    "Indexes on created_at, severity, category, source and confidence support the dashboard and alert table. The "
    "context table is additive, so a database created by an earlier version still opens; only new attack alerts have "
    "the full record and probability vectors. "
)
h2("11.6 Security, Reliability and Deployment")
body(
    "The response middleware adds a Content Security Policy restricted to same-origin assets, X-Content-Type-Options, "
    "X-Frame-Options, Referrer-Policy and Permissions-Policy. The upload endpoint applies a per-client sliding-window "
    "limit (30 requests per minute by default, configurable or disableable) and returns HTTP 429 with the same "
    "security headers. The model loader rejects missing pipelines, objects without predict_proba and incomplete "
    "selected-model metadata, logging the cause and exposing setup_required instead of crashing. "
)
body(
    "The Dockerfile pins Python 3.11.18, installs only requirements.txt, creates an unprivileged user and probes "
    "/health. Compose adds a named state volume and the replay download flag; Render and Railway manifests describe "
    "the same image. The CI workflow runs Ruff and the full test suite on Ubuntu and Windows with Python 3.11. The "
    "application remains single-worker by design because replay state and SQLite writes are process-local. "
)

# ---------------------------------------------------------------------------
# 12. Screenshots
# ---------------------------------------------------------------------------
h1("12. WORKING MODEL SCREENSHOTS / OUTPUT", new_page=True)
body(
    "The following screenshots were captured from the running application with a seeded demonstration database. "
    "They show the five views that a reviewer uses during a demonstration: the overview, the alert table, an alert "
    "drawer, model performance and the About page. "
)
h2("12.1 Overview")
body(
    "The overview shows the replay controls, five KPI cards, the ten-minute alert chart, the attack-category and "
    "severity distributions, and the latest six alerts. The status line reports the selected row count and the "
    "playback state; the top bar reports when live data last refreshed. "
)
figure(DOCS / "screenshots" / "overview.png", "Figure 12.1: Overview with replay controls, KPIs, charts and live feed.", 5.95)
h2("12.2 Alert History")
body(
    "The Alerts view supports free-text search, severity and category filters, date bounds, sortable columns, "
    "removable filter chips and a 10/25/50 row selector. The page status, sort order and open alert are mirrored in "
    "the URL, so a bookmark restores the same investigation. "
)
figure(DOCS / "screenshots" / "alerts.png", "Figure 12.2: Searchable, sortable and paginated alert history.", 5.95)
h2("12.3 Alert Detail")
body(
    "Opening an alert shows the severity reason, the binary and five-class probability vectors, and the saved "
    "connection fields. The drawer is a native dialog: Escape closes it, focus returns to the trigger, and the URL "
    "contains the alert identifier so the evidence can be shared. "
)
figure(DOCS / "screenshots" / "alert-detail.png", "Figure 12.3: Alert drawer with saved probabilities and connection fields.", 5.95)
h2("12.4 Model Performance")
body(
    "The performance view compares the four candidates for the selected task and shows the selected model's "
    "per-class precision, recall, F1 and support. The binary task also exposes the validation threshold table. "
)
figure(DOCS / "screenshots" / "performance.png", "Figure 12.4: Model comparison, threshold trade-offs and per-class scores.", 5.95)
h2("12.5 About", new_page=True)
body(
    "The About page records the team, the dataset summary, the selected models and the benchmark stack, and shows "
    "the five-stage detection pipeline. It is the page used to explain the project context in a viva. "
)
figure(DOCS / "screenshots" / "about.png", "Figure 12.5: About page with team, selected models and pipeline.", 5.95)

# ---------------------------------------------------------------------------
# 13. Test Cases and Results
# ---------------------------------------------------------------------------
h1("13. TEST CASES AND RESULTS", new_page=True)
h2("13.1 Test Strategy")
body(
    "The suite uses pytest and a temporary SQLite database. The API fixture creates a two-row replay file from the "
    "demo CSV, so tests do not require the raw NSL-KDD download. The saved pipelines are exercised through FastAPI, "
    "which means the tests cover the real preprocessor, real model probabilities, real database writes and real "
    "response shapes. The current suite contains 31 tests: 22 API/serving tests and 9 preprocessing tests. "
)
body(
    "A full run reports 31 passed, 0 failed. Two upstream deprecation warnings remain: FastAPI's OpenTelemetry "
    "telemetry module and Starlette's httpx test-client shim. They do not affect the application behaviour. "
)
h2("13.2 Selected Test Cases")
add_table(
    "Table 13.1: Representative test cases and observed results.",
    ["ID", "Scenario", "Expected", "Result"],
    [
        ["T1", "GET /api/health with the bundled model and replay file.", "200; model_ready and replay_ready true.", "Pass"],
        ["T2", "Upload the five-row demo CSV.", "200; five predictions; four alerts.", "Pass"],
        ["T3", "Upload a CSV with a malformed row.", "422; no partial write.", "Pass"],
        ["T4", "Upload a file above 2 MiB / 5,001 rows.", "413 or 422 before storage.", "Pass"],
        ["T5", "Send two uploads with a per-client limit of one.", "First 200; second 429 with headers.", "Pass"],
        ["T6", "Start, pause, resume, stop and reset replay.", "Documented phases and cursor.", "Pass"],
        ["T7", "Filter, sort, paginate and export alerts.", "Same filters and rows in page and CSV.", "Pass"],
        ["T8", "Request a malformed model bundle.", "setup_required; upload and replay return 503.", "Pass"],
        ["T9", "Inspect response headers on / and /api/health.", "CSP and X-Frame-Options present.", "Pass"],
        ["T10", "Set invalid PORT, REPLAY_COUNT or interval.", "ValueError naming the setting.", "Pass"],
    ],
    [0.55, 2.35, 2.55, 0.8],
    font_size=8.4,
)
h2("13.3 Model Comparison")
body(
    "Table 13.2 reproduces the measured official-test scores. Binary precision, recall and F1 refer to the Attack "
    "class; five-class values are macro averages. The selected model for both tasks was XGBoost, chosen by validation "
    "F1 before the test file was scored. "
)
add_table(
    "Table 13.2: Official test-set comparison (22,544 rows).",
    ["Task", "Model", "Val F1", "Acc.", "Prec.", "Recall", "F1", "ROC-AUC"],
    [
        ["Binary", "Logistic Regression", "0.9687", "0.7534", "0.9151", "0.6248", "0.7426", "0.8290"],
        ["Binary", "Decision Tree", "0.9975", "0.8245", "0.9254", "0.7523", "0.8299", "0.8658"],
        ["Binary", "Random Forest", "0.9980", "0.7632", "0.9673", "0.6045", "0.7440", "0.9656"],
        ["Binary", "XGBoost (selected)", "0.9988", "0.8056", "0.9694", "0.6800", "0.7993", "0.9635"],
        ["Five-class", "Logistic Regression", "0.6914", "0.7948", "0.6848", "0.6051", "0.6041", "—"],
        ["Five-class", "Decision Tree", "0.8408", "0.7634", "0.6557", "0.5320", "0.5411", "—"],
        ["Five-class", "Random Forest", "0.9565", "0.7457", "0.7560", "0.4842", "0.4972", "—"],
        ["Five-class", "XGBoost (selected)", "0.9703", "0.7845", "0.8134", "0.5432", "0.5686", "—"],
    ],
    [0.65, 1.35, 0.7, 0.65, 0.65, 0.65, 0.65, 0.7],
    font_size=8.0,
)
body(
    "The Decision Tree had the highest binary test F1 (0.8299) even though XGBoost had the highest validation F1 "
    "(0.9988). This is a useful warning about model selection: a single validation split can rank candidates "
    "differently from the official test set. The project keeps the pre-declared validation protocol, reports both "
    "columns, and does not silently switch the deployed model to the test winner. "
)
figure(DOCS / "figures" / "binary_confusion_matrices.png", "Figure 13.1: Binary confusion matrices for all four candidates on the official test set.", 5.9)
h2("13.4 Cascade and Per-Class Results")
body(
    "The deployed cascade uses the binary gate. Its overall test accuracy is 78.77% and its macro F1 is 0.5457. Table "
    "13.3 shows why the aggregate is misleading: Normal and DoS are strong, Probe is moderate, and R2L and U2R are "
    "rarely recognised. The high precision on R2L shows that when the model does flag R2L it is usually right; the "
    "problem is recall. "
)
add_table(
    "Table 13.3: Deployed cascade per-class results on the official test set.",
    ["Class", "Precision", "Recall", "F1", "Support"],
    [
        ["Normal", "0.6967", "0.9717", "0.8116", "9,711"],
        ["DoS", "0.9645", "0.8536", "0.9057", "7,458"],
        ["Probe", "0.7909", "0.6811", "0.7319", "2,421"],
        ["R2L", "0.9835", "0.1082", "0.1950", "2,754"],
        ["U2R", "0.6923", "0.0450", "0.0845", "200"],
    ],
    [1.0, 1.1, 1.1, 1.0, 1.0],
    font_size=8.8,
)
body(
    "The practical interpretation is that the platform is a useful teaching and triage demonstration but not a "
    "replacement for a production detector. A security team would need a modern dataset, a much larger set of rare "
    "examples, and a category-specific operating point before relying on the R2L or U2R outputs. "
)
h2("13.5 Threshold Trade-offs")
body(
    "The binary decision can be moved by lowering the Attack cutoff. Table 13.4 compares cutoffs on the 25,195-row "
    "validation split. At 0.40 the model finds four additional attacks for one additional false alert; below 0.30 "
    "the cost rises quickly. The deployed application uses 0.50 so the dashboard and the reported test metrics share "
    "the same rule. "
)
add_table(
    "Table 13.4: Binary attack-threshold trade-offs on validation data.",
    ["Cutoff", "Missed", "False alerts", "Extra attacks", "Extra false", "Cost per extra attack"],
    [
        ["0.50", "18", "11", "0", "0", "—"],
        ["0.40", "14", "12", "4", "1", "0.25"],
        ["0.30", "12", "17", "6", "6", "1.00"],
        ["0.20", "11", "30", "7", "19", "2.71"],
        ["0.10", "7", "50", "11", "39", "3.55"],
    ],
    [0.7, 0.8, 1.0, 1.1, 1.0, 1.9],
    font_size=8.8,
)
h2("13.6 Calibration and Stability")
body(
    "Calibration was measured on the official test set after fitting isotonic maps on the validation split. Raw "
    "binary scores had Brier 0.3583 and ECE 0.1766; calibrated scores had Brier 0.3595 and ECE 0.1832. Raw "
    "five-class scores had Brier 0.3848 and ECE 0.1883; calibrated scores had 0.4090 and 0.2019. Calibration did "
    "not improve the test error because the validation and test class mixes differ. The deployed bundle therefore "
    "keeps the raw scores, and the dashboard states that they are model outputs rather than calibrated probabilities. "
)
figure(DOCS / "figures" / "calibration.png", "Figure 13.2: Reliability curves before and after isotonic calibration.", 5.8)
body(
    "The five-fold stability check refits the selected XGBoost settings on five stratified folds of the training file. "
    "Binary F1 was 0.9987 ± 0.0001 and five-class macro F1 was 0.9433 ± 0.0211. These values are much higher than the "
    "official test scores because the folds share the training distribution; they show that the chosen settings are "
    "stable, not that the test set is easy. The official test file remains the benchmark. "
)

# ---------------------------------------------------------------------------
# 14. Applications
# ---------------------------------------------------------------------------
h1("14. APPLICATIONS")
body(
    "The platform is a small, transparent detector rather than a black-box service. Its strongest uses are therefore "
    "educational, investigative and experimental. "
)
bullets([
    "**Security operations centre (SOC) triage:** the alert table, severity mapping and CSV export demonstrate how a "
    "model output becomes an investigation queue with evidence attached.",
    "**Campus or laboratory network monitoring:** the same pipeline can be attached to a precomputed flow feed to "
    "flag suspicious connection patterns in a controlled environment.",
    "**Teaching and viva demonstrations:** the replay lets an examiner watch decisions arrive one by one, open a "
    "drawer, compare probabilities and explain why rare classes fail.",
    "**Benchmark research:** the project provides a reproducible split, four baselines, threshold analysis, "
    "calibration and stability reports that can be extended with new models.",
    "**Small-business pilot:** with a modern labelled dataset and an authenticated deployment, the architecture can "
    "serve as a low-cost first-pass filter before a commercial IDS.",
    "**Audit and reporting:** the CSV export and saved context make it possible to reproduce a decision and attach it "
    "to a report without re-running the model.",
])

# ---------------------------------------------------------------------------
# 15. Limitations / Future Scope
# ---------------------------------------------------------------------------
h1("15. LIMITATIONS / FUTURE SCOPE")
h2("15.1 Limitations")
bullets([
    "**Historical benchmark:** NSL-KDD is more than two decades old. Modern services, encrypted traffic and cloud "
    "protocols are not represented, so absolute scores should not be read as current detection capability.",
    "**Rare-class recall:** R2L recall is 10.82% and U2R recall is 4.50% in the deployed cascade. The training file "
    "contains only 796 and 42 examples of those classes.",
    "**Uncalibrated scores:** the displayed confidence is the model's raw probability. Isotonic fitting on validation "
    "did not improve test calibration because of distribution shift.",
    "**Single-process replay:** the cursor and the SQLite write lock live in one process. Multiple workers or "
    "replicas would need a shared job store and a database that supports concurrent writers.",
    "**SQLite:** the database is appropriate for a classroom instance but has limited concurrent-write capacity and "
    "no built-in replication.",
    "**No upload authentication:** anonymous users can add predictions to a public instance. The rate limit reduces "
    "abuse but does not identify a user.",
    "**Simplified severity:** the Low/Medium/High mapping is a teaching rule, not an organisational risk model.",
    "**No packet capture:** the system consumes prepared connection records; it does not parse live packets or "
    "reconstruct flows.",
    "**One validation split:** the selection protocol uses one stratified split; the five-fold check is descriptive, "
    "not a replacement for the official test.",
])
h2("15.2 Future Scope")
bullets([
    "Evaluate on modern datasets such as CICIDS2017, UNSW-NB15 or a current enterprise flow corpus, and report the "
    "difference from NSL-KDD.",
    "Add cost-sensitive learning, per-category thresholds and a calibration step fitted on a representative holdout.",
    "Replace the single process with a job queue and PostgreSQL, and persist the replay cursor so a restart can "
    "resume safely.",
    "Add authentication, role-based access and an audit log for uploads and data clearing.",
    "Add explainability (for example SHAP values) to the alert drawer so an analyst can see which fields drove a "
    "decision.",
    "Extend the front end into a case-management workflow with assignment, notes and false-positive feedback.",
    "Add live packet or flow ingestion with authorised collection and feature extraction, plus drift monitoring.",
    "Package the pipeline as a scheduled retraining job with dataset versioning and model registry metadata.",
])

# ---------------------------------------------------------------------------
# 16. Conclusion
# ---------------------------------------------------------------------------
h1("16. CONCLUSION")
body(
    "This report described the design, implementation and evaluation of a complete cyber threat detection platform. "
    "The project connects a reproducible NSL-KDD training pipeline to a two-model cascade, a FastAPI service, a "
    "SQLite evidence store and a five-view browser dashboard. The binary XGBoost gate reached 80.56% accuracy and "
    "0.9635 ROC-AUC on the official test file; the five-class model reached 78.45% accuracy and 0.5686 macro F1; the "
    "deployed cascade reached 78.77% accuracy and 0.5457 macro F1. The replay controller, alert filters, export and "
    "security controls are covered by 31 passing tests. "
)
body(
    "The most important lesson is not the headline accuracy. It is the gap between a good validation score and "
    "behaviour on a shifted test set, the cost of rare-class misses, and the value of showing probability evidence "
    "rather than a bare label. The threshold, calibration and stability analyses make those limitations visible. "
    "With a modern dataset, calibrated scores, an authenticated deployment and a durable job store, the same "
    "architecture could grow from a classroom demonstration into a useful first-pass triage tool."
)

# ---------------------------------------------------------------------------
# 17. References
# ---------------------------------------------------------------------------
h1("17. REFERENCES / BIBLIOGRAPHY", new_page=True)
references = [
    'M. Tavallaee, E. Bagheri, W. Lu and A. A. Ghorbani, "A detailed analysis of the KDD CUP 99 data set," in Proc. IEEE Symp. Computational Intelligence for Security and Defense Applications, 2009, doi: 10.1109/CISDA.2009.5356528.',
    'University of New Brunswick, "NSL-KDD dataset," Canadian Institute for Cybersecurity. [Online]. Available: https://www.unb.ca/cic/datasets/nsl.html',
    'T. Chen and C. Guestrin, "XGBoost: A scalable tree boosting system," in Proc. 22nd ACM SIGKDD Int. Conf. Knowledge Discovery and Data Mining, 2016, pp. 785–794.',
    'F. Pedregosa et al., "Scikit-learn: Machine learning in Python," Journal of Machine Learning Research, vol. 12, pp. 2825–2830, 2011.',
    'L. Breiman, "Random forests," Machine Learning, vol. 45, no. 1, pp. 5–32, 2001.',
    'J. R. Quinlan, "Induction of decision trees," Machine Learning, vol. 1, pp. 81–106, 1986.',
    'D. W. Hosmer, S. Lemeshow and R. X. Sturdivant, Applied Logistic Regression, 3rd ed. Hoboken, NJ: Wiley, 2013.',
    'T. Fawcett, "An introduction to ROC analysis," Pattern Recognition Letters, vol. 27, no. 8, pp. 861–874, 2006.',
    'A. Géron, Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow, 3rd ed. Sebastopol, CA: O\'Reilly Media, 2022.',
    'N. V. Chawla, K. W. Bowyer, L. O. Hall and W. P. Kegelmeyer, "SMOTE: Synthetic minority over-sampling technique," Journal of Artificial Intelligence Research, vol. 16, pp. 321–357, 2002.',
    'FastAPI, "FastAPI documentation." [Online]. Available: https://fastapi.tiangolo.com/',
    'SQLAlchemy, "SQLAlchemy documentation." [Online]. Available: https://docs.sqlalchemy.org/',
    'Chart.js, "Chart.js documentation." [Online]. Available: https://www.chartjs.org/',
    'Python Software Foundation, "Python 3.11 documentation." [Online]. Available: https://docs.python.org/3.11/',
    'OWASP, "Content Security Policy Cheat Sheet." [Online]. Available: https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html',
    'K. Scarfone and P. Mell, "Guide to Intrusion Detection and Prevention Systems (IDPS)," NIST Special Publication 800-94, 2007.',
    'S. Axelsson, "Intrusion detection systems: A survey and taxonomy," Chalmers University of Technology, Technical Report 99-15, 2000.',
    'M. H. Bhuyan, D. K. Bhattacharyya and J. K. Kalita, "Network anomaly detection: Methods, systems and tools," IEEE Communications Surveys & Tutorials, vol. 16, no. 1, pp. 303–336, 2014.',
    'A. L. Buczak and E. Guven, "A survey of data mining and machine learning methods for cyber security intrusion detection," IEEE Communications Surveys & Tutorials, vol. 18, no. 2, pp. 1153–1176, 2016.',
    'A. Niculescu-Mizil and R. Caruana, "Predicting good probabilities with supervised learning," in Proc. 22nd Int. Conf. Machine Learning, 2005, pp. 625–632.',
]
for index, reference in enumerate(references, 1):
    paragraph = doc.add_paragraph(style="Body Text")
    paragraph.paragraph_format.left_indent = Inches(0.32)
    paragraph.paragraph_format.first_line_indent = Inches(-0.32)
    paragraph.paragraph_format.line_spacing = 1.15
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = paragraph.add_run(f"[{index}]  {reference}")
    run.font.size = Pt(9.8)

# ---------------------------------------------------------------------------
# Final metadata and save
# ---------------------------------------------------------------------------
doc.core_properties.title = "Cyber Threat Detection Platform — Project Report"
doc.core_properties.author = "Shivam Naugain; S Barthwal (CSE4-G11)"
doc.core_properties.subject = "Minor Project (Computer Science and Engineering)"
doc.core_properties.keywords = "NSL-KDD, intrusion detection, XGBoost, FastAPI, SQLite, calibration"
doc.core_properties.comments = "Built from the Uttaranchal University project synopsis template."
doc.save(str(OUTPUT))
print(f"Saved {OUTPUT}")
