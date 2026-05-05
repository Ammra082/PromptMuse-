"""
PromptMuse — Streamlit Frontend API Client
Centralizes all HTTP calls to the FastAPI backend.
"""
import httpx
import streamlit as st
from typing import Any, Dict, List, Optional

BACKEND_URL = "http://localhost:8000"
TIMEOUT = 60.0


def _get(endpoint: str, params: Dict = None) -> Any:
    try:
        r = httpx.get(f"{BACKEND_URL}{endpoint}", params=params, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except httpx.ConnectError:
        st.error(" Cannot connect to backend. Make sure FastAPI is running on http://localhost:8000")
        return None
    except httpx.HTTPStatusError as e:
        st.error(f" Backend error {e.response.status_code}: {e.response.text}")
        return None
    except Exception as e:
        st.error(f" Request failed: {e}")
        return None


def _post(endpoint: str, payload: Dict) -> Any:
    try:
        r = httpx.post(f"{BACKEND_URL}{endpoint}", json=payload, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except httpx.ConnectError:
        st.error(" Cannot connect to backend. Make sure FastAPI is running on http://localhost:8000")
        return None
    except httpx.HTTPStatusError as e:
        st.error(f" Backend error {e.response.status_code}: {e.response.text}")
        return None
    except Exception as e:
        st.error(f" Request failed: {e}")
        return None


def _delete(endpoint: str) -> Any:
    try:
        r = httpx.delete(f"{BACKEND_URL}{endpoint}", timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except httpx.ConnectError:
        st.error(" Cannot connect to backend. Make sure FastAPI is running on http://localhost:8000")
        return None
    except httpx.HTTPStatusError as e:
        st.error(f" Backend error {e.response.status_code}: {e.response.text}")
        return None
    except Exception as e:
        st.error(f" Request failed: {e}")
        return None


# Public API

def health_check() -> Optional[Dict]:
    return _get("/health")


def run_prompt(prompt: str, model: str = None, temperature: float = 0.7,
               max_tokens: int = 1024, top_p: float = 1.0,
               task_type: str = "custom", save: bool = True) -> Optional[Dict]:
    return _post("/prompts/run", {
        "prompt": prompt, "model": model, "temperature": temperature,
        "max_tokens": max_tokens, "top_p": top_p,
        "task_type": task_type, "save": save,
    })


def optimize_prompt(prompt: str, focus: str = "clarity", task_type: str = "custom") -> Optional[Dict]:
    return _post("/prompts/optimize", {"prompt": prompt, "focus": focus, "task_type": task_type})


def compare_prompts(items: List[Dict], task_type: str = "custom") -> Optional[Dict]:
    return _post("/prompts/compare", {"items": items, "task_type": task_type})


def score_prompt(prompt: str, output: str, task_type: str = "custom",
                 experiment_id: int = None) -> Optional[Dict]:
    return _post("/prompts/score", {
        "prompt": prompt, "output": output,
        "task_type": task_type, "experiment_id": experiment_id,
    })


def save_prompt(title: str, content: str, task_type: str = "custom",
                notes: str = "", tags: List[str] = None) -> Optional[Dict]:
    return _post("/prompts/save", {
        "title": title, "content": content,
        "task_type": task_type, "notes": notes, "tags": tags or [],
    })


def get_history(limit: int = 50, task_type: str = None) -> Optional[List]:
    params = {"limit": limit}
    if task_type:
        params["task_type"] = task_type
    return _get("/prompts/history", params)


def get_library(limit: int = 50, task_type: str = None, search: str = None) -> Optional[List]:
    params = {"limit": limit}
    if task_type:
        params["task_type"] = task_type
    if search:
        params["search"] = search
    return _get("/prompts/library", params)


def get_similar_prompts(query: str, k: int = 5) -> Optional[Dict]:
    return _get("/prompts/similar", {"q": query, "k": k})


def get_templates(task_type: str = None) -> Optional[List]:
    endpoint = f"/templates/{task_type}" if task_type else "/templates/"
    return _get(endpoint)


def get_dashboard_stats() -> Optional[Dict]:
    return _get("/dashboard/stats")


def get_models() -> List[str]:
    result = _get("/prompts/models")
    if result:
        return result.get("models", [])
    return [
        "llama-3.1-8b-instant",
        "llama3-8b-8192",
        "mixtral-8x7b-32768",
    ]


def delete_prompt(prompt_id: int) -> Optional[Dict]:
    return _delete(f"/prompts/library/{prompt_id}")


def get_prompt_by_id(prompt_id: int) -> Optional[Dict]:
    return _get(f"/prompts/library/{prompt_id}")


def auto_optimize_full_cycle(task_type: str, initial_prompt: str, input_context: str = "", model: str = None, num_variants: int = 3) -> Optional[Dict]:
    payload = {
        "task_type": task_type,
        "initial_prompt": initial_prompt,
        "input_context": input_context,
        "model": model,
        "num_variants": num_variants
    }
    return _post("/optimize/full-cycle", payload)

def register_user(username: str, password: str) -> Optional[Dict]:
    payload = {"username": username, "password": password}
    return _post("/auth/register", payload)

def login_user(username: str, password: str) -> Optional[Dict]:
    payload = {"username": username, "password": password}
    return _post("/auth/login", payload)



