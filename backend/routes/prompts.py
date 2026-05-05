"""
/prompts/* API routes — run, optimize, compare, score, save, history.
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from backend.database.connection import get_db
from backend.database.models import (
    Experiment, ExperimentOutput, Prompt, PromptVersion,
    Score, Tag, PromptTag
)
from backend.schemas.prompt import (
    PromptRunRequest, PromptRunResponse,
    PromptOptimizeRequest, PromptOptimizeResponse,
    PromptCompareRequest, PromptCompareResponse, CompareResult,
    PromptScoreRequest, PromptScoreResponse,
    PromptSaveRequest, PromptSaveResponse,
    ExperimentHistoryItem,
)
from backend.services.prompt_service import prompt_service
from backend.services.optimizer_service import optimizer_service
from backend.services.scoring_service import scoring_service
from backend.services.retrieval_service import retrieval_service

router = APIRouter()


# ---------------------------------------------------------------------------
# POST /prompts/run
# ---------------------------------------------------------------------------

@router.post("/run", response_model=PromptRunResponse)
def run_prompt(request: PromptRunRequest, db: Session = Depends(get_db)):
    """Execute a prompt against the configured LLM provider."""
    try:
        return prompt_service.run(request, db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# POST /prompts/optimize
# ---------------------------------------------------------------------------

@router.post("/optimize", response_model=PromptOptimizeResponse)
def optimize_prompt(request: PromptOptimizeRequest):
    """Generate an improved version of the given prompt."""
    try:
        return optimizer_service.optimize(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# POST /prompts/compare
# ---------------------------------------------------------------------------

@router.post("/compare", response_model=PromptCompareResponse)
def compare_prompts(request: PromptCompareRequest, db: Session = Depends(get_db)):
    """Run multiple prompts/settings and return side-by-side results."""
    from backend.schemas.prompt import PromptRunRequest as RunReq
    results = []
    for i, item in enumerate(request.items):
        run_req = RunReq(
            prompt=item.prompt,
            model=item.model,
            temperature=item.temperature,
            max_tokens=item.max_tokens,
            task_type=request.task_type,
            save=True,
        )
        try:
            resp = prompt_service.run(run_req, db)
            results.append(CompareResult(
                label=item.label or f"Variant {i + 1}",
                prompt=item.prompt,
                output=resp.output,
                model=resp.model,
                latency_ms=resp.latency_ms,
                total_tokens=resp.total_tokens,
            ))
        except Exception as e:
            results.append(CompareResult(
                label=item.label or f"Variant {i + 1}",
                prompt=item.prompt,
                output=f"Error: {e}",
                model=item.model or "unknown",
                latency_ms=0,
                total_tokens=0,
            ))
    return PromptCompareResponse(results=results)


# ---------------------------------------------------------------------------
# POST /prompts/score
# ---------------------------------------------------------------------------

@router.post("/score", response_model=PromptScoreResponse)
def score_prompt(request: PromptScoreRequest, db: Session = Depends(get_db)):
    """Score a prompt+output pair on multiple dimensions."""
    try:
        score_result = scoring_service.score(request)
        # Persist score if experiment_id provided
        if request.experiment_id:
            # Also find prompt_id if the experiment has one
            exp = db.query(Experiment).filter(Experiment.id == request.experiment_id).first()
            prompt_id = exp.prompt_id if exp else None
            score_row = Score(
                experiment_id=request.experiment_id,
                prompt_id=prompt_id,
                relevance=score_result.relevance,
                clarity=score_result.clarity,
                structure=score_result.structure,
                tone_match=score_result.tone_match,
                hallucination_risk=score_result.hallucination_risk,
                efficiency=score_result.efficiency,
                overall=score_result.overall,
                explanation=score_result.explanation,
            )
            db.add(score_row)
            db.commit()
        return score_result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# POST /prompts/save
# ---------------------------------------------------------------------------

@router.post("/save", response_model=PromptSaveResponse)
def save_prompt(request: PromptSaveRequest, db: Session = Depends(get_db)):
    """Save a prompt to the library and index it in FAISS."""
    try:
        prompt = Prompt(
            title=request.title,
            content=request.content,
            task_type=request.task_type,
            notes=request.notes,
        )
        db.add(prompt)
        db.flush()

        # Handle tags
        for tag_name in request.tags:
            tag = db.query(Tag).filter(Tag.name == tag_name).first()
            if not tag:
                tag = Tag(name=tag_name)
                db.add(tag)
                db.flush()
            assoc = PromptTag(prompt_id=prompt.id, tag_id=tag.id)
            db.add(assoc)

        db.commit()

        # Index in FAISS
        try:
            retrieval_service.add_prompt(
                prompt_id=prompt.id,
                text=request.content,
                metadata={
                    "title": request.title,
                    "task_type": request.task_type,
                    "tags": request.tags,
                },
            )
        except Exception:
            pass  # FAISS indexing failure shouldn't block save

        return PromptSaveResponse(
            id=prompt.id,
            title=prompt.title,
            task_type=prompt.task_type,
            created_at=prompt.created_at.isoformat(),
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# GET /prompts/history
# ---------------------------------------------------------------------------

@router.get("/history", response_model=List[ExperimentHistoryItem])
def get_history(
    limit: int = Query(50, ge=1, le=200),
    task_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Return recent experiment runs with their outputs."""
    query = db.query(Experiment).order_by(desc(Experiment.created_at))
    if task_type:
        query = query.filter(Experiment.task_type == task_type)
    experiments = query.limit(limit).all()

    items = []
    for exp in experiments:
        output = exp.outputs[0] if exp.outputs else None
        items.append(ExperimentHistoryItem(
            id=exp.id,
            prompt_text=exp.prompt_text,
            model=exp.model,
            provider=exp.provider,
            temperature=exp.temperature,
            task_type=exp.task_type,
            output=output.output_text if output else None,
            latency_ms=output.latency_ms if output else None,
            total_tokens=output.total_tokens if output else None,
            created_at=exp.created_at.isoformat(),
        ))
    return items


