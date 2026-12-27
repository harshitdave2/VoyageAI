"""
OpenAI LLM provider — Phase 6A.

Uses the openai.AsyncOpenAI client.

DISABLED BY DEFAULT. The provider will raise LLMConfigurationError on any
generate call unless explicitly enabled. This ensures that:
  - Tests never make real API calls accidentally.
  - CI/CD pipelines without OPENAI_API_KEY still pass.

To enable:
    provider = OpenAIProvider(api_key="sk-...", enabled=True)

Or via config (when settings.openai_api_key is set):
    provider = OpenAIProvider.from_settings()

Implementation strategy for generate_structured:
  Uses JSON mode — the system prompt instructs the model to respond in JSON,
  then StructuredResponseValidator parses and validates the content.
  This avoids binding to OpenAI's `response_format` parameter which requires
  specific model versions.
"""

from __future__ import annotations

import time
from typing import Any, TypeVar

import structlog

from services.ai.provider.base import (
    GenerationRequest,
    GenerationResponse,
    LLMConfigurationError,
    LLMError,
    LLMProvider,
    LLMRateLimitError,
    LLMTimeoutError,
    LLMValidationError,
    TokenUsage,
)

logger = structlog.get_logger(__name__)

T = TypeVar("T")

_JSON_INSTRUCTION = (
    "\n\nIMPORTANT: Respond ONLY with valid JSON. "
    "Do not include any explanation or markdown formatting. "
    "The JSON must conform exactly to the requested schema."
)


class OpenAIProvider(LLMProvider):
    """
    LLM provider backed by the OpenAI chat completions API.

    Parameters
    ----------
    api_key : str | None
        OpenAI API key. Required when enabled=True.
    model : str
        Default model to use when GenerationRequest.model is None.
    timeout_seconds : float
        Per-request timeout.
    max_retries : int
        Number of times to retry on transient errors.
    enabled : bool
        Must be True for generate() to make real API calls.
        Default is False to prevent accidental calls in tests.
    """

    _PROVIDER_NAME = "openai"

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gpt-4o-mini",
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
        enabled: bool = False,
    ) -> None:
        self._api_key = api_key or ""
        self._model = model
        self._timeout_seconds = timeout_seconds
        self._max_retries = max_retries
        self._enabled = enabled
        self._client: Any | None = None  # lazy-init on first call

    @classmethod
    def from_settings(cls) -> "OpenAIProvider":
        """
        Build an OpenAIProvider from the application settings.

        The provider is enabled only if settings.openai_api_key is non-empty.
        """
        from config import settings

        has_key = bool(getattr(settings, "openai_api_key", ""))
        return cls(
            api_key=getattr(settings, "openai_api_key", ""),
            model=getattr(settings, "openai_model", "gpt-4o-mini"),
            timeout_seconds=getattr(settings, "openai_timeout_seconds", 30.0),
            max_retries=getattr(settings, "openai_max_retries", 3),
            enabled=has_key,
        )

    @property
    def provider_name(self) -> str:
        return self._PROVIDER_NAME

    @property
    def is_enabled(self) -> bool:
        return self._enabled

    @property
    def model(self) -> str:
        return self._model

    # ------------------------------------------------------------------
    # Core methods
    # ------------------------------------------------------------------

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """
        Generate a free-text completion using the OpenAI chat API.

        Raises
        ------
        LLMConfigurationError
            Provider is disabled or API key is missing.
        LLMTimeoutError
            API request exceeded timeout_seconds.
        LLMRateLimitError
            OpenAI rate-limit hit (429 / quota exceeded).
        LLMError
            Any other API-level error.
        """
        self._check_enabled()
        client = self._get_client()
        model = request.model or self._model
        t0 = time.monotonic()

        try:
            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": request.system_prompt},
                    {"role": "user", "content": request.user_prompt},
                ],
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                timeout=self._timeout_seconds,
            )
        except Exception as exc:
            return self._handle_exception(exc, model)

        latency_ms = (time.monotonic() - t0) * 1000
        return self._build_response(response, model, latency_ms)

    async def generate_structured(
        self,
        request: GenerationRequest,
        schema: type[T],
    ) -> T:
        """
        Generate a structured completion and validate against `schema`.

        Appends a JSON-only instruction to the user prompt, calls the API,
        then validates the response with StructuredResponseValidator.
        """
        from services.ai.validation.validator import StructuredResponseValidator

        json_request = GenerationRequest(
            system_prompt=request.system_prompt,
            user_prompt=request.user_prompt + _JSON_INSTRUCTION,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            model=request.model,
        )
        response = await self.generate(json_request)
        validator = StructuredResponseValidator()
        try:
            return validator.validate(response.content, schema)
        except Exception as exc:
            raise LLMValidationError(
                f"Failed to validate response against {schema.__name__}: {exc}",
                provider=self._PROVIDER_NAME,
                raw_content=response.content,
                schema_name=schema.__name__,
            ) from exc

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _check_enabled(self) -> None:
        if not self._enabled:
            raise LLMConfigurationError(
                "OpenAIProvider is disabled. "
                "Instantiate with enabled=True and a valid api_key, "
                "or use OpenAIProvider.from_settings() when OPENAI_API_KEY is set.",
                provider=self._PROVIDER_NAME,
            )
        if not self._api_key:
            raise LLMConfigurationError(
                "OpenAIProvider has no API key configured.",
                provider=self._PROVIDER_NAME,
            )

    def _get_client(self) -> Any:
        """Lazily initialize the AsyncOpenAI client."""
        if self._client is None:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(
                    api_key=self._api_key,
                    timeout=self._timeout_seconds,
                    max_retries=self._max_retries,
                )
            except ImportError as exc:
                raise LLMConfigurationError(
                    "openai package is not installed. Run: pip install openai",
                    provider=self._PROVIDER_NAME,
                ) from exc
        return self._client

    def _build_response(
        self,
        response: Any,
        model: str,
        latency_ms: float,
    ) -> GenerationResponse:
        """Convert an OpenAI API response object to GenerationResponse."""
        choice = response.choices[0]
        usage = response.usage

        return GenerationResponse(
            content=choice.message.content or "",
            model=response.model or model,
            usage=TokenUsage(
                prompt_tokens=usage.prompt_tokens if usage else 0,
                completion_tokens=usage.completion_tokens if usage else 0,
                total_tokens=usage.total_tokens if usage else 0,
            ),
            finish_reason=choice.finish_reason or "unknown",
            latency_ms=latency_ms,
        )

    def _handle_exception(self, exc: Exception, model: str) -> GenerationResponse:
        """
        Map OpenAI SDK exceptions to our LLM exception hierarchy.

        Re-raises as the appropriate LLMError subclass.
        """
        exc_type = type(exc).__name__
        exc_module = getattr(type(exc), "__module__", "")

        if "openai" in exc_module:
            if "Timeout" in exc_type or "APITimeout" in exc_type:
                raise LLMTimeoutError(
                    f"OpenAI request timed out after {self._timeout_seconds}s.",
                    provider=self._PROVIDER_NAME,
                    timeout_seconds=self._timeout_seconds,
                ) from exc
            if "RateLimit" in exc_type:
                raise LLMRateLimitError(
                    "OpenAI rate limit exceeded.",
                    provider=self._PROVIDER_NAME,
                ) from exc
            raise LLMError(
                f"OpenAI API error ({exc_type}): {exc}",
                provider=self._PROVIDER_NAME,
            ) from exc

        raise LLMError(
            f"Unexpected error during OpenAI call: {exc}",
            provider=self._PROVIDER_NAME,
        ) from exc
