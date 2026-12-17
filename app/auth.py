"""Bearer-token authentication backed by the users table.

Passwords are hashed with PBKDF2; API tokens are stored only as SHA-256 digests.
"""

import hashlib
import hmac
import secrets
import sqlite3
from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import get_db, utc_now

PBKDF2_ITERATIONS = 120_000
_bearer = HTTPBearer(auto_error=False)


@dataclass
class User:
    """The authenticated caller."""

    id: int
    email: str
    is_admin: bool


def hash_password(password: str, salt_hex: str) -> str:
    """Derive a password hash from the password and a hex-encoded salt."""
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), PBKDF2_ITERATIONS
    )
    return digest.hex()


def hash_token(token: str) -> str:
    """Tokens are high-entropy random strings, so a plain SHA-256 is enough."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_user(
    conn: sqlite3.Connection, email: str, password: str, is_admin: bool = False
) -> str:
    """Insert a user and return a freshly issued API token."""
    salt = secrets.token_hex(16)
    token = secrets.token_urlsafe(32)
    with conn:
        conn.execute(
            "INSERT INTO users (email, password_hash, salt, token_hash, is_admin, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                email.lower(),
                hash_password(password, salt),
                salt,
                hash_token(token),
                int(is_admin),
                utc_now(),
            ),
        )
    return token


def issue_token(conn: sqlite3.Connection, email: str, password: str) -> str | None:
    """Check the credentials and rotate the user's token. Returns None on failure."""
    row = conn.execute(
        "SELECT id, password_hash, salt FROM users WHERE email = ?", (email.lower(),)
    ).fetchone()
    if row is None:
        return None
    candidate = hash_password(password, row["salt"])
    if not hmac.compare_digest(candidate, row["password_hash"]):
        return None
    token = secrets.token_urlsafe(32)
    with conn:
        conn.execute(
            "UPDATE users SET token_hash = ? WHERE id = ?",
            (hash_token(token), row["id"]),
        )
    return token


def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    conn: sqlite3.Connection = Depends(get_db),
) -> User:
    """Resolve the bearer token to a user or answer 401."""
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing bearer token")
    row = conn.execute(
        "SELECT id, email, is_admin FROM users WHERE token_hash = ?",
        (hash_token(creds.credentials),),
    ).fetchone()
    if row is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token")
    return User(id=row["id"], email=row["email"], is_admin=bool(row["is_admin"]))


def require_admin(user: User = Depends(current_user)) -> User:
    """Dependency for admin-only endpoints."""
    if not user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "admin access required")
    return user
