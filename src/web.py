"""HTTP server, REST API router, and static web portal handler."""

from dataclasses import dataclass
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from src.config import (
    ALLOWED_CATEGORIES,
    ALLOWED_ITEM_TYPES,
    ALLOWED_STATUSES,
    DEFAULT_SECRET_KEY,
    STATIC_DIR,
)
from src.database import DatabaseManager
from src.models import AppError, AuthenticationError, User, ValidationError
from src.repositories import ItemRepository, UserRepository
from src.security import SessionManager
from src.services import AuthService, ItemService


@dataclass(slots=True)
class AppContext:
    """Shared dependency container attached to the HTTP server instance."""

    db: DatabaseManager
    auth_service: AuthService
    item_service: ItemService
    static_dir: Path
    quiet: bool = False


def build_app_context(
    db_path: Path | str,
    *,
    secret_key: str = DEFAULT_SECRET_KEY,
    seed_demo: bool = True,
    quiet: bool = False,
) -> AppContext:
    """Initialize SQLite storage and wire repositories and services."""
    db = DatabaseManager(db_path)
    db.initialize(seed_demo=seed_demo)
    users = UserRepository(db)
    items = ItemRepository(db)
    sessions = SessionManager(secret_key=secret_key)
    return AppContext(
        db=db,
        auth_service=AuthService(users, sessions),
        item_service=ItemService(items),
        static_dir=STATIC_DIR,
        quiet=quiet,
    )


