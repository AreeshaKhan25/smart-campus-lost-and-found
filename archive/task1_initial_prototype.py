"""Task 1 Initial AI-Generated Prototype (Preserved Before Task 2 Refactoring).

This single-file prototype implements the three minimum requirements from Lab Task 1:
1. User login (with predefined users)
2. Report lost/found item saved to SQLite
3. Search reported items by keyword and category

Note: Preserved in `archive/` as the "Before" baseline for Lab Task 2 Part A,
where weaknesses (plain-text password storage, missing input validation,
duplicated DB boilerplate, and inefficient full-table-scan search) were identified
and refactored into the modular `src/` package.
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import sqlite3
from urllib.parse import parse_qs, urlparse

DB_FILE = "prototype_lost_found.db"


def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(
        "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT)"
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY,
            item_name TEXT,
            category TEXT,
            description TEXT,
            location TEXT,
            date TEXT,
            type TEXT,
            reporter TEXT
        )"""
    )
    cur.execute("INSERT OR IGNORE INTO users (username, password) VALUES ('areesha', 'campus123')")
    cur.execute("INSERT OR IGNORE INTO users (username, password) VALUES ('admin', 'admin123')")
    conn.commit()
    conn.close()


class PrototypeHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length).decode("utf-8"))

        if self.path == "/login":
            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()
            cur.execute(
                "SELECT username, password FROM users WHERE username = ?",
                (data.get("username", ""),),
            )
            row = cur.fetchone()
            conn.close()
            if row and row[1] == data.get("password", ""):
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": True, "user": row[0]}).encode())
            else:
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "Wrong credentials"}).encode())

        elif self.path == "/report":
            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO items (item_name, category, description, location, date, type, reporter) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    data.get("item_name", ""),
                    data.get("category", ""),
                    data.get("description", ""),
                    data.get("location", ""),
                    data.get("date", ""),
                    data.get("type", ""),
                    data.get("reporter", ""),
                ),
            )
            conn.commit()
            conn.close()
            self.send_response(201)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True}).encode())

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/search":
            params = parse_qs(parsed.query)
            keyword = params.get("q", [""])[0].lower()
            category = params.get("category", [""])[0].lower()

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
                if category and r[2].lower() != category:
                    continue
                results.append(
                    {
                        "id": r[0],
                        "item_name": r[1],
                        "category": r[2],
                        "description": r[3],
                        "location": r[4],
                        "date": r[5],
                        "type": r[6],
                        "reporter": r[7],
                    }
                )

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            if not results:
                self.wfile.write(json.dumps({"results": [], "message": "No results"}).encode())
            else:
                self.wfile.write(json.dumps({"results": results}).encode())


if __name__ == "__main__":
    init_db()
    HTTPServer(("127.0.0.1", 8001), PrototypeHandler).serve_forever()
