# NEXORA OPS — Build & Verification Status

## DECISIONS (Autonomous Mode)
1. **Dynamic provider selection at startup (`config.py`, `main.py`)**: If `GEMINI_API_KEY` in `backend/.env` is non-empty (logging only its length), primary defaults to `gemini` with `ollama` fallback; when empty, primary defaults to `ollama` so zero-key local runs skip unnecessary cloud retries.
2. **Preserve `backend/tests/test_gateway.py` 503 test isolation**: Overrode `OLLAMA_BASE_URL` and cleared `GEMINI_API_KEY`/`ANTHROPIC_API_KEY` inside `test_gateway_returns_503_without_credentials` so local Ollama processes cannot break CI/unit isolation.
3. **Frontend API hydration strategy (`frontend/src/services/api.ts`, `missionStore.ts`)**: Joined `/api/v1/runs` with `/api/v1/incidents` and `/api/v1/agents` client-side instead of altering existing M2 response schemas, keeping all M2 API contracts and tests intact.
4. **Removed static `seedScenarios.ts` mock store**: Replaced Canvas/Inspector/Feed `"demo data"` with live SQLite/PostgreSQL API state and `/ws/runs/{run_id}` WebSocket + polling fallback so the UI never presents mock data as live.
5. **Cancelled 3.5-hour Ollama download stall & progressed Slice 2–4**: Cancelled `OllamaSetup.exe` (1.81 GB) download after measuring `146.1 KB/s` (`3h32m ETA`), logged it as a blocker, and continued shipping Slices 2–4 without stalling.
6. **Added `:5174` to default CORS origins (`config.py`, `.env.example`)**: Port `5173` was occupied by an existing Vite process during local browser verification, so allowing `5174` ensures Vite fallback ports work seamlessly without killing unrelated dev processes.
7. **Extracted shared workflow outcome/gate helpers (`backend/app/workflow/common.py`)**: Unified `record_step`, `finalize_outcome`, and `apply_gate_and_finish` across both `supplier-delay` and `ticket-spike` workflows to avoid logic duplication.
8. **Optional `ADMIN_PASSWORD` enforcement (`backend/app/core/security.py`)**: Enforces `hmac.compare_digest` (`401` on mismatch) via `require_admin` across all mutating endpoints (`/scenarios/*`, `/runs/*/approve|reject`, `/agents/*/promote|trust-evaluate`, `/policies/*`, `/integrations/slack/notify`), while allowing `open_local` mode when unset.
9. **Launch Hardening & Global Real-Time Sync (`main.py`, `security.py`, `governance.py`, `missionStore.ts`)**: Added `SecurityHeadersMiddleware`, `RateLimitMiddleware` (`429` + `Retry-After`), startup `hub.set_loop` + auto-seed when empty, `GET /api/v1/company/overview`, global `/ws/live` WebSocket subscription, `frontend/Dockerfile`, and 3-service `docker-compose.yml` + `render.yaml`.

---

## Milestone Checklist

### M1: Foundation — DONE
- FastAPI `/health`, `/docs`, SQLAlchemy 2.0 PostgreSQL + SQLite fallback, CI workflow.

### Canvas UI Shell (Frontend M5 Base) — DONE
- Mission Control canvas (`#0B0B0C` + `#D4FF3A`), 5-view bottom dock, `1px` smoothstep edges, replay scrubber, Inspector timeline.

### M2: Real Data Layer (Extended Seed + Trust Engine) — DONE
- `python -m app.seed` row counts verified: `agents: 6`, `suppliers: 8`, `inventory: 40`, `orders: 12`, `budgets: 5`, `tickets: 60`, `employees: 25`, `incidents: 30`, `runs: 30`, `shadow_decisions: 60`, `precedents: 15`, `policies: 3`, `integrations: 3`.

### M3: AI Gateway — OFFLINE HARDENING COMPLETE; LIVE MODEL CALL BLOCKED
- **Pricing Correction (`backend/app/gateway/pricing.py`)**: Cloud models return `None` (`cost_usd = NULL` in DB) until verified from live responses or official docs; only local Ollama (`qwen2.5:3b`, `qwen2.5:7b` at `$0.00`) is priced.

### Fast Track Slice 1 (`supplier-delay` Backend E2E) — STRUCTURALLY DONE; LIVE LLM BLOCKED
- `OrchestratorAgent`, `ProcurementAgent`, `FinanceAgent`, `CriticAgent`, `simulate_supplier_delay`, `evaluate_authority_gate`, `execute_supplier_delay_run`, `decide_waiting_run`, and `/ws/runs/{run_id}` + `/ws/live` merged to `main`.

