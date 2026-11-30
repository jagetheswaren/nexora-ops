# NEXORA OPS — Build & Verification Status

## Milestone Checklist

### M1: Foundation — DONE
- FastAPI `/health`, `/docs`, SQLAlchemy 2.0 PostgreSQL + SQLite fallback, CI workflow.

### Canvas UI Shell (Frontend M5 Base) — DONE
- Mission Control canvas (`#0B0B0C` + `#D4FF3A`), 5-view bottom dock, `1px` smoothstep edges, replay scrubber, Inspector timeline.
- Currently connected to `/health`; scenario timeline reads `seedScenarios.ts` (`demo data`) until M6 wires the real API/WebSocket.

### M2: Real Data Layer (Extended Seed + Trust Engine) — DONE
- **Evidence**:
  - `python -m app.seed` output: `{'agents': 6, 'suppliers': 8, 'inventory': 40, 'orders': 12, 'budgets': 5, 'tickets': 60, 'employees': 25, 'incidents': 30, 'runs': 30, 'shadow_decisions': 60, 'precedents': 15, 'policies': 3, 'integrations': 3}`.
  - Boundary agents: `procurement` (`19` runs, `18` approved — 1 run from promotion) and `support` (`28` runs, `26` approved — promotion proposal verified).
  - `test_trust_engine.py` and `test_api_m2.py` passing.

### M3: AI Gateway (`backend/app/gateway/`) — IMPLEMENTATION COMPLETE; LIVE CALL BLOCKED ON CREDENTIAL
- **Implemented & Verified Offline**:
  - Provider adapters: `GeminiProvider` (`google-genai==3.6.1`, `gemini-2.5-flash` / `gemini-2.5-pro`), `AnthropicProvider` (`anthropic==2.14.0`, `claude-haiku-5-5` / `claude-sonnet-5-5`), `OllamaProvider` (`ollama==0.6.3`, `qwen2.5:3b` / `qwen2.5:7b`) with ordered fallback (`AI_FALLBACK_ORDER=gemini,ollama,anthropic`).
  - Model router + `llm_calls` DB migration (`aa37af29682e_add_llm_calls_table.py`) logging tokens & USD cost.
  - Structured output Pydantic validation with 1 retry and loud `StructuredOutputError`.
  - Tool registry enforcing `L0`–`L4` permissions (write tools physically denied below `L2`).
  - Record/replay fixtures (`backend/app/gateway/recorder.py`) for deterministic offline tests.
  - Input prompt-injection firewall (`backend/app/gateway/firewall.py`).
  - MCP 2.3.0 stdio client (`mcp_client.py`) connected to local `mcp_ops_server.py` behind the tool registry.
- **What is Real vs. Offline Fixture**:
  - MCP client-server call (`get_inventory`), DB writes, firewall, tool registry, and `503` provider failure handling are 100% real.
  - LLM structured output tests replay a recorded fixture (`use_replay_fixture=True`) or sequence test adapter until a live API key or Ollama is provided.

---

## BLOCKERS (Action Required to Complete M3 Live LLM Call & Continue M4–M9)

1. **Missing LLM Credential / Local Ollama (Blocks M3 live LLM verification)**:
   - DNS check `nslookup oauth2.googleapis.com` and `nslookup generativelanguage.googleapis.com` **succeeded** via `8.8.8.8`.
   - However, `backend/.env` does not exist and neither `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, nor a running `ollama` install was found.
   - **To unblock Gemini (Recommended free tier)**: Create `backend/.env` with `GEMINI_API_KEY=your_key` and `AI_PROVIDER=gemini`.
   - **To unblock Ollama (Offline fallback, fits 4 GB VRAM)**: Install Ollama and run `ollama pull qwen2.5:3b` (recommended reliable JSON model for 4 GB VRAM; or `qwen2.5:7b` if quantized/offloaded), then set `AI_PROVIDER=ollama`.
   - **To unblock Anthropic**: Add `ANTHROPIC_API_KEY=your_key` to `backend/.env` and set `AI_PROVIDER=anthropic`.
2. **External Integration Credentials (M7, optional)**:
   - Slack, Google Sheets/Gmail, and GitHub OAuth credentials remain unconfigured (`not_configured`).
