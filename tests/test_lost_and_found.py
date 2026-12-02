"""Automated end-to-end and unit tests for Smart Campus Lost & Found (TC-01 to TC-08).

Compatible with both `pytest` and `python -m unittest`.
"""

import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from src.web import CampusHTTPServer, create_app_server


class TestSmartCampusLostAndFound(unittest.TestCase):
    """Covers Lab Task 3 test cases TC-01 through TC-08 against a live HTTP + SQLite server."""

    temp_dir: tempfile.TemporaryDirectory[str]
    server: CampusHTTPServer
    thread: threading.Thread
    base_url: str

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "test_campus.db"
        self.server = create_app_server(
            host="127.0.0.1",
            port=0,
            db_path=db_path,
            seed_demo=True,
            quiet=True,
        )
        port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp_dir.cleanup()

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, object] | None = None,
        token: str = "",
    ) -> tuple[int, dict[str, object]]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def _login_demo(self, username: str = "areesha", password: str = "campus123") -> str:
        status, payload = self._request(
            "POST",
            "/api/login",
            body={"username": username, "password": password},
        )
        self.assertEqual(status, 200)
        return str(payload["token"])

    def test_tc01_valid_login(self) -> None:
        """TC-01: Dedicated /login page loads and valid login returns 200, user info, and token."""
        with urlopen(f"{self.base_url}/login", timeout=5) as page_resp:
            self.assertEqual(page_resp.status, 200)
            html = page_resp.read().decode("utf-8")
            self.assertIn("Sign In to Portal", html)

        status, payload = self._request(
            "POST",
            "/api/login",
            body={"username": "areesha", "password": "campus123"},
        )
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        user = payload["user"]
        assert isinstance(user, dict)
        self.assertEqual(user["username"], "areesha")
        self.assertNotIn("password_hash", user)
        self.assertTrue(payload["token"])

    def test_tc02_invalid_login(self) -> None:
        """TC-02: Wrong password and empty credentials are rejected with clear errors."""
        status, payload = self._request(
            "POST",
            "/api/login",
            body={"username": "areesha", "password": "wrongpassword"},
        )
        self.assertEqual(status, 401)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["error"], "Invalid username or password.")

        empty_status, empty_payload = self._request(
            "POST",
            "/api/login",
            body={"username": "", "password": ""},
        )
        self.assertEqual(empty_status, 400)
        self.assertFalse(empty_payload["ok"])
        self.assertIn("required", str(empty_payload["error"]).lower())

    def test_tc03_submit_valid_item(self) -> None:
        """TC-03: Submitting a valid lost item saves it to SQLite and returns matches."""
        token = self._login_demo("areesha", "campus123")
        status, payload = self._request(
            "POST",
            "/api/items",
            token=token,
            body={
                "item_name": "Blue Lanyard Student Card",
                "category": "ID Card",
                "description": "Lost near Block A stairs with COMSATS Wah lanyard.",
                "location": "Academic Block A",
                "date": "2026-12-01",
                "type": "lost",
                "reporter": "areesha",
            },
        )
        self.assertEqual(status, 201)
        self.assertTrue(payload["ok"])
        item = payload["item"]
        assert isinstance(item, dict)
        self.assertEqual(item["item_name"], "Blue Lanyard Student Card")
        self.assertEqual(item["status"], "open")

        # Verify persisted in SQLite via search API
        s_status, s_payload = self._request("GET", "/api/items?q=Blue%20Lanyard%20Student%20Card")
        self.assertEqual(s_status, 200)
        self.assertGreaterEqual(int(s_payload["count"]), 1)

    def test_tc04_search_existing_item(self) -> None:
        """TC-04: Case-insensitive keyword and category search returns matching items."""
        query = urlencode({"q": "sandisk", "category": "Electronics & USB"})
        status, payload = self._request("GET", f"/api/items?{query}")
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["count"], 1)
        items = payload["items"]
        assert isinstance(items, list)
        self.assertIn("SanDisk", items[0]["item_name"])

    def test_tc05_incomplete_submission(self) -> None:
        """TC-05: Missing required fields returns 400 validation error and skips DB insert."""
        token = self._login_demo("areesha", "campus123")
        before_status, before_data = self._request("GET", "/api/items")
        self.assertEqual(before_status, 200)
        initial_count = int(before_data["count"])

        status, payload = self._request(
            "POST",
            "/api/items",
            token=token,
            body={
                "item_name": "Incomplete Earbuds",
                "category": "Electronics & USB",
                "description": "",
                "location": "",
                "date": "2026-12-01",
                "type": "lost",
                "reporter": "areesha",
            },
        )
        self.assertEqual(status, 400)
        self.assertFalse(payload["ok"])
        self.assertIn("description", str(payload["error"]).lower())
        self.assertIn("location", str(payload["error"]).lower())

        after_status, after_data = self._request("GET", "/api/items")
        self.assertEqual(after_status, 200)
        self.assertEqual(int(after_data["count"]), initial_count)

    def test_tc06_special_characters_search_and_length_boundary(self) -> None:
        """TC-06 (Own Edge-Case Test): Escaped LIKE wildcards ('%', '_') and >2000 char description."""
        # '%' must NOT behave as a SQL wildcard matching every item
        query = urlencode({"q": "100%_unlikely_token"})
        status, payload = self._request("GET", f"/api/items?{query}")
        self.assertEqual(status, 200)
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["message"], "No matching items found.")

        # Bare '%' must also match 0 items since demo items do not contain literal '%'
        bare_status, bare_payload = self._request("GET", f"/api/items?{urlencode({'q': '%'})}")
        self.assertEqual(bare_status, 200)
        self.assertEqual(bare_payload["count"], 0)

        # Oversized description (> 2000 characters) must be rejected cleanly
        token = self._login_demo("areesha", "campus123")
        long_status, long_payload = self._request(
            "POST",
            "/api/items",
            token=token,
            body={
                "item_name": "Notebook",
                "category": "Books & Notes",
                "description": "A" * 2001,
                "location": "Library",
                "date": "2026-12-01",
                "type": "lost",
                "reporter": "areesha",
            },
        )
        self.assertEqual(long_status, 400)
        self.assertIn("2000", str(long_payload["error"]))

    def test_tc07_search_no_results_handling(self) -> None:
        """TC-07: Searching for a non-existent keyword returns empty list and friendly message."""
        status, payload = self._request("GET", "/api/items?q=quantum_spaceship_404")
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["items"], [])
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["message"], "No matching items found.")

    def test_tc08_registration_duplicate_and_status_authorization(self) -> None:
        """TC-08: Registration, duplicate user conflict (409), and owner-only status updates."""
        reg_status, reg_data = self._request(
            "POST",
            "/api/register",
            body={
                "username": "sara_bse6a",
                "full_name": "Sara Tariq",
                "password": "securePassword1",
            },
        )
        self.assertEqual(reg_status, 201)
        sara_token = str(reg_data["token"])

        dup_status, _ = self._request(
            "POST",
            "/api/register",
            body={
                "username": "sara_bse6a",
                "full_name": "Sara Duplicate",
                "password": "securePassword2",
            },
        )
        self.assertEqual(dup_status, 409)

        # Sara submits an item
        create_status, created = self._request(
            "POST",
            "/api/items",
            token=sara_token,
            body={
                "item_name": "Silver Keychain",
                "category": "Wallet & Keys",
                "description": "Keychain with two hostel keys.",
                "location": "Parking Lot B",
                "date": "2026-12-02",
                "type": "found",
                "reporter": "sara_bse6a",
            },
        )
        self.assertEqual(create_status, 201)
        item_id = created["item"]["id"]

        # Another student (bilal) cannot mark Sara's item as claimed
        bilal_token = self._login_demo("bilal", "student123")
        forbid_status, _ = self._request(
            "PATCH",
            f"/api/items/{item_id}/status",
            token=bilal_token,
            body={"status": "claimed"},
        )
        self.assertEqual(forbid_status, 403)

        # Sara (owner) marks it claimed
        ok_status, updated = self._request(
            "PATCH",
            f"/api/items/{item_id}/status",
            token=sara_token,
            body={"status": "claimed"},
        )
        self.assertEqual(ok_status, 200)
        self.assertEqual(updated["item"]["status"], "claimed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
