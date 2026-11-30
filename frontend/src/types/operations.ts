export type AutonomyLevel = "L0" | "L1" | "L2" | "L3" | "L4";

export type AgentRole =
  | "Orchestrator"
  | "Procurement"
  | "Finance"
  | "Support"
  | "HR/Ops"
  | "Risk/Critic";

export type NodeRuntimeStatus =
  | "idle"
  | "active"
  | "waiting"
  | "approved"
  | "flagged"
  | "completed";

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
  approvalRate: number;
  summary: string;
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
  type: "intake" | "plan" | "proposal" | "objection" | "revision" | "simulation" | "gate" | "outcome";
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
}

export interface AuthorityDecision {
  verdict: "AUTO_EXECUTE" | "REQUIRE_APPROVAL" | "BLOCKED";
  actingAgentId: string;
  actingAgentName: string;
  agentLevel: AutonomyLevel;
  spendLimitUsd: number;
  proposedCostUsd: number;
  reason: string;
}

export interface RunRecord {
  id: string;
  scenarioId: string;
  title: string;
  category: string;
  incidentSummary: string;
  source: string;
  simulation: SimulationResult;
  authority: AuthorityDecision;
  messages: AgentMessage[];
  outcomeSummary: string;
  trustDelta: string;
  briefHeadline: string;
}
