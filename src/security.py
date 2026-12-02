"""Security helpers for password hashing and signed session tokens."""

import base64
import hashlib
import hmac
import json
import secrets
import time

from src.config import PBKDF2_ITERATIONS, TOKEN_TTL_SECONDS
from src.models import AuthenticationError


def hash_password(password: str, salt: bytes | None = None) -> str:
    """Hash a password with salted PBKDF2-HMAC-SHA256."""
    if not password:
        raise ValueError("Password cannot be empty.")
    actual_salt = salt if salt is not None else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        actual_salt,
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${actual_salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash in constant time."""
    if not password or not stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    try:
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected_digest = bytes.fromhex(parts[3])
    except ValueError:
        return False

    actual_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual_digest, expected_digest)


class SessionManager:
    """Issues and verifies HMAC-SHA256 signed session tokens."""

    def __init__(self, secret_key: str, ttl_seconds: int = TOKEN_TTL_SECONDS) -> None:
        self._secret = secret_key.encode("utf-8")
        self._ttl_seconds = ttl_seconds

    def create_token(self, user_id: int, username: str, role: str) -> str:
        """Create a signed, expiring session token for an authenticated user."""
        payload = {
            "uid": user_id,
            "username": username,
            "role": role,
            "exp": int(time.time()) + self._ttl_seconds,
        }
        payload_b64 = base64.urlsafe_b64encode(
            json.dumps(payload, separators=(",", ":")).encode("utf-8")
        ).decode("ascii")
        sig = hmac.new(self._secret, payload_b64.encode("ascii"), hashlib.sha256).hexdigest()
        return f"{payload_b64}.{sig}"

    def verify_token(self, token: str) -> dict[str, object]:
        """Validate token signature and expiration, returning the payload."""
        if not token or "." not in token:
            raise AuthenticationError("Authentication required. Please log in.")
        payload_b64, sig = token.rsplit(".", 1)
        expected_sig = hmac.new(
            self._secret, payload_b64.encode("ascii"), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            raise AuthenticationError("Invalid session token. Please log in again.")
        try:
            payload = json.loads(base64.urlsafe_b64decode(payload_b64.encode("ascii")).decode("utf-8"))
        except (ValueError, json.JSONDecodeError) as exc:
            raise AuthenticationError("Malformed session token.") from exc

        if int(payload.get("exp", 0)) < int(time.time()):
            raise AuthenticationError("Session expired. Please log in again.")
        return payload
