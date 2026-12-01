# NEXORA OPS — Build & Verification Status

## DECISIONS (Autonomous Mode)
1. **Dynamic provider selection at startup (`config.py`, `main.py`)**: If `GEMINI_API_KEY` in `backend/.env` is non-empty (logging only its length), primary defaults to `gemini` with `ollama` fallback; when empty, primary defaults to `ollama` so zero-key local runs skip unnecessary cloud retries.
2. **Preserve `backend/tests/test_gateway.py` 503 test isolation**: Overrode `OLLAMA_BASE_URL` and cleared `GEMINI_API_KEY`/`ANTHROPIC_API_KEY` inside `test_gateway_returns_503_without_credentials` so local Ollama processes cannot break CI/unit isolation.
3. **Frontend API hydration strategy (`frontend/src/services/api.ts`, `missionStore.ts`)**: Joined `/api/v1/runs` with `/api/v1/incidents` and `/api/v1/agents` client-side instead of altering existing M2 response schemas, keeping all M2 API contracts and tests intact.
4. **Removed static `seedScenarios.ts` mock store**: Replaced Canvas/Inspector/Feed `"demo data"` with live SQLite/PostgreSQL API state and `/ws/runs/{run_id}` WebSocket + polling fallback so the UI never presents mock data as live.
5. **Cancelled 3.5-hour Ollama download stall & progressed Slice 2–4**: Cancelled `OllamaSetup.exe` (1.81 GB) download after measuring `146.1 KB/s` (`3h32m ETA`), logged it as a blocker, and continued shipping Slices 2–4 without stalling.
6. **Added `:5174` to default CORS origins (`config.py`, `.env.example`)**: Port `5173` was occupied by an existing Vite process during local browser verification, so allowing `5174` ensures Vite fallback ports work seamlessly without killing unrelated dev processes.
7. **Extracted shared workflow outcome/gate helpers (`backend/app/workflow/common.py`)**: Unified `record_step`, `finalize_outcome`, and `apply_gate_and_finish` across both `supplier-delay` and `ticket-spike` workflows to avoid logic duplication.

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

### Fast Track Slice 2 (Frontend on Real API) — DONE (PR #1 Merged)
- Wired Canvas, Incident Feed, Inspector Drawer, Timeline Scrubber, **Boardroom** (`/boardroom`), **Approvals** (`/approvals`), and **Roster** (`/roster`) to FastAPI + WebSocket.
- **Verification**: `npm run lint` (`0` errors), `npm run build` (`3.25s`), Chrome 1440×900 (`0` JS/HTTP errors across all 4 routes), CI green (`13cef35`).

### Fast Track Slice 3 (Support & HR/Ops, Ticket Spike, Twin Lab, Audit, Replay, Brief) — DONE
- Added `SupportAgent` (`backend/app/agents/support.py`), `HROpsAgent` (`backend/app/agents/hr_ops.py`), `simulate_ticket_spike` (`backend/app/twin/simulator.py`), `execute_ticket_spike_run` (`backend/app/workflow/ticket_spike.py`), and `POST /api/v1/scenarios/ticket-spike/start`, `POST /api/v1/twin/what-if`, `GET /api/v1/runs/{run_id}/brief` (`backend/app/api/routes/slice3.py`).
- Added frontend **Twin Lab** (`/twin`), **Audit Ledger** (`/audit`), step-by-step Play/Pause replay scrubber (`TimelineScrubber.tsx`), `Delay 9d` / `3x Tickets` launchers (`IncidentFeed.tsx`), and **Export Brief (.md)** download buttons (`ApprovalsPage.tsx`, `BoardroomPage.tsx`).
- **Command Output**:
  - `ruff check app tests` -> `All checks passed!`
  - `pytest -v` -> `20 passed in 9.76s` (Slice 3 pipeline tested with `FakeTicketSpikeSequenceProvider` stub)
  - `npm run lint` -> exit `0`; `npm run build` -> built in `1.88s` (`✓ 2705 modules transformed`)
  - Chrome 1440×900 on `http://127.0.0.1:5174`: `0` HTTP errors, `0` console errors across `/twin` (Supplier Delay `46.2 -> 12` & Ticket Spike `45.5 -> 3.5`), `/audit` (`Events (4)`), `/approvals` (`Export Brief (.md)` + `RUN-4521`), and `/` (`32 runs`, replay controls).

---

## BLOCKERS (Active)

1. **No Live AI Model Available Yet (Blocks STEP A Live `models.list()` & Live LLM Execution)**:
   - `GEMINI_API_KEY` in `backend/.env` is empty (`AI_PROVIDER=ollama`, `GEMINI_API_KEY_LEN=0`).
   - Attempted automated `winget install Ollama.Ollama` and direct `curl.exe` download of `OllamaSetup.exe` v0.40.19 (`1,953,925,384` bytes / `1.81 GB`). Bandwidth on this network measured `146.1 KB/s` (`3h 32m` ETA for installer alone, before pulling `qwen2.5:3b`). Cancelled download to avoid multi-hour stall.
   - **To Unblock**: Either paste `GEMINI_API_KEY=<key>` in `backend/.env` (backend automatically selects Gemini primary on restart) or install Ollama on faster network + run `ollama pull qwen2.5:3b`.
