# Lab Task 2 — Code Refactoring and Debugging

**Project:** Smart Campus Lost and Found Management System  
**Course:** CSC 325 — Software Construction and Development (BSE-6A)

---

## Part A: Code Refactoring

After reviewing the initial AI-generated prototype ([archive/task1_initial_prototype.py](../archive/task1_initial_prototype.py)), two major weaknesses were identified and resolved through guided refactoring into the modular `src/` package.

### Weakness 1: Plain-Text Password Storage & Missing Input Validation

- **What is wrong:**
  1. Passwords in the initial prototype were inserted and compared in plain text (`if row and row[1] == data.get("password", ""):`).
  2. `POST /report` inserted `data.get(..., "")` directly into SQLite without checking for empty required fields, valid categories, valid `lost`/`found` types, or valid `YYYY-MM-DD` dates.
  3. Login did not issue a signed session token, leaving `/report` unprotected.
- **Why it matters:**
  - Plain-text passwords violate basic security hygiene: anyone reading `prototype_lost_found.db` obtains every student's credentials.
  - Accepting empty inputs lets incomplete or malformed reports corrupt search listings and confuses campus users.
  - Without session verification, any caller can impersonate another student's `reporter` name.

#### Before (from `archive/task1_initial_prototype.py`)
```python
cur.execute(
    "SELECT username, password FROM users WHERE username = ?",
    (data.get("username", ""),),
)
row = cur.fetchone()
if row and row[1] == data.get("password", ""):
    ...

# In /report: no validation at all
cur.execute(
    "INSERT INTO items (item_name, category, description, location, date, type, reporter) VALUES (?, ?, ?, ?, ?, ?, ?)",
    (data.get("item_name", ""), data.get("category", ""), ...),
)
```

#### After (from `src/security.py` and `src/services.py`)
```python
# src/security.py — salted PBKDF2-HMAC-SHA256 + constant-time verification
def hash_password(password: str, salt: bytes | None = None) -> str:
    actual_salt = salt if salt is not None else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), actual_salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${actual_salt.hex()}${digest.hex()}"

# src/services.py — strict validation before persistence
missing = [name for name, val in fields.items() if not val]
if missing:
    raise ValidationError(f"Missing required field(s): {', '.join(missing)}.")
if fields["category"] not in ALLOWED_CATEGORIES:
    raise ValidationError(f"Invalid category '{fields['category']}'.")
datetime.strptime(fields["date"], "%Y-%m-%d")
```

- **What changed:** Passwords are now salted and hashed with PBKDF2-HMAC-SHA256 (120,000 iterations), sessions use expiring HMAC-SHA256 tokens (`SessionManager`), and `ItemService.report_item` validates every required field, category, type, date format, and length bound before writing to SQLite.

---

### Weakness 2: Tight Coupling, Duplicated DB Boilerplate & Inefficient Full-Table Search

- **What is wrong:**
  1. `PrototypeHandler` mixed HTTP request parsing, raw SQL queries, `sqlite3.connect` / `close()` boilerplate, and JSON response formatting in one monolithic class.
  2. `/search` executed `SELECT ... FROM items` with no `WHERE` clause, loading the entire table into Python memory and filtering in a loop on every request.
- **Why it matters:**
  - Tightly coupling SQL inside HTTP handlers makes unit testing difficult and duplicates connection/error-handling code across endpoints.
  - If an exception occurs before `conn.close()`, database connections can leak without rollback.
  - Full-table Python scans scale poorly as campus item history grows and bypass SQLite indexes.

#### Before (from `archive/task1_initial_prototype.py`)
```python
conn = sqlite3.connect(DB_FILE)
cur = conn.cursor()
cur.execute("SELECT id, item_name, category, description, location, date, type, reporter FROM items")
all_rows = cur.fetchall()
conn.close()

results = []
for r in all_rows:
    text = f"{r[1]} {r[3]} {r[4]}".lower()
    if keyword and keyword not in text:
        continue
    ...
```

