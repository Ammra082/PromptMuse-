"""
LLM Provider Factory.
Returns the appropriate provider based on the LLM_PROVIDER env variable.
Adding a new provider: implement BaseLLMProvider and add an entry here.
"""
from functools import lru_cache
from backend.services.llm.base import BaseLLMProvider
from backend.config import settings


@lru_cache(maxsize=1)
def get_provider() -> BaseLLMProvider:
    """
    Return a cached LLM provider instance.
    Reads LLM_PROVIDER from settings (default: 'groq').
    """
    provider_name = settings.llm_provider.lower()

    if provider_name == "groq":
        from backend.services.llm.groq_provider import GroqProvider
        return GroqProvider()

    # Stub for future providers
    elif provider_name == "openai":
        raise NotImplementedError("OpenAI provider not yet implemented. Set LLM_PROVIDER=groq.")
    elif provider_name == "huggingface":
        raise NotImplementedError("HuggingFace provider not yet implemented. Set LLM_PROVIDER=groq.")
    else:
        raise ValueError(f"Unknown LLM provider: '{provider_name}'. Supported: groq")
