"""
SQLAlchemy ORM Models for PromptMuse.
All tables are defined here so init_db() can create them automatically.
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean,
    DateTime, ForeignKey, JSON
)
from sqlalchemy.orm import relationship

from backend.database.connection import Base


class PromptTemplate(Base):
    __tablename__ = "prompt_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, unique=True)
    task_type = Column(String(100), nullable=False)   # summarization, qa, etc.
    description = Column(Text, default="")
    template_text = Column(Text, nullable=False)
    fields = Column(JSON, default=list)               # editable field names
    created_at = Column(DateTime, default=datetime.utcnow)


class Prompt(Base):
    __tablename__ = "prompts"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), default="Untitled Prompt")
    task_type = Column(String(100), default="custom")
    content = Column(Text, nullable=False)
    notes = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    experiments = relationship("Experiment", back_populates="prompt", cascade="all, delete-orphan")
    versions = relationship("PromptVersion", back_populates="prompt", cascade="all, delete-orphan")
    scores = relationship("Score", back_populates="prompt", cascade="all, delete-orphan")
    tags = relationship("Tag", secondary="prompt_tags", back_populates="prompts")


class PromptVersion(Base):
    __tablename__ = "prompt_versions"

    id = Column(Integer, primary_key=True, index=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id"), nullable=False)
    version_number = Column(Integer, default=1)
    content = Column(Text, nullable=False)
    change_note = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    prompt = relationship("Prompt", back_populates="versions")


class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(Integer, primary_key=True, index=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id"), nullable=True)
    prompt_text = Column(Text, nullable=False)
    model = Column(String(100), nullable=False)
    provider = Column(String(100), default="groq")
    temperature = Column(Float, default=0.7)
    max_tokens = Column(Integer, default=1024)
    top_p = Column(Float, default=1.0)
    task_type = Column(String(100), default="custom")
    created_at = Column(DateTime, default=datetime.utcnow)

    prompt = relationship("Prompt", back_populates="experiments")
    outputs = relationship("ExperimentOutput", back_populates="experiment", cascade="all, delete-orphan")
    scores = relationship("Score", back_populates="experiment", cascade="all, delete-orphan")


class ExperimentOutput(Base):
    __tablename__ = "experiment_outputs"

    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    output_text = Column(Text, nullable=False)
    latency_ms = Column(Float, default=0.0)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    experiment = relationship("Experiment", back_populates="outputs")


class Score(Base):
    __tablename__ = "scores"

    id = Column(Integer, primary_key=True, index=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id"), nullable=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=True)
    relevance = Column(Float, default=0.0)
    clarity = Column(Float, default=0.0)
    structure = Column(Float, default=0.0)
    tone_match = Column(Float, default=0.0)
    hallucination_risk = Column(Float, default=0.0)  # lower is better
    efficiency = Column(Float, default=0.0)
    overall = Column(Float, default=0.0)
    explanation = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    prompt = relationship("Prompt", back_populates="scores")
    experiment = relationship("Experiment", back_populates="scores")


class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)

    prompts = relationship("Prompt", secondary="prompt_tags", back_populates="tags")


class PromptTag(Base):
    __tablename__ = "prompt_tags"

    prompt_id = Column(Integer, ForeignKey("prompts.id"), primary_key=True)
    tag_id = Column(Integer, ForeignKey("tags.id"), primary_key=True)


# ---------------------------------------------------------------------------
# Automatic Optimization Models (v2)
# ---------------------------------------------------------------------------

class OptimizationSession(Base):
    __tablename__ = "optimization_sessions"

    id = Column(Integer, primary_key=True, index=True)
    task_type = Column(String(100), nullable=False)
    initial_prompt = Column(Text, nullable=False)
    input_context = Column(Text, default="")
    model = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    variants = relationship("OptimizationVariant", back_populates="session", cascade="all, delete-orphan")
    runs = relationship("OptimizationRun", back_populates="session", cascade="all, delete-orphan")
    ranking = relationship("OptimizationRanking", back_populates="session", uselist=False, cascade="all, delete-orphan")


class OptimizationVariant(Base):
    __tablename__ = "optimization_variants"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("optimization_sessions.id"), nullable=False)
    strategy = Column(String(100), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("OptimizationSession", back_populates="variants")
    runs = relationship("OptimizationRun", back_populates="variant", cascade="all, delete-orphan")


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("optimization_sessions.id"), nullable=False)
    variant_id = Column(Integer, ForeignKey("optimization_variants.id"), nullable=False)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("OptimizationSession", back_populates="runs")
    variant = relationship("OptimizationVariant", back_populates="runs")
    experiment = relationship("Experiment")  # unidirectional mapping to leverage existing outputs
    evaluation = relationship("OptimizationEvaluation", back_populates="run", uselist=False, cascade="all, delete-orphan")


class OptimizationEvaluation(Base):
    __tablename__ = "optimization_evaluations"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("optimization_runs.id"), nullable=False)
    relevance = Column(Float, default=0.0)
    clarity = Column(Float, default=0.0)
    structure = Column(Float, default=0.0)
    format_adherence = Column(Float, default=0.0)
    completeness = Column(Float, default=0.0)
    hallucination_risk = Column(Float, default=0.0)
    cost_efficiency = Column(Float, default=0.0)
    latency_efficiency = Column(Float, default=0.0)
    task_weighted_score = Column(Float, default=0.0)
    explanation = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("OptimizationRun", back_populates="evaluation")


class OptimizationRanking(Base):
    __tablename__ = "optimization_rankings"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("optimization_sessions.id"), nullable=False)
    best_variant_id = Column(Integer, ForeignKey("optimization_variants.id"), nullable=False)
    ranking_json = Column(JSON, nullable=False)  # [{variant_id, score, rank}]
    reasoning = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    session = relationship("OptimizationSession", back_populates="ranking")
    best_variant = relationship("OptimizationVariant")

