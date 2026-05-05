"""
General utility helpers for PromptMuse backend.
"""
from datetime import datetime
from typing import Any, Dict


def utcnow_iso() -> str:
    """Return current UTC time as ISO 8601 string."""
    return datetime.utcnow().isoformat()


def truncate(text: str, max_len: int = 100) -> str:
    """Truncate text to max_len characters with ellipsis."""
    if len(text) <= max_len:
        return text
    return text[:max_len] + "..."


def safe_float(value: Any, default: float = 0.0) -> float:
    """Safely cast value to float."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def clean_dict(d: Dict[str, Any]) -> Dict[str, Any]:
    """Remove None values from a dictionary."""
    return {k: v for k, v in d.items() if v is not None}
