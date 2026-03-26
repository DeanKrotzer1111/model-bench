# ModelBench

LLM Evaluation & Observability Platform. A self-hosted alternative to Braintrust/Langfuse for running, scoring, and comparing LLM evaluations.

## Features

- **Dataset Management** -- Upload CSV/JSONL, version datasets, train/test splits
- **Multi-Model Evaluation** -- Run evals against Claude, OpenAI, Ollama (local models)
- **Scoring Suite** -- Exact match, BLEU, ROUGE, semantic similarity, LLM-as-judge
- **Regression Detection** -- Automatic alerts when scores drop below threshold
- **Comparison Views** -- Side-by-side output and score comparison across runs
- **Python SDK** -- Programmatic access with `@eval` decorator and CI integration
- **Dashboard** -- Real-time charts and drill-down into individual results

## Quick Start

```bash
# 1. Copy env file
cp .env.example .env
# Edit .env with your API keys

# 2. Start everything
make build
make up

# 3. Open the dashboard
open http://localhost:3000
```

## Architecture

| Component | Port | Description |
|-----------|------|-------------|
| Frontend  | 3000 | Next.js 14 + Tailwind + Recharts |
| Backend   | 8000 | FastAPI + async SQLAlchemy |
| Database  | 5432 | PostgreSQL 16 |

## Development

```bash
# Backend
make install-backend
make dev-backend

# Frontend
make install-frontend
make dev-frontend

# Tests
make test-local

# SDK
make install-sdk
```

## API Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/datasets` | List datasets |
| POST | `/api/datasets` | Create dataset |
| POST | `/api/datasets/:id/versions/:v/upload` | Upload CSV/JSONL |
| POST | `/api/evals` | Start eval run |
| GET | `/api/evals/:id` | Get run with results |
| POST | `/api/results/compare` | Compare multiple runs |
| GET | `/api/results/:id/regression` | Check for regressions |

## Project Structure

```
model-bench/
  backend/          FastAPI application
    src/
      api/          REST endpoints
      datasets/     Dataset models, CRUD, schemas
      runner/       Eval execution engine + model providers
      scorers/      Scoring implementations
      alerts/       Regression detection
      db/           Database setup + migrations
      config/       Settings
    tests/          Pytest suite
  frontend/         Next.js application
    src/
      app/          App Router pages
      components/   Reusable UI components
      lib/          API client + types
  sdk/              Python SDK package
    modelbench/
      client.py     REST client
      decorators.py @eval decorator
      ci.py         CI pipeline helpers
```
