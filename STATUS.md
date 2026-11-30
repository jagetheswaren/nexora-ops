# NEXORA OPS — Build & Verification Status

## Milestone Checklist

### M1: Foundation — DONE
- **Evidence**: `uvicorn app.main:app` `/health` returns `200 OK` (`database: sqlite`, `database_connected: true`), `/docs` OpenAPI active, `.github/workflows/ci.yml` configured.
- **Real vs Mock**: Real FastAPI server + real SQLAlchemy SQLite database connection (with PostgreSQL fallback support).

### Canvas UI Shell (Frontend M5 Base) — DONE
- **Evidence**:
  - `npm run lint` (`0` errors) and `npm run build` (`✓ built in 1.72s`).
  - Browser verification at `1440x900` and `390x844`: `0` console errors, `0` failed requests, orthogonal `1px` `smoothstep` edges (`borderRadius: 8`, `ArrowClosed` arrowheads, `#26262A` inactive, `#8E8E93` completed, `#D4FF3A` active).
- **Real vs Mock**: Top bar `/health` indicator is connected to the live FastAPI backend; Canvas scenario runs and Inspector timeline currently use seeded structures in `frontend/src/data/seedScenarios.ts` (`demo data`) until M6 wires the Canvas directly to M2–M5 backend APIs and WebSockets.

### M2: Real Data Layer — DONE
- **Evidence**:
  - Alembic migration `4718025aa04a_initial_schema.py` applied (`alembic upgrade head`).
  - Seed script (`python -m app.seed`) output: `{'agents': 6, 'suppliers': 8, 'inventory': 40, 'orders': 12, 'budgets': 5, 'tickets': 60, 'employees': 25, 'incidents': 1, 'runs': 1, 'policies': 3, 'integrations': 3}`.
  - `ruff check app tests` -> `All checks passed!`.
  - `pytest -v` -> `8 passed` (`test_trust_engine.py`, `test_api_m2.py`, `test_health.py`).
  - Live API checks (`http://127.0.0.1:8000/api/v1`): `/agents` (`6`), `/company/summary` (`suppliers=8`, `inventory_skus=40`, `low_stock_skus=1`, `open_orders=12`, `departments=5`, `open_tickets=25`, `employees=25`), `/runs` (`1`), `/policies` (`3`), `/integrations` (`slack`, `google_sheets`, `gmail` all `"not_configured"`).
- **Real vs Mock**: Real SQLite/PostgreSQL database, real Alembic migrations, real REST endpoints, real rule-based Trust Engine persisting `trust_events` and `audit_logs`.

### M3–M9: Pending
- **M3 (AI Gateway)**: Blocked on missing LLM provider credential (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, or local `ollama` install).
- **M4–M9**: Queued after M3 unblocks.

---

## BLOCKERS (Action Required Before M3+)

1. **LLM Provider Credential or Local Ollama (Blocks M3 live LLM call requirement)**:
   - Checked workspace `.env`, `backend/.env`, `where.exe ollama`, and env vars: **no `.env` file, no `ollama` binary, and no `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` / `GEMINI_API_KEY` are present**.
   - **Action needed**: Add an `ANTHROPIC_API_KEY` (or `OPENAI_API_KEY` / `GEMINI_API_KEY`) to `backend/.env`, OR install and start local `ollama` (`ollama pull llama3.2`), and confirm which provider you want used for M3.
2. **External Integration Credentials (Optional — for M7)**:
   - Slack (`SLACK_BOT_TOKEN`, `SLACK_SIGNING_SECRET`), Google Cloud OAuth (Sheets/Gmail), and GitHub OAuth credentials are not configured; integrations honestly report `not_configured`.
3. **GitHub CLI (`gh`) (Optional — for automated PR/release in M9)**:
   - `gh` is not installed (`winget install GitHub.cli` + `gh auth login`).
