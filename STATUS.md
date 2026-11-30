# NEXORA OPS — Build & Verification Status

## Milestone Checklist

### M1: Foundation — DONE
- FastAPI `/health`, `/docs`, SQLAlchemy 2.0 PostgreSQL + SQLite fallback, CI workflow.

### Canvas UI Shell (Frontend M5 Base) — DONE
- Mission Control canvas (`#0B0B0C` + `#D4FF3A`), 5-view bottom dock, `1px` smoothstep edges, replay scrubber, Inspector timeline.
- Connected to `/health`; scenario timeline reads `seedScenarios.ts` (`demo data`) until M6 wires the real API/WebSocket.

### M2: Real Data Layer (Extended Seed + Trust Engine) — DONE
- `python -m app.seed` row counts: `agents: 6`, `suppliers: 8`, `inventory: 40`, `orders: 12`, `budgets: 5`, `tickets: 60`, `employees: 25`, `incidents: 30`, `runs: 30`, `shadow_decisions: 60`, `precedents: 15`, `policies: 3`, `integrations: 3`.
- Promotion boundary verified (`procurement` 19/20, `support` 28/26).

### M3: AI Gateway — HARDENING COMPLETE; LIVE CALL BLOCKED ON MISSING KEY / OLLAMA
- **Dynamic Model Discovery**: `list_models()` implemented on `GeminiProvider`, `AnthropicProvider`, and `OllamaProvider` (exposed at `GET /api/v1/gateway/models`), avoiding stale hardcoded model lists.
- **Sourced Pricing (`backend/app/gateway/pricing.py`, verified `2026-11-30`)**:
  - Gemini (`https://ai.google.dev/pricing`): `gemini-3.8-flash` (`$0.75 / $3.75` per 1M), `gemini-4-hydrogen` (`$1.50 / $7.50`), `gemini-4-neon` (`$3.00 / $15.00`), `gemini-3.1-pro` (`$2.00 / $12.00`).
  - Anthropic (`https://www.anthropic.com/pricing`): `claude-haiku-5-5` (`$0.10 / $0.50`), `claude-sonnet-5-5` (`$2.00 / $10.00`).
  - Ollama (`local://ollama`): `qwen2.5:3b`, `qwen2.5:7b` (`$0.00`).
  - Unknown models log `cost_usd = NULL` (Alembic migration `4b58cac1cd53`).
- **Rate-Limit Backoff, Fallback & Secret Redaction**: Serialized queue + exponential backoff on HTTP 429 / quota errors before falling back to Ollama; secret redaction verified by `test_rate_limit_backoff_ollama_fallback_and_secret_redaction`.
- **Tests**: `ruff check app tests` (`All checks passed!`) and `pytest -v` (`15 passed`).

---

## BLOCKERS (User Action Required)

1. **Missing `backend/.env` & `GEMINI_API_KEY` / Ollama (Blocks live M3 LLM call & M4–M9)**:
   - Verified `Test-Path "backend\.env"` is `False` and `where.exe ollama` returned not found.
   - **Action**:
     1) Create `backend/.env` (copy `.env.example`), set `AI_PROVIDER=gemini` and `GEMINI_API_KEY=<your-key>`.
     2) Optionally install Ollama (`winget install Ollama.Ollama`) and run `ollama pull qwen2.5:3b` for offline fallback.
2. **GitHub Remote Not Configured Yet (`git remote -v` is empty)**:
   - All commits are currently local on `main`.
   - **Action**: Create an empty repo on GitHub and run:
     ```powershell
     git remote add origin https://github.com/<YOUR_USERNAME>/NEXORA-OPS.git
     git push -u origin main
     ```
