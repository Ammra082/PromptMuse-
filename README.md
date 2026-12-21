# 🎭 PromptMuse — Intelligent Prompt Engineering Assistant

PromptMuse is a full-stack AI application that helps you **write, test, optimize, compare, score, save, and track prompts** for large language models. With the recent v2.0 upgrade, it now acts as an automated, experiment-driven optimization system.

## ✨ Features

| Feature | Description |
|---|---|
| 🔐 **Authentication** | Secure local user registration and login to protect your workspace |
| 🧪 **Prompt Playground** | Test prompts with full parameter control (model, temp, max_tokens, top_p) |
| 📋 **Templates** | 12 expert templates across 6 task types with editable fields |
| ✨ **Auto-Optimizer** | Automated prompt generation, execution, evaluation, and ranking using LLM-as-a-judge |
| ⚖️ **Comparison** | Side-by-side comparison of 2–5 prompt variants |
| 🏷️ **Scoring** | 6-dimension LLM-as-judge evaluation (relevance, clarity, structure, tone, hallucination risk, efficiency) |
| 📚 **Library** | Save prompts, tag them, search history, FAISS semantic retrieval |
| 📊 **Dashboard** | Activity stats, score trends, task type distribution |

## 🏗️ Architecture

```
PromptMuse/
├── backend/           # FastAPI backend
│   ├── main.py        # App entrypoint
│   ├── config.py      # Settings (env vars)
│   ├── database/      # SQLAlchemy + SQLite
│   ├── routes/        # API route handlers
│   ├── schemas/       # Pydantic models
│   ├── services/      # Business logic (auth, optimizer, retrieval)
│   │   └── llm/       # Provider abstraction (Groq → OpenAI/HF later)
│   └── utils/
├── frontend/          # Streamlit frontend
│   ├── app.py         # Home page
│   ├── pages/         # Multi-page app (Playground, Optimizer, Auth, etc)
│   ├── components/    # Reusable UI helpers
│   └── api_client.py  # HTTP client for FastAPI
├── data/              # SQLite DB, FAISS index, and users.json
├── templates/         # Prompt template JSON
├── .env               # Your secrets (not committed)
└── requirements.txt
```

## 🚀 Quick Start

### 1. Clone / navigate to the project

```bash
cd e:\PromptMuse
```

### 2. Create and activate a virtual environment (recommended)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Mac/Linux
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
copy .env.example .env
```

Edit `.env` and add your **Groq API key** (get one free at https://console.groq.com):

```env
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_your_actual_key_here
GROQ_MODEL=llama3-8b-8192
```

### 5. Run the backend

```bash
uvicorn backend.main:app --reload --port 8000
```

Backend will be available at:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

### 6. Run the frontend (new terminal)

```bash
streamlit run frontend/app.py
```

Frontend will open at: http://localhost:8501

---

## 🔑 Getting a Groq API Key

1. Go to https://console.groq.com
2. Sign up (free)
3. Create an API key
4. Paste it in your `.env` file as `GROQ_API_KEY=...`

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/auth/login` | Login user |
| POST | `/auth/register` | Register user |
| POST | `/optimize/full-cycle`| Run auto-optimization experiment |
| POST | `/prompts/run` | Run a prompt |
| POST | `/prompts/compare` | Compare prompt variants |
| POST | `/prompts/score` | Score a prompt+output |
| POST | `/prompts/save` | Save to library |
| GET | `/prompts/history` | Experiment history |
| GET | `/prompts/library` | Saved prompts |
| GET | `/prompts/similar?q=...` | FAISS semantic search |
| GET | `/templates/` | All templates |
| GET | `/templates/{task_type}` | Templates by type |
| GET | `/dashboard/stats` | Dashboard analytics |

---

## ➕ Adding a New LLM Provider

1. Create `backend/services/llm/openai_provider.py` implementing `BaseLLMProvider`
2. Add an entry in `backend/services/llm/factory.py`
3. Set `LLM_PROVIDER=openai` and `OPENAI_API_KEY=...` in `.env`

---

## 🧪 Supported Groq Models

| Model | Context | Notes |
|-------|---------|-------|
| `llama3-8b-8192` | 8K | Fast, default |
| `llama3-70b-8192` | 8K | High quality |
| `mixtral-8x7b-32768` | 32K | Long context |
| `gemma-7b-it` | 8K | Google Gemma |

---

## 🗃️ Database

SQLite database is stored at `data/promptmuse.db`. Tables:
- `prompt_templates` — predefined templates
- `prompts` — saved prompt library
- `prompt_versions` — version history
- `experiments` — all prompt runs
- `experiment_outputs` — LLM outputs + token counts
- `scores` — dimension scores
- `tags` — prompt tags
- `prompt_tags` — many-to-many join
- `optimization_sessions` — Core optimization runs
- `optimization_variants` — Generated strategies
- `optimization_runs` — Execution results for variants
- `optimization_evaluations` — LLM-as-judge scores
- `optimization_rankings` — Final variant rankings

Users are stored locally in a secure `data/users.json` file.

---

## 🧠 Embeddings & FAISS

When you save a prompt to the library, it is automatically:
1. Embedded using `sentence-transformers/all-MiniLM-L6-v2`
2. Added to a FAISS flat-L2 index persisted at `data/faiss_index/`

Use the **Similar Search** tab in the Library to find semantically related prompts.

## Reproducing the scoring checks

Run `python -m pytest tests/test_judge.py` after installing dependencies and pytest. This uses mock responses only. Choose 2–6 variants including the original. Failures and malformed scores are excluded, and the UI displays their count. If none are valid the API returns 502 without a ranking. Only the five task-weighted dimensions determine the ranking. Treat the result as a model judgment for that run.
