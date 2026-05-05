"""
Experiment Runner Service — Executes prompt variants.
"""
from sqlalchemy.orm import Session
from backend.database.models import OptimizationSession, OptimizationVariant, OptimizationRun
from backend.services.prompt_service import prompt_service
from backend.schemas.prompt import PromptRunRequest

class ExperimentRunnerService:

    def run_all_variants(self, session_id: int, db: Session):
        """Runs all variants for a given optimization session."""
        session = db.query(OptimizationSession).filter(OptimizationSession.id == session_id).first()
        if not session:
            raise ValueError(f"Session {session_id} not found.")

        variants = db.query(OptimizationVariant).filter(OptimizationVariant.session_id == session_id).all()
        
        runs = []
        for variant in variants:
            # Prepare the prompt by combining input context and variant content
            # If input_context exists, prepend or append it. For now, let's just append it.
            prompt_to_run = variant.content
            if session.input_context:
                prompt_to_run = f"{prompt_to_run}\n\nInput Context:\n{session.input_context}"

            request = PromptRunRequest(
                prompt=prompt_to_run,
                task_type=session.task_type,
                model=session.model,
                temperature=0.7,
                max_tokens=1024,
                save=True
            )
            
            # Execute the prompt
            run_response = prompt_service.run(request, db)
            
            # Create optimization run record
            opt_run = OptimizationRun(
                session_id=session.id,
                variant_id=variant.id,
                experiment_id=run_response.experiment_id
            )
            db.add(opt_run)
            db.commit()
            db.refresh(opt_run)
            runs.append(opt_run)
            
        return runs

experiment_runner = ExperimentRunnerService()
