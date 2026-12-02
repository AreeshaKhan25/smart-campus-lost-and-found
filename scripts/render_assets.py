"""Render crisp UML diagrams and terminal evidence images for the Lab 06 report."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DIAGRAMS_DIR = ROOT / "assets" / "diagrams"
SCREENSHOTS_DIR = ROOT / "assets" / "screenshots"


def _load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = []
    if mono:
        candidates = ["consola.ttf", "cour.ttf", "DejaVuSansMono.ttf"]
    elif bold:
        candidates = ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"]
    else:
        candidates = ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"]
    for name in candidates:
        for base in [Path("C:/Windows/Fonts"), Path("/usr/share/fonts")]:
            p = base / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def _arrow(draw: ImageDraw.ImageDraw, x1: int, y1: int, x2: int, y2: int, color: str = "#1e3a5f", width: int = 2) -> None:
    draw.line([(x1, y1), (x2, y2)], fill=color, width=width)
    import math
    angle = math.atan2(y2 - y1, x2 - x1)
    head = 10
    p1 = (x2 - head * math.cos(angle - math.pi / 6), y2 - head * math.sin(angle - math.pi / 6))
    p2 = (x2 - head * math.cos(angle + math.pi / 6), y2 - head * math.sin(angle + math.pi / 6))
    draw.polygon([(x2, y2), p1, p2], fill=color)


def render_use_case_diagram() -> Path:
    img = Image.new("RGB", (1100, 620), "#ffffff")
    d = ImageDraw.Draw(img)
    title_f = _load_font(22, bold=True)
    sub_f = _load_font(15, bold=True)
    body_f = _load_font(15)

    d.text((32, 22), "UML Use Case Diagram — Smart Campus Lost & Found System", fill="#0d3263", font=title_f)
    d.rounded_rectangle([250, 75, 850, 580], radius=16, fill="#f7faff", outline="#14498c", width=3)
    d.text((385, 90), "Smart Campus Lost & Found Portal", fill="#14498c", font=sub_f)

    # Actors
    def draw_actor(cx: int, cy: int, label: str) -> None:
        d.ellipse([cx - 18, cy - 55, cx + 18, cy - 19], outline="#17253b", width=3, fill="#eef4fc")
        d.line([(cx, cy - 19), (cx, cy + 25)], fill="#17253b", width=3)
        d.line([(cx - 24, cy - 2), (cx + 24, cy - 2)], fill="#17253b", width=3)
        d.line([(cx, cy + 25), (cx - 20, cy + 58)], fill="#17253b", width=3)
        d.line([(cx, cy + 25), (cx + 20, cy + 58)], fill="#17253b", width=3)
        d.text((cx - 58, cy + 68), label, fill="#17253b", font=sub_f)

    draw_actor(110, 250, "Student / Staff")
    draw_actor(985, 340, "Campus Admin")

    use_cases = [
        (410, 145, 700, 195, "UC-1: Register Account"),
        (410, 215, 700, 265, "UC-2: Log In (PBKDF2 Auth)"),
        (410, 285, 700, 335, "UC-3: Report Lost / Found Item"),
        (410, 355, 700, 405, "UC-4: Search by Keyword & Category"),
        (410, 425, 700, 475, "UC-5: View Potential Matches"),
        (410, 495, 700, 545, "UC-6: Mark Item Claimed / Resolved"),
    ]
    for x1, y1, x2, y2, text in use_cases:
        d.ellipse([x1, y1, x2, y2], fill="#ffffff", outline="#14498c", width=2)
        d.text((x1 + 32, y1 + 14), text, fill="#17253b", font=body_f)

    for cy in [170, 240, 310, 380, 450, 520]:
        d.line([(135, 255), (410, cy)], fill="#4a6991", width=2)
    for cy in [240, 380, 520]:
        d.line([(960, 345), (700, cy)], fill="#4a6991", width=2)

    out = DIAGRAMS_DIR / "use_case_diagram.png"
    img.save(out)
    return out


def render_class_diagram() -> Path:
    img = Image.new("RGB", (1180, 680), "#ffffff")
    d = ImageDraw.Draw(img)
    title_f = _load_font(22, bold=True)
    head_f = _load_font(15, bold=True)
    body_f = _load_font(13, mono=True)

    d.text((32, 20), "UML Class Diagram — Refactored Modular Architecture", fill="#0d3263", font=title_f)

    def draw_class_box(x: int, y: int, w: int, name: str, attrs: list[str], methods: list[str]) -> tuple[int, int, int, int]:
        line_h = 20
        header_h = 34
        attr_h = max(24, len(attrs) * line_h + 12)
        meth_h = max(24, len(methods) * line_h + 12)
        total_h = header_h + attr_h + meth_h
        d.rectangle([x, y, x + w, y + total_h], fill="#ffffff", outline="#14498c", width=2)
        d.rectangle([x, y, x + w, y + header_h], fill="#14498c")
        d.text((x + 12, y + 8), name, fill="#ffffff", font=head_f)
        d.line([(x, y + header_h + attr_h), (x + w, y + header_h + attr_h)], fill="#14498c", width=2)
        for i, a in enumerate(attrs):
            d.text((x + 10, y + header_h + 6 + i * line_h), a, fill="#17253b", font=body_f)
        for i, m in enumerate(methods):
            d.text((x + 10, y + header_h + attr_h + 6 + i * line_h), m, fill="#17253b", font=body_f)
        return (x, y, x + w, y + total_h)

    draw_class_box(
        40, 80, 320, "DatabaseManager",
        ["+ db_path: Path"],
        ["+ get_connection(): Connection", "+ initialize(seed_demo: bool)", "+ seed_demo_data()"],
    )
    draw_class_box(
        430, 80, 340, "AuthService",
        ["- _users: UserRepository", "- _sessions: SessionManager"],
        ["+ register(username, full_name, pw)", "+ login(username, password)", "+ authenticate_token(token): User"],
    )
    draw_class_box(
        820, 80, 320, "User (Model)",
        ["+ id: int", "+ username: str", "+ full_name: str", "+ role: str", "+ created_at: str"],
        ["+ to_dict(): dict"],
    )
    draw_class_box(
        40, 350, 330, "ItemRepository",
        ["- _db: DatabaseManager"],
        ["+ create_item(...): LostFoundItem", "+ search_items(...): list", "+ find_opposite_candidates(item)", "+ update_status(id, status, by)"],
    )
    draw_class_box(
        430, 350, 340, "ItemService",
        ["- _items: ItemRepository"],
        ["+ report_item(...): tuple", "+ search_items(...): dict", "+ find_potential_matches(id)", "+ update_status(id, status, actor)"],
    )
    draw_class_box(
        820, 350, 320, "LostFoundItem (Model)",
        ["+ id: int", "+ item_name: str", "+ category: str", "+ description: str", "+ location: str", "+ item_date: str", "+ item_type: str", "+ reporter: str", "+ status: str"],
        ["+ to_dict(): dict"],
    )

    _arrow(d, 360, 140, 430, 140)
    _arrow(d, 770, 140, 820, 140)
    _arrow(d, 200, 240, 200, 350)
    _arrow(d, 370, 430, 430, 430)
    _arrow(d, 770, 430, 820, 430)

    out = DIAGRAMS_DIR / "class_diagram.png"
    img.save(out)
    return out


def render_activity_diagram() -> Path:
    img = Image.new("RGB", (1100, 620), "#ffffff")
    d = ImageDraw.Draw(img)
    title_f = _load_font(22, bold=True)
    node_f = _load_font(14, bold=True)
    sub_f = _load_font(13)

    d.text((32, 22), "System Activity Flowchart — Auth, Reporting & Search", fill="#0d3263", font=title_f)

    def box(x1: int, y1: int, x2: int, y2: int, title: str, sub: str = "", fill: str = "#f3f7fd") -> None:
        d.rounded_rectangle([x1, y1, x2, y2], radius=10, fill=fill, outline="#14498c", width=2)
        d.text((x1 + 14, y1 + 10), title, fill="#17253b", font=node_f)
        if sub:
            d.text((x1 + 14, y1 + 32), sub, fill="#475467", font=sub_f)

    box(40, 90, 280, 155, "1. Portal Entry", "Open Smart Campus Web UI", "#e8f0fe")
    box(340, 90, 630, 155, "2. Authenticate User", "PBKDF2 Verify + HMAC Token")
    box(690, 90, 1040, 155, "Invalid? -> Return HTTP 401/400", "Clear error displayed inline", "#feeceb")
    _arrow(d, 280, 122, 340, 122)
    _arrow(d, 630, 122, 690, 122)

    box(130, 240, 470, 315, "3A. Report Lost / Found Item", "Validate 7 fields + ISO date")
    box(600, 240, 970, 315, "3B. Search Reported Items", "Parameterized SQL LIKE + ESCAPE")
    _arrow(d, 480, 155, 310, 240)
    _arrow(d, 500, 155, 770, 240)

    box(130, 380, 470, 455, "4A. Persist & Match", "Save to SQLite + score matches", "#e7f6ec")
    box(600, 380, 970, 455, "4B. Render Results / Empty", "Show cards or 'No matching items'", "#e7f6ec")
    _arrow(d, 300, 315, 300, 380)
    _arrow(d, 785, 315, 785, 380)

    box(330, 515, 760, 580, "5. Claim / Resolve Lifecycle", "Owner or Admin updates status -> SQLite")
    _arrow(d, 300, 455, 450, 515)
    _arrow(d, 785, 455, 640, 515)

    out = DIAGRAMS_DIR / "activity_flowchart.png"
    img.save(out)
    return out


def render_terminal_card(title: str, content: str, out_path: Path) -> Path:
    lines = content.rstrip().splitlines()
    font = _load_font(14, mono=True)
    title_f = _load_font(15, bold=True)
    line_h = 21
    width = 1120
    height = max(240, 82 + len(lines) * line_h + 24)

    img = Image.new("RGB", (width, height), "#0f172a")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, width, 46], fill="#1e293b")
    d.ellipse([18, 16, 30, 28], fill="#ef4444")
    d.ellipse([38, 16, 50, 28], fill="#f59e0b")
    d.ellipse([58, 16, 70, 28], fill="#22c55e")
    d.text((90, 14), title, fill="#e2e8f0", font=title_f)

    for i, line in enumerate(lines):
        color = "#e2e8f0"
        if "PASSED" in line or "passed" in line or "After Fix" in line:
            color = "#4ade80"
        elif "ERROR" in line or "IndexError" in line or "Faulty Result" in line:
            color = "#f87171"
        elif line.startswith("==="):
            color = "#38bdf8"
        d.text((24, 64 + i * line_h), line[:128], fill=color, font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


import subprocess
import sys

def main() -> None:
    DIAGRAMS_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    print("Rendered:", render_use_case_diagram())
    print("Rendered:", render_class_diagram())
    print("Rendered:", render_activity_diagram())

    pytest_res = subprocess.run(
        [sys.executable, "-m", "pytest", "tests", "-v"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    pytest_output = "$ python -m pytest tests -v\n" + pytest_res.stdout + pytest_res.stderr
    print("Rendered:", render_terminal_card(
        "Terminal — Automated Test Execution (pytest)",
        pytest_output,
        SCREENSHOTS_DIR / "pytest_execution.png",
    ))

    debug_res = subprocess.run(
        [sys.executable, "-m", "scripts.debugging_demo"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    debug_output = "$ python -m scripts.debugging_demo\n" + debug_res.stdout + debug_res.stderr
    print("Rendered:", render_terminal_card(
        "Terminal — Lab Task 2 Debugging Cases (Before & After)",
        debug_output,
        SCREENSHOTS_DIR / "debugging_evidence.png",
    ))


if __name__ == "__main__":
    main()
