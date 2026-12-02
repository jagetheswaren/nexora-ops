<div align="center">

# NEXORA OPS

**Autonomous Enterprise Operations Command Platform**

[![CI](https://github.com/jagetheswaren/nexora-ops/actions/workflows/ci.yml/badge.svg)](https://github.com/jagetheswaren/nexora-ops/actions/workflows/ci.yml)
[![Pages](https://github.com/jagetheswaren/nexora-ops/actions/workflows/pages.yml/badge.svg)](https://jagetheswaren.github.io/nexora-ops/)
[![Release](https://img.shields.io/github/v/release/jagetheswaren/nexora-ops?color=D4FF3A&labelColor=141415)](https://github.com/jagetheswaren/nexora-ops/releases/tag/v1.0.0)
![Python](https://img.shields.io/badge/Python-3.11-141415?labelColor=26262A)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-141415?labelColor=26262A)
![React](https://img.shields.io/badge/React-18-141415?labelColor=26262A)

**[Live Product Site](https://jagetheswaren.github.io/nexora-ops/) · [Release v1.0.0](https://github.com/jagetheswaren/nexora-ops/releases/tag/v1.0.0) · [Verification Status](STATUS.md)**

<br />

<img src="docs/screenshots/canvas.jpg" alt="NEXORA OPS Mission Control Canvas" width="100%" />

</div>

---

## About the Project

Modern enterprises process hundreds of recurring operational exceptions every day—supplier shipment delays, customer support ticket spikes, budget variance checks, staffing shortages, and compliance approvals. Most AI tools stop at single-turn chat interfaces with no persistent state, no risk simulation, and no accountability.

**NEXORA OPS** replaces passive chat dashboards with a live **Autonomous Operations Command Environment** governed by three engineering pillars:

1. **Multi-Agent Debate & Structured Reasoning** — Specialized agents (`Orchestrator`, `Procurement`, `Finance`, `Support`, `HR / Ops`, `Risk / Critic`) query real SQL tables, cite historical precedents, challenge overspend or SLA exposure, and return schema-validated JSON.
2. **Deterministic Digital Twin (Monte Carlo)** — Before any action executes, a 1,000-iteration seeded Monte Carlo simulator quantifies before/after risk scores, stockout probability, SLA breach risk, and budget impact.
3. **Earned Autonomy (L0–L4) & Authority Gate** — Every agent operates like an employee on probation. Permissions scale strictly from `L0` to `L4` based on verified run outcomes, forecast accuracy, and human overrides.

---

## Architecture & Lifecycle

```mermaid
flowchart LR
    A["Incident Intake<br/>(Webhook / Scenario)"] --> B["Orchestrator<br/>(Playbook Match)"]
    B --> C["Specialist Proposals<br/>(Procurement / Support / HR-Ops)"]
    C --> D["Finance & Critic<br/>(Budget & Risk Debate)"]
    D --> E["Digital Twin<br/>(1,000-Run Monte Carlo)"]
    E --> F{"Authority Gate"}
    F -- "Within L3/L4 Caps" --> G["AUTO_EXECUTE"]
    F -- "Exceeds Level/Spend" --> H["REQUIRE_APPROVAL"]
    F -- "Budget / Policy Violation" --> I["BLOCKED"]
    G --> J["Outcome + Trust Ledger<br/>(Precedent & Audit Log)"]
    H --> J
```

---

## Earned Autonomy Matrix

| Level | Mode | Operational Authority |
|---|---|---|
| **L0** | Observe | Suggest only; all write tools and executions denied |
| **L1** | Draft | Prepare draft plans; human executes externally |
| **L2** | Act with approval | Execute only after manager confirmation (`REQUIRE_APPROVAL`) |
| **L3** | Act within limits | Auto-execute inside spend and risk ceilings, then log & notify |
| **L4** | Autonomous | Handle domain end-to-end; escalate anomalies only |

**Deterministic Trust Rules (`backend/app/trust/engine.py`)**:
- **Promotion Proposal**: Triggered automatically once an agent reaches `>= 20` completed runs with `>= 90%` approval rate and accurate Twin predictions; requires explicit human confirmation (`POST /api/v1/agents/{id}/promote`).
- **Auto-Demotion**: Any human override or failed outcome immediately demotes the agent by one level (clamped at `L0`) and logs an immutable `TrustEvent` + `AuditLog`.

---

## Interface Views

<table>
  <tr>
    <td width="50%">
      <strong>Digital Twin Lab (<code>/twin</code>)</strong><br />
      Interactive 1,000-run Monte Carlo what-if sliders for Supply Chain and Support SLA scenarios.
      <img src="docs/screenshots/twin-lab.jpg" alt="Digital Twin Lab" />
    </td>
    <td width="50%">
      <strong>Boardroom (<code>/boardroom</code>)</strong><br />
      Multi-agent debate stream, objection/revision badges, LLM token telemetry, and Markdown brief export.
      <img src="docs/screenshots/boardroom.jpg" alt="Boardroom Debate Transcript" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>Approvals Queue (<code>/approvals</code>)</strong><br />
      Side-by-side Twin delta cards, Authority Gate verdict reasoning, PO CSV export, and Approve/Reject actions.
      <img src="docs/screenshots/approvals.jpg" alt="Approvals & Authority Gate" />
    </td>
    <td width="50%">
      <strong>Earned Autonomy Roster (<code>/roster</code>)</strong><br />
      Agent L0–L4 capabilities, trust scores, threshold counters, human promotion confirmations, and trust history.
      <img src="docs/screenshots/roster.jpg" alt="Earned Autonomy Roster" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>Audit Ledger (<code>/audit</code>)</strong><br />
      Searchable immutable trail across promotions, approvals, policy changes, and integration events.
      <img src="docs/screenshots/audit-ledger.jpg" alt="Audit Ledger" />
    </td>
    <td width="50%">
      <strong>Integrations &amp; Exports (<code>/integrations</code>)</strong><br />
      Real `.env` status checks for Gemini, Ollama, Slack Incoming Webhook, Admin Auth, and PO CSV export.
      <img src="docs/screenshots/integrations.jpg" alt="Integrations & Exports" />
    </td>
  </tr>
</table>

---

## Tech Stack & Repository Layout

```text
├── backend/
│   ├── app/
│   │   ├── agents/          # BaseAgent, Orchestrator, Procurement, Finance, Support, HR/Ops, Critic
│   │   ├── api/routes/      # Health, Agents, Operations, Governance, Gateway, Slice 1/3/4 endpoints + WS
│   │   ├── gateway/         # Gemini / Ollama / Anthropic adapters, prompt-injection firewall, MCP client
│   │   ├── integrations/    # Slack incoming webhook client
│   │   ├── models/          # 19 SQLAlchemy 2.0 tables + Alembic migrations
│   │   ├── policy/          # Authority Gate evaluator
│   │   ├── trust/           # Pure deterministic Earned Autonomy engine
│   │   ├── twin/            # Seeded Monte Carlo simulator (supplier delay & ticket spike)
│   │   └── workflow/        # Async/background pipelines + WebSocket EventHub
│   ├── evals/               # 5 automated CI evaluation scenarios (run_evals.py)
│   └── tests/               # 23 pytest unit & integration tests
├── frontend/                # React 18, TypeScript, Vite, Tailwind CSS, React Flow, Zustand, TanStack Query
├── docs/                    # GitHub Pages static site & verified screenshots
├── .github/workflows/       # CI (ruff, alembic, seed, pytest, evals, eslint, vite) & Pages deployment
├── docker-compose.yml       # PostgreSQL 16 + FastAPI container stack
└── render.yaml              # Render deployment blueprint
```

---

## Key API Endpoints

| Method & Path | Purpose |
|---|---|
| `GET /health` | Database connectivity & active AI provider chain |
| `POST /api/v1/scenarios/supplier-delay/start` | Launch Supply Chain 9-day delay workflow |
| `POST /api/v1/scenarios/ticket-spike/start` | Launch Support 3x ticket spike workflow |
| `POST /api/v1/runs/{run_id}/approve` · `/reject` | Confirm or override `waiting_approval` runs |
| `GET /api/v1/runs/{run_id}/brief` | Export structured Markdown Executive Brief |
| `POST /api/v1/twin/what-if` | Run 1,000-iteration Monte Carlo simulation from sliders |
| `GET /api/v1/agents` · `POST /api/v1/agents/{id}/promote` | List roster & confirm earned autonomy promotions |
| `GET /api/v1/orders/export.csv` | Download Purchase Orders CSV |
| `GET /api/v1/gateway/models` · `/calls` | Discover live provider models & audit token telemetry |
| `WS /ws/runs/{run_id}` · `/ws/live` | Stream live step-by-step workflow events |

---

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLite/PostgreSQL)

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item ..\.env.example .env
.\venv\Scripts\alembic.exe upgrade head
.\venv\Scripts\python.exe -m app.seed
.\venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

### Environment Variables (`.env.example`)

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL DSN or local `sqlite:///./nexora.db` (automatic SQLite fallback) |
| `GEMINI_API_KEY` | Enables Gemini as primary LLM provider with Ollama fallback |
| `OLLAMA_BASE_URL` | Local Ollama endpoint (`http://localhost:11434`), auto-selected primary when `GEMINI_API_KEY` is empty |
| `SLACK_WEBHOOK_URL` | Optional Slack incoming webhook URL (`not_configured` when empty) |
| `ADMIN_PASSWORD` | Optional `.env` secret enforced via `X-Admin-Password` and `/api/v1/auth/verify` |

---

## Testing, Evals & Deployment

```powershell
# Backend lint, 23 pytest cases, and 5 CI evaluation scenarios
cd backend
.\venv\Scripts\ruff.exe check app tests evals
.\venv\Scripts\pytest.exe -v
.\venv\Scripts\python.exe -m evals.run_evals

# Frontend lint & production build
cd ..\frontend
npm run lint
npm run build
```

- **Docker Compose**: `docker compose up --build` starts PostgreSQL 16 and FastAPI (`backend/Dockerfile`).
- **Render + Vercel**: Use `render.yaml` for the Python API + managed PostgreSQL and `frontend/vercel.json` for SPA hosting.
- **GitHub Pages**: Static showcase site auto-deploys from `docs/` via `.github/workflows/pages.yml`.
