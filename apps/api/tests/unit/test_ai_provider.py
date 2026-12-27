"""
Unit tests for LLM provider abstractions — Phase 6A.

Covers:
  - TokenUsage: creation, validation, immutability
  - GenerationRequest: creation, validation guards
  - GenerationResponse: properties (is_complete, was_truncated)
  - LLMUsageMetrics: record, record_error, averages, rates, summary, reset
  - LLMProvider: is abstract — cannot instantiate directly
  - Exception hierarchy: all subclass LLMError, carry provider/message attrs
  - OpenAIProvider: disabled by default, from_settings(), exception wiring
  - MockLLMProvider: full test-double API
"""

from __future__ import annotations

import pytest

from services.ai.provider.base import (
    GenerationRequest,
    GenerationResponse,
    LLMConfigurationError,
    LLMError,
    LLMProvider,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMUsageMetrics,
    LLMValidationError,
    TokenUsage,
)
from services.ai.provider.mock import MockLLMProvider
from services.ai.provider.openai import OpenAIProvider


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_request(**kwargs) -> GenerationRequest:
    defaults = {
        "system_prompt": "You are a travel planner.",
        "user_prompt": "Plan a 3-day trip to Goa.",
    }
    defaults.update(kwargs)
    return GenerationRequest(**defaults)


def _make_usage(prompt: int = 10, completion: int = 20) -> TokenUsage:
    return TokenUsage(
        prompt_tokens=prompt,
        completion_tokens=completion,
        total_tokens=prompt + completion,
    )


def _make_response(**kwargs) -> GenerationResponse:
    defaults = {
        "content": "Here is your plan.",
        "model": "gpt-4o-mini",
        "usage": _make_usage(),
        "finish_reason": "stop",
        "latency_ms": 123.4,
    }
    defaults.update(kwargs)
    return GenerationResponse(**defaults)


# ---------------------------------------------------------------------------
# TokenUsage
# ---------------------------------------------------------------------------

class TestTokenUsage:
    def test_creation_happy_path(self):
        u = TokenUsage(prompt_tokens=10, completion_tokens=20, total_tokens=30)
        assert u.prompt_tokens == 10
        assert u.completion_tokens == 20
        assert u.total_tokens == 30

    def test_is_frozen(self):
        u = _make_usage()
        with pytest.raises((AttributeError, TypeError)):
            u.prompt_tokens = 99  # type: ignore[misc]

    def test_negative_prompt_tokens_raises(self):
        with pytest.raises(ValueError, match="negative"):
            TokenUsage(prompt_tokens=-1, completion_tokens=5, total_tokens=4)

    def test_negative_completion_tokens_raises(self):
        with pytest.raises(ValueError, match="negative"):
            TokenUsage(prompt_tokens=5, completion_tokens=-1, total_tokens=4)

    def test_zero_tokens_allowed(self):
        u = TokenUsage(prompt_tokens=0, completion_tokens=0, total_tokens=0)
        assert u.total_tokens == 0


# ---------------------------------------------------------------------------
# GenerationRequest
# ---------------------------------------------------------------------------

class TestGenerationRequest:
    def test_creation_minimal(self):
        req = _make_request()
        assert req.temperature == 0.7
        assert req.max_tokens == 4096
        assert req.model is None

    def test_blank_system_prompt_raises(self):
        with pytest.raises(ValueError, match="system_prompt"):
            GenerationRequest(system_prompt="   ", user_prompt="valid")

    def test_blank_user_prompt_raises(self):
        with pytest.raises(ValueError, match="user_prompt"):
            GenerationRequest(system_prompt="valid", user_prompt="")

    def test_temperature_out_of_range_raises(self):
        with pytest.raises(ValueError, match="temperature"):
            _make_request(temperature=2.5)

    def test_temperature_zero_allowed(self):
        req = _make_request(temperature=0.0)
        assert req.temperature == 0.0

    def test_temperature_max_allowed(self):
        req = _make_request(temperature=2.0)
        assert req.temperature == 2.0

    def test_max_tokens_zero_raises(self):
        with pytest.raises(ValueError, match="max_tokens"):
            _make_request(max_tokens=0)

    def test_model_override(self):
        req = _make_request(model="gpt-4o")
        assert req.model == "gpt-4o"

    def test_is_frozen(self):
        req = _make_request()
        with pytest.raises((AttributeError, TypeError)):
            req.temperature = 0.1  # type: ignore[misc]


