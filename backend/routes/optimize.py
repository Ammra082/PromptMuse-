"""
Optimization Pipeline Routes — Generate, Run, Evaluate, Rank variants.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict

from backend.database.connection import get_db
from backend.database.models import OptimizationSession, OptimizationVariant, OptimizationRun, OptimizationEvaluation, OptimizationRanking, Experiment, ExperimentOutput
from backend.schemas.optimize import OptimizeStartRequest, OptimizationSessionResponse, VariantSchema, FullCycleResponse, VariantResultSchema
from backend.services.variant_generator import variant_generator
from backend.services.experiment_runner import experiment_runner
from backend.services.evaluation_service import evaluation_service
from backend.services.ranking_service import ranking_service
from backend.config import settings

router = APIRouter()

@router.post("/generate-variants", response_model=OptimizationSessionResponse)
def generate_variants(request: OptimizeStartRequest, db: Session = Depends(get_db)):
    """
    Step 1: Start an optimization session and generate multiple prompt variants.
    """
    try:
        # Create session
        session = OptimizationSession(
            task_type=request.task_type,
            initial_prompt=request.initial_prompt,
            input_context=request.input_context,
            model=request.model or settings.groq_model,
        )
        db.add(session)
        db.commit()
        db.refresh(session)

        # Generate variants
        generated_variants = variant_generator.generate_variants(
            task_type=request.task_type,
            initial_prompt=request.initial_prompt,
            input_context=request.input_context,
            num_variants=request.num_variants
        )

        variant_schemas = []
        for v in generated_variants:
            db_variant = OptimizationVariant(
                session_id=session.id,
                strategy=v["strategy"],
                content=v["content"]
            )
            db.add(db_variant)
            db.commit()
            db.refresh(db_variant)

            variant_schemas.append(VariantSchema(
                id=db_variant.id,
                strategy=db_variant.strategy,
                content=db_variant.content
            ))

        return OptimizationSessionResponse(
            session_id=session.id,
            task_type=session.task_type,
            initial_prompt=session.initial_prompt,
            input_context=session.input_context,
            model=session.model,
            variants=variant_schemas
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/full-cycle", response_model=FullCycleResponse)
def full_cycle_optimization(request: OptimizeStartRequest, db: Session = Depends(get_db)):
    """
    Orchestrates the entire automated prompt optimization flow:
    1. Generate Variants
    2. Run Experiments
    3. Evaluate Outputs
    4. Rank & Recommend
    """
    try:
        # 1. Generate Variants
        session_resp = generate_variants(request, db)
        session_id = session_resp.session_id

        # 2. Run Experiments
        runs = experiment_runner.run_all_variants(session_id, db)

        # 3. Evaluate Outputs
        evaluations_for_ranking = []
        variant_results = []

        for run in runs:
            # Fetch variant and experiment data
            variant = db.query(OptimizationVariant).filter(OptimizationVariant.id == run.variant_id).first()
            experiment = db.query(Experiment).filter(Experiment.id == run.experiment_id).first()
            output = db.query(ExperimentOutput).filter(ExperimentOutput.experiment_id == run.experiment_id).first()

            if not variant or not experiment or not output:
                continue

            # Evaluate
            scores = evaluation_service.evaluate(
                prompt=variant.content,
                output=output.output_text,
                task_type=session_resp.task_type,
                latency_ms=output.latency_ms,
                total_tokens=output.total_tokens
            )

            if scores is None:
                continue

            # Save evaluation
            eval_record = OptimizationEvaluation(
                run_id=run.id,
                relevance=scores.get("relevance", 0.0),
                clarity=scores.get("clarity", 0.0),
                structure=scores.get("structure", 0.0),
                format_adherence=scores.get("format_adherence", 0.0),
                completeness=scores.get("completeness", 0.0),
                hallucination_risk=scores.get("hallucination_risk", 0.0),
                cost_efficiency=scores.get("cost_efficiency", 0.0),
                latency_efficiency=scores.get("latency_efficiency", 0.0),
                task_weighted_score=scores.get("task_weighted_score", 0.0),
                explanation=scores.get("explanation", "")
            )
            db.add(eval_record)
            db.commit()

            evaluations_for_ranking.append({
                "variant_id": variant.id,
                "strategy": variant.strategy,
                "prompt": variant.content,
                "scores": scores,
                "output": output.output_text
            })

            variant_results.append(VariantResultSchema(
                variant_id=variant.id,
                strategy=variant.strategy,
                prompt=variant.content,
                output=output.output_text,
                latency_ms=output.latency_ms,
                total_tokens=output.total_tokens,
                scores=scores,
                overall_score=scores.get("task_weighted_score", 0.0)
            ))

        if not evaluations_for_ranking:
            raise HTTPException(status_code=502, detail="No valid evaluations. Retry the experiment.")

        # 4. Rank & Recommend
        ranking_info = ranking_service.rank_and_explain(
            evaluations=evaluations_for_ranking,
            initial_prompt=request.initial_prompt,
            task_type=request.task_type
        )

        # Save ranking to DB
        if ranking_info:
            ranking_record = OptimizationRanking(
                session_id=session_id,
                best_variant_id=ranking_info["best_variant_id"],
                ranking_json=ranking_info["ranking_json"],
                reasoning=ranking_info["reasoning"]
            )
            db.add(ranking_record)
            db.commit()

        # Sort results by overall score descending
        variant_results.sort(key=lambda x: x.overall_score, reverse=True)

        return FullCycleResponse(
            session_id=session_id,
            best_variant_id=ranking_info.get("best_variant_id", -1),
            reasoning=ranking_info.get("reasoning", "No ranking generated."),
            failed_count=request.num_variants - len(variant_results),
            results=variant_results
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
