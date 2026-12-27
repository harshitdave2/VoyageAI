"""
JWT utilities — access token creation and verification.

Design decisions:
  - HS256 algorithm only. We explicitly reject tokens with any other algorithm
    to prevent the 'alg: none' and RS256/HS256 confusion attacks.
  - All claims are validated on decode: exp, iat, sub, type.
  - The 'type' claim distinguishes access tokens from any future token types.
  - TokenPayload is a Pydantic model so decoded claims are typed at call sites.
  - jose.jwt raises JWTError on any problem; we translate to our own
    InvalidTokenError to avoid leaking implementation details.
"""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

import structlog
from jose import JWTError, jwt
from pydantic import BaseModel, field_validator

from config import settings

logger = structlog.get_logger(__name__)

# The claim identifying the token as an API access token.
ACCESS_TOKEN_TYPE = "access"


# ---------------------------------------------------------------------------
# Decoded token payload schema
# ---------------------------------------------------------------------------

class TokenPayload(BaseModel):
    """
    Structured representation of a decoded JWT access token.

    Fields match standard JWT claim names:
      sub  — subject (user UUID as string)
      exp  — expiry (Unix timestamp, validated by jose)
      iat  — issued-at (Unix timestamp)
      role — user role (injected at creation; verified on sensitive routes)
      type — token type; must be 'access' for this endpoint
    """

    sub: str          # user UUID as string
    exp: int          # Unix timestamp
    iat: int          # Unix timestamp
    role: str
    type: str

    @field_validator("type")
    @classmethod
    def must_be_access_type(cls, v: str) -> str:
        if v != ACCESS_TOKEN_TYPE:
            raise ValueError(f"Invalid token type: {v!r}. Expected 'access'.")
        return v

    @property
    def user_id(self) -> UUID:
        """Parse sub as UUID for type-safe consumption by services."""
        return UUID(self.sub)


# ---------------------------------------------------------------------------
# Token creation
# ---------------------------------------------------------------------------

def create_access_token(
    user_id: UUID,
    role: str,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """
    Create a signed JWT access token.

    The token lifetime is taken from settings.jwt_access_token_expire_minutes.
    Claims are explicit to avoid accidental injection of sensitive data.

    Args:
        user_id:      The user's UUID — stored in the 'sub' claim.
        role:         The user's role ('user', 'premium', 'admin').
        extra_claims: Optional additional claims merged into the payload.
                      Never include passwords or secrets here.

    Returns:
        A signed JWT string in compact serialization (header.payload.signature).
    """
    now = datetime.now(tz=timezone.utc)
    expire = now + timedelta(minutes=settings.jwt_access_token_expire_minutes)

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "type": ACCESS_TOKEN_TYPE,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if extra_claims:
        # Prevent overriding reserved claims
        reserved = {"sub", "exp", "iat", "type", "role"}
        payload.update({k: v for k, v in extra_claims.items() if k not in reserved})

    return jwt.encode(
        payload,
        settings.effective_jwt_key,
        algorithm=settings.jwt_algorithm,
    )


# ---------------------------------------------------------------------------
# Token verification
# ---------------------------------------------------------------------------

def decode_access_token(token: str) -> TokenPayload:
    """
    Decode and validate a JWT access token.

    Validates:
      - Signature (HMAC-SHA256)
      - Expiry (`exp` claim)
      - Algorithm: only HS256 accepted (prevents alg:none attacks)
      - Token type: must be 'access'

    Raises:
        InvalidTokenError: For any validation failure. The error message is
                           deliberately vague to avoid leaking token internals.

    Args:
        token: The JWT string from the Authorization header.

    Returns:
        A validated TokenPayload instance.
    """
    # Import here to avoid circular imports (exceptions → jwt → exceptions)
    from api.exceptions import InvalidTokenError

    try:
        raw = jwt.decode(
            token,
            settings.effective_jwt_key,
            algorithms=[settings.jwt_algorithm],   # ← explicit allowlist
            options={"verify_exp": True},
        )
    except JWTError as exc:
        logger.debug("jwt_decode_failed", error=str(exc))
        raise InvalidTokenError("Token is invalid or has expired.") from exc

    try:
        return TokenPayload(**raw)
    except Exception as exc:
        logger.debug("jwt_payload_invalid", error=str(exc))
        raise InvalidTokenError("Token payload is malformed.") from exc
