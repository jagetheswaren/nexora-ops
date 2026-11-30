# NEXORA OPS — Build & Verification Status

## Milestone Checklist

### M1: Foundation — DONE
- FastAPI `/health`, `/docs`, SQLAlchemy 2.0 PostgreSQL + SQLite fallback, CI workflow.

### Canvas UI Shell (Frontend M5 Base) — DONE
- Mission Control canvas (`#0B0B0C` + `#D4FF3A`), 5-view bottom dock, `1px` smoothstep edges, replay scrubber, Inspector timeline.
- Connected to `/health`; scenario timeline reads `seedScenarios.ts` (`demo data`) until Slice 2 wires live API/WebSocket state.

### M2: Real Data Layer (Extended Seed + Trust Engine) — DONE
- `python -m app.seed` row counts: `agents: 6`, `suppliers: 8`, `inventory: 40`, `orders: 12`, `budgets: 5`, `tickets: 60`, `employees: 25`, `incidents: 30`, `runs: 30`, `shadow_decisions: 60`, `precedents: 15`, `policies: 3`, `integrations: 3`.
- Promotion boundary verified (`procurement` 19/20, `support` 28/26).

### M3: AI Gateway — CORRECTION APPLIED; LIVE CALL BLOCKED ON MISSING KEY / OLLAMA
- **Pricing Correction (`backend/app/gateway/pricing.py`)**: Removed unverified cloud pricing claims. Only local Ollama (`qwen2.5:3b`, `qwen2.5:7b` at `$0.00`) is populated; all cloud models return `None` (`cost_usd = NULL` in DB) until verified from live responses or official pricing tables.
- **Dynamic Model Discovery**: `list_models()` is implemented on `GeminiProvider`, `AnthropicProvider`, and `OllamaProvider` (`GET /api/v1/gateway/models`); live `models.list()` awaits `GEMINI_API_KEY`.
- **Rate-Limit Backoff, Fallback & Secret Redaction**: Serialized queue + exponential backoff before fallback; secret redaction verified in tests.

### Fast Track Slice 1 (`supplier-delay` Backend E2E) — IMPLEMENTED & OFFLINE-TESTED
- **Agents (`backend/app/agents/`)**: `OrchestratorAgent`, `ProcurementAgent`, `FinanceAgent`, and `CriticAgent` subclassing `BaseAgent`, returning schema-validated JSON with `reasoning` and `confidence`.
- **Deterministic Twin (`backend/app/twin/simulator.py`)**: Stockout Monte Carlo (1,000 seeded iterations), days-of-stock, and before/after risk scoring.
- **Authority Gate (`backend/app/policy/gate.py`)**: Evaluates autonomy level, spend limit, risk limit, remaining budget, single-order cap, and unresolved objections into `AUTO_EXECUTE | REQUIRE_APPROVAL | BLOCKED`.
- **Workflow Runner & Routes (`backend/app/workflow/runner.py`, `backend/app/api/routes/slice1.py`, `backend/app/websocket/hub.py`)**: `POST /api/v1/scenarios/supplier-delay/start`, `POST /api/v1/runs/{run_id}/approve`, `POST /api/v1/runs/{run_id}/reject`, `WS /ws/live`, `WS /ws/runs/{run_id}`.
- **Verification**: `ruff check app tests` (`All checks passed!`) and `pytest -v` (`18 passed in 14.38s`). Note: Slice 1 pipeline tests ran against a test-only sequence fixture (`FakeSlice1SequenceProvider`) because no live `GEMINI_API_KEY` or Ollama instance is present.

---

## BLOCKERS (User Action Required)

1. **Missing `backend/.env` & `GEMINI_API_KEY` / Ollama (Blocks live `models.list()` and live Slice 1 execution)**:
   - Verified `Test-Path "backend\.env"` is `False` and `where.exe ollama` returned not found.
   - **Action**:
     ```powershell
     Copy-Item backend\.env.example backend\.env
     # Edit backend\.env to set AI_PROVIDER=gemini and GEMINI_API_KEY=<your-key>
     ```
     Optionally install Ollama (`winget install Ollama.Ollama`) and run `ollama pull qwen2.5:3b` for offline fallback.
2. **GitHub Remote & `gh` CLI Missing (`git remote -v` is empty, `where.exe gh` not found)**:
   - All commits are currently local only.
   - **Action** (recommended):
     ```powershell
     winget install GitHub.cli
     gh auth login
     gh repo create nexora-ops --public --source=. --remote=origin --push
     ```
     Or add an existing remote manually and run `git push -u origin main`.
