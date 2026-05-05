"""
Pydantic schemas for prompt-related requests and responses.
"""
from __future__ import annotations
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


# ---------------------------------------------------------------------------
# Prompt Run
# ---------------------------------------------------------------------------

class PromptRunRequest(BaseModel):
    prompt: str = Field(..., description="The prompt text to send to the LLM")
    model: Optional[str] = Field(None, description="Override default model")
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(1024, ge=1, le=8192)
    top_p: float = Field(1.0, ge=0.0, le=1.0)
    task_type: str = Field("custom", description="Task category")
    save: bool = Field(True, description="Persist this run to the DB")


class PromptRunResponse(BaseModel):
    experiment_id: Optional[int] = None
    prompt: str
    output: str
    model: str
    provider: str
    temperature: float
    max_tokens: int
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    created_at: str


# ---------------------------------------------------------------------------
# Prompt Save
# ---------------------------------------------------------------------------

class PromptSaveRequest(BaseModel):
    title: str = Field("Untitled Prompt")
    content: str
    task_type: str = Field("custom")
    notes: str = Field("")
    tags: List[str] = Field(default_factory=list)


class PromptSaveResponse(BaseModel):
    id: int
    title: str
    task_type: str
    created_at: str


# ---------------------------------------------------------------------------
# Prompt Optimize
# ---------------------------------------------------------------------------

class PromptOptimizeRequest(BaseModel):
    prompt: str
    focus: str = Field(
        "clarity",
        description="Optimization focus: clarity | specificity | creativity | structure | conciseness"
    )
    task_type: str = Field("custom")


class PromptOptimizeResponse(BaseModel):
    original: str
    optimized: str
    explanation: str
    focus: str


# ---------------------------------------------------------------------------
# Prompt Compare
# ---------------------------------------------------------------------------

class CompareItem(BaseModel):
    prompt: str
    model: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 1024
    label: Optional[str] = None


class PromptCompareRequest(BaseModel):
    items: List[CompareItem] = Field(..., min_length=2, max_length=5)
    task_type: str = Field("custom")


class CompareResult(BaseModel):
    label: str
    prompt: str
    output: str
    model: str
    latency_ms: float
    total_tokens: int


class PromptCompareResponse(BaseModel):
    results: List[CompareResult]


# ---------------------------------------------------------------------------
# Prompt Score
# ---------------------------------------------------------------------------

class PromptScoreRequest(BaseModel):
    prompt: str
    output: str
    task_type: str = Field("custom")
    experiment_id: Optional[int] = None


class PromptScoreResponse(BaseModel):
    relevance: float
    clarity: float
    structure: float
    tone_match: float
    hallucination_risk: float
    efficiency: float
    overall: float
    explanation: str


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------

class ExperimentHistoryItem(BaseModel):
    id: int
    prompt_text: str
    model: str
    provider: str
    temperature: float
    task_type: str
    output: Optional[str] = None
    latency_ms: Optional[float] = None
    total_tokens: Optional[int] = None
    created_at: str

    model_config = {"from_attributes": True}
