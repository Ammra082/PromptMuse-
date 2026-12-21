"""
Task-Aware Evaluation Service — Scores LLM outputs based on optimization targets.
"""
from backend.services.llm.factory import get_provider
from backend.services.llm.base import LLMParams
import json

TASK_WEIGHTS = {
    "summarization": {"relevance": 1.2, "clarity": 1.0, "format_adherence": 0.8, "hallucination_risk": 1.5, "completeness": 1.0},
    "extraction": {"relevance": 1.0, "clarity": 0.8, "format_adherence": 1.5, "hallucination_risk": 1.0, "completeness": 1.5},
    "classification": {"relevance": 1.5, "clarity": 1.0, "format_adherence": 1.2, "hallucination_risk": 1.0, "completeness": 0.5},
    "question_answering": {"relevance": 1.5, "clarity": 1.2, "format_adherence": 0.5, "hallucination_risk": 1.5, "completeness": 1.0},
    "custom": {"relevance": 1.0, "clarity": 1.0, "format_adherence": 1.0, "hallucination_risk": 1.0, "completeness": 1.0},
}


class EvaluationService:

    def evaluate(self, prompt: str, output: str, task_type: str, latency_ms: float, total_tokens: int) -> dict | None:
        """Evaluate prompt output and calculate task-weighted score."""

        system_prompt = (
            "You are an expert AI evaluator. Grade the LLM output based on the provided prompt.\n"
            "Evaluate on the following dimensions (0.0 to 10.0 scale):\n"
            "- relevance: Does the output directly address the prompt?\n"
            "- clarity: Is the output easy to understand?\n"
            "- structure: Is the output well-organized?\n"
            "- format_adherence: Did the output follow specific formatting constraints?\n"
            "- completeness: Does the output contain all requested elements?\n"
            "- hallucination_risk: Estimate the likelihood of fabricated info (10 = high risk, 0 = safe).\n\n"
            "Return ONLY a valid JSON object with the exact keys: "
            "relevance, clarity, structure, format_adherence, completeness, hallucination_risk, explanation."
        )

        user_message = f"Prompt:\n{prompt}\n\nOutput:\n{output}\n\nProvide the JSON evaluation:"

        params = LLMParams(
            temperature=0.0,
            max_tokens=1024,
            system_prompt=system_prompt,
        )

        try:
            response = get_provider().complete(user_message, params)
            content = response.content.strip()

            if content.startswith("```json"):
                content = content[7:-3].strip()
            elif content.startswith("```"):
                content = content[3:-3].strip()

            scores = json.loads(content)
            fields = ("relevance", "clarity", "structure", "format_adherence",
                      "completeness", "hallucination_risk")
            if not isinstance(scores, dict) or not all(
                type(scores.get(key)) in (float, int) and 0 <= scores[key] <= 10
                for key in fields
            ) or not isinstance(scores.get("explanation"), str):
                return None
        except Exception:
            # A failed judge has no score and must never participate in ranking.
            return None

        # Calculate cost/latency efficiency (dummy logic for scoring 0-10)
        # Assuming 2000 tokens is a 5/10, 4000 is 0/10, etc.
        cost_eff = max(0.0, 10.0 - (total_tokens / 500))
        lat_eff = max(0.0, 10.0 - (latency_ms / 1000))

        scores["cost_efficiency"] = cost_eff
        scores["latency_efficiency"] = lat_eff

        # Task-weighted score calculation
        weights = TASK_WEIGHTS.get(task_type.lower(), TASK_WEIGHTS["custom"])

        weighted_sum = (
            scores.get("relevance", 5.0) * weights.get("relevance", 1.0) +
            scores.get("clarity", 5.0) * weights.get("clarity", 1.0) +
            scores.get("format_adherence", 5.0) * weights.get("format_adherence", 1.0) +
            scores.get("completeness", 5.0) * weights.get("completeness", 1.0) +
            (10.0 - scores.get("hallucination_risk", 5.0)) * weights.get("hallucination_risk", 1.0) # invert hallucination
        )
        total_weights = sum(weights.values())
        task_weighted_score = weighted_sum / total_weights if total_weights > 0 else 5.0

        scores["task_weighted_score"] = task_weighted_score

        return scores

evaluation_service = EvaluationService()
