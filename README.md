# Smart Campus Lost & Found Management System

> **COMSATS University Islamabad, Wah Campus — Department of Computer Science**  
> **Course:** Software Construction and Development (CSC 325) | **Class:** BSE-6A | **Lab 06:** AI-Assisted Software Construction

- **GitHub Repository:** https://github.com/AreeshaKhan25/smart-campus-lost-and-found
- **Local Sign-In Page (after running `python run.py`):** http://127.0.0.1:8000/login
- **Local Portal Dashboard:** http://127.0.0.1:8000
- **Full Lab Report (Markdown):** [REPORT.md](REPORT.md)
- **Printable Lab Report (PDF):** [docs/CSC325_Lab06_Report.pdf](docs/CSC325_Lab06_Report.pdf)

---

## Features

- **Secure User Authentication & Registration:** Salted `PBKDF2-HMAC-SHA256` password hashing (120,000 iterations), constant-time verification (`hmac.compare_digest`), and expiring HMAC-SHA256 session cookies/Bearer tokens.
- **Lost & Found Item Reporting:** Validated reporting for `lost` and `found` campus items across 6 categories (`ID Card`, `Books & Notes`, `Wallet & Keys`, `Electronics & USB`, `Clothing & Accessories`, `Other`) persisted in local SQLite (`campus_lost_found.db`).
- **Parameterized Search & Wildcard Safety:** Case-insensitive SQLite search across item name, description, location, and reporter with category/type/status filters, escaped `LIKE` wildcards (`%`, `_`), and friendly `"No matching items found."` handling.
- **Smart Opposite-Type Matching:** Automatically surfaces potential `lost` ↔ `found` matches in the same category based on overlapping keywords.
- **Item Claim & Resolution Lifecycle:** Only the original reporter or an administrator can mark an open item as `claimed` or `resolved`.
- **Zero External Runtime Dependencies:** Built on Python 3.10+ standard library (`http.server`, `sqlite3`, `hashlib`, `hmac`, `json`, `unittest`).

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/AreeshaKhan25/smart-campus-lost-and-found.git
cd smart-campus-lost-and-found

# 2. Start the application
python run.py
```

Open **http://127.0.0.1:8000** in your browser.

### Predefined Demo Accounts

| Username | Password | Role |
|---|---|---|
| `areesha` | `campus123` | Student |
| `bilal` | `student123` | Student |
| `admin` | `admin123` | Campus Admin |

---

## Live Portal Preview

### Dedicated Sign-In & Registration Page (`/login`)
![Smart Campus Dedicated Sign-In Page](assets/screenshots/app_login_page.png)

### Main Reporting & Search Workspace (`/`)
![Smart Campus Lost and Found Portal](assets/screenshots/app_portal_ui.png)

---

## Running Automated Tests

All 8 test cases (`TC-01` through `TC-08`) run against a live ephemeral HTTP server + isolated temporary SQLite database:

```bash
# Using unittest (zero external packages needed)
python -m unittest discover -s tests -v

# Or using pytest
python -m pytest tests -v
```

![Pytest Execution](assets/screenshots/pytest_execution.png)

---

## Project Architecture & Lab 06 Deliverables

```text
smart-campus-lost-and-found/
├── run.py                           # Web application entry point (http://127.0.0.1:8000)
├── REPORT.md                        # Complete 9-section Lab 06 Report
├── src/
│   ├── config.py                    # Constants, categories, limits
│   ├── models.py                    # User, LostFoundItem & AppError hierarchy
│   ├── security.py                  # PBKDF2-HMAC-SHA256 & HMAC SessionManager
│   ├── database.py                  # SQLite schema, indexes & demo data seeding
│   ├── repositories.py              # Parameterized SQL repositories
│   ├── services.py                  # AuthService & ItemService business logic
│   ├── web.py                       # ThreadingHTTPServer REST API + static UI
│   └── static/                      # HTML, CSS, and vanilla JS frontend
├── archive/
│   └── task1_initial_prototype.py   # Task 1 baseline before Task 2 refactoring
├── tests/
│   └── test_lost_and_found.py       # Automated test suite (TC-01 to TC-08)
├── scripts/
│   ├── debugging_demo.py            # Reproducible Task 2B debugging cases
│   ├── render_assets.py             # Generates UML diagrams & terminal screenshots
│   └── build_pdf_report.py          # Builds printable docs/CSC325_Lab06_Report.pdf
├── docs/
│   ├── task1_design.md              # Functional/Non-functional reqs, modules, Mermaid UML
│   ├── task2_refactoring_debugging.md
│   ├── task3_testing.md
│   ├── prompt_log.md
│   └── CSC325_Lab06_Report.pdf
└── assets/
    ├── diagrams/                    # Rendered Use Case, Class & Activity PNGs
    └── screenshots/                 # Live UI, pytest & debugging PNGs
```

### Lab Deliverables Index

- **Task 1 (Design & Prototype):** [docs/task1_design.md](docs/task1_design.md) • [archive/task1_initial_prototype.py](archive/task1_initial_prototype.py)
- **Task 2 (Refactoring & Debugging):** [docs/task2_refactoring_debugging.md](docs/task2_refactoring_debugging.md) • [scripts/debugging_demo.py](scripts/debugging_demo.py)
- **Task 3 (Testing):** [docs/task3_testing.md](docs/task3_testing.md) • [tests/test_lost_and_found.py](tests/test_lost_and_found.py)
- **Prompt Log & Reflection:** [docs/prompt_log.md](docs/prompt_log.md) • [REPORT.md](REPORT.md)
