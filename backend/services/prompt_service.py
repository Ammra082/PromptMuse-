"""
Prompt Service — orchestrates LLM calls, DB persistence, and response building.
"""
from datetime import datetime
from sqlalchemy.orm import Session

from backend.services.llm.factory import get_provider
from backend.services.llm.base import LLMParams
from backend.database.models import Experiment, ExperimentOutput
from backend.schemas.prompt import PromptRunRequest, PromptRunResponse


class PromptService:
    """Core service for running prompts against the configured LLM provider."""

    def run(self, request: PromptRunRequest, db: Session) -> PromptRunResponse:
        provider = get_provider()
        params = LLMParams(
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            top_p=request.top_p,
        )

        llm_response = provider.complete(request.prompt, params)

        experiment_id = None
        if request.save:
            experiment = Experiment(
                prompt_text=request.prompt,
                model=llm_response.model,
                provider=llm_response.provider,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                top_p=request.top_p,
                task_type=request.task_type,
            )
            db.add(experiment)
            db.flush()

            output = ExperimentOutput(
                experiment_id=experiment.id,
                output_text=llm_response.content,
                latency_ms=llm_response.latency_ms,
                prompt_tokens=llm_response.prompt_tokens,
                completion_tokens=llm_response.completion_tokens,
                total_tokens=llm_response.total_tokens,
            )
            db.add(output)
            db.commit()
            experiment_id = experiment.id

        return PromptRunResponse(
            experiment_id=experiment_id,
            prompt=request.prompt,
            output=llm_response.content,
            model=llm_response.model,
            provider=llm_response.provider,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            latency_ms=llm_response.latency_ms,
            prompt_tokens=llm_response.prompt_tokens,
            completion_tokens=llm_response.completion_tokens,
            total_tokens=llm_response.total_tokens,
            created_at=datetime.utcnow().isoformat(),
        )


prompt_service = PromptService()
