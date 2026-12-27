"""
Unit tests for AuthService.

Uses mocked repositories to test business logic without a database.
All external calls (UserRepository, TokenRepository) are mocked.
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from api.exceptions import (
    AuthenticationError,
    InvalidTokenError,
    UserAlreadyExistsError,
)
from services.auth_service import AuthService
from tests.conftest import make_user


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_db():
    """Minimal async session mock."""
    db = AsyncMock()
    db.commit = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    return db


@pytest.fixture
def auth_service(mock_db):
    return AuthService(db=mock_db)


# ---------------------------------------------------------------------------
# register()
# ---------------------------------------------------------------------------

class TestRegister:
    async def test_register_success(self, auth_service, mock_db):
        user = make_user(email="new@example.com")

        with (
            patch.object(auth_service.user_repo, "email_exists", return_value=False),
            patch.object(auth_service.user_repo, "create", return_value=user),
            patch.object(auth_service.token_repo, "create", return_value=MagicMock()),
        ):
            result_user, access_token, refresh_token = await auth_service.register(
                email="new@example.com",
                password="SecurePass1",
            )

        assert result_user.email == "new@example.com"
        assert isinstance(access_token, str)
        assert len(access_token) > 0
        assert isinstance(refresh_token, str)
        assert len(refresh_token) >= 40

    async def test_register_duplicate_email_raises(self, auth_service):
        with patch.object(auth_service.user_repo, "email_exists", return_value=True):
            with pytest.raises(UserAlreadyExistsError):
                await auth_service.register(
                    email="existing@example.com",
                    password="SecurePass1",
                )

    async def test_register_hashes_password(self, auth_service, mock_db):
        """The plain password should never be stored."""
        captured_kwargs = {}

        async def _capture_create(**kwargs):
            captured_kwargs.update(kwargs)
            return make_user()

        with (
            patch.object(auth_service.user_repo, "email_exists", return_value=False),
            patch.object(
                auth_service.user_repo, "create",
                side_effect=lambda **kw: (captured_kwargs.update(kw) or make_user())
            ),
            patch.object(auth_service.token_repo, "create", return_value=MagicMock()),
        ):
            await auth_service.register(
                email="user@example.com",
                password="SecurePass1",
            )

        stored_hash = captured_kwargs.get("hashed_password", "")
        assert stored_hash != "SecurePass1"
        assert stored_hash.startswith("$2b$")


# ---------------------------------------------------------------------------
# login()
# ---------------------------------------------------------------------------

class TestLogin:
    async def test_login_valid_credentials(self, auth_service, mock_db):
        from utils.security import hash_password
        user = make_user(hashed_password=hash_password("MyPass1!"))

        with (
            patch.object(auth_service.user_repo, "get_by_email", return_value=user),
            patch.object(auth_service.user_repo, "update_last_login", return_value=None),
            patch.object(auth_service.token_repo, "create", return_value=MagicMock()),
        ):
            result_user, access_token, refresh_token = await auth_service.login(
                email="test@example.com",
                password="MyPass1!",
            )

        assert result_user.id == user.id
        assert len(access_token) > 0

    async def test_login_wrong_password_raises(self, auth_service):
        from utils.security import hash_password
        user = make_user(hashed_password=hash_password("CorrectPass1"))

        with patch.object(auth_service.user_repo, "get_by_email", return_value=user):
            with pytest.raises(AuthenticationError):
                await auth_service.login(
                    email="test@example.com",
                    password="WrongPass1",
                )

    async def test_login_nonexistent_user_raises(self, auth_service):
        with patch.object(auth_service.user_repo, "get_by_email", return_value=None):
            with pytest.raises(AuthenticationError):
                await auth_service.login(
                    email="ghost@example.com",
                    password="AnyPass1!",
                )

    async def test_login_inactive_user_raises(self, auth_service):
        from utils.security import hash_password
        user = make_user(
            hashed_password=hash_password("MyPass1!"),
            is_active=False,
        )

        with patch.object(auth_service.user_repo, "get_by_email", return_value=user):
            with pytest.raises(AuthenticationError) as exc_info:
                await auth_service.login(
                    email="inactive@example.com",
                    password="MyPass1!",
                )
        assert "deactivated" in exc_info.value.detail.lower()


# ---------------------------------------------------------------------------
# refresh_tokens()
# ---------------------------------------------------------------------------

class TestRefreshTokens:
    async def test_refresh_valid_token_issues_new_pair(self, auth_service, mock_db):
        user = make_user()
        stored_token = MagicMock()
        stored_token.user_id = user.id

        with (
            patch.object(
                auth_service.token_repo, "get_by_plaintext", return_value=stored_token
            ),
            patch.object(auth_service.user_repo, "get_by_id", return_value=user),
            patch.object(auth_service.token_repo, "revoke", return_value=None),
            patch.object(auth_service.token_repo, "create", return_value=MagicMock()),
        ):
            access_token, refresh_token = await auth_service.refresh_tokens(
                refresh_token_plaintext="old_token",
            )

        assert len(access_token) > 0
        assert len(refresh_token) >= 40

    async def test_refresh_old_token_revoced(self, auth_service, mock_db):
        """Ensure the incoming token is revoked before issuing new ones."""
        user = make_user()
        stored_token = MagicMock()
        stored_token.user_id = user.id
        revoke_mock = AsyncMock()

        with (
            patch.object(
                auth_service.token_repo, "get_by_plaintext", return_value=stored_token
            ),
            patch.object(auth_service.user_repo, "get_by_id", return_value=user),
            patch.object(auth_service.token_repo, "revoke", revoke_mock),
            patch.object(auth_service.token_repo, "create", return_value=MagicMock()),
        ):
            await auth_service.refresh_tokens(refresh_token_plaintext="old_token")

        revoke_mock.assert_called_once_with(stored_token)

    async def test_refresh_invalid_token_raises(self, auth_service):
        with patch.object(
            auth_service.token_repo, "get_by_plaintext", return_value=None
        ):
            with pytest.raises(InvalidTokenError):
                await auth_service.refresh_tokens(
                    refresh_token_plaintext="invalid_token",
                )

    async def test_refresh_inactive_user_raises(self, auth_service):
        user = make_user(is_active=False)
        stored_token = MagicMock()
        stored_token.user_id = user.id

        with (
            patch.object(
                auth_service.token_repo, "get_by_plaintext", return_value=stored_token
            ),
            patch.object(auth_service.user_repo, "get_by_id", return_value=user),
        ):
            with pytest.raises(InvalidTokenError):
                await auth_service.refresh_tokens(
                    refresh_token_plaintext="some_token",
                )


# ---------------------------------------------------------------------------
# logout()
# ---------------------------------------------------------------------------

class TestLogout:
    async def test_logout_valid_token_revokes(self, auth_service, mock_db):
        stored_token = MagicMock()
        stored_token.user_id = uuid.uuid4()
        revoke_mock = AsyncMock()

        with (
            patch.object(
                auth_service.token_repo, "get_by_plaintext", return_value=stored_token
            ),
            patch.object(auth_service.token_repo, "revoke", revoke_mock),
        ):
            await auth_service.logout("valid_token")

        revoke_mock.assert_called_once()

    async def test_logout_invalid_token_is_noop(self, auth_service):
        """Logout with an invalid token should not raise."""
        with patch.object(
            auth_service.token_repo, "get_by_plaintext", return_value=None
        ):
            await auth_service.logout("nonexistent_token")  # should not raise
