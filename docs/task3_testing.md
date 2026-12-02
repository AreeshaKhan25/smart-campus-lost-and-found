# Lab Task 3 — AI-Assisted Software Testing

**Project:** Smart Campus Lost and Found Management System  
**Course:** CSC 325 — Software Construction and Development (BSE-6A)  
**Test Suite:** [tests/test_lost_and_found.py](../tests/test_lost_and_found.py)  
**Command Executed:** `python -m pytest tests -v`  
**Observed Result:** `8 passed in 6.82s`

---

## Executed Test Case Table

| TC ID | Test Scenario | Input / Steps | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|
| **TC-01** | Valid login | `POST /api/login` with `username="areesha"`, `password="campus123"` | HTTP 200, `ok=True`, user profile returned without `password_hash`, signed session token issued | HTTP 200 returned; `ok=True`, `user["username"]=="areesha"`, `password_hash` omitted, non-empty HMAC token returned | **PASS** |
| **TC-02** | Invalid login | (a) `POST /api/login` with `username="areesha"`, `password="wrongpassword"`; (b) empty username & password | (a) HTTP 401 with clear error; (b) HTTP 400 validation error | (a) HTTP 401, `ok=False`, `error="Invalid username or password."`; (b) HTTP 400, `ok=False`, `error="Both username and password are required."` | **PASS** |
| **TC-03** | Submit valid item | Authenticated `POST /api/items` with all 7 required fields (`Blue Lanyard Student Card`, `ID Card`, `2026-12-01`, `lost`, `areesha`), then `GET /api/items?q=Blue...` | HTTP 201, `status="open"`, item persisted in SQLite and returned in search | HTTP 201 returned with `item_name="Blue Lanyard Student Card"`, `status="open"`; follow-up `GET /api/items` returned `count >= 1` | **PASS** |
| **TC-04** | Search existing item | `GET /api/items?q=sandisk&category=Electronics+%26+USB` (case-insensitive) | HTTP 200, `count=1`, returns `SanDisk 64GB USB Flash Drive` | HTTP 200 returned; `ok=True`, `count=1`, first result `item_name="SanDisk 64GB USB Flash Drive"` | **PASS** |
| **TC-05** | Incomplete submission | Authenticated `POST /api/items` with `description=""` and `location=""` | HTTP 400 validation error naming missing fields; item count in SQLite unchanged | HTTP 400 returned with `"Missing required field(s): description, location."`; SQLite item count remained unchanged | **PASS** |
| **TC-06** | *(Own Edge-Case Test)* Special SQL wildcard chars & length boundary | (a) `GET /api/items?q=100%_unlikely_token` and `q=%`; (b) `POST /api/items` with 2001-char description | (a) `%` escaped literally -> `count=0`, `"No matching items found."`; (b) HTTP 400 rejecting >2000 chars | (a) Both queries returned HTTP 200 with `count=0` and `"No matching items found."`; (b) HTTP 400 returned mentioning `2000` char limit | **PASS** |
| **TC-07** | Search no-results handling | `GET /api/items?q=quantum_spaceship_404` | HTTP 200, `items=[]`, `count=0`, `message="No matching items found."` | HTTP 200 returned; `items=[]`, `count=0`, `message="No matching items found."` | **PASS** |
| **TC-08** | Registration, duplicate user & status authorization | Register `sara_bse6a`, attempt duplicate registration, create item, test `bilal` claiming Sara's item, then Sara claiming it | Register HTTP 201, duplicate HTTP 409, non-owner `PATCH` HTTP 403, owner `PATCH` HTTP 200 (`claimed`) | Registration HTTP 201, duplicate HTTP 409, `bilal` update blocked with HTTP 403, Sara update succeeded with HTTP 200 and `status="claimed"` | **PASS** |

---

## Test Execution Evidence

![Pytest Automated Execution](../assets/screenshots/pytest_execution.png)
