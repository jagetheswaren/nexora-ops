from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.base import AgentOutput, BaseAgent
from app.gateway.providers import LLMProvider
from app.models import Employee, LLMCall


class StaffingProposal(AgentOutput):
    assigned_staff_count: int = Field(ge=1, le=25)
    shift_hours: float = Field(ge=1.0, le=24.0)
    overtime_cost_usd: float = Field(ge=0.0)
    sla_recovery_hours: float = Field(ge=0.5)


class HROpsAgent(BaseAgent):
    agent_id = "hr-ops"
    system_prompt = (
        "You are the NEXORA OPS HR / Ops Staffing Agent. Allocate standby shift coverage "
        "within leave policies and compute exact overtime cost from staff count and hours."
    )

    def staffing_plan(
        self,
        db: Session,
        *,
        shift_hours_needed: float,
        urgent_tickets: int,
        run_id: str,
        custom_providers: list[LLMProvider] | None = None,
    ) -> tuple[StaffingProposal, LLMCall]:
        candidates = list(
            db.scalars(
                select(Employee)
                .where(Employee.department.in_(["Support", "Operations"]))
                .limit(6)
            ).all()
        )
        roster_text = "\n".join(
            f"- {e.id} ({e.name}, {e.role}, shift={e.shift}, leave_bal={e.leave_balance}d)"
            for e in candidates
        ) or "Standby pool available"

        prompt = (
            f"Urgent tickets={urgent_tickets}, requested_hours={shift_hours_needed}.\n"
            f"Available roster ({len(candidates)} shown):\n{roster_text}\n"
            "Propose assigned_staff_count, shift_hours, overtime_cost_usd, sla_recovery_hours, "
            "citing exact staff/hour numbers."
        )
        return self.run_structured(
            db, prompt=prompt, schema=StaffingProposal, risk_score=25.0,
            complexity="low", run_id=run_id, custom_providers=custom_providers,
        )
