# Lab 06 Report — AI-Assisted Software Construction

---

## 1. Title Page

- **University:** COMSATS University Islamabad, Wah Campus — Department of Computer Science
- **Course:** Software Construction and Development (CSC 325)
- **Class:** BSE-6A
- **Lab Number:** Lab 06
- **Lab Title:** Building a Smart Campus Lost and Found System with AI Tools
- **CLO:** CLO-3
- **Student Name:** Areesha Khan
- **Registration Number:** *[Fill Registration Number Before Printing]*
- **Date:** December 2, 2026
- **GitHub Repository:** https://github.com/AreeshaKhan25/smart-campus-lost-and-found

---

## 2. Introduction

### 2.1 Problem Statement
Students and faculty on campus frequently misplace or find personal belongings such as student ID cards, textbooks, calculators, USB flash drives, keys, and wallets. Without a centralized digital portal, recovery depends on fragmented notice boards or social-media messages. This lab constructs a **Smart Campus Lost and Found Management System** using Python 3.12 and SQLite where users can register/log in securely, submit structured lost or found item reports, search across reported items with keyword and category filters, discover potential opposite-type matches, and mark items as claimed or resolved.

### 2.2 AI Tools Used
- **Primary AI Assistant:** Antigravity (Gemini 4 Hydrogen High)
- **Supporting Tools:** Python 3.12.10 (`http.server`, `sqlite3`, `hashlib`, `unittest`), `pytest` 9.1.1, Pillow 12.3.0, ReportLab 5.0.1, Mermaid UML notation, and GitHub CLI (`gh`).

---

## 3. Task 1 — AI-Assisted Design and Code Generation

### 3.1 Software Requirements
Full requirements are documented in [docs/task1_design.md](docs/task1_design.md):
- **8 Functional Requirements (`FR-1` to `FR-8`):** User Registration, PBKDF2 User Authentication, Report Lost Item, Report Found Item, Keyword & Category Search, Friendly Empty-Search Handling, Potential Match Suggestions, and Item Claim/Resolution Lifecycle.
- **5 Non-Functional Requirements (`NFR-1` to `NFR-5`):** Salted PBKDF2-HMAC-SHA256 & HMAC Token Security, Parameterized SQL & Input Validation, Modular Layered Architecture, Responsive Web UI, and Zero-Dependency SQLite Portability.

### 3.2 Major System Modules
1. **Authentication & Security Module** (`src/security.py`, `AuthService`)
2. **Item Reporting Module** (`ItemService.report_item`, `ItemRepository.create_item`)
3. **Search & Smart Matching Module** (`ItemService.search_items`, `ItemService.find_potential_matches`)
4. **Verification & Lifecycle Module** (`ItemService.update_status`)
5. **Persistence & Schema Module** (`src/database.py`)
6. **Web Presentation & REST API Module** (`src/web.py`, `src/static/`)

### 3.3 System Design Diagrams

#### Use Case Diagram
![Use Case Diagram](assets/diagrams/use_case_diagram.png)

#### Class Diagram
![Class Diagram](assets/diagrams/class_diagram.png)

#### Activity Flowchart
![Activity Flowchart](assets/diagrams/activity_flowchart.png)

### 3.4 Working Application Output (Browser Screenshots)

#### Dedicated Sign-In & Registration Page (`/login`)
![Smart Campus Dedicated Sign-In Page](assets/screenshots/app_login_page.png)

#### Main Reporting & Search Workspace (`/`)
![Smart Campus Lost and Found Web Portal](assets/screenshots/app_portal_ui.png)

*Live browser captures showing the split-screen Sign In / Registration page (`/login`) with quick demo access and the two-column reporting and search portal (`/`).*

---

## 4. Task 2 — Code Refactoring and Debugging

Full before-and-after code listings and debugging details are available in [docs/task2_refactoring_debugging.md](docs/task2_refactoring_debugging.md).

### 4.1 Two Identified Weaknesses & Refactoring Summary
1. **Weakness 1 — Plain-Text Password Storage & Missing Input Validation:**
   - *Before:* `archive/task1_initial_prototype.py` stored and compared plain-text passwords and accepted empty strings for all `/report` fields without authentication tokens.
   - *After:* `src/security.py` hashes passwords with salted PBKDF2-HMAC-SHA256 (120,000 iterations) and issues expiring HMAC-SHA256 tokens; `src/services.py` enforces required fields, allowed categories/types, `YYYY-MM-DD` date validation, and length limits.
2. **Weakness 2 — Tight Coupling, Duplicated DB Boilerplate & Inefficient Full-Table Search:**
   - *Before:* `PrototypeHandler` mixed HTTP handling, raw `sqlite3.connect`/`close()` calls, and full-table `SELECT * FROM items` Python loops.
   - *After:* Separated into `DatabaseManager` (context-managed transactions + indexes), `UserRepository` / `ItemRepository` (parameterized SQL `LIKE` queries with escaped `%`/`_` wildcards), `AuthService` / `ItemService`, and `CampusPortalHandler`.

### 4.2 Two Debugging Cases
1. **Case 1 (Runtime Error):** Accessing `row["title"]` instead of `row["item_name"]` on `sqlite3.Row` raised `IndexError: No item with that key`. Fixed by aligning to `row["item_name"]`. **AI Diagnosis: Fully correct.**
2. **Case 2 (Logic Error):** Joining SQL `WHERE` clauses with `OR` instead of `AND` caused `keyword='sandisk'` + `category='Wallet & Keys'` to return unrelated items from other categories. Restored `" AND ".join(clauses)` to return `[] (count=0)`. **AI Diagnosis: Fully correct.**

