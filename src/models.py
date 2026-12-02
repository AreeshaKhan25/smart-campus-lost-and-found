"""Domain models and structured application exceptions."""

from dataclasses import asdict, dataclass


class AppError(Exception):
    """Base exception for domain and HTTP-mapped errors."""

    status_code: int = 400

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        if status_code is not None:
            self.status_code = status_code


class ValidationError(AppError):
    """Raised when user-supplied input fails validation."""

    status_code = 400


class AuthenticationError(AppError):
    """Raised when login credentials or session tokens are invalid."""

    status_code = 401


class AuthorizationError(AppError):
    """Raised when a user lacks permission for an operation."""

    status_code = 403


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    status_code = 404


class DuplicateUserError(AppError):
    """Raised when registering a username that already exists."""

    status_code = 409


@dataclass(frozen=True, slots=True)
class User:
    """Registered campus portal user."""

    id: int
    username: str
    full_name: str
    role: str
    created_at: str

    def to_dict(self) -> dict[str, object]:
        """Serialize public user attributes without password hashes."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class LostFoundItem:
    """A reported lost or found campus item."""

    id: int
    item_name: str
    category: str
    description: str
    location: str
    item_date: str
    item_type: str
    reporter: str
    status: str
    resolved_by: str | None
    created_at: str

    def to_dict(self) -> dict[str, object]:
        """Serialize item attributes to a JSON-friendly dictionary."""
        return asdict(self)
