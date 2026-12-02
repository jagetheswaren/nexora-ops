from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.routes.slice1 import StartRunResponse
from app.core.security import require_admin
from app.database.connection import DbSession
from app.models import AuthorityDecision, Incident, Run, RunMessage, Simulation
from app.twin.simulator import simulate_supplier_delay, simulate_ticket_spike
from app.workflow.ticket_spike import execute_ticket_spike_run

router = APIRouter(tags=["slice3"])


class StartTicketSpikeRequest(BaseModel):
    spike_multiplier: float = Field(default=3.0, ge=1.2, le=10.0)
    title: str = "3x Support Ticket Spike"
    summary: str = "Support ticket volume spiked 3x across billing and shipment delays."


class TwinWhatIfRequest(BaseModel):
    scenario: Literal["supplier_delay", "ticket_spike"] = "supplier_delay"
    # Supplier delay sliders
    on_hand: int = Field(default=150, ge=0, le=5000)
    avg_daily_demand: float = Field(default=25.0, ge=1.0, le=500.0)
    delay_days: float = Field(default=9.0, ge=1.0, le=60.0)
    expedite_qty: int = Field(default=120, ge=0, le=2000)
    proposed_cost_usd: float = Field(default=4400.0, ge=0.0, le=100000.0)
    # Ticket spike sliders
    open_tickets: int = Field(default=42, ge=1, le=1000)
    spike_multiplier: float = Field(default=3.0, ge=1.0, le=10.0)
    staff_assigned: int = Field(default=3, ge=1, le=25)
    shift_hours: float = Field(default=4.0, ge=1.0, le=24.0)
    overtime_cost_usd: float = Field(default=480.0, ge=0.0, le=50000.0)
    remaining_budget_usd: float = Field(default=14400.0, ge=100.0, le=500000.0)


@router.post(
    "/api/v1/scenarios/ticket-spike/start",
    response_model=StartRunResponse,
    dependencies=[Depends(require_admin)],
)
def start_ticket_spike(
    body: StartTicketSpikeRequest,
    background_tasks: BackgroundTasks,
    db: DbSession,
) -> StartRunResponse:
    inc = Incident(
        title=body.title,
        category="Support",
        source="Zendesk Queue Monitor",
        summary=body.summary,
        payload_json={"spike_multiplier": body.spike_multiplier},
        status="open",
    )
    db.add(inc)
    db.flush()

    run = Run(
        incident_id=inc.id,
        status="queued",
        current_stage="intake",
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    background_tasks.add_task(execute_ticket_spike_run, run.id)
    return StartRunResponse(run_id=run.id, incident_id=inc.id, status=run.status)


@router.post("/api/v1/twin/what-if")
def run_twin_what_if(body: TwinWhatIfRequest) -> dict[str, float | str]:
    if body.scenario == "ticket_spike":
        out = simulate_ticket_spike(
            open_tickets=body.open_tickets,
            spike_multiplier=body.spike_multiplier,
            staff_assigned=body.staff_assigned,
            shift_hours=body.shift_hours,
            overtime_cost_usd=body.overtime_cost_usd,
            remaining_budget_usd=body.remaining_budget_usd,
        )
    else:
        out = simulate_supplier_delay(
            on_hand=body.on_hand,
            avg_daily_demand=body.avg_daily_demand,
            unit_cost=32.0,
            primary_lead_mean=5.0,
            primary_lead_sd=1.8,
            primary_reliability=0.84,
            delay_days=body.delay_days,
            backup_lead_mean=6.0,
            backup_lead_sd=0.8,
            backup_reliability=0.96,
            expedite_qty=body.expedite_qty,
            proposed_cost_usd=body.proposed_cost_usd,
            remaining_budget_usd=body.remaining_budget_usd,
        )
    return {
        "scenario": body.scenario,
        "before_risk": out.before_risk,
        "after_risk": out.after_risk,
        "cost_usd": out.cost_usd,
        "cost_delta_pct": out.cost_delta_pct,
        "days_of_stock_before": out.days_of_stock_before,
        "days_of_stock_after": out.days_of_stock_after,
        "stockout_before_pct": out.stockout_before_pct,
        "stockout_after_pct": out.stockout_after_pct,
        "confidence": out.confidence,
    }


@router.get("/api/v1/runs/{run_id}/brief")
def export_executive_brief(run_id: str, db: DbSession) -> dict[str, str]:
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    inc = db.get(Incident, run.incident_id)
    sim = db.scalar(select(Simulation).where(Simulation.run_id == run_id))
    gate = db.scalar(select(AuthorityDecision).where(AuthorityDecision.run_id == run_id))
    msgs = list(
        db.scalars(
            select(RunMessage).where(RunMessage.run_id == run_id).order_by(RunMessage.step_index)
        ).all()
    )

    lines = [
        f"# Executive Brief — {run.id}",
        "",
        f"- **Incident**: {inc.title if inc else run.id}",
        f"- **Status**: {run.status} ({run.current_stage})",
        f"- **Headline**: {run.brief_headline or 'Pending summary'}",
        f"- **Outcome**: {run.outcome_summary or 'In progress'}",
        "",
    ]
    if sim:
        lines.extend(
            [
                "## Digital Twin Forecast",
                f"- Risk Score: {sim.before_risk} -> {sim.after_risk}",
                f"- Estimated Cost: ${sim.cost_usd:,.2f} ({sim.cost_delta_pct:+.1f}%)",
                f"- Stockout / SLA Breach Prob: {sim.stockout_before_pct}% -> "
                f"{sim.stockout_after_pct}%",
                "",
            ]
        )
    if gate:
        lines.extend(
            [
                "## Authority Gate",
                f"- Verdict: **{gate.verdict}** ({gate.acting_agent_id}, {gate.agent_level})",
                f"- Reason: {gate.reason}",
                "",
            ]
        )
    lines.append("## Agent Debate Timeline")
    for m in msgs:
        lines.append(f"- **Step {m.step_index} ({m.actor_name} · {m.stage_label})**: {m.content}")

    return {
        "run_id": run.id,
        "title": inc.title if inc else run.id,
        "status": run.status,
        "markdown": "\n".join(lines),
    }
