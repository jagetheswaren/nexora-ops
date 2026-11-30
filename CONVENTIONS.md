# NEXORA OPS Engineering Conventions

## 1. Product Identity & Stack
- **Product Name**: `NEXORA OPS` (use consistently across repo, UI, logs, and docs).
- **Frontend**: Vite, React 18, TypeScript (strict), React Router, TanStack Query, Zustand, Tailwind CSS, Lucide icons, `@xyflow/react`, `motion`, Recharts.
- **Typography & Theme**: `Geist` (body), `Geist Mono` (IDs, numbers, code), `Bricolage Grotesque` (headings & key figures); tokens in `frontend/src/styles/tokens.css` (`#0B0B0C` base, `#D4FF3A` signal lime).
- **Navigation Layout**: Mission Control canvas-first shell — slim top bar (`Ctrl+K`, `/health`, top-right menu for `Audit`, `Integrations`, `Settings`) and 5-view bottom dock (`Canvas`, `Boardroom`, `Twin Lab`, `Roster`, `Approvals`), no left sidebar.
- **Backend**: Python 3.11+, FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic, LangGraph, PostgreSQL (primary) with automatic SQLite fallback (`sqlite:///./nexora.db`).

## 2. File & Function Size
- Keep source files concise (under ~200 lines). Split large modules into focused, single-purpose helpers.
- Functions should do one thing well with shallow nesting and early returns.

## 3. Naming
- **Python**: `snake_case` for files, functions, variables; `PascalCase` for classes and Pydantic schemas; `UPPER_SNAKE_CASE` for constants.
- **TypeScript / React**: `PascalCase` for components (`AppShell.tsx`) and types/interfaces; `camelCase` for hooks (`useHealth.ts`), stores (`uiStore.ts`), and utilities; `kebab-case` or clear domain folders (`styles/tokens.css`).
- Use plain, descriptive names (`get_low_stock_items`, `check_db_health`), never vague names (`process_data_handler`).

## 4. Folder Layout
```text
NEXORA-OPS/
├── backend/
│   ├── app/
│   │   ├── api/routes/       # Versioned FastAPI route handlers
│   │   ├── core/             # Config, security, logging, permissions
│   │   ├── database/         # SQLAlchemy connection, models, migrations
│   │   ├── agents/           # LangGraph orchestrator & 8 specialist agents
│   │   ├── simulator/        # Digital Twin state & Monte Carlo risk engine
│   │   ├── policy/           # Approval & spend policy rules
│   │   ├── integrations/     # Slack, Gmail, Sheets, GitHub adapters + mock mode
│   │   ├── schemas/          # Pydantic request/response models
│   │   ├── services/         # Domain business logic
│   │   └── websocket/        # Live execution event streaming
│   └── tests/                # Pytest test suite
├── frontend/
│   └── src/
│       ├── components/       # Shared UI primitives & layout (AppShell)
│       ├── features/         # Feature-specific modules (agents, twin, workflows)
│       ├── hooks/            # Reusable React Query & utility hooks
│       ├── pages/            # Route page components
│       ├── services/         # Typed API & WebSocket clients
│       ├── stores/           # Minimal Zustand client stores
│       ├── styles/           # Design tokens (tokens.css)
│       └── types/            # Shared TypeScript interfaces
├── docs/                     # Architecture, ER schema, API & runbooks
├── docker-compose.yml
├── CONVENTIONS.md
├── DEVELOPMENT_PROGRESS.md
└── README.md
```

## 5. Comments & Code Hygiene
- Comment **only the WHY** behind non-obvious invariants, workarounds, or thresholds.
- Never write line-by-line narration, ASCII banner blocks, emojis in source code, or unused helper abstractions.
- Never commit `.env` files, tokens, or secrets. Keep `.env.example` synchronized.

## 6. Error Handling & Logging
- Backend raises explicit HTTP errors (`HTTPException` or typed domain errors) with consistent JSON error envelopes; never swallow exceptions silently.
- Use Python's structured `logging` module rather than bare `print()` in application code.
- Frontend displays loading, empty, and error states with retry actions on every data-driven screen.

## 7. Imports & Dependency Verification
- Always verify package names and versions (`npm view <pkg> version`, `pip index versions <pkg>`) before adding dependencies.
- Group imports cleanly: standard library / framework, third-party packages, local relative/aliased modules.

## 8. Git Workflow
- Develop each milestone on a dedicated feature branch (`feat/m1-foundation`, `feat/m2-database`, etc.) and merge into `main`.
- Write small, incremental commits with descriptive imperative messages (e.g., `add backend health endpoint with sqlite fallback`).