# ---------------------------------------------------------------------------
# GenerationResponse
# ---------------------------------------------------------------------------

class TestGenerationResponse:
    def test_is_complete_true(self):
        r = _make_response(finish_reason="stop")
        assert r.is_complete is True

    def test_is_complete_false(self):
        r = _make_response(finish_reason="length")
        assert r.is_complete is False

    def test_was_truncated_true(self):
        r = _make_response(finish_reason="length")
        assert r.was_truncated is True

    def test_was_truncated_false(self):
        r = _make_response(finish_reason="stop")
        assert r.was_truncated is False

    def test_content_preserved(self):
        r = _make_response(content="Hello world")
        assert r.content == "Hello world"

    def test_latency_preserved(self):
        r = _make_response(latency_ms=250.0)
        assert r.latency_ms == 250.0


# ---------------------------------------------------------------------------
# LLMUsageMetrics
# ---------------------------------------------------------------------------

class TestLLMUsageMetrics:
    def test_initial_state_is_zeros(self):
        m = LLMUsageMetrics()
        assert m.total_calls == 0
        assert m.successful_calls == 0
        assert m.failed_calls == 0
        assert m.total_tokens == 0
        assert m.total_latency_ms == 0.0

    def test_record_increments_counters(self):
        m = LLMUsageMetrics()
        r = _make_response()
        m.record(r)
        assert m.total_calls == 1
        assert m.successful_calls == 1
        assert m.failed_calls == 0
        assert m.total_tokens == r.usage.total_tokens
        assert m.total_latency_ms == r.latency_ms

    def test_record_error_increments_failed(self):
        m = LLMUsageMetrics()
        m.record_error()
        assert m.total_calls == 1
        assert m.failed_calls == 1
        assert m.successful_calls == 0

    def test_average_latency_no_calls_returns_zero(self):
        m = LLMUsageMetrics()
        assert m.average_latency_ms == 0.0

    def test_average_latency_computed(self):
        m = LLMUsageMetrics()
        m.record(_make_response(latency_ms=100.0))
        m.record(_make_response(latency_ms=200.0))
        assert m.average_latency_ms == pytest.approx(150.0)

    def test_average_tokens_no_calls_returns_zero(self):
        m = LLMUsageMetrics()
        assert m.average_tokens_per_call == 0.0

    def test_average_tokens_computed(self):
        m = LLMUsageMetrics()
        m.record(_make_response())
        assert m.average_tokens_per_call == pytest.approx(30.0)

    def test_error_rate_zero_when_no_calls(self):
        m = LLMUsageMetrics()
        assert m.error_rate == 0.0

    def test_error_rate_computed(self):
        m = LLMUsageMetrics()
        m.record(_make_response())
        m.record_error()
        assert m.error_rate == pytest.approx(0.5)

    def test_success_rate_complement_of_error_rate(self):
        m = LLMUsageMetrics()
        m.record(_make_response())
        m.record_error()
        assert m.success_rate == pytest.approx(0.5)

    def test_summary_returns_dict(self):
        m = LLMUsageMetrics()
        m.record(_make_response())
        s = m.summary()
        assert isinstance(s, dict)
        assert "total_calls" in s
        assert "average_latency_ms" in s
        assert "error_rate" in s

    def test_reset_clears_all_counters(self):
        m = LLMUsageMetrics()
        m.record(_make_response())
        m.record_error()
        m.reset()
        assert m.total_calls == 0
        assert m.total_tokens == 0
        assert m.total_latency_ms == 0.0


# ---------------------------------------------------------------------------
# LLMProvider (abstract)
# ---------------------------------------------------------------------------

