# NEXORA OPS — Autonomous Enterprise Operations Command Platform

NEXORA OPS is a multi-agent autonomous operations console built around **Earned Autonomy (L0–L4)**, **Digital Twin Monte Carlo simulation**, and an explainable **Authority Gate**.

## Architecture

- **Mission Control Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, React Flow (`@xyflow/react`), Zustand, TanStack Query.
  - **Canvas (`/`)**: Live agent collaboration graph, Incident Feed, Digital Twin & Authority Gate Inspector, step-by-step Replay Scrubber, and `Ctrl+K` command bar.
  - **Boardroom (`/boardroom`)**: Multi-agent debate transcript, stage filters, gateway LLM call telemetry, and Executive Brief export.
  - **Digital Twin Lab (`/twin`)**: Seeded 1,000-run Monte Carlo what-if sliders (`POST /api/v1/twin/what-if`) for Supplier Delay and Ticket Spike scenarios.
  - **Roster (`/roster`)**: Earned Autonomy L0–L4 agent table, spend/risk caps, 20-run / 90% promotion threshold tracking, human promotion confirmation, and Trust Events ledger.
  - **Approvals (`/approvals`)**: Escalated run review queue (`REQUIRE_APPROVAL`), inline Approve/Reject endpoints, and Markdown Executive Brief export.
  - **Audit Ledger (`/audit`)**: Filterable audit trail across incidents, trust transitions, approvals, and integrations.
  - **Integrations (`/integrations`) & Settings (`/settings`)**: Slack webhook alert dispatch, Purchase Order CSV export (`GET /api/v1/orders/export.csv`), and `.env`-backed `ADMIN_PASSWORD` verification.
- **FastAPI Backend (`backend/`)**: SQLAlchemy 2.0 + Alembic migrations (PostgreSQL primary with automatic SQLite fallback), WebSocket event hub (`/ws/live`, `/ws/runs/{run_id}`), AI Gateway (Gemini / Ollama / Anthropic fallback, input firewall, MCP tool permissions, structured JSON validation), and 5 CI eval scenarios (`backend/evals/run_evals.py`).

## Quick Start (Local)

### 1. Backend
```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item ..\.env.example .env
.\venv\Scripts\alembic.exe upgrade head
.\venv\Scripts\python.exe -m app.seed
.\venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```

## Environment Variables (`.env.example`)

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL URL or local `sqlite:///./nexora.db` |
| `GEMINI_API_KEY` | Enables Gemini as primary LLM provider with Ollama fallback |
| `OLLAMA_BASE_URL` | Local Ollama endpoint (`http://localhost:11434`), used as primary when `GEMINI_API_KEY` is empty |
| `SLACK_WEBHOOK_URL` | Optional Slack Incoming Webhook URL (`not_configured` when empty) |
| `ADMIN_PASSWORD` | Optional `.env` password enforced on `/api/v1/auth/verify` and `X-Admin-Password` |

## Testing & Evaluations

```powershell
# Backend lint, tests, and 5-scenario eval suite
cd backend
.\venv\Scripts\ruff.exe check app tests evals
.\venv\Scripts\pytest.exe -v
.\venv\Scripts\python.exe -m evals.run_evals

# Frontend lint and production build
cd ..\frontend
npm run lint
npm run build
```

## Deployment

- **Docker Compose**: `docker compose up --build` starts PostgreSQL + FastAPI (`docker-compose.yml`, `backend/Dockerfile`).
- **Render**: Blueprint provided in `render.yaml`.
- **Vercel**: SPA routing config provided in `frontend/vercel.json`.
