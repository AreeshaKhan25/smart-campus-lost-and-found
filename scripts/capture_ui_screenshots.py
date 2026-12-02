"""Capture headless Edge screenshots of the dedicated /login page and main portal."""

import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from src.web import create_app_server

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "screenshots"


def main() -> None:
    edge_candidates = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    browser = next((c for c in edge_candidates if c and Path(c).exists()), None)
    if not browser:
        raise RuntimeError("Microsoft Edge not found for screenshot capture.")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        srv = create_app_server(
            host="127.0.0.1",
            port=0,
            db_path=Path(tmp) / "ui_preview.db",
            seed_demo=True,
            quiet=True,
        )
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            captures = [
                ("app_login_page.png", f"http://127.0.0.1:{port}/login", "1366,860"),
                ("app_portal_ui.png", f"http://127.0.0.1:{port}/?guest=1", "1366,900"),
            ]
            for filename, url, size in captures:
                out_path = OUT_DIR / filename
                subprocess.run(
                    [
                        browser,
                        "--headless=new",
                        "--disable-gpu",
                        "--virtual-time-budget=2500",
                        f"--window-size={size}",
                        f"--screenshot={out_path}",
                        url,
                    ],
                    check=True,
                    timeout=25,
                )
                print("Saved:", out_path, out_path.stat().st_size, "bytes")
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    main()
