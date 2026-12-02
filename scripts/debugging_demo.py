"""Reproducible demonstration of Lab Task 2 Part B (Two Deliberate Debugging Cases).

Runs inside a temporary SQLite database and prints actual before/after outputs
for:
  Case 1 (Runtime Error): Mismatched sqlite3.Row column key (`row["title"]` vs `row["item_name"]`)
  Case 2 (Logic Error): SQL WHERE clauses joined with `OR` instead of `AND` in search
"""

from pathlib import Path
import tempfile

from src.database import DatabaseManager
from src.repositories import ItemRepository, _escape_like


def run_case_1_runtime_error(db: DatabaseManager) -> None:
    print("=== DEBUGGING CASE 1: RUNTIME ERROR (Mismatched Column Key) ===")
    with db.get_connection() as conn:
        row = conn.execute("SELECT * FROM items LIMIT 1").fetchone()

    print("Injected bug: reading row['title'] instead of row['item_name']")
    try:
        _ = row["title"]
    except IndexError as exc:
        print(f"Observed Exception: {type(exc).__name__}: {exc}")

    fixed_value = row["item_name"]
    print(f"After Fix (row['item_name']): {fixed_value!r}\n")


def run_case_2_logic_error(db: DatabaseManager) -> None:
    print("=== DEBUGGING CASE 2: LOGIC ERROR (OR instead of AND in Search Filter) ===")
    keyword = "sandisk"
    category = "Wallet & Keys"  # No SanDisk item exists in Wallet & Keys

    pattern = f"%{_escape_like(keyword.lower())}%"
    clauses = [
        "(LOWER(item_name) LIKE ? ESCAPE '\\' OR LOWER(description) LIKE ? ESCAPE '\\')",
        "LOWER(category) = LOWER(?)",
    ]
    params = [pattern, pattern, category]

    # Faulty query: joins filter predicates with OR instead of AND
    faulty_sql = f"SELECT item_name, category FROM items WHERE {' OR '.join(clauses)}"
    with db.get_connection() as conn:
        faulty_rows = conn.execute(faulty_sql, params).fetchall()

    print(
        f"Query: keyword='{keyword}', category='{category}' (expected 0 matches)"
    )
    print(
        "Faulty Result (WHERE ... OR ...): "
        f"{[(r['item_name'], r['category']) for r in faulty_rows]}"
    )

    # Fixed query via refactored ItemRepository (WHERE ... AND ...)
    repo = ItemRepository(db)
    fixed_rows = repo.search_items(keyword=keyword, category=category)
    print(f"After Fix (WHERE ... AND ...): {[item.item_name for item in fixed_rows]} (count={len(fixed_rows)})\n")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db = DatabaseManager(Path(tmp) / "debug_demo.db")
        db.initialize(seed_demo=True)
        run_case_1_runtime_error(db)
        run_case_2_logic_error(db)


if __name__ == "__main__":
    main()
