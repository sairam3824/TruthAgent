# TruthAgent

TruthAgent is a multi-model verification app that compares model answers, extracts claims, checks for conflicts, optionally runs deeper verification, and returns a verdict with an audit trail. The repo includes a Next.js dashboard in `frontend/` and a FastAPI API in `backend/`.

## What It Does

- Fans a question out to a configurable set of models through OpenRouter
- Extracts atomic claims from each response
- Clusters agreements and conflicts across models
- Runs optional deep verification with Socratic follow-ups, semantic entropy, and Tavily-backed web evidence
- Tracks benchmark runs against a seeded hallucination corpus across multiple risk domains

## Repo Layout

- `frontend/`: Next.js 14 app router dashboard
- `backend/`: FastAPI API and verification pipeline
- `backend/data/cases/`: seeded benchmark cases
- `backend/data/benchmark_history.json`: recent benchmark run history
- `backend/data/benchmark_runs/`: detailed benchmark artifacts

## Requirements

- Node.js 18+
- Python 3.11+ recommended
- `npm` for the frontend
- `pip` and `venv` for the backend

## Quick Start

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn src.main:app --reload
```

The backend starts on `http://127.0.0.1:8000` by default.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend starts on `http://127.0.0.1:3000`.

## Environment Variables

### Backend

Create `backend/.env` from `backend/.env.example`.

```bash
APP_ENV=development
LOG_LEVEL=info
OPENROUTER_API_KEY=
TAVILY_API_KEY=
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_REFERER=https://truth-agent.local
OPENROUTER_TITLE=TruthAgent
ALLOWED_ORIGINS=http://localhost:3000
TRUSTED_HOSTS=localhost,127.0.0.1
REQUEST_TIMEOUT_SECONDS=45
SEMANTIC_SIMILARITY_THRESHOLD=0.74
SEMANTIC_ENTROPY_SAMPLES=5
ARBITRATOR_MAX_CONCURRENCY=6
ACTIVE_MODEL_KEYS=gpt-4o,gpt-4.1,claude-sonnet-4,claude-3.7-sonnet,gemini-2.5-pro,gemini-2.5-flash,llama-3.3,deepseek-r1
DOCS_ENABLED=true
```

### Frontend

Create `frontend/.env.local`.

```bash
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

## Useful Commands

### Frontend

```bash
cd frontend
npm run dev
npm run build
npm run lint
```

### Backend

```bash
cd backend
python -m pytest
```

## API Overview

- `GET /api/health`: liveness check
- `GET /api/ready`: readiness check plus dataset counts
- `GET /api/cases`: list seeded benchmark cases
- `GET /api/cases/{case_id}`: fetch one seeded case
- `GET /api/leaderboard`: current leaderboard snapshot
- `POST /api/verify`: run one verification request
- `POST /api/verify/stream`: stream verification progress as NDJSON
- `POST /api/benchmark/run`: run a benchmark batch
- `POST /api/benchmark/run/stream`: stream benchmark progress as NDJSON
- `GET /api/benchmark/history`: list recent benchmark runs
- `GET /api/benchmark/history/{run_id}`: fetch one saved benchmark artifact

## Notes

- If `OPENROUTER_API_KEY` is not set, model calls fall back to mock responses so the app still works for local UI demos.
- If `TAVILY_API_KEY` is not set, deep verification skips live web evidence and marks it as unavailable.
- `deep_verify=false` now uses a true consensus-only path instead of running the full arbitrator and trimming the result afterward.

## Deployment

The repo includes Dockerfiles for both apps:

- `backend/Dockerfile`
- `frontend/Dockerfile`

Typical deployment split:

- Backend on Railway, Fly.io, Render, or another ASGI-friendly host
- Frontend on Vercel or any Next.js-compatible host

For production, set:

- `ALLOWED_ORIGINS` to your frontend origin
- `TRUSTED_HOSTS` to your backend hostname(s)
- `DOCS_ENABLED=false` if you do not want public OpenAPI/docs endpoints

## License

This project is licensed under the MIT License. See `LICENSE`.
