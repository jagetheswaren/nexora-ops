from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, new_id, utc_now


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(64), nullable=False)
    autonomy_level: Mapped[str] = mapped_column(String(8), nullable=False, default="L0")
    autonomy_label: Mapped[str] = mapped_column(String(64), nullable=False, default="Observe")
    spend_limit_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    risk_limit: Mapped[float] = mapped_column(Float, nullable=False, default=20.0)
    trust_score: Mapped[float] = mapped_column(Float, nullable=False, default=50.0)
    runs_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    approved_runs: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("INC"))
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    source: Mapped[str] = mapped_column(String(120), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Run(Base):
    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("RUN"))
    incident_id: Mapped[str] = mapped_column(ForeignKey("incidents.id"), index=True)
    playbook_id: Mapped[str | None] = mapped_column(
        ForeignKey("playbooks.id"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued")
    current_stage: Mapped[str] = mapped_column(String(64), nullable=False, default="intake")
    brief_headline: Mapped[str] = mapped_column(Text, nullable=False, default="")
    outcome_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RunMessage(Base):
    __tablename__ = "run_messages"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("MSG"))
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True)
    step_index: Mapped[int] = mapped_column(Integer, nullable=False)
    stage_label: Mapped[str] = mapped_column(String(80), nullable=False)
    from_node_id: Mapped[str] = mapped_column(String(64), nullable=False)
    to_node_id: Mapped[str] = mapped_column(String(64), nullable=False)
    edge_id: Mapped[str] = mapped_column(String(80), nullable=False)
    actor_name: Mapped[str] = mapped_column(String(80), nullable=False)
    message_type: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Simulation(Base):
    __tablename__ = "simulations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("SIM"))
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True)
    before_risk: Mapped[float] = mapped_column(Float, nullable=False)
    after_risk: Mapped[float] = mapped_column(Float, nullable=False)
    cost_usd: Mapped[float] = mapped_column(Float, nullable=False)
    cost_delta_pct: Mapped[float] = mapped_column(Float, nullable=False)
    days_of_stock_before: Mapped[float] = mapped_column(Float, nullable=False)
    days_of_stock_after: Mapped[float] = mapped_column(Float, nullable=False)
    stockout_before_pct: Mapped[float] = mapped_column(Float, nullable=False)
    stockout_after_pct: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    actual_risk: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class AuthorityDecision(Base):
    __tablename__ = "authority_decisions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_id("GATE"))
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True)
    acting_agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id"), index=True)
    agent_level: Mapped[str] = mapped_column(String(8), nullable=False)
    spend_limit_usd: Mapped[float] = mapped_column(Float, nullable=False)
    proposed_cost_usd: Mapped[float] = mapped_column(Float, nullable=False)
    verdict: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    decided_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
