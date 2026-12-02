"""SQLite database initialization, connection handling, and demo seeding."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator

from src.security import hash_password


class DatabaseManager:
    """Manages SQLite connections, schema setup, and predefined demo data."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)

    @contextmanager
    def get_connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a configured SQLite connection with commit/rollback safety."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self, seed_demo: bool = True) -> None:
        """Create tables and indexes, and optionally insert predefined demo records."""
        with self.get_connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'student',
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    location TEXT NOT NULL,
                    item_date TEXT NOT NULL,
                    item_type TEXT NOT NULL CHECK (item_type IN ('lost', 'found')),
                    reporter TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'claimed', 'resolved')),
                    resolved_by TEXT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE INDEX IF NOT EXISTS idx_items_category ON items(category);
                CREATE INDEX IF NOT EXISTS idx_items_type ON items(item_type);
                CREATE INDEX IF NOT EXISTS idx_items_status ON items(status);
                """
            )

        if seed_demo:
            self.seed_demo_data()

    def seed_demo_data(self) -> None:
        """Populate predefined users and realistic campus items if empty."""
        with self.get_connection() as conn:
            user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if user_count == 0:
                demo_users = [
                    ("areesha", "Areesha Khan", "student", hash_password("campus123")),
                    ("bilal", "Bilal Ahmed", "student", hash_password("student123")),
                    ("admin", "Campus Lost & Found Desk", "admin", hash_password("admin123")),
                ]
                conn.executemany(
                    """
                    INSERT INTO users (username, full_name, role, password_hash)
                    VALUES (?, ?, ?, ?)
                    """,
                    demo_users,
                )

            item_count = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
            if item_count == 0:
                demo_items = [
                    (
                        "COMSATS Student ID Card",
                        "ID Card",
                        "Blue lanyard with BSE-6A student card belonging to Areesha Khan.",
                        "Academic Block A - Room 204",
                        "2026-11-28",
                        "lost",
                        "areesha",
                        "open",
                    ),
                    (
                        "SanDisk 64GB USB Flash Drive",
                        "Electronics & USB",
                        "Black and red retractable 64GB USB drive containing CSC 325 lab files.",
                        "Central Computer Lab 3",
                        "2026-11-29",
                        "found",
                        "bilal",
                        "open",
                    ),
                    (
                        "Casio fx-991ES Plus Calculator",
                        "Electronics & USB",
                        "Silver scientific calculator with initials 'BA' etched on the back cover.",
                        "Main Library Reading Hall",
                        "2026-11-30",
                        "lost",
                        "bilal",
                        "open",
                    ),
                    (
                        "Brown Leather Wallet",
                        "Wallet & Keys",
                        "Bifold leather wallet containing library slip and metro card (no cash).",
                        "Campus Cafeteria Seating Area",
                        "2026-12-01",
                        "found",
                        "admin",
                        "open",
                    ),
                    (
                        "Software Construction & Dev Notebook",
                        "Books & Notes",
                        "Spiral-bound CSC 325 notebook with UML diagrams and sticky tabs.",
                        "Department of CS Notice Board",
                        "2026-12-01",
                        "found",
                        "areesha",
                        "open",
                    ),
                    (
                        "Student ID Card on Blue Lanyard",
                        "ID Card",
                        "Found a COMSATS Wah campus ID card near the Block A staircase.",
                        "Academic Block A - Ground Stairs",
                        "2026-11-29",
                        "found",
                        "admin",
                        "open",
                    ),
                ]
                conn.executemany(
                    """
                    INSERT INTO items (
                        item_name, category, description, location,
                        item_date, item_type, reporter, status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    demo_items,
                )
