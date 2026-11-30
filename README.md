# NEXORA OPS

Autonomous Enterprise Operations Platform.

## Requirements
- **Node.js**: 22 LTS (see `.nvmrc`; verified compatible with Node 22+ and npm 10+)
- **Python**: 3.11+
- **Docker**: Optional (SQLite fallback runs the entire backend locally without PostgreSQL or Redis containers)
- **GitHub CLI (`gh`)**: Optional for CLI repo management

## Architecture Layout
- `frontend/`: Vite + React 18 + TypeScript + React Router + TanStack Query + Zustand
- `backend/`: FastAPI + SQLAlchemy 2.0 (PostgreSQL primary with automatic SQLite fallback)
- `docs/`: Architecture, schema, API contracts, and operational guides

## Quick Start (Local, No Docker Required)

### 1. Backend
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`  
Health endpoint: `http://localhost:8000/health`

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
App URL: `http://localhost:5173`

## Testing & Verification
```powershell
# Backend tests
cd backend
pytest

# Frontend lint & production build
cd frontend
npm run lint
npm run build
```

## AI Execution Modes
- `demo` (default): deterministic workflow execution with real database persistence and zero API keys required.
- `cloud`: configurable cloud LLM provider.
- `local`: optional Ollama endpoint (`http://localhost:11434`).