### Fast Track Slice 2 (Frontend on Real API) — DONE (PR #1 Merged)
- Canvas, Boardroom, Approvals, and Roster wired to FastAPI + WebSocket (`13cef35`).

### Fast Track Slice 3 (Support & HR/Ops, Ticket Spike, Twin Lab, Audit, Replay, Brief) — DONE (PR #2 Merged)
- `SupportAgent`, `HROpsAgent`, `simulate_ticket_spike`, `POST /api/v1/scenarios/ticket-spike/start`, `POST /api/v1/twin/what-if`, `GET /api/v1/runs/{run_id}/brief`, **Twin Lab** (`/twin`), **Audit Ledger** (`/audit`), step-by-step Play/Pause replay, and Brief Export (`796bd26`).

### Fast Track Slice 4 (Slack, PO CSV, Admin Password, 5 CI Evals, Deploy, README, v1.0.0) — DONE
- **Backend**: `backend/app/integrations/slack.py` (`not_configured` when `SLACK_WEBHOOK_URL` empty), `GET /api/v1/orders/export.csv`, `POST /api/v1/auth/verify` (`ADMIN_PASSWORD`), `GET /api/v1/integrations/status`.
- **Frontend**: `IntegrationsPage.tsx` (`/integrations`), `SettingsPage.tsx` (`/settings`).
- **5 CI Evals (`backend/evals/run_evals.py`)**: Added to `.github/workflows/ci.yml`.
- **Deploy & Docs**: `backend/Dockerfile`, `docker-compose.yml`, `render.yaml`, `frontend/vercel.json`, `README.md`.
- **Command Output**:
  - `ruff check app tests evals` -> `All checks passed!`
  - `pytest -v` -> `26 passed in 18.57s` (including `test_security_headers_and_company_overview`, `test_admin_guard_enforced_across_mutating_routes`, `test_rate_limiter_triggers_429`)
  - `python -m evals.run_evals` -> `All 5 eval scenarios passed.`
  - `npm run lint` -> exit `0`; `npm run build` -> built in `2.01s` (`✓ 2706 modules transformed`)
  - Chrome 1440×900 on `http://127.0.0.1:5174/` & `/integrations`: `0` HTTP errors, `0` console errors (`live ws` indicator active + `Department Budgets (5)` & `Low-Stock Watchlist (1)` rendered).

---

## Real vs. Not Configured Matrix

| Feature | Status | Details |
|---|---|---|
| FastAPI + SQLAlchemy + Alembic + 30-run seed | **Real & Verified** | Live SQLite DB, Postgres fallback tested |
| Twin Monte Carlo + Authority Gate + Trust Engine | **Real & Verified** | 1,000-iteration seeded simulator, L0–L4 promotion/demotion |
| WebSocket + Canvas / Boardroom / Approvals / Roster / Twin Lab / Audit | **Real & Verified** | Verified in Chrome against `http://127.0.0.1:8000` |
| PO CSV Export (`GET /api/v1/orders/export.csv`) & Brief Export (`.md`) | **Real & Verified** | 13 CSV lines (12 orders + header) |
| Admin Password Guard (`ADMIN_PASSWORD`) | **Implemented / `not_configured` in `.env`** | Code enforced (`401` test passes); empty in local `.env` (`open_local`) |
| Slack Incoming Webhook (`SLACK_WEBHOOK_URL`) | **Implemented / `not_configured` in `.env`** | Code + mock test verified; empty in local `.env` |
| Live LLM Calls (Gemini / Ollama) | **BLOCKED (Not Configured)** | See `BLOCKERS` below |
| Render / Vercel Cloud Deployment | **Config Ready / Not Deployed** | `render.yaml`, `Dockerfile`, `vercel.json` committed; awaits account login |

---

## BLOCKERS (Active)

1. **No Live AI Model Available (`GEMINI_API_KEY` empty & `qwen2.5:0.5b` pull at `51%`)**:
   - `GEMINI_API_KEY` in `backend/.env` is empty (`GEMINI_API_KEY_LEN=0`).
   - Ollama v0.40.19 (`C:\Users\jaget\AppData\Local\Programs\Ollama\ollama.exe`) is running headless on `127.0.0.1:11434`. `ollama pull qwen2.5:0.5b` reached `204 MB / 397 MB (51%)` at `107 KB/s` (`~30m` remaining ETA on this connection). Cached blobs are saved in `~/.ollama/models/blobs` to resume anytime.
2. **External Credentials Requiring User Account Login**:
   - `SLACK_WEBHOOK_URL` (Slack app incoming webhook creation).
   - Render & Vercel dashboard login/deployment.
