"""
PromptMuse — FastAPI Backend Entry Point
"""
import sys
import os
from pathlib import Path

# Ensure backend package is importable
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import settings
from backend.routes import prompts, templates, dashboard, optimize, auth
from backend.database.connection import init_db

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="PromptMuse API",
    description="Intelligent Prompt Engineering Assistant — Backend API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

@app.on_event("startup")
async def startup_event():
    """Initialize database tables on startup."""
    init_db()


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/health", tags=["System"])
async def health_check():
    """Returns service health and current configuration."""
    return JSONResponse(
        content={
            "status": "healthy",
            "service": "PromptMuse API",
            "version": "1.0.0",
            "llm_provider": settings.llm_provider,
            "groq_model": settings.groq_model,
            "database": settings.database_url,
        }
    )


@app.get("/", tags=["System"])
async def root():
    return {"message": "Welcome to PromptMuse API. Visit /docs for the interactive API reference."}


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(prompts.router, prefix="/prompts", tags=["Prompts"])
app.include_router(templates.router, prefix="/templates", tags=["Templates"])
app.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
app.include_router(optimize.router, prefix="/optimize", tags=["Optimize"])


