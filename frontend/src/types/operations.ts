export type AutonomyLevel = "L0" | "L1" | "L2" | "L3" | "L4";

export type AgentRole =
  | "Orchestrator"
  | "Procurement"
  | "Finance"
  | "Support"
  | "HR/Ops"
  | "Risk/Critic";

export type MessageKind =
  | "intake"
  | "plan"
  | "proposal"
  | "objection"
  | "revision"
  | "simulation"
  | "gate"
  | "outcome";

export interface AgentProfile {
  id: string;
  name: string;
  role: AgentRole;
  autonomyLevel: AutonomyLevel;
  autonomyLabel: string;
  spendLimitUsd: number;
  riskLimit: number;
  trustScore: number;
  runsTotal: number;
  approvedRuns?: number;
  approvalRate: number;
  summary: string;
  isActive?: boolean;
}

export interface AgentMessage {
  id: string;
  runId: string;
  stepIndex: number;
  stageLabel: string;
  fromNodeId: string;
  toNodeId: string;
  edgeId: string;
  actorName: string;
  type: MessageKind;
  content: string;
  confidence: number;
  timestamp: string;
}

export interface SimulationResult {
  beforeRisk: number;
  afterRisk: number;
  costUsd: number;
  costDeltaPct: number;
  daysOfStockBefore: number;
  daysOfStockAfter: number;
  stockoutBeforePct: number;
  stockoutAfterPct: number;
  confidence: number;
  actualRisk?: number | null;
}

export interface AuthorityDecision {
  verdict: "AUTO_EXECUTE" | "REQUIRE_APPROVAL" | "BLOCKED";
  actingAgentId: string;
  actingAgentName: string;
  agentLevel: AutonomyLevel;
  spendLimitUsd: number;
  proposedCostUsd: number;
  reason: string;
  decidedBy?: string | null;
}

export interface RunRecord {
  id: string;
  incidentId?: string;
  scenarioId: string;
  playbookId?: string | null;
  title: string;
  category: string;
  incidentSummary: string;
  source: string;
  status: string;
  currentStage?: string;
  simulation: SimulationResult | null;
  authority: AuthorityDecision | null;
  messages: AgentMessage[];
  outcomeSummary: string;
  trustDelta?: string;
  briefHeadline: string;
  createdAt?: string;
  completedAt?: string | null;
}

export interface TrustEventItem {
  id: string;
  agentId: string;
  runId: string | null;
  eventType: string;
  previousLevel: string;
  newLevel: string;
  previousScore: number;
  newScore: number;
  reason: string;
  confirmedBy: string | null;
  createdAt: string;
}

export interface LLMCallItem {
  id: string;
  runId: string | null;
  agentId: string;
  provider: string;
  model: string;
  riskTier: string;
  inputTokens: number;
  outputTokens: number;
  costUsd: number | null;
  latencyMs: number;
  replayed: boolean;
  status: string;
  errorDetail: string;
  createdAt: string;
}

export interface ApiAgent {
  id: string;
  name: string;
  role: string;
  autonomy_level: string;
  autonomy_label: string;
  spend_limit_usd: number;
  risk_limit: number;
  trust_score: number;
  runs_total: number;
  approved_runs: number;
  summary: string;
  is_active: boolean;
}

export interface ApiIncident {
  id: string;
  title: string;
  category: string;
  source: string;
  summary: string;
  payload_json: Record<string, unknown>;
  status: string;
  created_at: string;
}

export interface ApiRunMessage {
  id: string;
  run_id: string;
  step_index: number;
  stage_label: string;
  from_node_id: string;
  to_node_id: string;
  edge_id: string;
  actor_name: string;
  message_type: string;
  content: string;
  confidence: number;
  created_at: string;
}

export interface ApiSimulation {
  id: string;
  run_id: string;
  before_risk: number;
  after_risk: number;
  cost_usd: number;
  cost_delta_pct: number;
  days_of_stock_before: number;
  days_of_stock_after: number;
  stockout_before_pct: number;
  stockout_after_pct: number;
  confidence: number;
  actual_risk: number | null;
}

export interface ApiAuthorityDecision {
  id: string;
  run_id: string;
  acting_agent_id: string;
  agent_level: string;
  spend_limit_usd: number;
  proposed_cost_usd: number;
  verdict: string;
  reason: string;
  decided_by: string | null;
}

export interface ApiRunSummary {
  id: string;
  incident_id: string;
  playbook_id: string | null;
  status: string;
  current_stage: string;
  brief_headline: string;
  outcome_summary: string;
  created_at: string;
  completed_at: string | null;
}

export interface ApiRunDetail extends ApiRunSummary {
  messages: ApiRunMessage[];
  simulation: ApiSimulation | null;
  authority: ApiAuthorityDecision | null;
}
