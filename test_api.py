"""Quick smoke test for all major API endpoints."""
import httpx
import json

BASE = "http://localhost:8000"

def test(label, method, url, payload=None):
    try:
        if method == "GET":
            r = httpx.get(url, timeout=30)
        else:
            r = httpx.post(url, json=payload, timeout=60)
        status = "✅" if r.status_code == 200 else "❌"
        print(f"{status} [{r.status_code}] {label}")
        return r.json() if r.status_code == 200 else None
    except Exception as e:
        print(f"❌ {label}: {e}")
        return None

print("=" * 55)
print("PromptMuse API Smoke Test")
print("=" * 55)

# Health
test("GET /health", "GET", f"{BASE}/health")

# Templates
templates = test("GET /templates/", "GET", f"{BASE}/templates/")
if templates:
    print(f"   -> {len(templates)} templates loaded")

# Run prompt
result = test("POST /prompts/run", "POST", f"{BASE}/prompts/run", {
    "prompt": "Say exactly: PromptMuse is working!",
    "temperature": 0.0,
    "max_tokens": 20,
    "task_type": "custom",
    "save": True
})
exp_id = None
if result:
    print(f"   -> Model: {result['model']}")
    print(f"   -> Output: {result['output'].strip()[:60]}")
    print(f"   -> Latency: {result['latency_ms']:.0f}ms")
    exp_id = result.get("experiment_id")

# History
hist = test("GET /prompts/history", "GET", f"{BASE}/prompts/history?limit=5")
if hist:
    print(f"   -> {len(hist)} experiments in history")

# Optimize
opt = test("POST /prompts/optimize", "POST", f"{BASE}/prompts/optimize", {
    "prompt": "Write a summary",
    "focus": "clarity",
    "task_type": "summarization"
})
if opt:
    print(f"   -> Optimized length: {len(opt['optimized'])} chars")

# Score
if result:
    score = test("POST /prompts/score", "POST", f"{BASE}/prompts/score", {
        "prompt": result["prompt"],
        "output": result["output"],
        "task_type": "custom",
        "experiment_id": exp_id
    })
    if score:
        print(f"   -> Overall score: {score['overall']}/10")

# Save
saved = test("POST /prompts/save", "POST", f"{BASE}/prompts/save", {
    "title": "Test Prompt",
    "content": "Say exactly: PromptMuse is working!",
    "task_type": "custom",
    "notes": "Smoke test",
    "tags": ["test", "smoke"]
})
if saved:
    print(f"   -> Saved with ID: {saved['id']}")

# Dashboard
dash = test("GET /dashboard/stats", "GET", f"{BASE}/dashboard/stats")
if dash:
    print(f"   -> Total experiments: {dash['total_experiments']}")
    print(f"   -> Total saved: {dash['total_prompts_saved']}")

print("=" * 55)
print("All tests complete!")
