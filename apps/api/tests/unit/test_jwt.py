"""
Unit tests for utils/jwt.py

Tests JWT access token creation and validation.
No infrastructure required — tests use the real jwt module with test settings.
"""

import time
import uuid
from datetime import timedelta
from unittest.mock import patch

import pytest
from jose import jwt as jose_jwt

from api.exceptions import InvalidTokenError
from utils.jwt import (
    ACCESS_TOKEN_TYPE,
    TokenPayload,
    create_access_token,
    decode_access_token,
)


TEST_USER_ID = uuid.uuid4()
TEST_ROLE = "user"


class TestCreateAccessToken:
    def test_returns_string(self):
        token = create_access_token(user_id=TEST_USER_ID, role=TEST_ROLE)
        assert isinstance(token, str)

    def test_token_has_three_parts(self):
        """JWT compact serialization is header.payload.signature"""
        token = create_access_token(user_id=TEST_USER_ID, role=TEST_ROLE)
        parts = token.split(".")
        assert len(parts) == 3

    def test_token_contains_user_id(self):
        from config import settings
        token = create_access_token(user_id=TEST_USER_ID, role=TEST_ROLE)
        raw = jose_jwt.decode(
            token,
            settings.effective_jwt_key,
            algorithms=[settings.jwt_algorithm],
        )
        assert raw["sub"] == str(TEST_USER_ID)

    def test_token_contains_correct_role(self):
        from config import settings
        token = create_access_token(user_id=TEST_USER_ID, role="admin")
        raw = jose_jwt.decode(
            token,
            settings.effective_jwt_key,
            algorithms=[settings.jwt_algorithm],
        )
        assert raw["role"] == "admin"

    def test_token_contains_access_type(self):
        from config import settings
        token = create_access_token(user_id=TEST_USER_ID, role=TEST_ROLE)
        raw = jose_jwt.decode(
            token,
            settings.effective_jwt_key,
            algorithms=[settings.jwt_algorithm],
        )
        assert raw["type"] == ACCESS_TOKEN_TYPE

    def test_token_has_exp_claim(self):
        from config import settings
        token = create_access_token(user_id=TEST_USER_ID, role=TEST_ROLE)
        raw = jose_jwt.decode(
            token,
            settings.effective_jwt_key,
            algorithms=[settings.jwt_algorithm],
        )
        assert "exp" in raw
        assert raw["exp"] > int(time.time())

    def test_extra_claims_are_included(self):
        from config import settings
        token = create_access_token(
            user_id=TEST_USER_ID,
            role=TEST_ROLE,
            extra_claims={"custom_field": "custom_value"},
        )
        raw = jose_jwt.decode(
            token,
            settings.effective_jwt_key,
            algorithms=[settings.jwt_algorithm],
        )
        assert raw.get("custom_field") == "custom_value"

    def test_reserved_claims_not_overridden_by_extra_claims(self):
        """sub and exp cannot be overridden via extra_claims."""
        from config import settings
        token = create_access_token(
            user_id=TEST_USER_ID,
            role=TEST_ROLE,
            extra_claims={"sub": "attacker", "exp": 0},
        )
        raw = jose_jwt.decode(
            token,
            settings.effective_jwt_key,
            algorithms=[settings.jwt_algorithm],
        )
        assert raw["sub"] == str(TEST_USER_ID)
        assert raw["exp"] > 0


class TestDecodeAccessToken:
    def test_valid_token_returns_payload(self):
        token = create_access_token(user_id=TEST_USER_ID, role=TEST_ROLE)
        payload = decode_access_token(token)
        assert isinstance(payload, TokenPayload)
        assert payload.user_id == TEST_USER_ID
        assert payload.role == TEST_ROLE

    def test_tampered_token_raises(self):
        token = create_access_token(user_id=TEST_USER_ID, role=TEST_ROLE)
        tampered = token[:-5] + "XXXXX"
        with pytest.raises(InvalidTokenError):
            decode_access_token(tampered)

    def test_wrong_algorithm_token_raises(self):
        """Tokens signed with a different algorithm must be rejected."""
        import hmac, hashlib, base64, json
        # Construct a 'none' algorithm token
        header = base64.urlsafe_b64encode(
            json.dumps({"alg": "none", "typ": "JWT"}).encode()
        ).rstrip(b"=").decode()
        payload = base64.urlsafe_b64encode(
            json.dumps({"sub": str(TEST_USER_ID), "type": "access", "exp": 9999999999}).encode()
        ).rstrip(b"=").decode()
        fake_token = f"{header}.{payload}."

        with pytest.raises(InvalidTokenError):
            decode_access_token(fake_token)

    def test_garbage_string_raises(self):
        with pytest.raises(InvalidTokenError):
            decode_access_token("not.a.jwt.at.all")

    def test_empty_string_raises(self):
        with pytest.raises(InvalidTokenError):
            decode_access_token("")

    def test_payload_user_id_property(self):
        token = create_access_token(user_id=TEST_USER_ID, role=TEST_ROLE)
        payload = decode_access_token(token)
        assert payload.user_id == TEST_USER_ID

    def test_wrong_token_type_raises(self):
        """A refresh token shape (wrong type claim) must be rejected."""
        from config import settings
        raw_payload = {
            "sub": str(TEST_USER_ID),
            "role": "user",
            "type": "refresh",   # wrong type
            "iat": int(time.time()),
            "exp": int(time.time()) + 3600,
        }
        token = jose_jwt.encode(
            raw_payload,
            settings.effective_jwt_key,
            algorithm=settings.jwt_algorithm,
        )
        with pytest.raises(InvalidTokenError):
            decode_access_token(token)
