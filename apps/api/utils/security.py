"""
Security utilities — password hashing and token generation.

All cryptographic operations are centralized here so:
  - The rest of the codebase never calls passlib or hashlib directly.
  - Tests can mock at the boundary rather than at the library level.
  - Rounds/algorithms are controlled by config, not scattered constants.

Design decisions:
  - bcrypt is used for passwords (adaptive cost factor, timing-safe verify).
  - SHA-256 is used for refresh token hashing (tokens are random, so
    pre-image resistance > collision resistance; no need for bcrypt here).
  - secrets.token_urlsafe is used for token generation (OS CSPRNG).
"""

import hashlib
import secrets

import bcrypt

from config import settings


# ---------------------------------------------------------------------------
# Password hashing context
# ---------------------------------------------------------------------------

def hash_password(plain_password: str) -> str:
    """
    Hash a plaintext password with bcrypt.

    The returned hash includes the salt and cost factor so it is
    self-contained for future verification.

    Args:
        plain_password: The user-supplied plaintext password.

    Returns:
        A bcrypt hash string suitable for storage in the database.
    """
    password_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    return bcrypt.hashpw(password_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plaintext password against its stored bcrypt hash.

    Uses constant-time comparison internally — safe against timing attacks.

    Args:
        plain_password:  The password to check (from the login request).
        hashed_password: The bcrypt hash from the database.

    Returns:
        True if the password matches; False otherwise.
    """
    password_bytes = plain_password.encode("utf-8")
    if len(password_bytes) > 72:
        return False
    hash_bytes = hashed_password.encode("utf-8")
    return bcrypt.checkpw(password_bytes, hash_bytes)


# ---------------------------------------------------------------------------
# Refresh token generation and hashing
# ---------------------------------------------------------------------------

def generate_secure_token(nbytes: int = 32) -> str:
    """
    Generate a cryptographically secure random URL-safe token.

    Used for refresh tokens. The plaintext is returned to the client;
    only its hash is stored in the database.

    Args:
        nbytes: Number of random bytes. 32 bytes → 43-char base64url string.

    Returns:
        A URL-safe base64 token string.
    """
    return secrets.token_urlsafe(nbytes)


def generate_token_hash(token: str) -> str:
    """
    Compute a SHA-256 hex digest of a token.

    Used to convert a plaintext refresh token into a value safe for
    database storage. The token itself is random enough that a plain
    SHA-256 digest provides sufficient pre-image resistance without
    needing the bcrypt cost factor.

    Args:
        token: The plaintext token (e.g. from generate_secure_token).

    Returns:
        A 64-character hex string (SHA-256 digest).
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
