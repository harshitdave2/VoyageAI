"""
LLM Provider abstract base — Phase 6A.

Defines:
  TokenUsage         — per-call token accounting
  GenerationRequest  — typed input for every LLM call
  GenerationResponse — typed output from every LLM call
  LLMUsageMetrics    — aggregated metrics across many calls
  LLMProvider        — abstract base class all providers must implement

  Exception hierarchy:
    LLMError
    ├── LLMConfigurationError   — provider misconfigured / disabled
    ├── LLMTimeoutError         — request timed out
    ├── LLMRateLimitError       — quota exceeded
    └── LLMValidationError      — structured output parsing failed

Design notes:
  * All providers are async-first.
  * `generate_structured` accepts *any* Pydantic model class T and returns T.
  * Providers that are disabled must raise LLMConfigurationError immediately
    rather than making a network call.
  * LLMUsageMetrics is deliberately mutable (use .record() to accumulate stats).
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Generic, TypeVar

T = TypeVar("T")


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TokenUsage:
    """
    Token accounting for a single LLM call.

    All counts are as reported by the provider. For providers that don't
    expose per-call token counts, use 0 for all fields.
    """
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int

    def __post_init__(self) -> None:
        if self.prompt_tokens < 0 or self.completion_tokens < 0:
            raise ValueError("Token counts cannot be negative.")


@dataclass(frozen=True)
class GenerationRequest:
    """
    Typed input for a single LLM call.

    system_prompt — the system/context message (set the AI's behaviour)
    user_prompt   — the task-specific user message (the actual prompt)
    temperature   — sampling temperature [0.0, 2.0]; 0 = deterministic
    max_tokens    — maximum tokens in the completion
    model         — override the provider default; None = use config default
    """
    system_prompt: str
    user_prompt: str
    temperature: float = 0.7
    max_tokens: int = 4096
    model: str | None = None

    def __post_init__(self) -> None:
        if not self.system_prompt.strip():
            raise ValueError("system_prompt cannot be blank.")
        if not self.user_prompt.strip():
            raise ValueError("user_prompt cannot be blank.")
        if not 0.0 <= self.temperature <= 2.0:
            raise ValueError(f"temperature must be in [0.0, 2.0]; got {self.temperature}.")
        if self.max_tokens < 1:
            raise ValueError(f"max_tokens must be ≥ 1; got {self.max_tokens}.")


@dataclass
class GenerationResponse:
    """
    Typed output from a single LLM call.

    content       — raw text content of the completion
    model         — model identifier as reported by the provider
    usage         — token accounting
    finish_reason — "stop" | "length" | "content_filter" | "error" | provider-specific
    latency_ms    — wall-clock time for the entire API call in milliseconds
    """
    content: str
    model: str
    usage: TokenUsage
    finish_reason: str
    latency_ms: float

    @property
    def is_complete(self) -> bool:
        """True if the model stopped naturally (not cut off by token limit)."""
        return self.finish_reason == "stop"

    @property
    def was_truncated(self) -> bool:
        """True if completion was cut off by max_tokens."""
        return self.finish_reason == "length"


# ---------------------------------------------------------------------------
# Usage metrics aggregator
# ---------------------------------------------------------------------------

@dataclass
class LLMUsageMetrics:
    """
    Aggregated metrics across multiple LLM calls.

    Usage:
        metrics = LLMUsageMetrics()
        response = await provider.generate(request)
        metrics.record(response)
        print(metrics.average_latency_ms)

    Thread-safety: NOT thread-safe. Use per-request or per-session instances.
    """
    total_calls: int = field(default=0)
    successful_calls: int = field(default=0)
    failed_calls: int = field(default=0)
    total_prompt_tokens: int = field(default=0)
    total_completion_tokens: int = field(default=0)
    total_tokens: int = field(default=0)
    total_latency_ms: float = field(default=0.0)

    def record(self, response: GenerationResponse) -> None:
        """Record a successful generation response."""
        self.total_calls += 1
        self.successful_calls += 1
        self.total_prompt_tokens += response.usage.prompt_tokens
        self.total_completion_tokens += response.usage.completion_tokens
        self.total_tokens += response.usage.total_tokens
        self.total_latency_ms += response.latency_ms

    def record_error(self) -> None:
        """Record a failed generation attempt."""
        self.total_calls += 1
        self.failed_calls += 1

    def reset(self) -> None:
        """Reset all counters to zero."""
        self.total_calls = 0
        self.successful_calls = 0
        self.failed_calls = 0
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0
        self.total_tokens = 0
        self.total_latency_ms = 0.0

    @property
    def average_latency_ms(self) -> float:
        """Mean latency per successful call. Returns 0.0 if no calls recorded."""
        if self.successful_calls == 0:
            return 0.0
        return self.total_latency_ms / self.successful_calls

    @property
    def average_tokens_per_call(self) -> float:
        """Mean total tokens per successful call."""
        if self.successful_calls == 0:
            return 0.0
        return self.total_tokens / self.successful_calls

    @property
    def error_rate(self) -> float:
        """Fraction of calls that failed [0.0, 1.0]."""
        if self.total_calls == 0:
            return 0.0
        return self.failed_calls / self.total_calls

    @property
    def success_rate(self) -> float:
        """Fraction of calls that succeeded [0.0, 1.0]."""
        return 1.0 - self.error_rate

    def summary(self) -> dict:
        """Return a flat dict suitable for structured logging."""
        return {
            "total_calls": self.total_calls,
            "successful_calls": self.successful_calls,
            "failed_calls": self.failed_calls,
            "total_tokens": self.total_tokens,
            "average_latency_ms": round(self.average_latency_ms, 2),
            "average_tokens_per_call": round(self.average_tokens_per_call, 2),
            "error_rate": round(self.error_rate, 4),
        }


# ---------------------------------------------------------------------------
# Exception hierarchy
# ---------------------------------------------------------------------------

class LLMError(Exception):
    """Base class for all LLM provider errors."""

    def __init__(self, message: str, *, provider: str = "unknown") -> None:
        super().__init__(message)
        self.provider = provider
        self.message = message

    def __repr__(self) -> str:
        return f"{type(self).__name__}(provider={self.provider!r}, message={self.message!r})"


class LLMConfigurationError(LLMError):
    """
    Provider is misconfigured or explicitly disabled.

    Raised when:
      - The provider's `is_enabled` property returns False.
      - A required API key is missing or empty.
      - An unsupported model is requested.
    """


class LLMTimeoutError(LLMError):
    """
    The LLM API call timed out.

    `timeout_seconds` records the configured timeout that was exceeded.
    """

    def __init__(
        self,
        message: str,
        *,
        provider: str = "unknown",
        timeout_seconds: float | None = None,
    ) -> None:
        super().__init__(message, provider=provider)
        self.timeout_seconds = timeout_seconds


class LLMRateLimitError(LLMError):
    """
    The provider's rate limit was exceeded.

    `retry_after_seconds` is the provider-reported wait time, if available.
    """

    def __init__(
        self,
        message: str,
        *,
        provider: str = "unknown",
        retry_after_seconds: float | None = None,
    ) -> None:
        super().__init__(message, provider=provider)
        self.retry_after_seconds = retry_after_seconds


class LLMValidationError(LLMError):
    """
    The LLM's response could not be parsed or validated against the expected schema.

    `raw_content` is the raw string that failed validation.
    `schema_name` is the Pydantic class name that was expected.
    """

    def __init__(
        self,
        message: str,
        *,
        provider: str = "unknown",
        raw_content: str | None = None,
        schema_name: str | None = None,
    ) -> None:
        super().__init__(message, provider=provider)
        self.raw_content = raw_content
        self.schema_name = schema_name


# ---------------------------------------------------------------------------
# Abstract base provider
# ---------------------------------------------------------------------------

class LLMProvider(ABC):
    """
    Abstract base class for all LLM providers.

    Concrete implementations:
      OpenAIProvider  — calls the OpenAI chat completions API
      MockLLMProvider — returns canned responses for testing

    Contract:
      * generate() must be awaitable.
      * generate_structured() must validate the response against `schema`
        and raise LLMValidationError if validation fails.
      * If is_enabled returns False, both methods must raise
        LLMConfigurationError immediately (no network calls).
    """

    @abstractmethod
    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """
        Generate a free-text completion.

        Args:
            request: Typed generation parameters.

        Returns:
            GenerationResponse with validated content.

        Raises:
            LLMConfigurationError: Provider is disabled or misconfigured.
            LLMTimeoutError: Request timed out.
            LLMRateLimitError: Rate limit exceeded.
            LLMError: Any other provider-level error.
        """

    @abstractmethod
    async def generate_structured(
        self,
        request: GenerationRequest,
        schema: type[T],
    ) -> T:
        """
        Generate a structured completion and validate it against `schema`.

        The implementation MUST:
          1. Append JSON-output instructions to the user prompt.
          2. Call the LLM API.
          3. Extract and parse JSON from the response.
          4. Validate the parsed dict against `schema` using Pydantic.
          5. Return the validated model instance.

        Args:
            request: Typed generation parameters.
            schema:  Pydantic model class to validate the response against.

        Returns:
            An instance of `schema`.

        Raises:
            LLMValidationError: Response could not be parsed or validated.
            LLMConfigurationError: Provider is disabled or misconfigured.
            LLMTimeoutError: Request timed out.
            LLMRateLimitError: Rate limit exceeded.
        """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable provider identifier (e.g., "openai", "mock")."""

    @property
    @abstractmethod
    def is_enabled(self) -> bool:
        """
        Whether the provider is active and will make real API calls.

        False for MockLLMProvider and for OpenAIProvider when no API key
        is configured or when explicitly disabled.
        """
