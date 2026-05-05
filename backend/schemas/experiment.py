"""
Pydantic schemas for experiment-related responses.
"""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel
from datetime import datetime


class ExperimentSchema(BaseModel):
    id: int
    prompt_text: str
    model: str
    provider: str
    temperature: float
    max_tokens: int
    task_type: str
    created_at: str

    model_config = {"from_attributes": True}
