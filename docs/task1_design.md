# Lab Task 1 — AI-Assisted System Design

**Project:** Smart Campus Lost and Found Management System  
**Course:** CSC 325 — Software Construction and Development (BSE-6A)  
**University:** COMSATS University Islamabad, Wah Campus  

---

## 1. Software Requirements

### 1.1 Functional Requirements (FR)

| ID | Requirement | Description |
|---|---|---|
| **FR-1** | User Registration | Students and staff shall be able to register an account using a unique username, full name, campus email, and password. |
| **FR-2** | User Authentication | Registered and predefined demo users shall log in with username and password; invalid credentials or empty fields shall return a clear error message. |
| **FR-3** | Report Lost Item | Authenticated users shall submit a lost item report containing item name, category, description, campus location, date, type (`lost`), and reporter identity. |
| **FR-4** | Report Found Item | Authenticated users shall submit a found item report with the same structured fields and type (`found`), persisted in SQLite storage. |
| **FR-5** | Keyword & Category Search | Users shall search reported items by keyword (matching item name, description, location, or reporter), filter by category and/or type (`lost`/`found`), and receive matching results. |
| **FR-6** | Empty Search Handling | When no items match the search criteria, the system shall display a clear `"No matching items found"` state without throwing errors. |
| **FR-7** | Potential Match Suggestions | When viewing or reporting an item, the system shall highlight opposite-type (`lost` vs. `found`) items in the same category with overlapping keywords. |
| **FR-8** | Item Claim / Resolution | The original reporter (or an administrator) shall be able to mark an open item as `claimed` or `resolved` so active listings stay accurate. |

### 1.2 Non-Functional Requirements (NFR)

| ID | Requirement | Target / Constraint |
|---|---|---|
| **NFR-1** | Security (Credential Protection) | Passwords must never be stored in plain text; they shall be hashed using salted PBKDF2-HMAC-SHA256 with constant-time comparison, and sessions shall use signed HMAC tokens. |
| **NFR-2** | Input Validation & Injection Safety | All SQL queries must use parameterized bindings (`?`) and all user inputs must be validated for required fields, valid categories, valid dates (`YYYY-MM-DD`), and length bounds. |
| **NFR-3** | Maintainability & Modularity | The codebase shall separate HTTP/UI presentation, business services, data repositories, security helpers, and database initialization into distinct modules. |
| **NFR-4** | Usability & Responsiveness | The web interface shall provide clear feedback messages, intuitive forms, and responsive layout across desktop and mobile viewports. |
| **NFR-5** | Reliability & Zero-Setup Portability | Data shall persist in a local SQLite database with no external server required, running cleanly on Python 3.10+ standard library. |

---

## 2. Major System Modules

1. **Authentication & Security Module (`security.py`, `AuthService`)**
   - Handles password hashing/verification, signed session token issuance/validation, user registration, and login checks.
2. **Item Reporting Module (`ItemService`, `ItemRepository`)**
   - Validates and persists lost/found reports, prevents incomplete submissions, and tracks item status (`open`, `claimed`, `resolved`).
3. **Search & Smart Matching Module (`ItemService.search_items`, `MatchingService`)**
   - Performs safe, case-insensitive SQL `LIKE` queries with escaped wildcards (`%`, `_`), category/type filtering, and cross-type match scoring.
4. **Verification & Lifecycle Module (`ItemService.update_status`)**
   - Ensures only the item reporter or an admin can mark an item as claimed or resolved.
5. **Persistence & Schema Module (`database.py`)**
   - Initializes SQLite tables (`users`, `items`), creates indexes on `category`, `item_type`, and `status`, and seeds predefined demo accounts and sample campus items.
6. **Web Presentation & API Module (`web.py`, `static/`)**
   - Serves the single-page web portal (`index.html`, `styles.css`, `app.js`) and exposes clean JSON REST endpoints (`/api/register`, `/api/login`, `/api/logout`, `/api/items`, `/api/items/<id>/status`, `/api/matches`).

---

## 3. System Design Diagrams (Mermaid)

### 3.1 Use Case / System Flow Diagram

```mermaid
flowchart LR
    Student([Campus Student / Staff])
    Admin([Campus Admin])

    subgraph System["Smart Campus Lost & Found System"]
        UC1["Register Account"]
        UC2["Log In (PBKDF2 Auth)"]
        UC3["Report Lost / Found Item"]
        UC4["Search Items by Keyword & Category"]
        UC5["View Suggested Matches"]
        UC6["Mark Item Claimed / Resolved"]
    end

    Student --> UC1
    Student --> UC2
    Student --> UC3
    Student --> UC4
    Student --> UC5
    Student --> UC6
    Admin --> UC2
    Admin --> UC4
    Admin --> UC6
```

### 3.2 Class Diagram

```mermaid
classDiagram
    class DatabaseManager {
        +Path db_path
        +get_connection() Connection
        +initialize_schema() void
        +seed_demo_data() void
    }

    class User {
        +int id
        +str username
        +str full_name
        +str role
        +str password_hash
        +str created_at
    }

    class LostFoundItem {
        +int id
        +str item_name
        +str category
        +str description
        +str location
        +str item_date
        +str item_type
        +str reporter
        +str status
        +str created_at
    }

    class AuthService {
        +register(username, full_name, password) User
        +login(username, password) tuple
        +verify_token(token) User
    }

    class ItemService {
        +report_item(...) LostFoundItem
        +search_items(keyword, category, item_type, status) list
        +find_potential_matches(item_id) list
        +update_status(item_id, new_status, actor) LostFoundItem
    }

    DatabaseManager --> User : persists
    DatabaseManager --> LostFoundItem : persists
    AuthService --> User : authenticates
    ItemService --> LostFoundItem : manages
```

### 3.3 Activity Flowchart (Report & Search Flow)

```mermaid
flowchart TD
    Start([User Opens Portal]) --> AuthCheck{Authenticated?}
    AuthCheck -- No --> Login["Enter Credentials or Register"]
    Login --> ValidCreds{Valid Credentials?}
    ValidCreds -- No --> AuthErr["Show Clear Error Message"] --> Login
    ValidCreds -- Yes --> Dashboard["Load Campus Dashboard"]
    AuthCheck -- Yes --> Dashboard

    Dashboard --> Action{Choose Action}
    Action -- Report Item --> Form["Fill Name, Category, Description, Location, Date, Type"]
    Form --> ValidItem{All Required Fields Valid?}
    ValidItem -- No --> FormErr["Return Validation Error"] --> Form
    ValidItem -- Yes --> SaveDB["Insert into SQLite + Find Matches"] --> Dashboard

    Action -- Search Items --> Query["Enter Keyword / Category / Type"]
    Query --> RunSQL["Execute Parameterized SQLite Search"]
    RunSQL --> HasResults{Matches Found?}
    HasResults -- Yes --> ShowCards["Render Matching Item Cards"]
    HasResults -- No --> ShowEmpty["Display 'No matching items found'"]
```
