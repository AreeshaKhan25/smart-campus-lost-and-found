"""Data access repositories for users and lost/found items."""

import sqlite3

from src.database import DatabaseManager
from src.models import DuplicateUserError, LostFoundItem, User


def _escape_like(term: str) -> str:
    """Escape SQLite LIKE special characters so they match literally."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _row_to_user(row: sqlite3.Row) -> User:
    return User(
        id=int(row["id"]),
        username=str(row["username"]),
        full_name=str(row["full_name"]),
        role=str(row["role"]),
        created_at=str(row["created_at"]),
    )


def _row_to_item(row: sqlite3.Row) -> LostFoundItem:
    return LostFoundItem(
        id=int(row["id"]),
        item_name=str(row["item_name"]),
        category=str(row["category"]),
        description=str(row["description"]),
        location=str(row["location"]),
        item_date=str(row["item_date"]),
        item_type=str(row["item_type"]),
        reporter=str(row["reporter"]),
        status=str(row["status"]),
        resolved_by=str(row["resolved_by"]) if row["resolved_by"] is not None else None,
        created_at=str(row["created_at"]),
    )


class UserRepository:
    """SQLite persistence operations for user accounts."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create_user(
        self,
        username: str,
        full_name: str,
        password_hash: str,
        role: str = "student",
    ) -> User:
        """Insert a new user record and return the created User."""
        with self._db.get_connection() as conn:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO users (username, full_name, role, password_hash)
                    VALUES (?, ?, ?, ?)
                    """,
                    (username, full_name, role, password_hash),
                )
            except sqlite3.IntegrityError as exc:
                raise DuplicateUserError(
                    f"Username '{username}' is already registered."
                ) from exc

            row = conn.execute(
                "SELECT id, username, full_name, role, created_at FROM users WHERE id = ?",
                (cur.lastrowid,),
            ).fetchone()
        return _row_to_user(row)

    def get_auth_record(self, username: str) -> tuple[User, str] | None:
        """Fetch user metadata alongside the stored password hash for login."""
        with self._db.get_connection() as conn:
            row = conn.execute(
                """
                SELECT id, username, full_name, role, password_hash, created_at
                FROM users
                WHERE LOWER(username) = LOWER(?)
                """,
                (username,),
            ).fetchone()
        if row is None:
            return None
        return _row_to_user(row), str(row["password_hash"])

    def get_by_id(self, user_id: int) -> User | None:
        """Fetch a user by primary key."""
        with self._db.get_connection() as conn:
            row = conn.execute(
                "SELECT id, username, full_name, role, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        return _row_to_user(row) if row is not None else None


class ItemRepository:
    """SQLite persistence and search queries for lost/found items."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create_item(
        self,
        *,
        item_name: str,
        category: str,
        description: str,
        location: str,
        item_date: str,
        item_type: str,
        reporter: str,
    ) -> LostFoundItem:
        """Insert a newly reported lost or found item."""
        with self._db.get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO items (
                    item_name, category, description, location,
                    item_date, item_type, reporter, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'open')
                """,
                (item_name, category, description, location, item_date, item_type, reporter),
            )
            row = conn.execute(
                "SELECT * FROM items WHERE id = ?",
                (cur.lastrowid,),
            ).fetchone()
        return _row_to_item(row)

    def get_by_id(self, item_id: int) -> LostFoundItem | None:
        """Fetch an item by ID."""
        with self._db.get_connection() as conn:
            row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        return _row_to_item(row) if row is not None else None

    def search_items(
        self,
        *,
        keyword: str = "",
        category: str = "",
        item_type: str = "",
        status: str = "",
    ) -> list[LostFoundItem]:
        """Search items directly in SQLite using parameterized filters."""
        clauses: list[str] = []
        params: list[str] = []

        if keyword:
            pattern = f"%{_escape_like(keyword.lower())}%"
            clauses.append(
                "("
                "LOWER(item_name) LIKE ? ESCAPE '\\' "
                "OR LOWER(description) LIKE ? ESCAPE '\\' "
                "OR LOWER(location) LIKE ? ESCAPE '\\' "
                "OR LOWER(reporter) LIKE ? ESCAPE '\\'"
                ")"
            )
            params.extend([pattern, pattern, pattern, pattern])

        if category:
            clauses.append("LOWER(category) = LOWER(?)")
            params.append(category)

        if item_type:
            clauses.append("LOWER(item_type) = LOWER(?)")
            params.append(item_type)

        if status:
            clauses.append("LOWER(status) = LOWER(?)")
            params.append(status)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = f"""
            SELECT *
            FROM items
            {where_sql}
            ORDER BY item_date DESC, id DESC
        """
        with self._db.get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
        return [_row_to_item(row) for row in rows]

    def find_opposite_candidates(self, item: LostFoundItem) -> list[LostFoundItem]:
        """Return open items of the opposite type in the same category."""
        opposite_type = "found" if item.item_type == "lost" else "lost"
        with self._db.get_connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM items
                WHERE item_type = ?
                  AND LOWER(category) = LOWER(?)
                  AND status = 'open'
                  AND id != ?
                ORDER BY item_date DESC, id DESC
                """,
                (opposite_type, item.category, item.id),
            ).fetchall()
        return [_row_to_item(row) for row in rows]

    def update_status(
        self,
        item_id: int,
        new_status: str,
        resolved_by: str | None,
    ) -> LostFoundItem | None:
        """Update item lifecycle status."""
        with self._db.get_connection() as conn:
            cur = conn.execute(
                """
                UPDATE items
                SET status = ?, resolved_by = ?
                WHERE id = ?
                """,
                (new_status, resolved_by, item_id),
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        return _row_to_item(row)

    def get_stats(self) -> dict[str, int]:
        """Compute summary counts for the portal dashboard."""
        with self._db.get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN item_type = 'lost' THEN 1 ELSE 0 END) AS lost_count,
                    SUM(CASE WHEN item_type = 'found' THEN 1 ELSE 0 END) AS found_count,
                    SUM(CASE WHEN status = 'open' THEN 1 ELSE 0 END) AS open_count,
                    SUM(CASE WHEN status IN ('claimed', 'resolved') THEN 1 ELSE 0 END) AS resolved_count
                FROM items
                """
            ).fetchone()
        return {
            "total": int(row["total"] or 0),
            "lost": int(row["lost_count"] or 0),
            "found": int(row["found_count"] or 0),
            "open": int(row["open_count"] or 0),
            "resolved": int(row["resolved_count"] or 0),
        }
