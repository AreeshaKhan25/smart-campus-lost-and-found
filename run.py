"""CLI entry point for the Smart Campus Lost and Found web application."""

import argparse
from pathlib import Path

from src.config import DEFAULT_DB_PATH
from src.web import create_app_server


def main() -> None:
    """Parse CLI options and start the Smart Campus Lost and Found server."""
    parser = argparse.ArgumentParser(
        description="Smart Campus Lost and Found Management System (CSC 325 Lab 06)"
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Listen port (default: 8000)")
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to SQLite database file",
    )
    args = parser.parse_args()

    server = create_app_server(
        host=args.host,
        port=args.port,
        db_path=args.db,
        seed_demo=True,
    )
    actual_host, actual_port = server.server_address
    print(f"Smart Campus Lost & Found running at http://{actual_host}:{actual_port}")
    print(f"Using SQLite database: {args.db}")
    print("Demo accounts: areesha / campus123 | bilal / student123 | admin / admin123")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
