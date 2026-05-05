"""
Optimizer Service — generates improved prompt variants via the LLM.
"""
from backend.services.llm.factory import get_provider
from backend.services.llm.base import LLMParams
from backend.schemas.prompt import PromptOptimizeRequest, PromptOptimizeResponse


FOCUS_INSTRUCTIONS = {
    "clarity": "Make the prompt clearer and easier for an LLM to follow. Remove ambiguity.",
    "specificity": "Make the prompt more specific. Add concrete constraints, examples, or context.",
    "creativity": "Make the prompt more creative and open-ended to encourage imaginative responses.",
    "structure": "Improve the structure of the prompt using numbered steps, headings, or logical ordering.",
    "conciseness": "Make the prompt more concise. Remove unnecessary words while keeping full intent.",
}


class OptimizerService:

    def optimize(self, request: PromptOptimizeRequest) -> PromptOptimizeResponse:
        provider = get_provider()
        focus_instruction = FOCUS_INSTRUCTIONS.get(
            request.focus,
            "Improve the overall quality of the prompt."
        )

        system_prompt = (
            "You are an expert prompt engineer. Your job is to improve LLM prompts. "
            "When given a prompt, rewrite it to be significantly better according to the given focus. "
            "Return your response in this exact format:\n\n"
            "OPTIMIZED PROMPT:\n<improved prompt here>\n\n"
            "EXPLANATION:\n<brief explanation of what was improved and why>"
        )

        user_message = (
            f"Focus: {focus_instruction}\n\n"
            f"Task type: {request.task_type}\n\n"
            f"Original prompt:\n{request.prompt}\n\n"
            "Now provide the optimized prompt and explanation."
        )

        params = LLMParams(
            temperature=0.5,
            max_tokens=2048,
            system_prompt=system_prompt,
        )

        response = provider.complete(user_message, params)
        optimized, explanation = self._parse_response(response.content, request.prompt)

        return PromptOptimizeResponse(
            original=request.prompt,
            optimized=optimized,
            explanation=explanation,
            focus=request.focus,
        )

    def _parse_response(self, content: str, original: str) -> tuple[str, str]:
        """Parse the structured LLM response into (optimized, explanation)."""
        optimized = original
        explanation = "The LLM provided an optimized version."

        if "OPTIMIZED PROMPT:" in content and "EXPLANATION:" in content:
            parts = content.split("EXPLANATION:")
            opt_part = parts[0].replace("OPTIMIZED PROMPT:", "").strip()
            exp_part = parts[1].strip() if len(parts) > 1 else explanation
            optimized = opt_part
            explanation = exp_part
        elif "OPTIMIZED PROMPT:" in content:
            optimized = content.replace("OPTIMIZED PROMPT:", "").strip()
        else:
            # Fallback: treat whole response as optimized
            optimized = content.strip()

        return optimized, explanation


optimizer_service = OptimizerService()