#### After (from `src/database.py` and `src/repositories.py`)
```python
# src/database.py — context-managed connections with automatic commit/rollback
@contextmanager
def get_connection(self) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(self.db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

# src/repositories.py — parameterized SQLite filtering + escaped LIKE wildcards
if keyword:
    pattern = f"%{_escape_like(keyword.lower())}%"
    clauses.append(
        "(LOWER(item_name) LIKE ? ESCAPE '\\' OR LOWER(description) LIKE ? ESCAPE '\\' "
        "OR LOWER(location) LIKE ? ESCAPE '\\' OR LOWER(reporter) LIKE ? ESCAPE '\\')"
    )
    params.extend([pattern, pattern, pattern, pattern])
```

- **What changed:** Separated the codebase into `DatabaseManager` (connections, schema, indexes), `UserRepository` / `ItemRepository` (parameterized SQL queries), `AuthService` / `ItemService` (business rules), and `CampusPortalHandler` (HTTP/JSON transport). Search now executes directly in SQLite using indexed columns and safely escaped `LIKE` patterns.

---

## Part B: Debugging (Two Deliberately Introduced Errors)

Both debugging cases are reproducibly executed in [scripts/debugging_demo.py](../scripts/debugging_demo.py).

### Debugging Case 1: Runtime Error — Mismatched SQLite Column Key

- **Injected Error:** In item row deserialization, replaced `row["item_name"]` with `row["title"]`.
- **Symptom / Error Message:**
  ```text
  Observed Exception: IndexError: No item with that key
  ```
- **AI Prompt Used:**  
  *"When fetching items from SQLite in Python using `sqlite3.Row`, accessing `row['title']` raises `IndexError: No item with that key`. Here is the table DDL (`item_name TEXT NOT NULL`) and the mapper function. Identify the bug and provide the fix."*
- **AI Diagnosis:** `sqlite3.Row` raises `IndexError` when a requested column name does not exist in the `SELECT` projection. The `items` table defines the column as `item_name`, not `title`.
- **Fix Applied:** Changed `row["title"]` back to `row["item_name"]` in `_row_to_item`.
- **Observed Result After Fix:**
  ```text
  After Fix (row['item_name']): 'COMSATS Student ID Card'
  ```
- **Evaluation of AI Diagnosis:** **Fully correct.** The AI immediately identified the schema-to-mapper column mismatch and exact exception behavior.

---

### Debugging Case 2: Logic Error — `OR` Instead of `AND` in Search Filter Clause

- **Injected Error:** In `ItemRepository.search_items`, changed `where_sql = f"WHERE {' AND '.join(clauses)}"` to `where_sql = f"WHERE {' OR '.join(clauses)}"`.
- **Symptom / Incorrect Behaviour:**  
  Searching for `keyword='sandisk'` AND `category='Wallet & Keys'` (which should return **0** matches) wrongly returned items from *other* categories (`Electronics & USB`) and *other* keywords (`Brown Leather Wallet`):
  ```text
  Query: keyword='sandisk', category='Wallet & Keys' (expected 0 matches)
  Faulty Result (WHERE ... OR ...): [('SanDisk 64GB USB Flash Drive', 'Electronics & USB'), ('Brown Leather Wallet', 'Wallet & Keys')]
  ```
- **AI Prompt Used:**  
  *"Users filtering by both keyword `'sandisk'` and category `'Wallet & Keys'` are receiving items from `'Electronics & USB'` and unrelated wallets. Review `search_items` SQL builder and explain why the filter is too permissive."*
- **AI Diagnosis:** Joining dynamic `WHERE` predicates with `OR` turns a conjunctive filter (`keyword AND category`) into a union, matching any row that satisfies *either* predicate alone.
- **Fix Applied:** Restored `" AND ".join(clauses)` in `ItemRepository.search_items`.
- **Observed Result After Fix:**
  ```text
  After Fix (WHERE ... AND ...): [] (count=0)
  ```
- **Evaluation of AI Diagnosis:** **Fully correct.** The AI pinpointed the boolean operator error in the dynamic `WHERE` clause builder without needing extra hints.

### Terminal Evidence (Task 2 Debugging Cases)

![Task 2 Debugging Evidence](../assets/screenshots/debugging_evidence.png)
