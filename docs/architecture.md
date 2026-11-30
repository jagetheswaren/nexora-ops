# NEXORA OPS Architecture

## Core Layers
1. **Client (`frontend/`)**: Vite, React 18, TypeScript, React Router, TanStack Query, Zustand, Tailwind CSS.
2. **API Gateway (`backend/app/`)**: FastAPI, Pydantic v2, WebSockets, JWT RBAC (planned Milestone 4).
3. **Orchestration (`backend/app/agents/`)**: LangGraph multi-agent state graph and 8 specialist agent roles (planned Milestone 4/6).
4. **Persistence (`backend/app/database/`)**: SQLAlchemy 2.0 supporting PostgreSQL primary and SQLite local fallback (`sqlite:///./nexora.db`).
