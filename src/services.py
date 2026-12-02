"""Business services for authentication, item reporting, search, and matching."""

from datetime import datetime
import re

from src.config import (
    ALLOWED_CATEGORIES,
    ALLOWED_ITEM_TYPES,
    ALLOWED_STATUSES,
    MAX_DESCRIPTION_LENGTH,
    MAX_LOCATION_LENGTH,
    MAX_NAME_LENGTH,
    MAX_REPORTER_LENGTH,
    MIN_PASSWORD_LENGTH,
)
from src.models import (
    AuthenticationError,
    AuthorizationError,
    LostFoundItem,
    NotFoundError,
    User,
    ValidationError,
)
from src.repositories import ItemRepository, UserRepository
from src.security import SessionManager, hash_password, verify_password

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
TOKEN_SPLIT_PATTERN = re.compile(r"[A-Za-z0-9]+")
STOP_WORDS = frozenset(
    {"the", "and", "for", "with", "near", "from", "card", "item", "found", "lost", "campus"}
)


def _extract_keywords(text: str) -> set[str]:
    """Extract normalized search tokens for smart lost/found match scoring."""
    tokens = {tok.lower() for tok in TOKEN_SPLIT_PATTERN.findall(text) if len(tok) >= 3}
    return tokens - STOP_WORDS


