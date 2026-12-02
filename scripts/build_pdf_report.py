"""Generate the print-ready Lab 06 Report PDF (docs/CSC325_Lab06_Report.pdf)."""

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
OUT_PDF = ROOT / "docs" / "CSC325_Lab06_Report.pdf"


def _scaled_image(path: Path, max_w: float = 6.5 * inch, max_h: float = 3.8 * inch) -> RLImage:
    from PIL import Image as PILImage

    with PILImage.open(path) as im:
        w, h = im.size
    ratio = min(max_w / w, max_h / h)
    return RLImage(str(path), width=w * ratio, height=h * ratio)


def _styled_table(rows: list[list[str]], col_widths: list[float], body_style: ParagraphStyle) -> Table:
    header_style = ParagraphStyle(
        "TblHeader",
        parent=body_style,
        fontName="Helvetica-Bold",
        textColor=colors.white,
        fontSize=8.5,
        leading=11,
    )
    cell_style = ParagraphStyle(
        "TblCell",
        parent=body_style,
        fontSize=8.2,
        leading=10.5,
    )
    formatted = []
    for idx, row in enumerate(rows):
        st = header_style if idx == 0 else cell_style
        formatted.append([Paragraph(escape(c), st) for c in row])

    tbl = Table(formatted, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14498c")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f7fb")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return tbl