# ---------------------------------------------------------------------------
# GET /prompts/similar
# ---------------------------------------------------------------------------

@router.get("/similar")
def get_similar_prompts(q: str = Query(..., description="Query prompt text"), k: int = 5):
    """Find semantically similar prompts using FAISS."""
    try:
        results = retrieval_service.search(q, k=k)
        return {"query": q, "results": results, "total_indexed": retrieval_service.total_indexed}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# GET /prompts/library
# ---------------------------------------------------------------------------

@router.get("/library")
def get_library(
    limit: int = Query(50, ge=1, le=200),
    task_type: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Return saved prompts from the library."""
    query = db.query(Prompt).order_by(desc(Prompt.created_at))
    if task_type:
        query = query.filter(Prompt.task_type == task_type)
    if search:
        query = query.filter(Prompt.content.contains(search) | Prompt.title.contains(search))
    prompts = query.limit(limit).all()

    return [
        {
            "id": p.id,
            "title": p.title,
            "content": p.content,
            "task_type": p.task_type,
            "notes": p.notes,
            "tags": [t.name for t in p.tags],
            "created_at": p.created_at.isoformat(),
        }
        for p in prompts
    ]


# ---------------------------------------------------------------------------
# GET /prompts/library/{id}
# ---------------------------------------------------------------------------

@router.get("/library/{prompt_id}")
def get_prompt_by_id(prompt_id: int, db: Session = Depends(get_db)):
    """Return a single saved prompt by ID."""
    p = db.query(Prompt).filter(Prompt.id == prompt_id).first()
    if not p:
        raise HTTPException(status_code=404, detail=f"Prompt {prompt_id} not found")
    return {
        "id": p.id,
        "title": p.title,
        "content": p.content,
        "task_type": p.task_type,
        "notes": p.notes,
        "tags": [t.name for t in p.tags],
        "created_at": p.created_at.isoformat(),
    }


# ---------------------------------------------------------------------------
# DELETE /prompts/library/{id}
# ---------------------------------------------------------------------------

@router.delete("/library/{prompt_id}")
def delete_prompt(prompt_id: int, db: Session = Depends(get_db)):
    """Delete a saved prompt from the library."""
    p = db.query(Prompt).filter(Prompt.id == prompt_id).first()
    if not p:
        raise HTTPException(status_code=404, detail=f"Prompt {prompt_id} not found")
    db.delete(p)
    db.commit()
    return {"deleted": True, "id": prompt_id}


# ---------------------------------------------------------------------------
# GET /prompts/models  — available Groq models
# ---------------------------------------------------------------------------

GROQ_MODELS = [
    "llama-3.1-8b-instant",
    "llama-3.1-70b-versatile",
    "llama3-8b-8192",
    "llama3-70b-8192",
    "mixtral-8x7b-32768",
    "gemma2-9b-it",
    "gemma-7b-it",
]


@router.get("/models")
def get_models():
    """Return list of available Groq models."""
    return {"models": GROQ_MODELS}
