"""
MockLLMProvider — Phase 6A.

A fully controllable, synchronous-compatible test double for LLMProvider.

Usage — basic::

    mock = MockLLMProvider()
    mock.add_response('{"destination": "Goa", "feasible": true}')
    response = await mock.generate(request)
    assert mock.call_count == 1

Usage — structured::

    mock = MockLLMProvider()
    mock.add_response('{"destination": "Goa", "feasible": true}')
    result = await mock.generate_structured(request, MySchema)
    assert isinstance(result, MySchema)

Usage — failure simulation::

    mock = MockLLMProvider()
    mock.set_next_error(LLMTimeoutError("timeout", provider="mock"))
    with pytest.raises(LLMTimeoutError):
        await mock.generate(request)

The mock is always enabled and never makes network calls.
"""

from __future__ import annotations

import time
from typing import TypeVar

from services.ai.provider.base import (
    GenerationRequest,
    GenerationResponse,
    LLMConfigurationError,
    LLMError,
    LLMProvider,
    TokenUsage,
)

T = TypeVar("T")

# Sentinel response used when the response queue is empty.
_DEFAULT_RESPONSE = '{"mock": true, "message": "MockLLMProvider default response"}'


class MockLLMProvider(LLMProvider):
    """
    In-memory LLM provider for unit and integration tests.

    The mock maintains:
      * A FIFO queue of response strings (add_response / add_responses).
      * An optional "next error" that is raised once and then cleared.
      * A full request history accessible via .requests.

    When the response queue is empty, the mock returns a default JSON string.
    """

    _PROVIDER_NAME = "mock"

    def __init__(
        self,
        responses: list[str] | None = None,
        *,
        default_response: str = _DEFAULT_RESPONSE,
        simulated_latency_ms: float = 5.0,
    ) -> None:
        """
        Parameters
        ----------
        responses
            Optional pre-loaded list of response strings (FIFO).
        default_response
            Returned when the response queue is exhausted.
        simulated_latency_ms
            Latency reported in GenerationResponse.latency_ms.
        """
        self._response_queue: list[str] = list(responses or [])
        self._default_response = default_response
        self._simulated_latency_ms = simulated_latency_ms
        self._requests: list[GenerationRequest] = []
        self._next_error: Exception | None = None

    # ------------------------------------------------------------------
    # LLMProvider interface
    # ------------------------------------------------------------------

    @property
    def provider_name(self) -> str:
        return self._PROVIDER_NAME

    @property
    def is_enabled(self) -> bool:
        """MockLLMProvider is always enabled."""
        return True

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """
        Return the next canned response from the queue.

        If set_next_error() was called, that error is raised and cleared.
        If the queue is empty, the default response is returned.
        """
        self._requests.append(request)
        self._maybe_raise()

        content = (
            self._response_queue.pop(0)
            if self._response_queue
            else self._default_response
        )

        return GenerationResponse(
            content=content,
            model=f"mock/{self._PROVIDER_NAME}",
            usage=TokenUsage(
                prompt_tokens=len(request.system_prompt.split()) + len(request.user_prompt.split()),
                completion_tokens=len(content.split()),
                total_tokens=len(request.system_prompt.split()) + len(request.user_prompt.split()) + len(content.split()),
            ),
            finish_reason="stop",
            latency_ms=self._simulated_latency_ms,
        )

    async def generate_structured(
        self,
        request: GenerationRequest,
        schema: type[T],
    ) -> T:
        """
        Return the next canned response, parsed and validated against `schema`.

        Raises LLMValidationError if the canned response cannot be validated.
        """
        from services.ai.provider.base import LLMValidationError
        from services.ai.validation.validator import StructuredResponseValidator

        response = await self.generate(request)
        validator = StructuredResponseValidator()
        try:
            return validator.validate(response.content, schema)
        except Exception as exc:
            raise LLMValidationError(
                f"MockLLMProvider: failed to validate response against {schema.__name__}: {exc}",
                provider=self._PROVIDER_NAME,
                raw_content=response.content,
                schema_name=schema.__name__,
            ) from exc

    # ------------------------------------------------------------------
    # Test control API
    # ------------------------------------------------------------------

    def add_response(self, response: str) -> None:
        """Enqueue a single response string."""
        self._response_queue.append(response)

    def add_responses(self, responses: list[str]) -> None:
        """Enqueue multiple response strings."""
        self._response_queue.extend(responses)

    def set_next_error(self, error: Exception) -> None:
        """
        Cause the next generate() call to raise `error`.

        The error is consumed after one call; subsequent calls proceed normally.
        """
        self._next_error = error

    def clear_responses(self) -> None:
        """Drain the response queue."""
        self._response_queue.clear()

    def clear_history(self) -> None:
        """Clear the request history."""
        self._requests.clear()

    def reset(self) -> None:
        """Full reset: clear queue, history, and pending error."""
        self._response_queue.clear()
        self._requests.clear()
        self._next_error = None

    # ------------------------------------------------------------------
    # Inspection
    # ------------------------------------------------------------------

    @property
    def call_count(self) -> int:
        """Total number of generate() calls made."""
        return len(self._requests)

    @property
    def requests(self) -> list[GenerationRequest]:
        """Ordered list of all GenerationRequests received."""
        return list(self._requests)

    @property
    def last_request(self) -> GenerationRequest | None:
        """The most recent GenerationRequest, or None if no calls made."""
        return self._requests[-1] if self._requests else None

    @property
    def queued_response_count(self) -> int:
        """Number of responses remaining in the queue."""
        return len(self._response_queue)

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    def _maybe_raise(self) -> None:
        """If a pending error is set, raise and clear it."""
        if self._next_error is not None:
            err = self._next_error
            self._next_error = None
            raise err
