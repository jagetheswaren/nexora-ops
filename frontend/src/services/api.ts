import type { HealthStatus } from "../types/health";
import type {
  AgentMessage,
  AgentProfile,
  AgentRole,
  ApiAgent,
  ApiIncident,
  ApiRunDetail,
  ApiRunMessage,
  ApiRunSummary,
  AutonomyLevel,
  LLMCallItem,
  MessageKind,
  RunRecord,
  TrustEventItem,
} from "../types/operations";

export const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const WS_BASE = API_BASE.replace(/^http/i, "ws");

const ADMIN_STORAGE_KEY = "nexora_admin_password";

export function setStoredAdminPassword(password: string): void {
  if (password) {
    sessionStorage.setItem(ADMIN_STORAGE_KEY, password);
  } else {
    sessionStorage.removeItem(ADMIN_STORAGE_KEY);
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const adminPw = sessionStorage.getItem(ADMIN_STORAGE_KEY);
  const method = (init?.method || "GET").toUpperCase();
  const authHeader =
    adminPw && method !== "GET" ? { "X-Admin-Password": adminPw } : undefined;
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...authHeader,
      ...(init?.headers || {}),
    },
    ...init,
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body?.detail) detail = body.detail;
    } catch {
      // Keep status message when response body is non-JSON.
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

function formatTime(iso: string): string {
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export function mapApiAgent(a: ApiAgent): AgentProfile {
  const approvalRate = a.runs_total > 0 ? Math.round((a.approved_runs / a.runs_total) * 100) : 0;
  return {
    id: a.id,
    name: a.name,
    role: a.role as AgentRole,
    autonomyLevel: a.autonomy_level as AutonomyLevel,
    autonomyLabel: a.autonomy_label,
    spendLimitUsd: a.spend_limit_usd,
    riskLimit: a.risk_limit,
    trustScore: a.trust_score,
    runsTotal: a.runs_total,
    approvedRuns: a.approved_runs,
    approvalRate,
    summary: a.summary,
    isActive: a.is_active,
  };
}

export function mapApiMessage(m: ApiRunMessage): AgentMessage {
  return {
    id: m.id,
    runId: m.run_id,
    stepIndex: m.step_index,
    stageLabel: m.stage_label,
    fromNodeId: m.from_node_id,
    toNodeId: m.to_node_id,
    edgeId: m.edge_id,
    actorName: m.actor_name,
    type: m.message_type as MessageKind,
    content: m.content,
    confidence: m.confidence,
    timestamp: formatTime(m.created_at),
  };
}

export function mapApiRunRecord(
  summary: ApiRunSummary,
  incident: ApiIncident | undefined,
  detail: ApiRunDetail | undefined,
  agents: AgentProfile[],
): RunRecord {
  const byId = Object.fromEntries(agents.map((a) => [a.id, a]));
  return {
    id: summary.id,
    incidentId: summary.incident_id,
    scenarioId:
      incident?.category.toLowerCase().includes("supply")
        ? "supplier-delay"
        : incident?.category.toLowerCase().includes("support")
          ? "ticket-spike"
          : "operations",
    playbookId: summary.playbook_id,
    title: incident?.title || summary.brief_headline || summary.id,
    category: incident?.category || "Operations",
    incidentSummary: incident?.summary || summary.outcome_summary,
    source: incident?.source || "API",
    status: detail?.status || summary.status,
    currentStage: detail?.current_stage || summary.current_stage,
    simulation: detail?.simulation
      ? {
          beforeRisk: detail.simulation.before_risk,
          afterRisk: detail.simulation.after_risk,
          costUsd: detail.simulation.cost_usd,
          costDeltaPct: detail.simulation.cost_delta_pct,
          daysOfStockBefore: detail.simulation.days_of_stock_before,
          daysOfStockAfter: detail.simulation.days_of_stock_after,
          stockoutBeforePct: detail.simulation.stockout_before_pct,
          stockoutAfterPct: detail.simulation.stockout_after_pct,
          confidence: detail.simulation.confidence,
          actualRisk: detail.simulation.actual_risk,
        }
      : null,
    authority: detail?.authority
      ? {
          verdict: detail.authority.verdict as "AUTO_EXECUTE" | "REQUIRE_APPROVAL" | "BLOCKED",
          actingAgentId: detail.authority.acting_agent_id,
          actingAgentName:
            byId[detail.authority.acting_agent_id]?.name || detail.authority.acting_agent_id,
          agentLevel: detail.authority.agent_level as AutonomyLevel,
          spendLimitUsd: detail.authority.spend_limit_usd,
          proposedCostUsd: detail.authority.proposed_cost_usd,
          reason: detail.authority.reason,
          decidedBy: detail.authority.decided_by,
        }
      : null,
    messages: (detail?.messages || []).map(mapApiMessage),
    outcomeSummary: detail?.outcome_summary || summary.outcome_summary,
    briefHeadline: detail?.brief_headline || summary.brief_headline,
    createdAt: summary.created_at,
    completedAt: detail?.completed_at || summary.completed_at,
  };
}

export function fetchHealth(): Promise<HealthStatus> {
  return requestJson<HealthStatus>("/health");
}

export async function fetchAgents(): Promise<AgentProfile[]> {
  const rows = await requestJson<ApiAgent[]>("/api/v1/agents");
  return rows.map(mapApiAgent);
}

export function fetchIncidents(): Promise<ApiIncident[]> {
  return requestJson<ApiIncident[]>("/api/v1/incidents");
}

export function fetchRuns(): Promise<ApiRunSummary[]> {
  return requestJson<ApiRunSummary[]>("/api/v1/runs");
}

export function fetchRunDetail(runId: string): Promise<ApiRunDetail> {
  return requestJson<ApiRunDetail>(`/api/v1/runs/${encodeURIComponent(runId)}`);
}

export async function fetchTrustEvents(): Promise<TrustEventItem[]> {
  const rows = await requestJson<
    Array<{
      id: string;
      agent_id: string;
      run_id: string | null;
      event_type: string;
      previous_level: string;
      new_level: string;
      previous_score: number;
      new_score: number;
      reason: string;
      confirmed_by: string | null;
      created_at: string;
    }>
  >("/api/v1/trust-events");
  return rows.map((e) => ({
    id: e.id,
    agentId: e.agent_id,
    runId: e.run_id,
    eventType: e.event_type,
    previousLevel: e.previous_level,
    newLevel: e.new_level,
    previousScore: e.previous_score,
    newScore: e.new_score,
    reason: e.reason,
    confirmedBy: e.confirmed_by,
    createdAt: e.created_at,
  }));
}

export async function fetchLLMCalls(limit = 40): Promise<LLMCallItem[]> {
  const rows = await requestJson<
    Array<{
      id: string;
      run_id: string | null;
      agent_id: string;
      provider: string;
      model: string;
      risk_tier: string;
      input_tokens: number;
      output_tokens: number;
      cost_usd: number | null;
      latency_ms: number;
      replayed: boolean;
      status: string;
      error_detail: string;
      created_at: string;
    }>
  >(`/api/v1/gateway/calls?limit=${limit}`);
  return rows.map((c) => ({
    id: c.id,
    runId: c.run_id,
    agentId: c.agent_id,
    provider: c.provider,
    model: c.model,
    riskTier: c.risk_tier,
    inputTokens: c.input_tokens,
    outputTokens: c.output_tokens,
    costUsd: c.cost_usd,
    latencyMs: c.latency_ms,
    replayed: c.replayed,
    status: c.status,
    errorDetail: c.error_detail,
    createdAt: c.created_at,
  }));
}

export function startSupplierDelayRun(payload?: {
  sku?: string;
  delay_days?: number;
  title?: string;
  summary?: string;
}): Promise<{ run_id: string; incident_id: string; status: string }> {
  return requestJson("/api/v1/scenarios/supplier-delay/start", {
    method: "POST",
    body: JSON.stringify(payload || {}),
  });
}

export function startTicketSpikeRun(payload?: {
  spike_multiplier?: number;
  title?: string;
  summary?: string;
}): Promise<{ run_id: string; incident_id: string; status: string }> {
  return requestJson("/api/v1/scenarios/ticket-spike/start", {
    method: "POST",
    body: JSON.stringify(payload || {}),
  });
}

export interface TwinWhatIfPayload {
  scenario: "supplier_delay" | "ticket_spike";
  on_hand?: number;
  avg_daily_demand?: number;
  delay_days?: number;
  expedite_qty?: number;
  proposed_cost_usd?: number;
  open_tickets?: number;
  spike_multiplier?: number;
  staff_assigned?: number;
  shift_hours?: number;
  overtime_cost_usd?: number;
  remaining_budget_usd?: number;
}

export interface TwinWhatIfResult {
  scenario: string;
  before_risk: number;
  after_risk: number;
  cost_usd: number;
  cost_delta_pct: number;
  days_of_stock_before: number;
  days_of_stock_after: number;
  stockout_before_pct: number;
  stockout_after_pct: number;
  confidence: number;
}

export function runTwinWhatIf(payload: TwinWhatIfPayload): Promise<TwinWhatIfResult> {
  return requestJson("/api/v1/twin/what-if", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export interface AuditLogItem {
  id: string;
  actor_type: string;
  actor_id: string;
  action: string;
  resource_type: string;
  resource_id: string;
  detail_json: Record<string, unknown>;
  created_at: string;
}

export function fetchAuditLogs(limit = 100): Promise<AuditLogItem[]> {
  return requestJson(`/api/v1/audit-logs?limit=${limit}`);
}

export async function downloadExecutiveBrief(runId: string): Promise<string> {
  const data = await requestJson<{ run_id: string; markdown: string }>(
    `/api/v1/runs/${encodeURIComponent(runId)}/brief`,
  );
  const blob = new Blob([data.markdown], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${runId}-executive-brief.md`;
  a.click();
  URL.revokeObjectURL(url);
  return data.markdown;
}

export interface IntegrationStatusSummary {
  slack: { configured: boolean; status: string };
  gemini: { configured: boolean; status: string };
  ollama: { configured: boolean; base_url: string; status: string };
  admin_auth: { configured: boolean; status: string };
}

export function fetchIntegrationsStatus(): Promise<IntegrationStatusSummary> {
  return requestJson("/api/v1/integrations/status");
}

export function sendSlackNotification(payload: {
  title: string;
  summary: string;
  run_id?: string;
}): Promise<{ configured: boolean; status: string; detail?: string; http_status?: number }> {
  return requestJson("/api/v1/integrations/slack/notify", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export interface CompanyOverview {
  budgets: Array<{ department: string; total_usd: number; spent_usd: number; remaining_usd: number }>;
  low_stock_items: Array<{
    sku: string;
    name: string;
    on_hand: number;
    reorder_point: number;
    days_of_stock: number;
  }>;
  suppliers: Array<{ id: string; name: string; lead_time_mean: number; reliability: number }>;
  recent_orders: Array<{
    id: string;
    sku: string;
    qty: number;
    supplier_id: string;
    status: string;
    cost_usd: number;
  }>;
}

export function fetchCompanyOverview(): Promise<CompanyOverview> {
  return requestJson("/api/v1/company/overview");
}

export function openGlobalWebSocket(
  onEvent: (event: Record<string, unknown>) => void,
  onStatus: (connected: boolean) => void,
): WebSocket {
  const ws = new WebSocket(`${WS_BASE}/ws/live`);
  ws.onopen = () => onStatus(true);
  ws.onclose = () => onStatus(false);
  ws.onerror = () => onStatus(false);
  ws.onmessage = (msg) => {
    try {
      onEvent(JSON.parse(msg.data) as Record<string, unknown>);
    } catch {
      // Ignore malformed frames.
    }
  };
  return ws;
}

export function verifyAdminPassword(
  password: string,
): Promise<{ configured: boolean; verified: boolean; mode: string }> {
  return requestJson("/api/v1/auth/verify", {
    method: "POST",
    body: JSON.stringify({ password }),
  });
}

export function getOrdersCsvUrl(): string {
  return `${API_BASE}/api/v1/orders/export.csv`;
}

export function approveRun(
  runId: string,
  decidedBy = "ops.manager",
  notes = "",
): Promise<{ run_id: string; status: string; outcome_summary: string }> {
  return requestJson(`/api/v1/runs/${encodeURIComponent(runId)}/approve`, {
    method: "POST",
    body: JSON.stringify({ decided_by: decidedBy, notes }),
  });
}

export function rejectRun(
  runId: string,
  decidedBy = "ops.manager",
  notes = "",
): Promise<{ run_id: string; status: string; outcome_summary: string }> {
  return requestJson(`/api/v1/runs/${encodeURIComponent(runId)}/reject`, {
    method: "POST",
    body: JSON.stringify({ decided_by: decidedBy, notes }),
  });
}

export function promoteAgent(agentId: string, confirmedBy = "ops.manager"): Promise<unknown> {
  return requestJson(`/api/v1/agents/${encodeURIComponent(agentId)}/promote`, {
    method: "POST",
    body: JSON.stringify({ confirmed_by: confirmedBy }),
  });
}

export function openRunWebSocket(
  runId: string,
  onEvent: (event: Record<string, unknown>) => void,
  onStatus: (connected: boolean) => void,
): WebSocket {
  const ws = new WebSocket(`${WS_BASE}/ws/runs/${encodeURIComponent(runId)}`);
  ws.onopen = () => onStatus(true);
  ws.onclose = () => onStatus(false);
  ws.onerror = () => onStatus(false);
  ws.onmessage = (msg) => {
    try {
      onEvent(JSON.parse(msg.data) as Record<string, unknown>);
    } catch {
      // Ignore malformed frames.
    }
  };
  return ws;
}
