"""
Scoring Service — evaluates prompt+output pairs on multiple dimensions.
Uses heuristic rules + LLM-as-judge for explainable scores.
"""
import re
from backend.services.llm.factory import get_provider
from backend.services.llm.base import LLMParams
from backend.schemas.prompt import PromptScoreRequest, PromptScoreResponse


class ScoringService:

    def score(self, request: PromptScoreRequest) -> PromptScoreResponse:
        provider = get_provider()

        system_prompt = (
            "You are an expert prompt evaluation judge. "
            "Score the following prompt and its output on these six dimensions, "
            "each on a scale from 0.0 to 10.0:\n"
            "1. Relevance: Does the output directly address the prompt?\n"
            "2. Clarity: Is the prompt well-written and unambiguous?\n"
            "3. Structure: Is the output logically organized?\n"
            "4. Tone Match: Does the output match the expected tone for the task?\n"
            "5. Hallucination Risk: Estimate the risk of hallucinated or fabricated content (0=low risk, 10=high risk).\n"
            "6. Efficiency: Is the prompt concise without missing important context?\n\n"
            "Respond ONLY in this exact format:\n"
            "RELEVANCE: <score>\n"
            "CLARITY: <score>\n"
            "STRUCTURE: <score>\n"
            "TONE_MATCH: <score>\n"
            "HALLUCINATION_RISK: <score>\n"
            "EFFICIENCY: <score>\n"
            "EXPLANATION: <2-3 sentence explanation>"
        )

        user_message = (
            f"Task type: {request.task_type}\n\n"
            f"Prompt:\n{request.prompt}\n\n"
            f"Output:\n{request.output}\n\n"
            "Please evaluate."
        )

        params = LLMParams(temperature=0.2, max_tokens=512, system_prompt=system_prompt)
        response = provider.complete(user_message, params)

        scores = self._parse_scores(response.content)
        return PromptScoreResponse(**scores)

    def _parse_scores(self, content: str) -> dict:
        """Extract numerical scores from the LLM judge response."""
        def extract(key: str) -> float:
            pattern = rf"{key}:\s*([\d.]+)"
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                return min(10.0, max(0.0, float(match.group(1))))
            return 5.0  # default if parsing fails

        relevance = extract("RELEVANCE")
        clarity = extract("CLARITY")
        structure = extract("STRUCTURE")
        tone_match = extract("TONE_MATCH")
        hallucination_risk = extract("HALLUCINATION_RISK")
        efficiency = extract("EFFICIENCY")

        # Overall = average of positive dimensions; hallucination is inverted
        positive_avg = (relevance + clarity + structure + tone_match + efficiency) / 5
        hall_penalty = hallucination_risk / 10  # 0-1
        overall = round(positive_avg * (1 - hall_penalty * 0.3), 2)

        explanation = ""
        if "EXPLANATION:" in content:
            explanation = content.split("EXPLANATION:")[-1].strip()

        return {
            "relevance": relevance,
            "clarity": clarity,
            "structure": structure,
            "tone_match": tone_match,
            "hallucination_risk": hallucination_risk,
            "efficiency": efficiency,
            "overall": overall,
            "explanation": explanation,
        }


scoring_service = ScoringService()
