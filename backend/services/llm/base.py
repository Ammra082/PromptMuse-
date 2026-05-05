"""
Abstract base class for all LLM providers.
New providers (OpenAI, HuggingFace, etc.) must implement this interface.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LLMResponse:
    """Standardized response returned by every LLM provider."""
    content: str
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    raw: Optional[dict] = field(default=None, repr=False)


@dataclass
class LLMParams:
    """Parameters that control LLM generation."""
    model: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 1024
    top_p: float = 1.0
    system_prompt: Optional[str] = None


class BaseLLMProvider(ABC):
    """
    Provider-agnostic interface for LLM calls.
    All implementations must override `complete`.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable provider name, e.g. 'groq'."""

    @property
    @abstractmethod
    def default_model(self) -> str:
        """Default model identifier for this provider."""

    @abstractmethod
    def complete(self, prompt: str, params: LLMParams) -> LLMResponse:
        """
        Send `prompt` to the LLM and return a standardized LLMResponse.

        Args:
            prompt: The user prompt text.
            params: Generation parameters.

        Returns:
            LLMResponse with content, token counts, and latency.
        """

    def validate(self) -> bool:
        """Optional: validate that credentials are present. Returns True if OK."""
        return True