![Debugging Cases Evidence](assets/screenshots/debugging_evidence.png)

---

## 5. Task 3 — AI-Assisted Software Testing

Automated tests in [tests/test_lost_and_found.py](tests/test_lost_and_found.py) were executed with `python -m pytest tests -v` (**8 passed in 6.82s**). Full details are in [docs/task3_testing.md](docs/task3_testing.md).

| TC ID | Test Scenario | Expected Result | Actual Observed Result | Status |
|---|---|---|---|---|
| **TC-01** | Valid login | HTTP 200, user info, session token | HTTP 200, `ok=True`, `areesha` returned without `password_hash`, token issued | **PASS** |
| **TC-02** | Invalid login | HTTP 401 on wrong password; HTTP 400 on empty input | HTTP 401 `"Invalid username or password."`; HTTP 400 `"Both username and password are required."` | **PASS** |
| **TC-03** | Submit valid item | HTTP 201, persisted in SQLite | HTTP 201, `Blue Lanyard Student Card` persisted and searchable (`count >= 1`) | **PASS** |
| **TC-04** | Search existing item | HTTP 200, matching SanDisk item | HTTP 200, `count=1`, returned `SanDisk 64GB USB Flash Drive` | **PASS** |
| **TC-05** | Incomplete submission | HTTP 400 naming missing fields, no DB insert | HTTP 400 `"Missing required field(s): description, location."`; DB count unchanged | **PASS** |
| **TC-06** | *(Own)* Wildcard `%`/`_` search & >2000 char boundary | Literal `%` returns 0; >2000 chars rejected (400) | Literal `%` returned `count=0`; 2001-char description returned HTTP 400 | **PASS** |
| **TC-07** | Search no results | HTTP 200, empty list + friendly message | HTTP 200, `items=[]`, `count=0`, `"No matching items found."` | **PASS** |
| **TC-08** | Registration, duplicate & authorization | Register 201, duplicate 409, non-owner 403, owner 200 | Observed 201, 409, 403 (`bilal`), and 200 (`claimed` by `sara_bse6a`) | **PASS** |

![Pytest Execution Evidence](assets/screenshots/pytest_execution.png)

---

## 6. Prompt Log

See [docs/prompt_log.md](docs/prompt_log.md) for the complete structured table of prompts used across Tasks 1–3, what worked, and what required manual correction.

---

## 7. Reflection

AI-assisted construction accelerated boilerplate scaffolding, requirements drafting, UML diagram generation, and repetitive test-case setup the most, reducing hours of manual typing to minutes. However, it saved noticeably less time during requirements alignment, boundary-condition design, and end-to-end verification, where carefully reading every line of code, running tests, and inspecting SQLite behavior remained essential.

Reviewing the initial AI-generated prototype revealed serious security and structural weaknesses. First, the prototype stored and compared user passwords in plain text and omitted server-side field validation, allowing empty item submissions. Second, it coupled raw SQL queries directly inside HTTP handlers and performed full-table Python scans for search. During refactoring and testing, we also guarded against `sqlite3.Row` column-name mismatches (`row["title"]` versus `row["item_name"]`), boolean `OR`/`AND` SQL filter bugs, and unescaped `LIKE` wildcard characters (`%` and `_`).

Prompt specificity directly governed output quality. A vague prompt ("make a login system") produced an insecure single-file script, whereas a structured prompt specifying role, context, PBKDF2-HMAC-SHA256 hashing, input validation, parameterized SQL, and modular repository/service boundaries yielded clean, maintainable architecture.

Developers must remain vigilant about subtle hallucinations, insecure defaults, over-reliance, and academic integrity. AI can generate plausible-looking code that hides authorization bypasses or logic errors, so treating AI as an author rather than an assistant creates real engineering and ethical risks. In a real-world project, I would use AI for rapid prototyping, design exploration, and test scaffolding, while verifying every change through static linting, automated unit and integration tests, manual code review, and security checks before deployment.

---

## 8. Conclusion

Through Lab 06, we built, refactored, debugged, and tested a full-stack **Smart Campus Lost and Found Management System** with Python and SQLite. Applying structured prompts alongside critical human review transformed a fragile initial prototype into a modular, secure, zero-dependency web application verified by 8 passing end-to-end tests.

---

## 9. Appendix: Complete Final Source Code

The complete final source code resides in the repository:
- [run.py](run.py) — CLI server entry point
- [src/config.py](src/config.py) — Configuration & domain constants
- [src/models.py](src/models.py) — Dataclasses & structured exceptions
- [src/security.py](src/security.py) — PBKDF2-HMAC-SHA256 & HMAC session tokens
- [src/database.py](src/database.py) — SQLite schema, indexes & demo seed data
- [src/repositories.py](src/repositories.py) — Parameterized SQL repositories
- [src/services.py](src/services.py) — Auth, validation, search & smart matching services
- [src/web.py](src/web.py) — HTTP server, REST API & static asset delivery
- [src/static/index.html](src/static/index.html), [src/static/styles.css](src/static/styles.css), [src/static/app.js](src/static/app.js) — Frontend UI
- [tests/test_lost_and_found.py](tests/test_lost_and_found.py) — Automated test suite

*(Note: The print-ready PDF [docs/CSC325_Lab06_Report.pdf](docs/CSC325_Lab06_Report.pdf) embeds the full verbatim Python source code in Section 9 Appendix for hard-copy submission.)*
