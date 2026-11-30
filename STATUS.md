# NEXORA OPS — Build & Verification Status

## DECISIONS (Autonomous Mode)
1. **Dynamic provider selection at startup (`config.py`, `main.py`)**: If `GEMINI_API_KEY` in `backend/.env` is non-empty (logging only its length), primary defaults to `gemini` with `ollama` fallback; when empty, primary defaults to `ollama` so zero-key local runs skip unnecessary cloud retries.
2. **Preserve `backend/tests/test_gateway.py` 503 test isolation**: Overrode `OLLAMA_BASE_URL` and cleared `GEMINI_API_KEY`/`ANTHROPIC_API_KEY` inside `test_gateway_returns_503_without_credentials` so local Ollama processes cannot break CI/unit isolation.
3. **Frontend API hydration strategy (`frontend/src/services/api.ts`, `missionStore.ts`)**: Joined `/api/v1/runs` with `/api/v1/incidents` and `/api/v1/agents` client-side instead of altering existing M2 response schemas, keeping all M2 API contracts and tests intact.
4. **Removed static `seedScenarios.ts` mock store**: Replaced Canvas/Inspector/Feed `"demo data"` with live SQLite/PostgreSQL API state and `/ws/runs/{run_id}` WebSocket + polling fallback so the UI never presents mock data as live.
5. **Cancelled 3.5-hour Ollama download stall & progressed Slice 2–4**: Cancelled `OllamaSetup.exe` (1.81 GB) download after measuring `146.1 KB/s` (`3h32m ETA`), logged it as a blocker, and continued shipping Slices 2–4 without stalling.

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
- **Verification**: `ruff check app tests` (`All checks passed!`) and `pytest -v` (`18 passed in 15.66s`).

### Fast Track Slice 1 (`supplier-delay` Backend E2E) — STRUCTURALLY DONE; LIVE LLM BLOCKED
- `OrchestratorAgent`, `ProcurementAgent`, `FinanceAgent`, `CriticAgent`, `simulate_supplier_delay`, `evaluate_authority_gate`, `execute_supplier_delay_run`, `decide_waiting_run`, and `/ws/runs/{run_id}` + `/ws/live` merged to `main`.
- **Verification**: Tested end-to-end with test fixture `FakeSlice1SequenceProvider` (`18 passed` in `pytest`). Live `GET /api/v1/gateway/models` and live `supplier-delay` execution remain blocked until Ollama or `GEMINI_API_KEY` is present.

### Fast Track Slice 2 (Frontend on Real API) — DONE
- Wired Canvas, Incident Feed, Inspector Drawer, Timeline Scrubber, **Boardroom** (`/boardroom`), **Approvals** (`/approvals`), and **Roster** (`/roster`) to FastAPI + WebSocket.
- **Command Output**:
  - `npm run lint` (`eslint .`) -> exit `0` (0 errors, 0 warnings)
  - `npm run build` (`tsc -b && vite build`) -> built cleanly in `3.25s` (`✓ 2703 modules transformed`)
  - Chrome 1440×900 live verification against `http://127.0.0.1:8000` + `http://127.0.0.1:5173`: header shows `live` / `live db`, `30 runs` + `6 agents` loaded, `0` JS console errors, `0` failed HTTP requests across `/`, `/boardroom`, `/approvals`, and `/roster`.

---

## BLOCKERS (Active)

1. **No Live AI Model Available Yet (Blocks STEP A Live `models.list()` & Live `supplier-delay` Run)**:
   - `GEMINI_API_KEY` in `backend/.env` is empty (`AI_PROVIDER=ollama`, `GEMINI_API_KEY_LEN=0`).
   - Attempted automated `winget install Ollama.Ollama` and direct `curl.exe` download of `OllamaSetup.exe` v0.40.19 (`1,953,925,384` bytes / `1.81 GB`). Bandwidth on this network measured `146.1 KB/s` (`3h 32m` ETA for installer alone, before pulling `qwen2.5:3b`). Cancelled download to avoid multi-hour stall.
   - **To Unblock**: Either paste `GEMINI_API_KEY=<key>` in `backend/.env` (backend automatically selects Gemini primary on restart) or install Ollama on faster network + run `ollama pull qwen2.5:3b`.