class TestLLMProviderAbstract:
    def test_cannot_instantiate_directly(self):
        with pytest.raises(TypeError):
            LLMProvider()  # type: ignore[abstract]

    def test_has_expected_abstract_methods(self):
        abstract = getattr(LLMProvider, "__abstractmethods__", set())
        assert "generate" in abstract
        assert "generate_structured" in abstract
        assert "provider_name" in abstract
        assert "is_enabled" in abstract


# ---------------------------------------------------------------------------
# Exception hierarchy
# ---------------------------------------------------------------------------

class TestExceptionHierarchy:
    def test_llm_error_is_exception(self):
        e = LLMError("fail", provider="test")
        assert isinstance(e, Exception)
        assert e.provider == "test"
        assert e.message == "fail"

    def test_configuration_error_is_llm_error(self):
        e = LLMConfigurationError("disabled", provider="openai")
        assert isinstance(e, LLMError)

    def test_timeout_error_carries_timeout_seconds(self):
        e = LLMTimeoutError("slow", provider="openai", timeout_seconds=30.0)
        assert isinstance(e, LLMError)
        assert e.timeout_seconds == 30.0

    def test_rate_limit_error_carries_retry_after(self):
        e = LLMRateLimitError("limited", provider="openai", retry_after_seconds=60.0)
        assert isinstance(e, LLMError)
        assert e.retry_after_seconds == 60.0

    def test_validation_error_carries_raw_content(self):
        e = LLMValidationError(
            "bad json",
            provider="openai",
            raw_content="not json",
            schema_name="MyModel",
        )
        assert isinstance(e, LLMError)
        assert e.raw_content == "not json"
        assert e.schema_name == "MyModel"

    def test_llm_error_repr(self):
        e = LLMError("test", provider="mock")
        assert "mock" in repr(e)
        assert "test" in repr(e)

    def test_all_exceptions_carry_provider(self):
        for cls in (LLMConfigurationError, LLMTimeoutError, LLMRateLimitError, LLMValidationError):
            e = cls("msg", provider="p")
            assert e.provider == "p"


# ---------------------------------------------------------------------------
# OpenAIProvider
# ---------------------------------------------------------------------------

