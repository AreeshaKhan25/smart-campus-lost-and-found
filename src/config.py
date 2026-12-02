"""Application configuration and domain constants."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(__file__).resolve().parent / "static"
DEFAULT_DB_PATH = BASE_DIR / "campus_lost_found.db"

ALLOWED_CATEGORIES: tuple[str, ...] = (
    "ID Card",
    "Books & Notes",
    "Wallet & Keys",
    "Electronics & USB",
    "Clothing & Accessories",
    "Other",
)

ALLOWED_ITEM_TYPES: tuple[str, ...] = ("lost", "found")
ALLOWED_STATUSES: tuple[str, ...] = ("open", "claimed", "resolved")

MAX_NAME_LENGTH = 120
MAX_LOCATION_LENGTH = 120
MAX_REPORTER_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 2000
MIN_PASSWORD_LENGTH = 6

PBKDF2_ITERATIONS = 120_000
TOKEN_TTL_SECONDS = 86_400
DEFAULT_SECRET_KEY = "comsats-wah-csc325-smart-campus-dev-secret"