class AuthService:
    """Handles user registration, login verification, and session tokens."""

    def __init__(self, users: UserRepository, sessions: SessionManager) -> None:
        self._users = users
        self._sessions = sessions

    def register(self, username: str, full_name: str, password: str) -> tuple[User, str]:
        """Validate registration fields, hash password, create user, and issue token."""
        clean_username = (username or "").strip()
        clean_name = (full_name or "").strip()
        raw_password = password or ""

        if not clean_username or not clean_name or not raw_password:
            raise ValidationError("Username, full name, and password are all required.")
        if not USERNAME_PATTERN.match(clean_username):
            raise ValidationError(
                "Username must be 3-32 characters (letters, numbers, '.', '_', '-')."
            )
        if len(raw_password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(
                f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
            )

        password_hash = hash_password(raw_password)
        user = self._users.create_user(
            username=clean_username,
            full_name=clean_name,
            password_hash=password_hash,
            role="student",
        )
        token = self._sessions.create_token(user.id, user.username, user.role)
        return user, token

    def login(self, username: str, password: str) -> tuple[User, str]:
        """Authenticate a user and return the User object and signed session token."""
        clean_username = (username or "").strip()
        raw_password = password or ""

        if not clean_username or not raw_password:
            raise ValidationError("Both username and password are required.")

        record = self._users.get_auth_record(clean_username)
        if record is None:
            raise AuthenticationError("Invalid username or password.")

        user, stored_hash = record
        if not verify_password(raw_password, stored_hash):
            raise AuthenticationError("Invalid username or password.")

        token = self._sessions.create_token(user.id, user.username, user.role)
        return user, token

    def authenticate_token(self, token: str) -> User:
        """Resolve a valid session token into the corresponding User."""
        payload = self._sessions.verify_token(token)
        user_id = int(payload["uid"])
        user = self._users.get_by_id(user_id)
        if user is None:
            raise AuthenticationError("User account no longer exists.")
        return user


class ItemService:
    """Validates and coordinates item reporting, searching, matching, and status updates."""

    def __init__(self, items: ItemRepository) -> None:
        self._items = items

    def report_item(
        self,
        *,
        item_name: str,
        category: str,
        description: str,
        location: str,
        item_date: str,
        item_type: str,
        reporter: str,
    ) -> tuple[LostFoundItem, list[LostFoundItem]]:
        """Validate all required item fields, persist report, and find potential matches."""
        fields = {
            "item_name": (item_name or "").strip(),
            "category": (category or "").strip(),
            "description": (description or "").strip(),
            "location": (location or "").strip(),
            "date": (item_date or "").strip(),
            "type": (item_type or "").strip().lower(),
            "reporter": (reporter or "").strip(),
        }

        missing = [name for name, val in fields.items() if not val]
        if missing:
            raise ValidationError(
                f"Missing required field(s): {', '.join(missing)}."
            )

        if fields["category"] not in ALLOWED_CATEGORIES:
            raise ValidationError(
                f"Invalid category '{fields['category']}'. Allowed: {', '.join(ALLOWED_CATEGORIES)}."
            )

        if fields["type"] not in ALLOWED_ITEM_TYPES:
            raise ValidationError("Item type must be either 'lost' or 'found'.")

        try:
            datetime.strptime(fields["date"], "%Y-%m-%d")
        except ValueError as exc:
            raise ValidationError("Date must follow YYYY-MM-DD format.") from exc

        if len(fields["item_name"]) > MAX_NAME_LENGTH:
            raise ValidationError(
                f"Item name cannot exceed {MAX_NAME_LENGTH} characters."
            )
        if len(fields["location"]) > MAX_LOCATION_LENGTH:
            raise ValidationError(
                f"Location cannot exceed {MAX_LOCATION_LENGTH} characters."
            )
        if len(fields["reporter"]) > MAX_REPORTER_LENGTH:
            raise ValidationError(
                f"Reporter name cannot exceed {MAX_REPORTER_LENGTH} characters."
            )
        if len(fields["description"]) > MAX_DESCRIPTION_LENGTH:
            raise ValidationError(
                f"Description cannot exceed {MAX_DESCRIPTION_LENGTH} characters."
            )

        created = self._items.create_item(
            item_name=fields["item_name"],
            category=fields["category"],
            description=fields["description"],
            location=fields["location"],
            item_date=fields["date"],
            item_type=fields["type"],
            reporter=fields["reporter"],
        )
        matches = self.find_potential_matches(created.id)
        return created, matches

    def search_items(
        self,
        *,
        keyword: str = "",
        category: str = "",
        item_type: str = "",
        status: str = "",
    ) -> dict[str, object]:
        """Search items by keyword/category/type/status and include friendly empty handling."""
        clean_keyword = (keyword or "").strip()
        clean_category = (category or "").strip()
        clean_type = (item_type or "").strip().lower()
        clean_status = (status or "").strip().lower()

        if clean_category and clean_category not in ALLOWED_CATEGORIES:
            raise ValidationError(f"Unknown category '{clean_category}'.")
        if clean_type and clean_type not in ALLOWED_ITEM_TYPES:
            raise ValidationError("Filter type must be 'lost' or 'found'.")
        if clean_status and clean_status not in ALLOWED_STATUSES:
            raise ValidationError("Filter status must be 'open', 'claimed', or 'resolved'.")

        results = self._items.search_items(
            keyword=clean_keyword,
            category=clean_category,
            item_type=clean_type,
            status=clean_status,
        )
        message = (
            f"Found {len(results)} matching item(s)."
            if results
            else "No matching items found."
        )
        return {
            "items": [item.to_dict() for item in results],
            "count": len(results),
            "message": message,
            "stats": self._items.get_stats(),
        }

    def find_potential_matches(self, item_id: int) -> list[LostFoundItem]:
        """Rank open opposite-type items in the same category by keyword overlap."""
        item = self._items.get_by_id(item_id)
        if item is None:
            raise NotFoundError(f"Item #{item_id} was not found.")

        candidates = self._items.find_opposite_candidates(item)
        source_tokens = _extract_keywords(
            f"{item.item_name} {item.description} {item.location}"
        )

        scored: list[tuple[int, LostFoundItem]] = []
        for candidate in candidates:
            target_tokens = _extract_keywords(
                f"{candidate.item_name} {candidate.description} {candidate.location}"
            )
            overlap = len(source_tokens & target_tokens)
            scored.append((overlap, candidate))

        scored.sort(key=lambda pair: (pair[0], pair[1].item_date), reverse=True)
        return [candidate for score, candidate in scored if score > 0 or len(scored) <= 2][:3]

    def update_status(
        self,
        *,
        item_id: int,
        new_status: str,
        actor: User,
    ) -> LostFoundItem:
        """Mark an item as open, claimed, or resolved if actor is owner or admin."""
        clean_status = (new_status or "").strip().lower()
        if clean_status not in ALLOWED_STATUSES:
            raise ValidationError(
                f"Invalid status '{new_status}'. Allowed: {', '.join(ALLOWED_STATUSES)}."
            )

        existing = self._items.get_by_id(item_id)
        if existing is None:
            raise NotFoundError(f"Item #{item_id} was not found.")

        if actor.role != "admin" and actor.username.lower() != existing.reporter.lower():
            raise AuthorizationError(
                "Only the original reporter or an administrator can update this item's status."
            )

        resolved_by = actor.username if clean_status in ("claimed", "resolved") else None
        updated = self._items.update_status(item_id, clean_status, resolved_by)
        assert updated is not None
        return updated
