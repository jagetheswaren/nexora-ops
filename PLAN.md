# NEXORA OPS v2 — Earned Autonomy & Mission Control Plan

## 1. Core Concept: Earned Autonomy
NEXORA OPS manages specialist AI agents like employees on probation. Each agent holds an autonomy level (`L0`–`L4`), spend/risk limits, and a live trust score calibrated by comparing Digital Twin predictions against actual post-execution outcomes.

| Level | Name | Authority |
| :--- | :--- | :--- |
| `L0` | Observe | Suggest only; zero execution privileges |
| `L1` | Draft | Prepare payloads; human executes |
| `L2` | Act with approval | Execute after human confirms Approve |
| `L3` | Act within limits | Auto-execute within spend and risk thresholds, then notify |
| `L4` | Autonomous | Manage domain autonomously; escalate anomalies only |

### Trust Rules
- **Promotion**: Proposed after 20 runs with `>= 90%` approval rate and small Twin prediction error; confirmed by a human.
- **Demotion**: A bad outcome or human override automatically demotes the agent one level and writes an audit record.

### 9-Stage Run Lifecycle
1. `Intake` (incident or command)
2. `Plan` (match saved playbook or compile plain-language playbook)
3. `Specialists` (parallel execution)
4. `Debate` (max 2 rounds with Risk/Critic)
5. `Twin Simulation` (Monte Carlo risk & cost impact)
6. `Authority Gate` (evaluates agent level + spend/risk limits)
7. `Execute or Escalate`
8. `Outcome Check & Trust Update`
9. `Executive Brief`

## 2. Unified Agent Roster
- `Orchestrator` (`AGT-01`)
- `Procurement` (`AGT-02`)
- `Finance` (`AGT-03`)
- `Support` (`AGT-04`)
- `HR/Ops` (`AGT-05`)
- `Risk/Critic` (`AGT-06`)
- `Twin` (`TWIN-01`)

## 3. Milestones
| # | Milestone | Completion Criteria |
| :--- | :--- | :--- |
| M1 | Foundation | **Done.** FastAPI, SQLAlchemy 2.0, SQLite fallback, `/health`, `/docs`, CI. |
| M2 | Data & Roster | Seeded company, agent roster with levels and limits, REST API. |
| M3 | Agents & Debate | Specialist agents + Critic + Orchestrator run in deterministic demo mode. |
| M4 | Twin, Gate & Trust | Scenario A runs; Authority Gate evaluates limits; Trust Engine updates score/level. |
| M5 | Mission Control UI | Full-screen React Flow canvas, Inspector drawer, 5-view dock, Roster, Boardroom, Twin Lab, Approvals. |
| M6 | Playbook Builder | Plain-language process -> Pydantic-validated JSON -> editable runnable graph. |
| M7 | Integrations | Slack, Google Sheets, Gmail adapters with mock mode + live mode. |
| M8 | Replay & Brief | Run timeline scrubber (time travel) + one-click Executive Brief export. |
| M9 | Deploy & Publish | Live deployment, GitHub release `v1.0.0`, complete README. |

## 4. Visual System (Theme B — Dark Signal Lime)
- Tokens in `frontend/src/styles/tokens.css`: `--bg: #0B0B0C`, `--surface: #141415`, `--border: #26262A`, `--text: #F2F2F0`, `--muted: #8E8E93`, `--accent: #D4FF3A`, `--success: #34D399`, `--warning: #F5A524`, `--danger: #FF5A4E`.
- Fonts: `Bricolage Grotesque` (headings & big figures), `Geist` (body), `Geist Mono` (IDs & numbers).
- Layout: Slim top bar (`Ctrl+K` command bar, `/health` status, `demo data` indicator, `Run`, top-right menu for `Audit`, `Integrations`, `Settings`), full-screen Canvas home, 5-item bottom dock (`Canvas`, `Boardroom`, `Twin Lab`, `Roster`, `Approvals`), and Right Inspector Drawer.