class TestOpenAIProvider:
    def test_provider_name(self):
        p = OpenAIProvider()
        assert p.provider_name == "openai"

    def test_disabled_by_default(self):
        p = OpenAIProvider()
        assert p.is_enabled is False

    def test_enabled_when_flag_set(self):
        p = OpenAIProvider(api_key="sk-test", enabled=True)
        assert p.is_enabled is True

    def test_generate_raises_when_disabled(self):
        p = OpenAIProvider()
        import asyncio
        with pytest.raises(LLMConfigurationError):
            asyncio.run(p.generate(_make_request()))

    def test_generate_structured_raises_when_disabled(self):
        from pydantic import BaseModel

        class Dummy(BaseModel):
            x: int

        p = OpenAIProvider()
        import asyncio
        with pytest.raises(LLMConfigurationError):
            asyncio.run(p.generate_structured(_make_request(), Dummy))

    def test_from_settings_returns_instance(self):
        p = OpenAIProvider.from_settings()
        assert isinstance(p, OpenAIProvider)

    def test_from_settings_disabled_when_no_key(self):
        # In test env, OPENAI_API_KEY is not set → disabled
        p = OpenAIProvider.from_settings()
        assert p.is_enabled is False

    @pytest.mark.asyncio
    async def test_generate_with_mocked_client_happy_path(self, monkeypatch):
        """Patch AsyncOpenAI to return a controlled response."""
        from unittest.mock import AsyncMock, MagicMock

        fake_choice = MagicMock()
        fake_choice.message.content = "Travel plan here."
        fake_choice.finish_reason = "stop"

        fake_usage = MagicMock()
        fake_usage.prompt_tokens = 5
        fake_usage.completion_tokens = 10
        fake_usage.total_tokens = 15

        fake_api_response = MagicMock()
        fake_api_response.choices = [fake_choice]
        fake_api_response.usage = fake_usage
        fake_api_response.model = "gpt-4o-mini"

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(return_value=fake_api_response)

        provider = OpenAIProvider(api_key="sk-test", enabled=True)
        provider._client = mock_client

        response = await provider.generate(_make_request())
        assert response.content == "Travel plan here."
        assert response.usage.total_tokens == 15
        assert response.is_complete is True

    @pytest.mark.asyncio
    async def test_generate_timeout_raises_llm_timeout_error(self, monkeypatch):
        """OpenAI APITimeoutError should map to LLMTimeoutError."""
        from unittest.mock import AsyncMock, MagicMock

        class FakeTimeoutError(Exception):
            pass
        FakeTimeoutError.__name__ = "APITimeoutError"
        FakeTimeoutError.__module__ = "openai"

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(side_effect=FakeTimeoutError("timeout"))

        provider = OpenAIProvider(api_key="sk-test", enabled=True)
        provider._client = mock_client

        with pytest.raises(LLMTimeoutError):
            await provider.generate(_make_request())

    @pytest.mark.asyncio
    async def test_generate_rate_limit_raises_llm_rate_limit_error(self, monkeypatch):
        """OpenAI RateLimitError should map to LLMRateLimitError."""
        from unittest.mock import AsyncMock, MagicMock

        class FakeRateLimitError(Exception):
            pass
        FakeRateLimitError.__name__ = "RateLimitError"
        FakeRateLimitError.__module__ = "openai"

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(side_effect=FakeRateLimitError("rate"))

        provider = OpenAIProvider(api_key="sk-test", enabled=True)
        provider._client = mock_client

        with pytest.raises(LLMRateLimitError):
            await provider.generate(_make_request())

    @pytest.mark.asyncio
    async def test_generate_structured_validates_response(self):
        """generate_structured should parse JSON and return a Pydantic model."""
        from unittest.mock import AsyncMock, MagicMock
        from pydantic import BaseModel

        class TripSchema(BaseModel):
            destination: str
            days: int

        fake_choice = MagicMock()
        fake_choice.message.content = '{"destination": "Goa", "days": 3}'
        fake_choice.finish_reason = "stop"
        fake_usage = MagicMock()
        fake_usage.prompt_tokens = 5
        fake_usage.completion_tokens = 10
        fake_usage.total_tokens = 15

        fake_api_response = MagicMock()
        fake_api_response.choices = [fake_choice]
        fake_api_response.usage = fake_usage
        fake_api_response.model = "gpt-4o-mini"

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(return_value=fake_api_response)

        provider = OpenAIProvider(api_key="sk-test", enabled=True)
        provider._client = mock_client

        result = await provider.generate_structured(_make_request(), TripSchema)
        assert isinstance(result, TripSchema)
        assert result.destination == "Goa"
        assert result.days == 3

    @pytest.mark.asyncio
    async def test_generate_structured_invalid_json_raises_validation_error(self):
        """Invalid JSON from provider should raise LLMValidationError."""
        from unittest.mock import AsyncMock, MagicMock
        from pydantic import BaseModel

        class TripSchema(BaseModel):
            destination: str

        fake_choice = MagicMock()
        fake_choice.message.content = "not json at all"
        fake_choice.finish_reason = "stop"
        fake_usage = MagicMock()
        fake_usage.prompt_tokens = 5
        fake_usage.completion_tokens = 5
        fake_usage.total_tokens = 10

        fake_api_response = MagicMock()
        fake_api_response.choices = [fake_choice]
        fake_api_response.usage = fake_usage
        fake_api_response.model = "gpt-4o-mini"

        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(return_value=fake_api_response)

        provider = OpenAIProvider(api_key="sk-test", enabled=True)
        provider._client = mock_client

        with pytest.raises(LLMValidationError):
            await provider.generate_structured(_make_request(), TripSchema)


# ---------------------------------------------------------------------------
# MockLLMProvider
# ---------------------------------------------------------------------------

