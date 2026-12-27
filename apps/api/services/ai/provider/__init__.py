"""
LLM provider abstractions — Phase 6A.

Exports the abstract base, all data types, custom exceptions,
and the LLMUsageMetrics aggregator.
"""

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

__all__ = [
    "LLMProvider",
    "GenerationRequest",
    "GenerationResponse",
    "TokenUsage",
    "LLMUsageMetrics",
    "LLMError",
    "LLMConfigurationError",
    "LLMTimeoutError",
    "LLMRateLimitError",
    "LLMValidationError",
    "OpenAIProvider",
    "MockLLMProvider",
]
