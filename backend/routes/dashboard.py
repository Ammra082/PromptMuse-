"""
/dashboard/stats — aggregated analytics for the dashboard.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from backend.database.connection import get_db
from backend.database.models import Experiment, ExperimentOutput, Score, Prompt

router = APIRouter()


@router.get("/stats", summary="Get dashboard statistics")
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Return aggregated statistics for the main dashboard."""

    # Total counts
    total_experiments = db.query(func.count(Experiment.id)).scalar() or 0
    total_prompts_saved = db.query(func.count(Prompt.id)).scalar() or 0
    total_scores = db.query(func.count(Score.id)).scalar() or 0

    # Average overall score
    avg_score = db.query(func.avg(Score.overall)).scalar()
    avg_score = round(float(avg_score), 2) if avg_score else 0.0

    # Most-used task types
    task_type_counts = (
        db.query(Experiment.task_type, func.count(Experiment.id).label("count"))
        .group_by(Experiment.task_type)
        .order_by(desc("count"))
        .limit(6)
        .all()
    )

    # Recent experiments (last 10)
    recent = (
        db.query(Experiment)
        .order_by(desc(Experiment.created_at))
        .limit(10)
        .all()
    )

    recent_items = []
    for exp in recent:
        output = exp.outputs[0] if exp.outputs else None
        recent_items.append({
            "id": exp.id,
            "prompt_preview": exp.prompt_text[:120] + ("..." if len(exp.prompt_text) > 120 else ""),
            "model": exp.model,
            "task_type": exp.task_type,
            "latency_ms": output.latency_ms if output else 0,
            "total_tokens": output.total_tokens if output else 0,
            "created_at": exp.created_at.isoformat(),
        })

    # Score trend (last 20 scores)
    score_trend = (
        db.query(Score.overall, Score.created_at)
        .order_by(desc(Score.created_at))
        .limit(20)
        .all()
    )

    # Average latency
    avg_latency = db.query(func.avg(ExperimentOutput.latency_ms)).scalar()
    avg_latency = round(float(avg_latency), 1) if avg_latency else 0.0

    # Total tokens used
    total_tokens = db.query(func.sum(ExperimentOutput.total_tokens)).scalar() or 0

    return {
        "total_experiments": total_experiments,
        "total_prompts_saved": total_prompts_saved,
        "total_scores": total_scores,
        "avg_score": avg_score,
        "avg_latency_ms": avg_latency,
        "total_tokens_used": int(total_tokens),
        "task_type_distribution": [
            {"task_type": row.task_type, "count": row.count}
            for row in task_type_counts
        ],
        "recent_experiments": recent_items,
        "score_trend": [
            {"score": round(float(s.overall), 2), "created_at": s.created_at.isoformat()}
            for s in reversed(score_trend)
        ],
    }
