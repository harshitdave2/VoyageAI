"""
Application exception hierarchy.

All application-level exceptions inherit from AppException.
FastAPI exception handlers (registered in main.py) translate each
subclass to its HTTP status code and ErrorResponse body.

Design rules:
  1. Never raise HTTPException directly in service or repository code —
     raise AppException subclasses instead. Routers translate them.
  2. Include a `detail` string that is safe to show to the client.
  3. Include an optional `code` string for machine-readable error codes
     that the frontend can act on (e.g. "TOKEN_EXPIRED" → refresh UI).
  4. Log at the appropriate level in the exception handler, not here.

HTTP status mapping:
  AppException            — 500 Internal Server Error (should never surface)
  AuthenticationError     — 401 Unauthorized
  InvalidTokenError       — 401 Unauthorized
  AuthorizationError      — 403 Forbidden
  TripOwnershipError      — 403 Forbidden
  ResourceNotFoundError   — 404 Not Found
  UserAlreadyExistsError  — 409 Conflict
  ValidationError         — 422 Unprocessable Entity (Pydantic handles most)
  RateLimitError          — 429 Too Many Requests
"""

from typing import Optional


class AppException(Exception):
    """
    Base class for all application-specific exceptions.

    Attributes:
        detail:  Human-readable error message (shown to the client).
        code:    Machine-readable error code (optional; used by frontend).
        status_code: HTTP status code for this exception type.
    """

    status_code: int = 500
    default_detail: str = "An unexpected error occurred."
    default_code: Optional[str] = None

    def __init__(
        self,
        detail: Optional[str] = None,
        code: Optional[str] = None,
    ) -> None:
        self.detail = detail or self.default_detail
        self.code = code or self.default_code
        super().__init__(self.detail)


# ---------------------------------------------------------------------------
# 401 — Authentication failures
# ---------------------------------------------------------------------------

class AuthenticationError(AppException):
    """
    Raised when credentials are invalid or missing.

    Examples:
      - Wrong password on login
      - User account is inactive or deleted
    """

    status_code = 401
    default_detail = "Authentication failed. Check your credentials."
    default_code = "AUTH_FAILED"


class InvalidTokenError(AppException):
    """
    Raised when a JWT or refresh token is invalid, expired, or revoked.

    Kept separate from AuthenticationError so the frontend can distinguish
    'bad credentials' (show login form) from 'expired session' (auto-refresh).
    """

    status_code = 401
    default_detail = "Token is invalid or has expired."
    default_code = "TOKEN_INVALID"


# ---------------------------------------------------------------------------
# 403 — Authorization failures
# ---------------------------------------------------------------------------

class AuthorizationError(AppException):
    """Raised when the authenticated user lacks permission for an action."""

    status_code = 403
    default_detail = "You do not have permission to perform this action."
    default_code = "FORBIDDEN"


class TripOwnershipError(AuthorizationError):
    """Raised when a user attempts to access another user's trip."""

    default_detail = "You do not have access to this trip."
    default_code = "TRIP_ACCESS_DENIED"


# ---------------------------------------------------------------------------
# 404 — Not found
# ---------------------------------------------------------------------------

class ResourceNotFoundError(AppException):
    """
    Raised when a requested resource does not exist.

    Intentionally generic — use the `detail` parameter to describe
    which resource was not found.
    """

    status_code = 404
    default_detail = "The requested resource was not found."
    default_code = "NOT_FOUND"


# ---------------------------------------------------------------------------
# 409 — Conflict
# ---------------------------------------------------------------------------

class UserAlreadyExistsError(AppException):
    """Raised when registering with an email that is already taken."""

    status_code = 409
    default_detail = "An account with this email already exists."
    default_code = "EMAIL_TAKEN"


# ---------------------------------------------------------------------------
# 429 — Rate limiting
# ---------------------------------------------------------------------------

class RateLimitError(AppException):
    """Raised when a user exceeds the per-endpoint rate limit."""

    status_code = 429
    default_detail = "Too many requests. Please slow down."
    default_code = "RATE_LIMIT_EXCEEDED"
