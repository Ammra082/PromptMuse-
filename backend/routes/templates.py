"""
Prompt templates data and /templates API route.
"""
import json
from pathlib import Path
from fastapi import APIRouter, HTTPException

router = APIRouter()

TEMPLATES_FILE = Path(__file__).parent.parent.parent / "templates" / "prompt_templates.json"


def load_templates() -> list:
    try:
        with open(TEMPLATES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not load templates: {e}")


@router.get("/", summary="Get all prompt templates")
def get_templates():
    """Return all predefined prompt templates."""
    return load_templates()


@router.get("/{task_type}", summary="Get templates for a specific task type")
def get_templates_by_type(task_type: str):
    """Return prompt templates filtered by task type (empty list if none found)."""
    templates = load_templates()
    return [t for t in templates if t.get("task_type", "").lower() == task_type.lower()]
