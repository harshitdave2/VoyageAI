import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from api.v1.generate import _get_llm_provider
from config import settings
from schemas.api.auth import RegisterRequest
from services.ai.provider.mock import MockLLMProvider
from services.ai.provider.openai import OpenAIProvider
from utils.security import verify_password


def test_provider_modes(monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", "")
    monkeypatch.setattr(settings, "environment", "development")
    assert isinstance(_get_llm_provider(3, "Delhi"), MockLLMProvider)
    monkeypatch.setattr(settings, "environment", "production")
    with pytest.raises(HTTPException) as exc:
        _get_llm_provider(3, "Delhi")
    assert exc.value.status_code == 503
    monkeypatch.setattr(settings, "openai_api_key", "test-only")
    assert isinstance(_get_llm_provider(3, "Delhi"), OpenAIProvider)


def test_long_utf8_password():
    password = "Trip1234" + "旅" * 23
    with pytest.raises(ValidationError, match="72 UTF-8 bytes"):
        RegisterRequest(email="test@example.com", full_name="Tester", password=password)
    assert not verify_password(password, "unused")
