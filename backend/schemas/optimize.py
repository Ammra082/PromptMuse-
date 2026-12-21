from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class OptimizeStartRequest(BaseModel):
    task_type: str = Field(..., description="e.g. summarization, extraction, custom")
    initial_prompt: str = Field(..., description="The user's starting prompt")
    input_context: str = Field("", description="The data/text the prompt will operate on")
    model: Optional[str] = Field(None, description="LLM model to use")
    num_variants: int = Field(3, ge=2, le=6, description="Total including the original (2-6)")

class VariantSchema(BaseModel):
    id: int
    strategy: str
    content: str

class OptimizationSessionResponse(BaseModel):
    session_id: int
    task_type: str
    initial_prompt: str
    input_context: str
    model: str
    variants: List[VariantSchema]

class RunVariantRequest(BaseModel):
    session_id: int
    variant_id: int

class RunVariantResponse(BaseModel):
    run_id: int
    experiment_id: int
    output: str
    latency_ms: float
    total_tokens: int

class EvaluateRunRequest(BaseModel):
    run_id: int

class FullCycleRequest(OptimizeStartRequest):
    pass

class VariantResultSchema(BaseModel):
    variant_id: int
    strategy: str
    prompt: str
    output: str
    latency_ms: float
    total_tokens: int
    scores: Dict[str, Any]
    overall_score: float

class FullCycleResponse(BaseModel):
    session_id: int
    failed_count: int
    best_variant_id: int
    reasoning: str
    results: List[VariantResultSchema]