class TestMockLLMProvider:
    def test_provider_name_is_mock(self):
        m = MockLLMProvider()
        assert m.provider_name == "mock"

    def test_is_always_enabled(self):
        m = MockLLMProvider()
        assert m.is_enabled is True

    @pytest.mark.asyncio
    async def test_generate_returns_default_when_queue_empty(self):
        m = MockLLMProvider()
        r = await m.generate(_make_request())
        assert isinstance(r, GenerationResponse)
        assert r.content  # non-empty

    @pytest.mark.asyncio
    async def test_generate_returns_queued_response(self):
        m = MockLLMProvider()
        m.add_response("custom response")
        r = await m.generate(_make_request())
        assert r.content == "custom response"

    @pytest.mark.asyncio
    async def test_generate_consumes_queue_fifo(self):
        m = MockLLMProvider()
        m.add_responses(["first", "second", "third"])
        r1 = await m.generate(_make_request())
        r2 = await m.generate(_make_request())
        r3 = await m.generate(_make_request())
        assert r1.content == "first"
        assert r2.content == "second"
        assert r3.content == "third"

    @pytest.mark.asyncio
    async def test_generate_records_request_history(self):
        m = MockLLMProvider()
        req = _make_request()
        await m.generate(req)
        assert m.call_count == 1
        assert m.last_request is req

    @pytest.mark.asyncio
    async def test_set_next_error_raises_once(self):
        m = MockLLMProvider()
        m.set_next_error(LLMTimeoutError("timeout", provider="mock"))
        with pytest.raises(LLMTimeoutError):
            await m.generate(_make_request())
        # Second call succeeds
        r = await m.generate(_make_request())
        assert isinstance(r, GenerationResponse)

    def test_queued_response_count(self):
        m = MockLLMProvider()
        m.add_responses(["a", "b"])
        assert m.queued_response_count == 2

    @pytest.mark.asyncio
    async def test_clear_responses_drains_queue(self):
        m = MockLLMProvider()
        m.add_responses(["a", "b"])
        m.clear_responses()
        r = await m.generate(_make_request())
        assert r.content  # falls back to default

    def test_reset_clears_everything(self):
        m = MockLLMProvider()
        m.add_response("x")
        m.set_next_error(LLMError("err", provider="mock"))
        m.reset()
        assert m.call_count == 0
        assert m.queued_response_count == 0
        assert m._next_error is None

    @pytest.mark.asyncio
    async def test_generate_structured_validates_queued_json(self):
        from pydantic import BaseModel

        class MySchema(BaseModel):
            key: str

        m = MockLLMProvider()
        m.add_response('{"key": "value"}')
        result = await m.generate_structured(_make_request(), MySchema)
        assert isinstance(result, MySchema)
        assert result.key == "value"

    @pytest.mark.asyncio
    async def test_generate_structured_bad_json_raises(self):
        from pydantic import BaseModel

        class MySchema(BaseModel):
            key: str

        m = MockLLMProvider(default_response="not valid json for schema")
        m.clear_responses()
        with pytest.raises(LLMValidationError):
            await m.generate_structured(_make_request(), MySchema)

    @pytest.mark.asyncio
    async def test_generate_response_has_token_usage(self):
        m = MockLLMProvider()
        r = await m.generate(_make_request())
        assert r.usage.total_tokens >= 0

    @pytest.mark.asyncio
    async def test_generate_finish_reason_is_stop(self):
        m = MockLLMProvider()
        r = await m.generate(_make_request())
        assert r.finish_reason == "stop"

    def test_requests_property_returns_copy(self):
        m = MockLLMProvider()
        reqs = m.requests
        assert isinstance(reqs, list)

    @pytest.mark.asyncio
    async def test_last_request_none_before_any_call(self):
        m = MockLLMProvider()
        assert m.last_request is None

    @pytest.mark.asyncio
    async def test_preloaded_responses_constructor(self):
        m = MockLLMProvider(responses=["hello"])
        r = await m.generate(_make_request())
        assert r.content == "hello"
