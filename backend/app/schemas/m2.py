from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AgentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    role: str
    autonomy_level: str
    autonomy_label: str
    spend_limit_usd: float
    risk_limit: float
    trust_score: float
    runs_total: int
    approved_runs: int
    summary: str
    is_active: bool


class TrustEvaluateRequest(BaseModel):
    prediction_error: float = Field(ge=0.0, le=100.0)
    outcome_ok: bool
    human_override: bool = False
    run_id: str | None = None


class PromoteAgentRequest(BaseModel):
    confirmed_by: str = Field(min_length=2, max_length=120)


class TrustEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    agent_id: str
    run_id: str | None
    event_type: str
    previous_level: str
    new_level: str
    previous_score: float
    new_score: float
    reason: str
    confirmed_by: str | None
    created_at: datetime


class TrustEvaluationResponse(BaseModel):
    agent: AgentOut
    event: TrustEventOut
    promotion_proposed: bool


class IncidentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    category: str = Field(min_length=2, max_length=80)
    source: str = Field(min_length=2, max_length=120)
    summary: str = Field(min_length=5)
    payload_json: dict[str, Any] = Field(default_factory=dict)


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    category: str
    source: str
    summary: str
    payload_json: dict[str, Any]
    status: str
    created_at: datetime


class RunMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    run_id: str
    step_index: int
    stage_label: str
    from_node_id: str
    to_node_id: str
    edge_id: str
    actor_name: str
    message_type: str
    content: str
    confidence: float
    created_at: datetime


class SimulationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    run_id: str
    before_risk: float
    after_risk: float
    cost_usd: float
    cost_delta_pct: float
    days_of_stock_before: float
    days_of_stock_after: float
    stockout_before_pct: float
    stockout_after_pct: float
    confidence: float
    actual_risk: float | None


class AuthorityDecisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    run_id: str
    acting_agent_id: str
    agent_level: str
    spend_limit_usd: float
    proposed_cost_usd: float
    verdict: str
    reason: str
    decided_by: str | None


class RunSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    playbook_id: str | None
    status: str
    current_stage: str
    brief_headline: str
    outcome_summary: str
    created_at: datetime
    completed_at: datetime | None


class RunDetailOut(RunSummaryOut):
    messages: list[RunMessageOut]
    simulation: SimulationOut | None
    authority: AuthorityDecisionOut | None


class PolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    rule_json: dict[str, Any]
    is_active: bool
    updated_at: datetime


class PolicyUpdate(BaseModel):
    rule_json: dict[str, Any]
    is_active: bool = True


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor_type: str
    actor_id: str
    action: str
    resource_type: str
    resource_id: str
    detail_json: dict[str, Any]
    created_at: datetime


class IntegrationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    provider: str
    status: str
    updated_at: datetime


class CompanySummaryOut(BaseModel):
    suppliers: int
    inventory_skus: int
    low_stock_skus: int
    open_orders: int
    departments: int
    open_tickets: int
    employees: int