class CampusPortalHandler(BaseHTTPRequestHandler):
    """Handles static UI assets and JSON REST API endpoints."""

    server: "CampusHTTPServer"

    def log_message(self, format: str, *args: Any) -> None:
        if not self.server.context.quiet:
            super().log_message(format, *args)

    def _send_json(
        self,
        status_code: int,
        payload: dict[str, Any],
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        raw_len = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_len)
        except ValueError as exc:
            raise ValidationError("Invalid Content-Length header.") from exc
        if length <= 0:
            return {}
        raw_bytes = self.rfile.read(length)
        try:
            data = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationError("Request body must be valid JSON.") from exc
        if not isinstance(data, dict):
            raise ValidationError("JSON payload must be an object.")
        return data

    def _extract_token(self) -> str:
        auth_header = self.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header[7:].strip()
        cookie_header = self.headers.get("Cookie", "")
        if cookie_header:
            jar = cookies.SimpleCookie()
            jar.load(cookie_header)
            if "campus_session" in jar:
                return jar["campus_session"].value
        return ""

    def _require_user(self) -> User:
        token = self._extract_token()
        return self.server.context.auth_service.authenticate_token(token)

    def _serve_static(self, rel_path: str) -> None:
        static_root = self.server.context.static_dir.resolve()
        target = (static_root / rel_path.lstrip("/")).resolve()
        if not str(target).startswith(str(static_root)) or not target.is_file():
            self._send_json(404, {"ok": False, "error": "Resource not found."})
            return
        mime_type, _ = mimetypes.guess_type(str(target))
        content = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{mime_type or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _handle_exception(self, exc: Exception) -> None:
        if isinstance(exc, AppError):
            self._send_json(exc.status_code, {"ok": False, "error": str(exc)})
            return
        self._send_json(500, {"ok": False, "error": "Internal server error."})

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        ctx = self.server.context

        try:
            if path in ("/", "/index.html"):
                self._serve_static("index.html")
                return
            if path in ("/login", "/login.html"):
                self._serve_static("login.html")
                return
            if path in ("/styles.css", "/app.js", "/login.css", "/login.js"):
                self._serve_static(path.lstrip("/"))
                return
            if path == "/api/health":
                self._send_json(200, {"ok": True, "status": "healthy"})
                return
            if path == "/api/meta":
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "categories": list(ALLOWED_CATEGORIES),
                        "item_types": list(ALLOWED_ITEM_TYPES),
                        "statuses": list(ALLOWED_STATUSES),
                    },
                )
                return
            if path == "/api/me":
                user = self._require_user()
                self._send_json(200, {"ok": True, "user": user.to_dict()})
                return
            if path == "/api/items":
                qs = parse_qs(parsed.query)
                result = ctx.item_service.search_items(
                    keyword=qs.get("q", [""])[0],
                    category=qs.get("category", [""])[0],
                    item_type=qs.get("type", [""])[0],
                    status=qs.get("status", [""])[0],
                )
                self._send_json(200, {"ok": True, **result})
                return
            if path.startswith("/api/items/") and path.endswith("/matches"):
                parts = [p for p in path.split("/") if p]
                if len(parts) == 4 and parts[2].isdigit():
                    item_id = int(parts[2])
                    matches = ctx.item_service.find_potential_matches(item_id)
                    self._send_json(
                        200,
                        {"ok": True, "matches": [m.to_dict() for m in matches]},
                    )
                    return

            self._send_json(404, {"ok": False, "error": "Endpoint not found."})
        except Exception as exc:
            self._handle_exception(exc)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        ctx = self.server.context

        try:
            body = self._read_json_body()

            if path == "/api/register":
                user, token = ctx.auth_service.register(
                    username=str(body.get("username", "")),
                    full_name=str(body.get("full_name", "")),
                    password=str(body.get("password", "")),
                )
                cookie_val = f"campus_session={token}; HttpOnly; SameSite=Lax; Path=/"
                self._send_json(
                    201,
                    {"ok": True, "user": user.to_dict(), "token": token},
                    extra_headers={"Set-Cookie": cookie_val},
                )
                return

            if path == "/api/login":
                user, token = ctx.auth_service.login(
                    username=str(body.get("username", "")),
                    password=str(body.get("password", "")),
                )
                cookie_val = f"campus_session={token}; HttpOnly; SameSite=Lax; Path=/"
                self._send_json(
                    200,
                    {"ok": True, "user": user.to_dict(), "token": token},
                    extra_headers={"Set-Cookie": cookie_val},
                )
                return

            if path == "/api/logout":
                self._send_json(
                    200,
                    {"ok": True, "message": "Logged out successfully."},
                    extra_headers={"Set-Cookie": "campus_session=; Max-Age=0; Path=/"},
                )
                return

            if path == "/api/items":
                user = self._require_user()
                reporter = str(body.get("reporter") or user.username)
                item, matches = ctx.item_service.report_item(
                    item_name=str(body.get("item_name", "")),
                    category=str(body.get("category", "")),
                    description=str(body.get("description", "")),
                    location=str(body.get("location", "")),
                    item_date=str(body.get("date", "")),
                    item_type=str(body.get("type", "")),
                    reporter=reporter,
                )
                self._send_json(
                    201,
                    {
                        "ok": True,
                        "item": item.to_dict(),
                        "potential_matches": [m.to_dict() for m in matches],
                    },
                )
                return

            self._send_json(404, {"ok": False, "error": "Endpoint not found."})
        except Exception as exc:
            self._handle_exception(exc)

    def do_PATCH(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        ctx = self.server.context

        try:
            body = self._read_json_body()
            parts = [p for p in path.split("/") if p]
            if (
                len(parts) == 4
                and parts[0] == "api"
                and parts[1] == "items"
                and parts[2].isdigit()
                and parts[3] == "status"
            ):
                user = self._require_user()
                updated = ctx.item_service.update_status(
                    item_id=int(parts[2]),
                    new_status=str(body.get("status", "")),
                    actor=user,
                )
                self._send_json(200, {"ok": True, "item": updated.to_dict()})
                return

            self._send_json(404, {"ok": False, "error": "Endpoint not found."})
        except AuthenticationError as exc:
            self._handle_exception(exc)
        except Exception as exc:
            self._handle_exception(exc)


class CampusHTTPServer(ThreadingHTTPServer):
    """Threaded HTTP server carrying the application context."""

    def __init__(
        self,
        server_address: tuple[str, int],
        context: AppContext,
    ) -> None:
        self.context = context
        super().__init__(server_address, CampusPortalHandler)


def create_app_server(
    *,
    host: str = "127.0.0.1",
    port: int = 8000,
    db_path: Path | str,
    secret_key: str = DEFAULT_SECRET_KEY,
    seed_demo: bool = True,
    quiet: bool = False,
) -> CampusHTTPServer:
    """Create and configure the Smart Campus Lost & Found HTTP server."""
    context = build_app_context(
        db_path=db_path,
        secret_key=secret_key,
        seed_demo=seed_demo,
        quiet=quiet,
    )
    return CampusHTTPServer((host, port), context)
