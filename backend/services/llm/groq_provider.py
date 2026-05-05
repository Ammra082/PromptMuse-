"""
Groq LLM Provider implementation.
Uses the official `groq` Python SDK.
"""
import time
from groq import Groq

from backend.services.llm.base import BaseLLMProvider, LLMParams, LLMResponse
from backend.config import settings


class GroqProvider(BaseLLMProvider):
    """Groq provider — fast inference via Groq Cloud."""

    def __init__(self):
        self._client = Groq(api_key=settings.groq_api_key)

    @property
    def provider_name(self) -> str:
        return "groq"

    @property
    def default_model(self) -> str:
        return settings.groq_model

    def validate(self) -> bool:
        return bool(settings.groq_api_key)

    def complete(self, prompt: str, params: LLMParams) -> LLMResponse:
        model = params.model or self.default_model

        messages = []
        if params.system_prompt:
            messages.append({"role": "system", "content": params.system_prompt})
        messages.append({"role": "user", "content": prompt})

        start = time.time()
        response = self._client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=params.temperature,
            max_tokens=params.max_tokens,
            top_p=params.top_p,
        )
        latency_ms = (time.time() - start) * 1000

        usage = response.usage
        return LLMResponse(
            content=response.choices[0].message.content or "",
            model=model,
            provider=self.provider_name,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            total_tokens=usage.total_tokens if usage else 0,
            latency_ms=round(latency_ms, 2),
            raw=response.model_dump() if hasattr(response, "model_dump") else None,
        )
