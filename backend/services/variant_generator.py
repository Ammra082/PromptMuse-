"""
Variant Generator Service — Generates multiple improved prompt variants.
"""
from typing import List, Dict
from backend.services.llm.factory import get_provider
from backend.services.llm.base import LLMParams
import json

STRATEGIES = [
    {
        "id": "clarity",
        "instruction": "Rewrite the prompt to be perfectly unambiguous and clear. Use precise language and eliminate any vague terms. Do not add formatting like markdown headers if not necessary, just focus on wording clarity."
    },
    {
        "id": "structure",
        "instruction": "Rewrite the prompt to use a highly structured format. Use Markdown headers, bullet points, and numbered lists to separate context, instructions, and constraints."
    },
    {
        "id": "role-playing",
        "instruction": "Rewrite the prompt by assigning a highly qualified expert persona to the AI. Set the tone and expertise level explicitly before giving the instructions."
    },
    {
        "id": "constraint-heavy",
        "instruction": "Rewrite the prompt by explicitly listing strict constraints. Focus heavily on what the AI MUST NOT do, format requirements, and exact boundaries."
    },
    {
        "id": "concise",
        "instruction": "Rewrite the prompt to be as short, direct, and token-efficient as possible without losing the core intent."
    }
]


class VariantGeneratorService:

    def generate_variants(self, task_type: str, initial_prompt: str, input_context: str, num_variants: int) -> List[Dict]:
        """Generate multiple variants using different strategies."""
        provider = get_provider()
        strategies_to_use = STRATEGIES[:num_variants]
        variants = []

        system_prompt = (
            "You are an expert Prompt Engineer. Your task is to rewrite a user's initial prompt "
            "into a highly optimized version based on a specific strategy. "
            "Return ONLY the rewritten prompt. Do not include any explanations, preambles, or markdown blocks like ```markdown."
        )

        # Generate the baseline variant (the original)
        variants.append({
            "strategy": "baseline",
            "content": initial_prompt
        })

        # Generate the required number of new variants based on strategies
        for i in range(num_variants - 1):
            if i < len(strategies_to_use):
                strategy = strategies_to_use[i]
                
                user_message = (
                    f"Task Type: {task_type}\n\n"
                    f"Input Context (if any): {input_context}\n\n"
                    f"Initial Prompt:\n{initial_prompt}\n\n"
                    f"Optimization Strategy: {strategy['instruction']}\n\n"
                    "Now provide the rewritten prompt."
                )

                params = LLMParams(
                    temperature=0.7,
                    max_tokens=2048,
                    system_prompt=system_prompt,
                )

                try:
                    response = provider.complete(user_message, params)
                    content = response.content.strip()
                    # Strip any markdown code block wrappers if the LLM leaked them
                    if content.startswith("```"):
                        lines = content.split("\n")
                        if len(lines) > 2:
                            content = "\n".join(lines[1:-1]).strip()
                    
                    variants.append({
                        "strategy": strategy["id"],
                        "content": content
                    })
                except Exception as e:
                    print(f"Error generating variant {strategy['id']}: {e}")

        return variants

variant_generator = VariantGeneratorService()
