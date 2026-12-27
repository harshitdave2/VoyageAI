"""
Unit tests for utils/security.py

Tests bcrypt hashing, password verification, and token generation.
No infrastructure required — pure Python tests.
"""

import pytest

from utils.security import (
    generate_secure_token,
    generate_token_hash,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    def test_hash_is_not_plaintext(self):
        hashed = hash_password("MyPassword1")
        assert hashed != "MyPassword1"

    def test_hash_starts_with_bcrypt_marker(self):
        hashed = hash_password("MyPassword1")
        assert hashed.startswith("$2b$")

    def test_verify_correct_password_returns_true(self):
        hashed = hash_password("MyPassword1")
        assert verify_password("MyPassword1", hashed) is True

    def test_verify_wrong_password_returns_false(self):
        hashed = hash_password("MyPassword1")
        assert verify_password("WrongPass99", hashed) is False

    def test_same_password_produces_different_hashes(self):
        """bcrypt includes a random salt per hash."""
        h1 = hash_password("MyPassword1")
        h2 = hash_password("MyPassword1")
        assert h1 != h2

    def test_verify_empty_password_returns_false(self):
        hashed = hash_password("MyPassword1")
        assert verify_password("", hashed) is False


class TestTokenGeneration:
    def test_generate_secure_token_returns_string(self):
        token = generate_secure_token()
        assert isinstance(token, str)

    def test_generate_secure_token_default_length(self):
        """32 bytes of entropy → at least 40 characters in URL-safe base64."""
        token = generate_secure_token()
        assert len(token) >= 40

    def test_generate_secure_token_is_unique(self):
        tokens = {generate_secure_token() for _ in range(100)}
        assert len(tokens) == 100

    def test_generate_secure_token_custom_bytes(self):
        token = generate_secure_token(nbytes=16)
        assert len(token) >= 20

    def test_generate_token_hash_returns_hex_string(self):
        token_hash = generate_token_hash("some_token_value")
        assert len(token_hash) == 64  # SHA-256 → 64 hex chars
        assert all(c in "0123456789abcdef" for c in token_hash)

    def test_generate_token_hash_is_deterministic(self):
        h1 = generate_token_hash("same_token")
        h2 = generate_token_hash("same_token")
        assert h1 == h2

    def test_generate_token_hash_different_inputs_different_outputs(self):
        h1 = generate_token_hash("token_a")
        h2 = generate_token_hash("token_b")
        assert h1 != h2

    def test_hash_does_not_reveal_input_length(self):
        """SHA-256 output is always 64 hex chars regardless of input."""
        h1 = generate_token_hash("a")
        h2 = generate_token_hash("a" * 10000)
        assert len(h1) == len(h2) == 64
