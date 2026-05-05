"""
Ranking Service — Determines the best prompt variant based on evaluation scores.
"""
from backend.services.llm.factory import get_provider
from backend.services.llm.base import LLMParams
import json

class RankingService:

    def rank_and_explain(self, evaluations: list, initial_prompt: str, task_type: str) -> dict:
        """
        Ranks the evaluations and uses the LLM to explain the winning choice.
        evaluations: list of dicts containing {'variant_id': int, 'strategy': str, 'prompt': str, 'scores': dict, 'output': str}
        """
        if not evaluations:
            return {}

        # Sort variants by task_weighted_score descending
        sorted_evals = sorted(evaluations, key=lambda x: x['scores'].get('task_weighted_score', 0.0), reverse=True)
        winner = sorted_evals[0]

        # Prepare summary for the LLM to write the reasoning
        summary_text = f"Task: {task_type}\nInitial Prompt: {initial_prompt}\n\n"
        summary_text += f"Winning Variant ({winner['strategy']}):\n{winner['prompt']}\n\n"
        summary_text += "Scores for all variants:\n"
        for ev in sorted_evals:
            summary_text += f"- Variant ID {ev['variant_id']} ({ev['strategy']}): {ev['scores'].get('task_weighted_score', 0.0):.2f}\n"

        provider = get_provider()
        system_prompt = (
            "You are an expert Prompt Engineer analyzing an A/B test of multiple prompt variants. "
            "You will be given the winning prompt variant and the score distribution of all variants. "
            "Write a brief (2-3 sentences) explanation of WHY the winning prompt likely performed the best "
            "based on its strategy and structure compared to the original prompt."
        )

        params = LLMParams(
            temperature=0.4,
            max_tokens=300,
            system_prompt=system_prompt,
        )

        try:
            response = provider.complete(summary_text, params)
            reasoning = response.content.strip()
        except Exception as e:
            print(f"Ranking reasoning error: {e}")
            reasoning = "The winning prompt scored highest across the task-weighted evaluation dimensions."

        ranking_data = [{"variant_id": ev["variant_id"], "score": ev["scores"].get("task_weighted_score", 0.0), "rank": i+1} for i, ev in enumerate(sorted_evals)]

        return {
            "best_variant_id": winner["variant_id"],
            "ranking_json": ranking_data,
            "reasoning": reasoning
        }

ranking_service = RankingService()