def build_pdf() -> Path:
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title="CSC 325 Lab 06 Report - Smart Campus Lost and Found System",
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], textColor=colors.HexColor("#0d3263"), fontSize=15, spaceBefore=10, spaceAfter=6)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=colors.HexColor("#14498c"), fontSize=12, spaceBefore=8, spaceAfter=4)
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=9.5, leading=13.5, spaceAfter=6)
    code_st = ParagraphStyle("Code", parent=styles["Code"], fontName="Courier", fontSize=7.2, leading=9.2)
    title_big = ParagraphStyle("TitleBig", parent=styles["Title"], textColor=colors.HexColor("#0d3263"), fontSize=22, leading=27, spaceAfter=10)
    subtitle_st = ParagraphStyle("Subtitle", parent=styles["Normal"], textColor=colors.HexColor("#334155"), fontSize=12, alignment=1, spaceAfter=24)

    story = []

    # 1. Title Page
    story.append(Spacer(1, 0.8 * inch))
    story.append(Paragraph("COMSATS University Islamabad, Wah Campus", subtitle_st))
    story.append(Paragraph("Department of Computer Science", subtitle_st))
    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph("LAB 06 REPORT<br/>AI-Assisted Software Construction", title_big))
    story.append(Paragraph("Smart Campus Lost and Found Management System", subtitle_st))
    story.append(Spacer(1, 0.3 * inch))
    meta_rows = [
        ["Field", "Details"],
        ["Course", "Software Construction and Development (CSC 325)"],
        ["Class", "BSE-6A"],
        ["Lab Number & Title", "Lab 06 — Building a Smart Campus Lost and Found System with AI Tools"],
        ["CLO", "CLO-3"],
        ["Student Name", "Areesha Khan"],
        ["Registration Number", "[Fill Registration Number Before Signing]"],
        ["Date", "December 2, 2026"],
        ["GitHub Repository", "https://github.com/AreeshaKhan25/smart-campus-lost-and-found"],
    ]
    story.append(_styled_table(meta_rows, [2.0 * inch, 4.7 * inch], body))
    story.append(PageBreak())

    # 2. Introduction
    story.append(Paragraph("2. Introduction", h1))
    story.append(Paragraph(
        "Campus students and staff frequently lose or find personal belongings such as student ID cards, "
        "notebooks, calculators, wallets, and USB flash drives. This project implements a centralized Smart "
        "Campus Lost and Found Management System backed by Python 3.12 and SQLite, enabling secure user "
        "authentication, structured lost/found item reporting, keyword and category search, opposite-type "
        "match suggestions, and claim/resolution tracking.",
        body,
    ))
    story.append(Paragraph(
        "<b>AI Tool Used:</b> Antigravity (Gemini 4 Hydrogen High). Supporting tooling includes Python 3.12.10 "
        "(http.server, sqlite3, hashlib, unittest), pytest 9.1.1, Pillow 12.3.0, and ReportLab 5.0.1.",
        body,
    ))

    # 3. Task 1
    story.append(Paragraph("3. Task 1 — AI-Assisted Design and Code Generation", h1))
    story.append(Paragraph("3.1 Functional & Non-Functional Requirements", h2))
    req_rows = [
        ["ID", "Category", "Specification"],
        ["FR-1", "Functional", "User registration with unique username, full name, and hashed password."],
        ["FR-2", "Functional", "User login with credential verification and clear error messages on invalid/empty input."],
        ["FR-3", "Functional", "Report lost item (name, category, description, location, date, type, reporter) to SQLite."],
        ["FR-4", "Functional", "Report found item with structured metadata persisted in SQLite."],
        ["FR-5", "Functional", "Search reported items by keyword, category, type, and status."],
        ["FR-6", "Functional", "Graceful empty-result handling displaying 'No matching items found.'."],
        ["FR-7", "Functional", "Automatic opposite-type (lost vs. found) match suggestions by category & keyword overlap."],
        ["FR-8", "Functional", "Owner/admin claim and resolution status updates."],
        ["NFR-1", "Security", "Salted PBKDF2-HMAC-SHA256 password hashing (120,000 iterations) & signed HMAC tokens."],
        ["NFR-2", "Validation", "Parameterized SQL queries, escaped LIKE wildcards, and strict field/date validation."],
        ["NFR-3", "Modularity", "Layered separation across database, repositories, services, security, and HTTP/UI."],
        ["NFR-4", "Portability", "Zero external runtime dependencies; executes cleanly with local SQLite on Python 3.10+."],
    ]
    story.append(_styled_table(req_rows, [0.7 * inch, 1.1 * inch, 4.9 * inch], body))
    story.append(Spacer(1, 0.15 * inch))

    story.append(Paragraph("3.2 Major System Modules", h2))
    story.append(Paragraph(
        "1. Authentication & Security (src/security.py, AuthService) • "
        "2. Item Reporting (ItemService, ItemRepository) • "
        "3. Search & Smart Matching (ItemService.search_items, find_potential_matches) • "
        "4. Verification & Lifecycle (ItemService.update_status) • "
        "5. SQLite Persistence (src/database.py) • "
        "6. Web Portal & REST API (src/web.py, src/static/).",
        body,
    ))

    story.append(Paragraph("3.3 UML Design Diagrams", h2))
    for caption, img_name in [
        ("Use Case Diagram", "use_case_diagram.png"),
        ("Class Diagram", "class_diagram.png"),
        ("Activity Flowchart", "activity_flowchart.png"),
    ]:
        story.append(Paragraph(f"<b>{caption}</b>", body))
        story.append(_scaled_image(ROOT / "assets" / "diagrams" / img_name, max_h=3.2 * inch))
        story.append(Spacer(1, 0.1 * inch))

    story.append(Paragraph("3.4 Running Application Screenshots", h2))
    story.append(Paragraph("<b>Dedicated Sign-In &amp; Registration Page (/login)</b>", body))
    story.append(_scaled_image(ROOT / "assets" / "screenshots" / "app_login_page.png", max_h=3.2 * inch))
    story.append(Spacer(1, 0.1 * inch))
    story.append(Paragraph("<b>Reporting &amp; Search Workspace (/)</b>", body))
    story.append(_scaled_image(ROOT / "assets" / "screenshots" / "app_portal_ui.png", max_h=3.2 * inch))
    story.append(PageBreak())

    # 4. Task 2
    story.append(Paragraph("4. Task 2 — Code Refactoring and Debugging", h1))
    story.append(Paragraph("4.1 Identified Weaknesses & Before/After Refactoring", h2))
    story.append(Paragraph(
        "<b>Weakness 1 (Security & Validation):</b> The initial prototype (archive/task1_initial_prototype.py) "
        "stored plain-text passwords, omitted session tokens, and inserted empty strings into SQLite on /report. "
        "<i>Why it matters:</i> Any DB leak exposes student passwords and empty records corrupt listings. "
        "<i>Fix:</i> Introduced salted PBKDF2-HMAC-SHA256 (src/security.py), signed HMAC tokens, and strict "
        "field/date/length validation in ItemService.report_item (src/services.py).",
        body,
    ))
    story.append(Paragraph(
        "<b>Weakness 2 (Tight Coupling & Inefficient Full-Table Search):</b> PrototypeHandler mixed HTTP parsing, "
        "repeated sqlite3.connect/close blocks, and full-table Python scans (SELECT * FROM items). "
        "<i>Why it matters:</i> Leaks connections on errors, hinders unit testing, and degrades on large datasets. "
        "<i>Fix:</i> Extracted DatabaseManager context transactions, UserRepository/ItemRepository with indexed "
        "parameterized SQL LIKE queries and escaped wildcards, AuthService/ItemService, and CampusPortalHandler.",
        body,
    ))

    story.append(Paragraph("4.2 Debugging Cases (scripts/debugging_demo.py)", h2))
    debug_rows = [
        ["Case", "Injected Error", "Observed Symptom", "AI Diagnosis & Fix", "Accuracy"],
        [
            "Case 1 (Runtime)",
            "Reading row['title'] instead of row['item_name'] in SQLite row mapper",
            "IndexError: No item with that key",
            "Identified schema column mismatch; changed to row['item_name'] -> 'COMSATS Student ID Card'",
            "Fully correct",
        ],
        [
            "Case 2 (Logic)",
            "Joining dynamic SQL WHERE predicates with 'OR' instead of 'AND'",
            "keyword='sandisk' + category='Wallet & Keys' wrongly returned 2 items from other categories",
            "Identified permissive boolean operator; restored ' AND '.join(clauses) -> [] (count=0)",
            "Fully correct",
        ],
    ]
    story.append(_styled_table(debug_rows, [0.9 * inch, 1.5 * inch, 1.6 * inch, 1.9 * inch, 0.8 * inch], body))
    story.append(Spacer(1, 0.1 * inch))
    story.append(_scaled_image(ROOT / "assets" / "screenshots" / "debugging_evidence.png", max_h=2.8 * inch))

    # 5. Task 3
    story.append(Paragraph("5. Task 3 — AI-Assisted Software Testing", h1))
    tc_rows = [
        ["TC ID", "Scenario", "Input / Steps", "Expected Result", "Actual Result", "Status"],
        ["TC-01", "Valid login", "POST /api/login (areesha / campus123)", "HTTP 200, user info & token", "HTTP 200, ok=True, token issued", "PASS"],
        ["TC-02", "Invalid login", "Wrong password + empty input", "HTTP 401 / 400 error", "HTTP 401 & 400 clear errors", "PASS"],
        ["TC-03", "Submit valid item", "POST /api/items (7 valid fields)", "HTTP 201, saved to SQLite", "HTTP 201, searchable in DB", "PASS"],
        ["TC-04", "Search existing item", "GET /api/items?q=sandisk&category=...", "HTTP 200, count=1", "HTTP 200, SanDisk 64GB USB", "PASS"],
        ["TC-05", "Incomplete submit", "POST /api/items missing location/desc", "HTTP 400, no DB insert", "HTTP 400, count unchanged", "PASS"],
        ["TC-06", "Own edge test", "Wildcard '%', '_' & 2001-char desc", "Literal '%' -> 0; >2000 -> 400", "count=0 for '%'; HTTP 400", "PASS"],
        ["TC-07", "No results search", "GET /api/items?q=quantum_spaceship_404", "HTTP 200, count=0", "count=0, 'No matching items found.'", "PASS"],
        ["TC-08", "Register & authz", "Register, dup 409, bilal PATCH, owner PATCH", "409 dup, 403 non-owner, 200 owner", "409, 403, and 200 ('claimed')", "PASS"],
    ]
    story.append(_styled_table(tc_rows, [0.55 * inch, 1.1 * inch, 1.55 * inch, 1.25 * inch, 1.65 * inch, 0.6 * inch], body))
    story.append(Spacer(1, 0.1 * inch))
    story.append(_scaled_image(ROOT / "assets" / "screenshots" / "pytest_execution.png", max_h=3.0 * inch))
    story.append(PageBreak())

    # 6. Prompt Log
    story.append(Paragraph("6. Prompt Log", h1))
    prompt_rows = [
        ["No.", "Task", "Prompt Summary", "AI Tool", "What Worked", "What Needed Correction"],
        ["1", "1A Reqs", "Generate >=6 FR & >=4 NFR for Campus Lost & Found (SQLite)", "Antigravity (Gemini 4 Hydrogen High)", "Clear FR-1..FR-8 & NFR-1..NFR-5", "Added wildcard safety & portability targets"],
        ["2", "1A UML", "Identify modules & output Mermaid Use Case, Class & Activity diagrams", "Antigravity (Gemini 4 Hydrogen High)", "Consistent modular boundaries", "Rendered diagrams to PNG & synced method names"],
        ["3", "1B Code", "Single-file Python + SQLite prototype for login, report & search", "Antigravity (Gemini 4 Hydrogen High)", "Runnable baseline prototype", "Had plain-text passwords & no input validation"],
        ["4", "2A Refactor", "Refactor into layered modules with PBKDF2, HMAC & parameterized SQL", "Antigravity (Gemini 4 Hydrogen High)", "Clean repository/service split", "Added ESCAPE '\\' for LIKE & owner-only PATCH"],
        ["5", "2B Debug", "Diagnose sqlite3.Row KeyError/IndexError & permissive search bug", "Antigravity (Gemini 4 Hydrogen High)", "Exact root-cause diagnosis", "Built reproducible scripts/debugging_demo.py"],
        ["6", "3 Testing", "Generate 5 automated HTTP/SQLite test cases (TC-01..TC-05)", "Antigravity (Gemini 4 Hydrogen High)", "Clean isolated temp-DB tests", "Added TC-06..TC-08 edge & authz tests"],
    ]
    story.append(_styled_table(prompt_rows, [0.4 * inch, 0.8 * inch, 1.75 * inch, 1.15 * inch, 1.3 * inch, 1.3 * inch], body))

    # 7. Reflection
    story.append(Paragraph("7. Reflection", h1))
    reflection_paras = [
        "AI-assisted construction accelerated boilerplate scaffolding, requirements drafting, UML diagram generation, and repetitive test-case setup the most, reducing hours of manual typing to minutes. However, it saved noticeably less time during requirements alignment, boundary-condition design, and end-to-end verification, where carefully reading every line of code, running tests, and inspecting SQLite behavior remained essential.",
        "Reviewing the initial AI-generated prototype revealed serious security and structural weaknesses. First, the prototype stored and compared user passwords in plain text and omitted server-side field validation, allowing empty item submissions. Second, it coupled raw SQL queries directly inside HTTP handlers and performed full-table Python scans for search. During refactoring and testing, we also guarded against sqlite3.Row column-name mismatches (row['title'] versus row['item_name']), boolean OR/AND SQL filter bugs, and unescaped LIKE wildcard characters (% and _).",
        "Prompt specificity directly governed output quality. A vague prompt ('make a login system') produced an insecure single-file script, whereas a structured prompt specifying role, context, PBKDF2-HMAC-SHA256 hashing, input validation, parameterized SQL, and modular repository/service boundaries yielded clean, maintainable architecture.",
        "Developers must remain vigilant about subtle hallucinations, insecure defaults, over-reliance, and academic integrity. AI can generate plausible-looking code that hides authorization bypasses or logic errors, so treating AI as an author rather than an assistant creates real engineering and ethical risks. In a real-world project, I would use AI for rapid prototyping, design exploration, and test scaffolding, while verifying every change through static linting, automated unit and integration tests, manual code review, and security checks before deployment.",
    ]
    for p in reflection_paras:
        story.append(Paragraph(p, body))

    # 8. Conclusion
    story.append(Paragraph("8. Conclusion", h1))
    story.append(Paragraph(
        "Lab 06 demonstrated how AI-assisted construction supports every phase of the software lifecycle when paired "
        "with disciplined engineering review. Starting from an initial single-file prototype, systematic refactoring "
        "and debugging produced a modular, zero-dependency Smart Campus Lost and Found web application backed by "
        "SQLite and verified by 8 passing automated tests.",
        body,
    ))
    story.append(PageBreak())

    # 9. Appendix: Complete Final Source Code
    story.append(Paragraph("9. Appendix: Complete Final Source Code", h1))
    source_files = [
        "run.py",
        "src/config.py",
        "src/models.py",
        "src/security.py",
        "src/database.py",
        "src/repositories.py",
        "src/services.py",
        "src/web.py",
        "tests/test_lost_and_found.py",
    ]
    for rel in source_files:
        story.append(Paragraph(f"File: {rel}", h2))
        text = (ROOT / rel).read_text(encoding="utf-8")
        story.append(Preformatted(text, code_st))

    doc.build(story)
    return OUT_PDF


if __name__ == "__main__":
    pdf_path = build_pdf()
    print("Built PDF:", pdf_path)
